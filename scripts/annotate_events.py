"""Frame-accurate, prediction-blind annotation UI for tennis events.

The tool never loads model predictions. It reads one source video and one v2
annotation file, verifies their identities, and writes only explicit human labels.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import cv2
except ImportError as error:  # pragma: no cover - exercised by the operator environment
    raise SystemExit(
        "OpenCV is required for the annotation UI. Install the 'annotation' extra: "
        "python -m pip install -e .[annotation]"
    ) from error


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.calibration import (  # noqa: E402
    MAX_PLAYER_WALL_DISTANCE_M,
    MIN_PLAYER_WALL_DISTANCE_M,
    WallHomography,
    validate_player_wall_distance,
)


RAW_DIR = ROOT / "data/raw"
ANNOTATION_DIR = ROOT / "data/annotations"
SEALED_TEST_DIR = ANNOTATION_DIR / "sealed_test"
CALIBRATION_DIR = ROOT / "data/calibration"
SEALED_TEST_CALIBRATION_DIR = CALIBRATION_DIR / "sealed_test"
MAX_PAIR_GAP_SECONDS = 3.0

KEY_ALIASES = {
    "a": {"a", "A", "ש"},
    "d": {"d", "D", "ג"},
    "j": {"j", "J", "ח"},
    "l": {"l", "L", "ך"},
    "c": {"c", "C", "ב"},
    "i": {"i", "I", "ן"},
    "f": {"f", "F", "כ"},
    "b": {"b", "B", "נ"},
    "u": {"u", "U", "ו"},
    "x": {"x", "X", "ס"},
    "s": {"s", "S", "ד"},
    "q": {"q", "Q", "/"},
}


def canonical_key(key_code: int) -> str | None:
    """Convert OpenCV key codes to stable actions across case and HE/EN layouts."""
    special = {
        27: "escape",
        32: "space",
        9: "tab",
        2424832: "left",
        2555904: "right",
    }
    if key_code in special:
        return special[key_code]
    for candidate in (key_code, key_code & 0xFF):
        if candidate in (ord("1"), ord("2"), ord("3")):
            return chr(candidate)
        if not 0 <= candidate <= 0x10FFFF:
            continue
        character = chr(candidate)
        for action, aliases in KEY_ALIASES.items():
            if character in aliases:
                return action
    return None


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def annotation_path(session_id: str, allow_test: bool) -> Path:
    if session_id == "session05":
        if not allow_test:
            raise ValueError("session05 is sealed; pass --allow-test only for independent labeling")
        return SEALED_TEST_DIR / f"{session_id}.annotations.v2.json"
    return ANNOTATION_DIR / f"{session_id}.annotations.v2.json"


def calibration_path(session_id: str, allow_test: bool) -> Path:
    if session_id == "session05":
        if not allow_test:
            raise ValueError("session05 is sealed; pass --allow-test only for independent labeling")
        return SEALED_TEST_CALIBRATION_DIR / f"{session_id}.wall.v1.json"
    return CALIBRATION_DIR / f"{session_id}.wall.v1.json"


def save_calibration_metadata(path: Path, payload: dict) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def confirm_player_wall_distance(
    session_id: str,
    calibration: Path,
    payload: dict,
    supplied_distance_m: float | None,
) -> float:
    """Confirm the session distance before annotation and persist corrections."""
    saved_value = payload.get("player_wall_distance_m")
    saved_distance = (
        validate_player_wall_distance(saved_value) if saved_value is not None else None
    )
    if supplied_distance_m is not None:
        distance_m = validate_player_wall_distance(supplied_distance_m)
    else:
        while True:
            if saved_distance is None:
                prompt = (
                    f"{session_id} player-to-wall distance "
                    f"[{MIN_PLAYER_WALL_DISTANCE_M:.1f}-{MAX_PLAYER_WALL_DISTANCE_M:.1f} m]: "
                )
            else:
                prompt = (
                    f"{session_id} player-to-wall distance is {saved_distance:.2f} m. "
                    "Press Enter to confirm or type a corrected value: "
                )
            raw_value = input(prompt).strip()
            if not raw_value and saved_distance is not None:
                distance_m = saved_distance
                break
            try:
                distance_m = validate_player_wall_distance(float(raw_value))
                break
            except (TypeError, ValueError) as error:
                print(f"Invalid distance: {error}")

    if saved_distance != distance_m or payload.get("player_wall_distance_source") is None:
        payload["player_wall_distance_m"] = distance_m
        payload["player_wall_distance_source"] = "manual_user_input"
        save_calibration_metadata(calibration, payload)
        print(f"Updated {calibration.relative_to(ROOT)} with distance {distance_m:.2f} m")
    else:
        print(f"Confirmed player-to-wall distance: {distance_m:.2f} m")
    return distance_m


def load_inputs(
    session_id: str,
    allow_test: bool,
    supplied_distance_m: float | None,
) -> tuple[Path, Path, dict, dict]:
    if session_id == "session07":
        raise ValueError("session07 is excluded from the active experiment")
    video = RAW_DIR / f"{session_id}.mp4"
    truth = annotation_path(session_id, allow_test)
    calibration = calibration_path(session_id, allow_test)
    if not video.exists():
        raise FileNotFoundError(video)
    if not truth.exists():
        raise FileNotFoundError(f"Create the template first: {truth}")
    if not calibration.exists():
        raise FileNotFoundError(
            f"Calibrate the wall before annotation: {calibration.relative_to(ROOT)}"
        )
    payload = json.loads(truth.read_text(encoding="utf-8"))
    calibration_payload = json.loads(calibration.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 2 or payload.get("session_id") != session_id:
        raise ValueError("Annotation file does not match session or schema v2")
    actual_hash = sha256(video)
    if actual_hash != payload["video_sha256"]:
        raise ValueError("Video SHA256 does not match the annotation contract")
    if calibration_payload.get("session_id") != session_id:
        raise ValueError("Wall calibration belongs to a different session")
    if calibration_payload.get("video_sha256") != actual_hash:
        raise ValueError("Wall calibration belongs to different video contents")
    confirm_player_wall_distance(
        session_id,
        calibration,
        calibration_payload,
        supplied_distance_m,
    )
    return video, truth, payload, calibration_payload


def next_number(events: list[dict], prefix: str, field: str) -> int:
    numbers = []
    for event in events:
        value = event.get(field, "")
        if value.startswith(prefix):
            try:
                numbers.append(int(value.rsplit("_", 1)[1]))
            except ValueError:
                pass
    return max(numbers, default=0) + 1


def active_event(events: list[dict], frame: int) -> dict | None:
    matches = [event for event in events if event["frame"] == frame]
    return matches[-1] if matches else None


def selected_or_current_event(
    events: list[dict], selected_id: str | None, frame: int
) -> dict | None:
    selected = next(
        (
            event
            for event in events
            if event["event_id"] == selected_id and event["frame"] == frame
        ),
        None,
    )
    return selected or active_event(events, frame)


def new_event(events: list[dict], event_type: str, frame: int, fps: float) -> dict:
    event_number = next_number(events, f"{event_type}_", "event_id")
    shot_id: str
    if event_type == "wall_impact":
        max_gap = round(MAX_PAIR_GAP_SECONDS * fps)
        candidates = [
            event
            for event in events
            if event["event_type"] == "contact"
            and 0 < frame - event["frame"] <= max_gap
            and not any(
                other["event_type"] == "wall_impact"
                and other["shot_id"] == event["shot_id"]
                for other in events
            )
        ]
        shot_id = max(candidates, key=lambda item: item["frame"])["shot_id"] if candidates else ""
    else:
        shot_id = ""
    if not shot_id:
        shot_number = next_number(events, "shot_", "shot_id")
        shot_id = f"shot_{shot_number:04d}"
    return {
        "event_id": f"{event_type}_{event_number:04d}",
        "shot_id": shot_id,
        "event_type": event_type,
        "frame": frame,
        "timestamp_seconds": round(frame / fps, 6),
        "certainty": "certain",
        "stroke": "abstain" if event_type == "contact" else "not_applicable",
        "image_point": None,
        "notes": "",
    }


def validate_before_save(payload: dict) -> None:
    events = payload["events"]
    ids = [event["event_id"] for event in events]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate event_id")
    seen_type_frame: set[tuple[str, int]] = set()
    for event in events:
        frame = event["frame"]
        key = (event["event_type"], frame)
        if key in seen_type_frame:
            raise ValueError(f"Duplicate {event['event_type']} at frame {frame}")
        seen_type_frame.add(key)
        if not 0 <= frame < payload["total_frames"]:
            raise ValueError(f"Frame outside video: {frame}")
        expected = round(frame / payload["fps"], 6)
        if abs(event["timestamp_seconds"] - expected) > 1e-6:
            raise ValueError(f"Timestamp/frame mismatch in {event['event_id']}")
        if event["event_type"] == "wall_impact" and event["stroke"] != "not_applicable":
            raise ValueError("wall_impact stroke must be not_applicable")


def complete_review(payload: dict, reviewer: str) -> None:
    """Mark an explicitly saved second pass without claiming independent review."""
    reviewer = reviewer.strip()
    if not reviewer:
        raise ValueError("Reviewer name must not be empty")
    payload["reviewed_by"] = reviewer
    payload["status"] = "reviewed"
    if reviewer == payload.get("annotator"):
        note = "Second pass completed by the original annotator; not an independent review."
        existing = payload.get("notes", "").strip()
        if note not in existing:
            payload["notes"] = f"{existing} {note}".strip()


def atomic_save(path: Path, payload: dict) -> None:
    validate_before_save(payload)
    payload["events"].sort(key=lambda event: (event["frame"], event["event_type"]))
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def run(
    session_id: str,
    allow_test: bool,
    start_frame: int,
    supplied_distance_m: float | None,
    reviewer: str | None = None,
    frame_range: tuple[int, int] | None = None,
) -> None:
    video_path, truth_path, payload, calibration_payload = load_inputs(
        session_id,
        allow_test,
        supplied_distance_m,
    )
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open {video_path}")
    actual_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if actual_frames != payload["total_frames"]:
        raise ValueError(f"Frame count mismatch: video={actual_frames}, manifest={payload['total_frames']}")
    first_frame, last_frame = frame_range or (0, actual_frames - 1)
    if not 0 <= first_frame <= last_frame < actual_frames:
        raise ValueError("Invalid annotation frame range")
    if not first_frame <= start_frame <= last_frame:
        raise ValueError(f"--start-frame must be in {first_frame}..{last_frame}")
    if any(not first_frame <= event["frame"] <= last_frame for event in payload["events"]):
        raise ValueError("An existing event lies outside the annotation frame range")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    wall = WallHomography.from_payload(calibration_payload)
    wall.validate_for_frame(width, height)
    distance_m = validate_player_wall_distance(calibration_payload["player_wall_distance_m"])
    scale = min(1.0, 800 / width, 720 / height)
    display_size = (round(width * scale), round(height * scale))
    panel_height = 184
    frame_index = start_frame
    events = payload["events"]
    dirty = False
    redraw = True
    playing = False
    selected_id: str | None = None
    window = f"Tennis Ground Truth | {session_id} | {payload['split'].upper()}"
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)

    def seek(position: int) -> None:
        nonlocal frame_index, redraw, selected_id
        frame_index = first_frame + position
        redraw = True
        current = active_event(events, frame_index)
        selected_id = current["event_id"] if current else None

    cv2.createTrackbar("Frame", window, frame_index - first_frame, last_frame - first_frame, seek)

    def move_to(frame: int) -> None:
        position = max(first_frame, min(last_frame, frame)) - first_frame
        cv2.setTrackbarPos("Frame", window, position)

    def click(event_code: int, x: int, y: int, _flags: int, _param: object) -> None:
        nonlocal dirty, redraw
        if event_code != cv2.EVENT_LBUTTONDOWN:
            return
        current = selected_or_current_event(events, selected_id, frame_index)
        if current is None or current["frame"] != frame_index:
            print("Select or create an event on this frame before setting its point")
            return
        video_y = y - panel_height
        if video_y < 0:
            print("Click inside the video, below the control panel")
            return
        original_point = (x / scale, video_y / scale)
        if current["event_type"] == "wall_impact" and not wall.contains(original_point):
            print("Wall-impact point must be inside the calibrated wall polygon")
            return
        current["image_point"] = {
            "x_normalized": round(max(0.0, min(1.0, x / display_size[0])), 6),
            "y_normalized": round(max(0.0, min(1.0, video_y / display_size[1])), 6),
        }
        if current["event_type"] == "wall_impact":
            wall_x, wall_y = wall.image_to_wall(original_point)
            print(f"Normalized wall point: ({wall_x:.4f}, {wall_y:.4f})")
        dirty = True
        redraw = True

    cv2.setMouseCallback(window, click)
    try:
        while True:
            if redraw:
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
                ok, frame = cap.read()
                if not ok:
                    raise RuntimeError(f"Could not decode frame {frame_index}")
                video_image = cv2.resize(frame, display_size, interpolation=cv2.INTER_AREA)
                image = cv2.copyMakeBorder(
                    video_image,
                    panel_height,
                    0,
                    0,
                    0,
                    cv2.BORDER_CONSTANT,
                    value=(18, 22, 24),
                )
                polygon = [
                    (round(float(px) * scale), panel_height + round(float(py) * scale))
                    for px, py in wall.points
                ]
                for first, second in zip(polygon, polygon[1:] + polygon[:1]):
                    cv2.line(image, first, second, (0, 220, 220), 2)
                current_events = [event for event in events if event["frame"] == frame_index]
                for event in current_events:
                    point = event.get("image_point")
                    if point:
                        px = round(point["x_normalized"] * display_size[0])
                        py = panel_height + round(point["y_normalized"] * display_size[1])
                        cv2.circle(image, (px, py), 10, (0, 255, 255), 2)
                cv2.rectangle(image, (0, 0), (display_size[0], panel_height), (18, 22, 24), -1)
                rows = [
                    f"{session_id} | {payload['split'].upper()} | FRAME {frame_index}/{last_frame} | {frame_index / payload['fps']:.3f}s",
                    f"EVENTS {len(events)} | {'UNSAVED' if dirty else 'SAVED'} | {'PLAY' if playing else 'PAUSE'} | WALL {distance_m:.2f} m",
                    "A/D or arrows: +/-1 | J/L: +/-30 | SPACE: play/pause",
                    "C: contact | I: wall impact | click: ball point | TAB: select event",
                    "1: certain | 2: uncertain | 3: not visible",
                    "F: forehand | B: backhand | U: abstain | X: delete | S: save | Q: exit",
                ]
                for row, label in enumerate(rows):
                    cv2.putText(
                        image,
                        label,
                        (10, 25 + row * 28),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.42 if row > 1 else 0.5,
                        (240, 245, 245),
                        1,
                        cv2.LINE_AA,
                    )
                if current_events:
                    labels = []
                    for event in current_events:
                        marker = ">" if event["event_id"] == selected_id else ""
                        labels.append(
                            f"{marker}{event['event_id']} {event['certainty']} {event['stroke']} {event['shot_id']}"
                        )
                    cv2.putText(
                        image,
                        " | ".join(labels),
                        (10, panel_height + 24),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.42,
                        (0, 255, 255),
                        1,
                        cv2.LINE_AA,
                    )
                cv2.imshow(window, image)
                redraw = False

            # OpenCV 5 reports a newly created window as hidden until the first
            # frame is shown. Check for a user-closed window only after imshow.
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break

            wait_ms = max(1, round(1000 / payload["fps"])) if playing else 30
            key = cv2.waitKeyEx(wait_ms)
            if key < 0:
                if playing:
                    if frame_index < last_frame:
                        move_to(frame_index + 1)
                    else:
                        playing = False
                continue
            action = canonical_key(key)
            if action in ("q", "escape"):
                if dirty:
                    print("Unsaved changes: press S before exiting")
                    continue
                break
            if action == "space":
                playing = not playing
                redraw = True
            elif action in ("a", "left"):
                playing = False
                move_to(frame_index - 1)
            elif action in ("d", "right"):
                playing = False
                move_to(frame_index + 1)
            elif action == "j":
                playing = False
                move_to(frame_index - 30)
            elif action == "l":
                playing = False
                move_to(frame_index + 30)
            elif action in ("c", "i"):
                event_type = "contact" if action == "c" else "wall_impact"
                duplicate = next(
                    (event for event in events if event["frame"] == frame_index and event["event_type"] == event_type),
                    None,
                )
                if duplicate:
                    selected_id = duplicate["event_id"]
                    print(f"Already labeled: {selected_id}")
                else:
                    created = new_event(events, event_type, frame_index, payload["fps"])
                    events.append(created)
                    selected_id = created["event_id"]
                    dirty = True
                redraw = True
            elif action == "tab":
                candidates = [event for event in events if event["frame"] == frame_index]
                if candidates:
                    ids = [event["event_id"] for event in candidates]
                    current_index = ids.index(selected_id) if selected_id in ids else -1
                    selected_id = ids[(current_index + 1) % len(ids)]
                    redraw = True
            elif action in ("1", "2", "3"):
                current = selected_or_current_event(events, selected_id, frame_index)
                if current:
                    current["certainty"] = {
                        "1": "certain",
                        "2": "uncertain",
                        "3": "not_visible",
                    }[action]
                    selected_id = current["event_id"]
                    dirty = True
                    redraw = True
            elif action in ("f", "b", "u"):
                current = selected_or_current_event(events, selected_id, frame_index)
                if current and current["event_type"] == "contact":
                    current["stroke"] = {
                        "f": "forehand",
                        "b": "backhand",
                        "u": "abstain",
                    }[action]
                    selected_id = current["event_id"]
                    dirty = True
                    redraw = True
            elif action == "x":
                current = selected_or_current_event(events, selected_id, frame_index)
                if current:
                    events.remove(current)
                    selected_id = None
                    dirty = True
                    redraw = True
                    print(f"Deleted {current['event_id']} from frame {frame_index}")
                else:
                    print(f"No event to delete on frame {frame_index}")
            elif action == "s":
                if reviewer is not None:
                    complete_review(payload, reviewer)
                atomic_save(truth_path, payload)
                dirty = False
                redraw = True
                print(f"Saved {len(events)} events to {truth_path.relative_to(ROOT)}")
    finally:
        cap.release()
        cv2.destroyAllWindows()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id", choices=[f"session{number:02d}" for number in range(1, 8)])
    parser.add_argument("--allow-test", action="store_true")
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument(
        "--reviewer",
        help="Mark the file reviewed by this person only after an explicit save",
    )
    parser.add_argument(
        "--wall-distance-m",
        type=float,
        help="Confirm or correct the manual player-to-wall distance (2.0-6.0 m)",
    )
    args = parser.parse_args()
    try:
        run(args.session_id, args.allow_test, args.start_frame, args.wall_distance_m, args.reviewer)
    except (ValueError, FileNotFoundError, RuntimeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
