"""Research-only TrackNet V1 versus the local detector on existing centre labels.

Architecture/weights: https://huggingface.co/vishnushenoy09/tracknet-v1-tennis
Preprocessing and output interpretation follow the public TrackNet V1 convention.
The checkpoints are loaded as tensors only, and no service is called during inference.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
import statistics
import sys
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "models/tracknet_v1_research/tracknet_weights.pth"
ORIENTATION = sys.argv[1] if len(sys.argv) > 1 else "stretch"
if ORIENTATION not in {"stretch", "rotate", "letterbox"}:
    raise ValueError("Expected stretch, rotate or letterbox")
OUT = ROOT / ("outputs/tracknet_center_baseline_v1.json" if ORIENTATION == "stretch"
              else f"outputs/tracknet_center_{ORIENTATION}_v2.json")
INPUTS = {
    "session01": ("data/raw/session01.mp4", "data/annotations/session01.ball_centers.v1.json", "outputs/original_regression_20261129/original_session01.jsonl"),
    "session02": ("data/raw/session02.mp4", "data/annotations/session02.ball_centers.v1.json", "outputs/sessions/181b1c92-b644-4551-a38a-146280fc423d/cache/detections.json"),
    "session06": ("data/raw/session06.mp4", "data/annotations/session06.ball_centers.v1.json", "outputs/original_regression_20261129/original_session06.jsonl"),
}


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class ConvBlock(nn.Module):
    def __init__(self, inputs: int, outputs: int):
        super().__init__()
        self.block = nn.Sequential(nn.Conv2d(inputs, outputs, 3, padding=1), nn.ReLU(), nn.BatchNorm2d(outputs))

    def forward(self, value):
        return self.block(value)


class TrackNetV1(nn.Module):
    def __init__(self):
        super().__init__()
        channels = (9, 64, 64, 128, 128, 256, 256, 256, 512, 512, 512, 256, 256, 256, 128, 128, 64, 64, 256)
        for index, (src, dst) in enumerate(itertools.pairwise(channels), 1):
            setattr(self, f"conv{index}", ConvBlock(src, dst))
        for index in range(1, 4):
            setattr(self, f"pool{index}", nn.MaxPool2d(2, 2))
            setattr(self, f"ups{index}", nn.Upsample(scale_factor=2))

    def forward(self, value):
        batch = value.shape[0]
        for index in range(1, 19):
            value = getattr(self, f"conv{index}")(value)
            if index in (2, 4, 7):
                value = getattr(self, f"pool{(2, 4, 7).index(index)+1}")(value)
            if index in (10, 13, 15):
                value = getattr(self, f"ups{(10, 13, 15).index(index)+1}")(value)
        return value.reshape(batch, 256, -1)


def point(class_map, width, height):
    heat = class_map.reshape(360, 640).astype(np.uint8)
    count, labels, stats, centers = cv2.connectedComponentsWithStats((heat > 127).astype(np.uint8))
    components = []
    for index in range(1, count):
        area = int(stats[index, cv2.CC_STAT_AREA])
        if 2 <= area <= 100:
            peak = float(heat[labels == index].max())
            components.append((peak + min(area, 20) * 1.5, index))
    if not components:
        return None
    _, index = max(components)
    x, y = centers[index]
    return [float(x * width / 640), float(y * height / 360)]


def prepare_frame(frame):
    if ORIENTATION == "rotate":
        frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    if ORIENTATION != "letterbox":
        return cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA)
    h, w = frame.shape[:2]
    scale = min(640 / w, 360 / h)
    tw, th = max(1, round(w * scale)), max(1, round(h * scale))
    canvas = np.zeros((360, 640, 3), dtype=np.uint8)
    left, top = (640-tw)//2, (360-th)//2
    canvas[top:top+th, left:left+tw] = cv2.resize(frame, (tw, th), interpolation=cv2.INTER_AREA)
    return canvas


def restore_point(heatmap, width, height):
    if ORIENTATION == "stretch":
        return point(heatmap, width, height)
    if ORIENTATION == "rotate":
        p = point(heatmap, height, width)
        return [p[1], height-1-p[0]] if p else None
    scale = min(640/width, 360/height)
    tw, th = max(1, round(width*scale)), max(1, round(height*scale))
    p = point(heatmap, 640, 360)
    if p is None:
        return None
    # Use the actual rounded dimensions, not the pre-rounding scale.
    x = (p[0]-(640-tw)//2) * width / tw
    y = (p[1]-(360-th)//2) * height / th
    return [x, y] if 0 <= x < width and 0 <= y < height else None


def load_baseline(path: Path):
    if path.suffix == ".jsonl":
        return [json.loads(line)["predictions"]["predictions"] for line in path.read_text(encoding="utf-8").splitlines()]
    return [frame["predictions"] for frame in json.loads(path.read_text(encoding="utf-8"))["frames"]]


def metrics(records):
    visible = [r for r in records if r["status"] == "visible"]
    absent = [r for r in records if r["status"] == "absent"]
    output = {}
    for method in ("tracknet", "rfdetr"):
        distances = [r[method]["error_px"] for r in visible if r[method]["error_px"] is not None]
        output[method] = {"visible_samples": len(visible), "visible_with_position": len(distances),
            "within_30px": sum(d <= 30 for d in distances),
            "visible_without_position": len(visible) - len(distances),
            "median_error_px": statistics.median(distances) if distances else None,
            "absent_samples": len(absent), "positions_on_absent": sum(r[method]["position"] is not None for r in absent)}
    return output


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")
    model = TrackNetV1().to("cuda")
    model.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True), strict=True)
    model.eval()
    result = {"model": "TrackNet V1 public pretrained, no fine tuning", "weights_sha256": sha(WEIGHTS),
        "preprocessing": f"three BGR frames newest-first; {ORIENTATION} into 640x360",
        "selection": "class argmax >127, connected component area 2..100, highest peak + 1.5*min(area,20)",
        "position_tolerance_px": 30, "first_two_frames_excluded": True,
        "scope": ("reviewed wall impact points, not ball-centre labels; development videos; no generalization claim"
                  if any(name.startswith("youtube") for name in INPUTS) else
                  "existing stratified centre labels; train videos; no independent review or generalization claim"),
        "sessions": {}}
    for name, (video_path, labels_path, baseline_path) in INPUTS.items():
        video, annotation, baseline = ROOT / video_path, ROOT / labels_path, ROOT / baseline_path
        labels = json.loads(annotation.read_text(encoding="utf-8"))
        if labels["video_sha256"].lower() != sha(video):
            raise ValueError(f"Video hash mismatch: {name}")
        by_index = {row["frame_index"]: row for row in labels["labels"] if row["frame_index"] >= 2}
        baseline_frames = load_baseline(baseline)
        capture = cv2.VideoCapture(str(video))
        if not capture.isOpened():
            raise RuntimeError(f"Cannot open {video}")
        width, height = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if (width, height) != (labels["frame_width"], labels["frame_height"]):
            raise ValueError(f"Resolution mismatch: {name}")
        if int(capture.get(cv2.CAP_PROP_FRAME_COUNT)) != len(baseline_frames):
            raise ValueError(f"Baseline frame count mismatch: {name}")
        recent, records, index = deque(maxlen=3), [], 0
        start = time.monotonic()
        with torch.inference_mode():
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                recent.append(prepare_frame(frame))
                if index in by_index:
                    target = by_index[index]
                    stacked = np.concatenate(tuple(reversed(recent)), axis=2)
                    tensor = torch.from_numpy(np.moveaxis(stacked.astype(np.float32)/255, 2, 0)[None]).to("cuda")
                    heatmap = model(tensor).argmax(dim=1).cpu().numpy()[0]
                    tracknet = restore_point(heatmap, width, height)
                    balls = [v for v in baseline_frames[index] if v["class"] == "tennis_ball" and v["confidence"] >= .5]
                    chosen = max(balls, key=lambda v: v["confidence"], default=None)
                    raw = [float(chosen["x"]), float(chosen["y"])] if chosen else None
                    def detail(position, label=target):
                        error = math.hypot(position[0]-label["x"], position[1]-label["y"]) if position and label["status"] == "visible" else None
                        return {"position": position, "error_px": error}
                    records.append({"frame_index": index, "status": target["status"], "strata": target["strata"],
                                    "tracknet": detail(tracknet), "rfdetr": detail(raw),
                                    "heatmap_max_class": int(heatmap.max()),
                                    "heatmap_pixels_over_127": int(np.count_nonzero(heatmap > 127))})
                index += 1
        capture.release()
        if index != len(baseline_frames) or len(records) != len(by_index):
            raise ValueError(f"Incomplete sample: {name}")
        result["sessions"][name] = {"video_sha256": sha(video), "labels_sha256": sha(annotation),
            "baseline_sha256": sha(baseline), "label_review_status": labels["review_status"],
            "elapsed_seconds": round(time.monotonic()-start, 2), "metrics": metrics(records), "records": records}
        print(name, json.dumps(result["sessions"][name]["metrics"]), flush=True)
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
