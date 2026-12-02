"""Create an evidence comparison from the same original frame and saved track outputs."""

import csv
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_pose import atomic_json, file_sha256


def main() -> None:
    frame_index = 590
    video = ROOT / "data/raw/session01.mp4"
    experiment = ROOT / "artifacts/runs/tracking/session01/recovery-v2"
    output = ROOT / "reports/process/stages/10-kalman-baseline/recovery-comparison-590.jpg"
    capture = cv2.VideoCapture(str(video))
    capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, original = capture.read()
    capture.release()
    if not ok:
        raise RuntimeError("Could not decode comparison frame")
    # Identical source crop in both panels, selected to show the ball and stale prediction.
    x1, y1, x2, y2 = 350, 750, 1000, 1590
    panels = {}
    positions = {}
    for name, color, panel_number in (
        ("baseline", (0, 145, 230), "1"), ("recovery", (45, 180, 0), "2")
    ):
        with (experiment / f"{name}.csv").open(encoding="utf-8", newline="") as handle:
            record = next(r for r in csv.DictReader(handle) if int(r["frame_index"]) == frame_index)
        x, y = float(record["x"]), float(record["y"])
        positions[name] = {"x": x, "y": y, "status": record["status"]}
        panel = original[y1:y2, x1:x2].copy()
        point = (round(x - x1), round(y - y1))
        cv2.circle(panel, point, 37, (255, 255, 255), 6, cv2.LINE_AA)
        cv2.circle(panel, point, 37, color, 3, cv2.LINE_AA)
        cv2.drawMarker(panel, point, color, cv2.MARKER_CROSS, 20, 3, cv2.LINE_AA)
        cv2.rectangle(panel, (18, 18), (82, 82), (30, 41, 59), -1)
        cv2.putText(panel, panel_number, (38, 64), cv2.FONT_HERSHEY_SIMPLEX,
                    1.25, (255, 255, 255), 2, cv2.LINE_AA)
        panels[name] = cv2.copyMakeBorder(panel, 0, 0, 6, 6, cv2.BORDER_CONSTANT,
                                         value=(255, 255, 255))
    output.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(output), cv2.hconcat([panels["recovery"], panels["baseline"]])):
        raise RuntimeError("Could not write comparison image")
    atomic_json(output.with_suffix(".json"), {
        "session_id": "session01", "frame_index": frame_index,
        "video_sha256": file_sha256(video), "crop_xyxy": [x1, y1, x2, y2],
        "left_panel": "recovery", "right_panel": "baseline", "track_positions": positions,
        "source_tracks": {name: file_sha256(experiment / f"{name}.csv") for name in panels},
        "image_sha256": file_sha256(output),
        "interpretation": "same_frame_same_crop_model_outputs_not_manual_ground_truth",
    })
    print(output)


if __name__ == "__main__":
    main()
