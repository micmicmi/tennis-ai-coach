"""RF-DETR inference in a persistent local process with an isolated environment."""
from __future__ import annotations

import hashlib
import json
import os
import queue
import struct
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from .models import Detection, FrameDetections


class DetectorCancelled(Exception):
    """The analysis was cancelled while the detector was processing a frame."""


class LocalDetector:
    # The scan may process Pose while this detector works on the next frame.
    supports_pipeline_overlap = True
    supports_threshold_override = True

    def __init__(self, python: Path, worker: Path, weights: Path, device: str, confidence: float):
        for path in (python, worker, weights):
            if not path.is_file():
                raise FileNotFoundError(f"Local detector file is missing: {path}")
        with weights.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        self.model_id = f"local-rfdetr-sha256:{digest}:confidence:{confidence}"
        self.cancellation_check: Callable[[], bool] = lambda: False
        self._first_prediction = True
        self.process = subprocess.Popen(
            [str(python), "-u", str(worker), str(weights), device, str(confidence)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def predict(
        self,
        frame_bgr: Any,
        frame_index: int = 0,
        *,
        threshold: float | None = None,
    ) -> FrameDetections:
        height, width = frame_bgr.shape[:2]
        if frame_bgr.dtype != np.uint8 or frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
            raise ValueError("Detector frame must be an 8-bit BGR image")
        assert self.process.stdin and self.process.stdout
        raw_bytes = np.ascontiguousarray(frame_bgr).tobytes()
        if threshold is None:
            payload = struct.pack("!II", height, width) + raw_bytes
        else:
            payload = b"THR\x00" + struct.pack("!fII", float(threshold), height, width) + raw_bytes
        result: queue.Queue[tuple[bytes | None, Exception | None]] = queue.Queue(maxsize=1)

        def exchange() -> None:
            try:
                self.process.stdin.write(struct.pack("!I", len(payload)) + payload)
                self.process.stdin.flush()
                header = self.process.stdout.read(4)
                if len(header) != 4:
                    raise RuntimeError("Local detector stopped before returning a prediction; check the server log")
                size = struct.unpack("!I", header)[0]
                if size > 10_000_000:
                    raise RuntimeError("Invalid response from local detector")
                response = self.process.stdout.read(size)
                if len(response) != size:
                    raise RuntimeError("Incomplete response from local detector")
                result.put((response, None))
            except (OSError, ValueError, RuntimeError, struct.error) as exc:
                result.put((None, exc))

        thread = threading.Thread(target=exchange, daemon=True)
        thread.start()
        timeout = 300 if self._first_prediction else 60
        deadline = time.monotonic() + timeout
        while True:
            if self.cancellation_check():
                self._terminate()
                thread.join(timeout=5)
                raise DetectorCancelled("Local detection cancelled")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self._terminate()
                thread.join(timeout=5)
                raise TimeoutError(f"Local detector did not respond within {timeout} seconds; check the server log")
            try:
                response, error = result.get(timeout=min(0.2, remaining))
                break
            except queue.Empty:
                continue
        if error is not None:
            raise RuntimeError("Local detector process failed; check the server log") from error
        assert response is not None
        self._first_prediction = False
        detections = []
        for label, confidence, x1, y1, x2, y2 in json.loads(response):
            if x2 > x1 and y2 > y1:
                detections.append(Detection(label, confidence, (x1+x2)/2, (y1+y2)/2, x2-x1, y2-y1))
        return FrameDetections(frame_index, width, height, tuple(detections))

    def _terminate(self) -> None:
        if self.process.poll() is not None:
            return
        if os.name == "nt":
            # A Windows venv launcher may have a separate Python child holding the pipes.
            try:
                subprocess.run(
                    ["taskkill", "/PID", str(self.process.pid), "/T", "/F"],
                    capture_output=True, check=False, timeout=5,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except (OSError, subprocess.TimeoutExpired):
                pass
        if self.process.poll() is None:
            self.process.kill()

    def close(self) -> None:
        # A cancelled exchange may still hold the buffered stdin lock while
        # writing a large frame. Stop the child before closing its pipes.
        self._terminate()
        if self.process.stdin:
            self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._terminate()
            self.process.wait()
        if self.process.stdout:
            self.process.stdout.close()
