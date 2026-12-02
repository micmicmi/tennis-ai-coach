"""Run the existing TrackNet checkpoint locally on the user's two shorts.

Outputs are raw positions only; no physical event, accuracy or confidence claim.
"""
from __future__ import annotations

import json
import time
from collections import deque
from pathlib import Path

import cv2
import evaluate_tracknet_centers as tracknet
import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/incoming/youtube_20261129_new"
OUT = ROOT / "outputs/tracknet_new_shorts_v1"


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")
    protocol = json.loads((SOURCE / "diagnostic_protocol.json").read_text(encoding="utf-8"))
    for item in protocol["inputs"].values():
        if tracknet.sha(SOURCE / item["file"]) != item["sha256"]:
            raise ValueError("Video changed since diagnostic protocol")
    model = tracknet.TrackNetV1().to("cuda")
    model.load_state_dict(torch.load(tracknet.WEIGHTS, map_location="cpu", weights_only=True), strict=True)
    model.eval()
    OUT.mkdir(parents=True)
    result = {"weights_sha256": tracknet.sha(tracknet.WEIGHTS), "orientation": tracknet.ORIENTATION,
              "scope": "raw detections only; no event labels, no recall or precision",
              "videos": {}}
    for name, item in protocol["inputs"].items():
        path = SOURCE / item["file"]
        cap = cv2.VideoCapture(str(path))
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open {path}")
        width, height = int(cap.get(3)), int(cap.get(4))
        expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if (width, height) != (item["frame_width"], item["frame_height"]):
            raise ValueError("Unexpected dimensions")
        recent, index, found = deque(maxlen=3), 0, 0
        started = time.monotonic()
        output_path = OUT / f"{name}.jsonl"
        with output_path.open("x", encoding="utf-8") as stream, torch.inference_mode():
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                recent.append(tracknet.prepare_frame(frame))
                position = None
                if len(recent) == 3:
                    stacked = np.concatenate(tuple(reversed(recent)), axis=2)
                    tensor = torch.from_numpy(np.moveaxis(stacked.astype(np.float32)/255, 2, 0)[None]).to("cuda")
                    heat = model(tensor).argmax(dim=1).cpu().numpy()[0]
                    position = tracknet.restore_point(heat, width, height)
                    found += position is not None
                stream.write(json.dumps({"frame_index": index, "position": position}) + "\n")
                index += 1
                if index % 100 == 0:
                    print(f"{name}: {index}/{expected}", flush=True)
        cap.release()
        if index != expected:
            raise ValueError(f"Incomplete read: {name} {index}/{expected}")
        result["videos"][name] = {"video_sha256": item["sha256"], "frames": index,
            "first_two_frames_unavailable": True, "positions_reported": found,
            "positions_sha256": tracknet.sha(output_path), "seconds": round(time.monotonic()-started, 2)}
        print(name, result["videos"][name], flush=True)
    (OUT / "summary.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
