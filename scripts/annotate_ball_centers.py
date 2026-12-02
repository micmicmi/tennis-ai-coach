"""Prediction-blind manual ball centers, with a frozen sample and resumable labels.

Left click: visible center. A: absent. U: unlabelable. N/P: next/previous.
S: save. Q/Escape: save and quit. --prepare-only writes the sample without a GUI.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_pose import atomic_json, file_sha256, resolve_session


def fresh_sample_indices(frame_count: int, excluded: set[int]) -> list[int]:
    """Fixed half-second offset from the original uniform sample; no model-based selection."""
    return [i for i in range(15, frame_count, 30) if i not in excluded]


def prepare(run_dir: Path, output: Path, *, exclude_labels: Path | None = None) -> dict:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    session_id = manifest["session_id"]
    row, video = resolve_session(session_id)
    if manifest["status"] != "completed" or manifest["video_sha256"] != row["sha256"].upper():
        raise ValueError("Expected a completed run for the canonical video")
    if file_sha256(video) != manifest["video_sha256"]:
        raise ValueError("Source video hash mismatch")
    tracks = run_dir / "tracks.csv"
    with tracks.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    if [int(r["frame_index"]) for r in records] != list(range(int(row["frames"]))):
        raise ValueError("Track timeline differs from the source video")
    uniform = set(range(0, len(records), 30)) | {len(records) - 1}
    rejected = {
        int(r["frame_index"]) for r in records
        if r["raw_x"] and r["observed"].lower() == "false"
    }
    sampling = "every_30_frames_plus_last_and_all_raw_not_associated"
    prior_hash = None
    if exclude_labels is not None:
        prior = json.loads(exclude_labels.read_text(encoding="utf-8"))
        if prior["video_sha256"] != manifest["video_sha256"] or prior["tracks_sha256"] != file_sha256(tracks):
            raise ValueError("Excluded labels must refer to the same source and baseline")
        excluded = {label["frame_index"] for label in prior["labels"]}
        uniform = set(fresh_sample_indices(len(records), excluded))
        rejected = set()
        sampling = "every_30_frames_offset_15_excluding_prior_annotations"
        prior_hash = file_sha256(exclude_labels)
        if not uniform:
            raise ValueError("No fresh sample frames remain")
    samples = [
        {"frame_index": i, "strata": [name for name, members in (
            ("uniform", uniform), ("raw_not_associated", rejected)
        ) if i in members]}
        for i in sorted(uniform | rejected)
    ]
    payload = {
        "schema_version": 1, "session_id": session_id, "split": row["split"],
        "video_sha256": manifest["video_sha256"],
        "tracks_sha256": file_sha256(tracks), "tracking_run": str(run_dir.resolve()),
        "frame_width": 1080, "frame_height": 1920,
        "sampling": sampling,
        "prediction_blind_display": True,
        "annotator": "human_pending", "review_status": "draft",
        "labels": [{**sample, "status": "pending", "x": None, "y": None} for sample in samples],
    }
    if exclude_labels is not None:
        payload.update(
            prior_labels_sha256=prior_hash,
            prior_labels_path=str(exclude_labels.resolve()),
            scope="new_annotations_same_training_video_not_independent_session_validation",
            frozen_comparison={
                "baseline": {**manifest["settings"], "recovery_enabled": False},
                "recovery": {**manifest["settings"], "recovery_enabled": True},
            },
        )
    if output.exists():
        existing = json.loads(output.read_text(encoding="utf-8"))
        if any(existing.get(key) != payload.get(key) for key in (
            "video_sha256", "tracks_sha256", "sampling", "prior_labels_sha256"
        )):
            raise ValueError("Existing labels refer to a different sample or run")
        return existing
    atomic_json(output, payload)
    return payload


def annotate(payload: dict, output: Path, annotator: str) -> None:
    if not annotator.strip():
        raise ValueError("A nonempty annotator name is required")
    _, video = resolve_session(payload["session_id"])
    payload["annotator"] = annotator.strip()
    capture = cv2.VideoCapture(str(video))
    if not capture.isOpened():
        raise RuntimeError("Could not open source video")
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    payload.update(frame_width=width, frame_height=height)
    screen_height = ctypes.windll.user32.GetSystemMetrics(1) if sys.platform == "win32" else 1080
    scale = min(max(300, screen_height - 230) / height, 900 / width, 1)
    index = next((i for i, label in enumerate(payload["labels"])
                  if label["status"] == "pending"), 0)
    window = f"Ball centers - {output.stem}"
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
    display_width = max(500, round(width * scale))
    bottom = round(height * scale)
    buttons = [
        ("Prev [4]", "previous"), ("Next [6]", "next"),
        ("Absent [1]", "absent"), ("Unclear [2]", "unlabelable"),
        ("Save + Exit", "quit"),
    ]
    should_close = False

    def save() -> None:
        payload["review_status"] = (
            "annotated_pending_second_review"
            if all(l["status"] != "pending" for l in payload["labels"]) else "draft"
        )
        atomic_json(output, payload)

    def action(name):
        nonlocal index, should_close
        if name == "next":
            index = min(index + 1, len(payload["labels"]) - 1)
        elif name == "previous":
            index = max(index - 1, 0)
        elif name == "quit":
            should_close = True
        else:
            payload["labels"][index].update(status=name, x=None, y=None)
        save()

    def click(event, x, y, _flags, _params):
        if event != cv2.EVENT_LBUTTONDOWN:
            return
        if bottom + 55 <= y < bottom + 100:
            button_index = min(x // (display_width // len(buttons)), len(buttons) - 1)
            action(buttons[button_index][1])
            return
        if event == cv2.EVENT_LBUTTONDOWN and 0 <= x < round(width * scale) and 0 <= y < round(height * scale):
            payload["labels"][index].update(status="visible", x=round(x / scale, 2),
                                             y=round(y / scale, 2))
            save()

    cv2.setMouseCallback(window, click)
    try:
        while not should_close:
            label = payload["labels"][index]
            capture.set(cv2.CAP_PROP_POS_FRAMES, label["frame_index"])
            ok, image = capture.read()
            if not ok:
                raise RuntimeError("Could not decode sample frame")
            display = cv2.resize(image, (round(width * scale), round(height * scale)))
            if label["status"] == "visible":
                cv2.drawMarker(display, (round(label["x"] * scale), round(label["y"] * scale)),
                               (0, 255, 255), cv2.MARKER_CROSS, 16, 1)
            display = cv2.copyMakeBorder(display, 0, 110, 0,
                                        display_width - display.shape[1], cv2.BORDER_CONSTANT)
            cv2.putText(display, f"{index + 1}/{len(payload['labels'])} frame={label['frame_index']} {label['status']}",
                        (8, bottom + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.putText(display, "Click ball center, then Next. Or choose Absent / Unclear.",
                        (8, bottom + 43), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
            for button_index, (text, _) in enumerate(buttons):
                left = button_index * (display_width // len(buttons))
                right = (button_index + 1) * (display_width // len(buttons)) - 3
                cv2.rectangle(display, (left + 2, bottom + 55), (right, bottom + 100),
                              (70, 70, 70), -1)
                cv2.putText(display, text, (left + 5, bottom + 82),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
            cv2.imshow(window, display)
            key = cv2.waitKey(30) & 0xFF
            if key in (ord("q"), 27) or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key in (ord("a"), ord("A"), ord("1")):
                action("absent")
            if key in (ord("u"), ord("U"), ord("2")):
                action("unlabelable")
            if key in (ord("n"), ord("N"), ord("6"), 13, 32):
                action("next")
            if key in (ord("p"), ord("P"), ord("4")):
                action("previous")
            if key == ord("s"):
                save()
    finally:
        save()
        capture.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--annotator", default="human")
    parser.add_argument("--exclude-labels", type=Path,
                        help="Prepare a fresh fixed-offset sample excluding these annotated frames")
    args = parser.parse_args()
    sample = prepare(args.run, args.output, exclude_labels=args.exclude_labels)
    print(f"Frozen sample: {len(sample['labels'])} frames; labels: {args.output}")
    if not args.prepare_only:
        annotate(sample, args.output, args.annotator)
