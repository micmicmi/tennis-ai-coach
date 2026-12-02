"""Generate TrackNet points for pairing research using local, verified videos."""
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
OUT = ROOT / "outputs/tracknet_pairing_research_20261129"


def main():
    if tracknet.ORIENTATION != "letterbox":
        raise ValueError("Run with the letterbox argument")
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable")
    youtube = json.loads((ROOT / "outputs/youtube_01_03_comparison_20261129/manifest.json").read_text(encoding="utf-8"))
    regression = json.loads((ROOT / "outputs/original_regression_20261129/manifest.json").read_text(encoding="utf-8"))
    inputs = {f"youtube{k}": v for k, v in youtube["videos"].items()}
    inputs["session01"] = regression["videos"]["session01"]
    for item in inputs.values():
        if tracknet.sha(ROOT / item["path"]) != item["sha256"]:
            raise ValueError("Video hash mismatch")
    model = tracknet.TrackNetV1().to("cuda")
    model.load_state_dict(torch.load(tracknet.WEIGHTS, map_location="cpu", weights_only=True), strict=True)
    model.eval()
    OUT.mkdir(parents=True)
    manifest = {"orientation": tracknet.ORIENTATION, "weights_sha256": tracknet.sha(tracknet.WEIGHTS),
                "scope": "research only; positions are not validated events or probabilities", "videos": {}}
    (OUT / "protocol.json").write_text(json.dumps({"inputs": inputs, **manifest}, indent=2) + "\n", encoding="utf-8")
    for name, item in inputs.items():
        cap = cv2.VideoCapture(str(ROOT / item["path"]))
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open video {name}")
        width, height = int(cap.get(3)), int(cap.get(4))
        expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        recent, index, found = deque(maxlen=3), 0, 0
        started = time.monotonic()
        path = OUT / f"{name}.jsonl"
        try:
            with path.open("x", encoding="utf-8") as stream, torch.inference_mode():
                while True:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    recent.append(tracknet.prepare_frame(frame))
                    position = None
                    if len(recent) == 3:
                        stacked = np.concatenate(tuple(reversed(recent)), axis=2)
                        tensor = torch.from_numpy(np.moveaxis(stacked.astype(np.float32) / 255, 2, 0)[None]).to("cuda")
                        heat = model(tensor).argmax(dim=1).cpu().numpy()[0]
                        position = tracknet.restore_point(heat, width, height)
                        found += position is not None
                    stream.write(json.dumps({"frame_index": index, "position": position}) + "\n")
                    index += 1
                    if index % 200 == 0:
                        print(f"{name}: {index}/{expected}", flush=True)
        finally:
            cap.release()
        if index != expected:
            raise ValueError(f"Incomplete read: {name} {index}/{expected}")
        manifest["videos"][name] = {"video_sha256": item["sha256"], "frames": index,
            "first_two_frames_unavailable": True, "positions_reported": found,
            "positions_sha256": tracknet.sha(path), "seconds": round(time.monotonic() - started, 2)}
        print(name, "completed", manifest["videos"][name], flush=True)
    (OUT / "summary.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
