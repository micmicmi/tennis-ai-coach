"""Run the local detector in its own Python environment using a framed pipe."""
from __future__ import annotations

import contextlib
import json
import os
import struct
import sys
from pathlib import Path

import cv2
import numpy as np

CLASSES = ("player", "tennis_ball", "tennis_racket")
THRESHOLD_MAGIC = b"THR\x00"


def _detect_class_id_offset(weights_path: Path) -> int:
    meta_path = weights_path.parent / "model_metadata.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("class_id_offset") in (0, 1):
                return int(meta["class_id_offset"])
        except (OSError, ValueError):
            pass
    if "zero_based" in weights_path.name.lower():
        return 0
    import torch

    ckpt = torch.load(weights_path, map_location="cpu", weights_only=False)
    bias = ckpt.get("model", {}).get("class_embed.bias")
    if bias is not None and len(bias) == len(CLASSES) + 1:
        return 1 if int(bias.argmin().item()) == 0 else 0
    return 0


def read_exact(stream, size):
    data = bytearray()
    while len(data) < size:
        chunk = stream.read(size - len(data))
        if not chunk:
            raise EOFError("Incomplete detector request")
        data.extend(chunk)
    return bytes(data)


def main():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("DO_NOT_TRACK", "1")
    output = sys.stdout.buffer
    source = sys.stdin.buffer
    with contextlib.redirect_stdout(sys.stderr):
        import torch
        from rfdetr import RFDETRSmall

        weights_path = Path(sys.argv[1])
        requested_device = sys.argv[2]
        device = (
            ("cuda" if torch.cuda.is_available() else "cpu")
            if requested_device == "auto"
            else requested_device
        )
        class_offset = _detect_class_id_offset(weights_path)
        model = RFDETRSmall(pretrain_weights=str(weights_path), num_classes=3, device=device)
        predictor = model.inference(compile=False)
        del model
        default_threshold = float(sys.argv[3])
        while header := source.read(4):
            size = struct.unpack("!I", header)[0]
            if size < 8:
                raise ValueError("Invalid detector frame header")
            prefix = read_exact(source, 8)
            req_threshold = default_threshold
            if prefix == b"\x89PNG\r\n\x1a\n":
                # Compatibility with an already-running server until it is restarted.
                frame = cv2.imdecode(np.frombuffer(prefix + read_exact(source, size - 8), dtype=np.uint8), cv2.IMREAD_COLOR)
                if frame is None:
                    raise ValueError("Could not decode detector frame")
            elif prefix[:4] == THRESHOLD_MAGIC:
                req_threshold = float(struct.unpack("!f", prefix[4:8])[0])
                if size < 16:
                    raise ValueError("Invalid custom-threshold detector frame header")
                height, width = struct.unpack("!II", read_exact(source, 8))
                if not height or not width or size - 16 != height * width * 3:
                    raise ValueError("Invalid custom-threshold detector frame dimensions")
                frame = np.frombuffer(read_exact(source, size - 16), dtype=np.uint8).reshape(height, width, 3)
            else:
                height, width = struct.unpack("!II", prefix)
                if not height or not width or size - 8 != height * width * 3:
                    raise ValueError("Invalid detector frame dimensions")
                frame = np.frombuffer(read_exact(source, size - 8), dtype=np.uint8).reshape(height, width, 3)
            predictions = predictor.predict(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), threshold=req_threshold)
            rows = []
            for box, score, class_id in zip(predictions.xyxy, predictions.confidence, predictions.class_id):
                category = int(class_id) - class_offset
                if category not in range(len(CLASSES)):
                    continue
                x1, y1, x2, y2 = map(float, box)
                rows.append([CLASSES[category], float(score), x1, y1, x2, y2])
            payload = json.dumps(rows, allow_nan=False).encode("utf-8")
            output.write(struct.pack("!I", len(payload)) + payload)
            output.flush()


if __name__ == "__main__":
    main()
