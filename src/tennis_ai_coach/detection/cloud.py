# מטרת הקובץ: קריאות לספק הזיהוי בענן והמרת פלטיו למבנה המקומי.
"""Cloud HTTP object-detection client and JSON detection cache for uploaded videos."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import httpx

from .models import Detection, FrameDetections


class RoboflowCloudDetector:
    """Call Roboflow Serverless Hosted Inference and emit provider-independent detections."""

    supports_threshold_override = True

    def __init__(
        self,
        api_url: str,
        api_key: str,
        model_id: str,
        confidence: float = 0.50,
        *,
        timeout: float = 30.0,
        client: httpx.Client | None = None,
    ) -> None:
        """Configure inference and track ownership of the optional HTTP client."""
        if not model_id or "/" not in model_id.strip("/"):
            raise ValueError("ROBOFLOW_MODEL_ID must be formatted as '<workspace>/<model>'")
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.model_id = model_id.strip("/")
        self.confidence = float(confidence)
        self.timeout = float(timeout)
        self._owns_client = client is None
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self.client = client or httpx.Client(timeout=self.timeout, headers=headers)

    def clone(self) -> RoboflowCloudDetector:
        """Create a dedicated HTTP client per worker thread."""
        return RoboflowCloudDetector(
            self.api_url,
            self.api_key,
            self.model_id,
            self.confidence,
            timeout=self.timeout,
        )

    def close(self) -> None:
        """Close the HTTP client only when this detector created it."""
        if self._owns_client:
            self.client.close()

    def predict(
        self,
        frame_bgr: Any,
        frame_index: int = 0,
        *,
        threshold: float | None = None,
    ) -> FrameDetections:
        """Send a frame for inference and convert supported boxes into local detections."""
        effective_conf = self.confidence if threshold is None else float(threshold)
        height, width = frame_bgr.shape[:2]
        ok, encoded = cv2.imencode(".jpg", frame_bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if not ok:
            raise RuntimeError(f"Failed to encode frame {frame_index} for inference")
        payload_b64 = base64.b64encode(encoded.tobytes()).decode("ascii")
        url = f"{self.api_url}/{self.model_id}"
        response = self.client.post(
            url,
            params={"confidence": effective_conf},
            content=payload_b64,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        body = response.json()
        if isinstance(body, list) and body:
            body = body[0]
        if not isinstance(body, dict):
            return FrameDetections(frame_index=frame_index, frame_width=width, frame_height=height)

        detections: list[Detection] = []
        for item in body.get("predictions", []):
            if not isinstance(item, dict):
                continue
            conf = float(item.get("confidence", 0.0))
            if conf < effective_conf:
                continue
            label = str(item.get("class") or item.get("class_name") or item.get("label") or "").strip()
            if not label:
                continue
            if {"x", "y", "width", "height"}.issubset(item):
                cx, cy = float(item["x"]), float(item["y"])
                bw, bh = float(item["width"]), float(item["height"])
            # Providers may return corners instead of center and dimensions.
            elif {"x1", "y1", "x2", "y2"}.issubset(item):
                x1, y1, x2, y2 = (float(item[k]) for k in ("x1", "y1", "x2", "y2"))
                cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
                bw, bh = x2 - x1, y2 - y1
            else:
                continue
            if bw <= 0.0 or bh <= 0.0:
                continue
            detections.append(
                Detection(
                    label=label,
                    confidence=min(1.0, max(0.0, conf)),
                    x=cx,
                    y=cy,
                    width=bw,
                    height=bh,
                )
            )
        return FrameDetections(
            frame_index=frame_index,
            frame_width=width,
            frame_height=height,
            detections=tuple(detections),
        )


def save_detection_cache(
    path: str | Path,
    *,
    video_path: str | Path,
    model_id: str | None,
    frames: tuple[FrameDetections, ...] | list[FrameDetections],
) -> None:
    """Persist per-frame detections cleanly for local debugging and cached reruns."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": 2,
        "video": str(video_path),
        "video_sha256": _video_hash(video_path),
        "model_id": model_id,
        "frame_count": len(frames),
        "frames": [
            {
                "frame_index": frame.frame_index,
                "frame_width": frame.frame_width,
                "frame_height": frame.frame_height,
                "predictions": [
                    {
                        "class": det.label,
                        "confidence": det.confidence,
                        "x": det.x,
                        "y": det.y,
                        "width": det.width,
                        "height": det.height,
                    }
                    for det in frame.detections
                ],
            }
            for frame in frames
        ],
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _video_hash(path: str | Path) -> str:
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_detection_cache(path: str | Path) -> tuple[FrameDetections, ...]:
    """Load cached per-frame detections saved by `save_detection_cache`."""
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    raw_frames = payload.get("frames")
    if not isinstance(raw_frames, list):
        raise TypeError(f"Invalid detection cache: {path}")
    out: list[FrameDetections] = []
    for index, record in enumerate(raw_frames):
        dets = tuple(
            Detection(
                label=str(p["class"]),
                confidence=float(p["confidence"]),
                x=float(p["x"]),
                y=float(p["y"]),
                width=float(p["width"]),
                height=float(p["height"]),
            )
            for p in record.get("predictions", [])
        )
        out.append(
            FrameDetections(
                frame_index=int(record.get("frame_index", index)),
                frame_width=record.get("frame_width"),
                frame_height=record.get("frame_height"),
                detections=dets,
            )
        )
    return tuple(out)
