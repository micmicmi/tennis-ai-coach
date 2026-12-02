"""Create a versioned four-point wall calibration for one session."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    import cv2
except ImportError as error:  # pragma: no cover
    raise SystemExit(
        "OpenCV is required. Install the annotation extra: "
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


MANIFEST = ROOT / "data/manifests/video_manifest.csv"
RAW_DIR = ROOT / "data/raw"
CALIBRATION_DIR = ROOT / "data/calibration"
SEALED_TEST_DIR = CALIBRATION_DIR / "sealed_test"
POINT_NAMES = ("TL", "TR", "BR", "BL")


def prompt_player_wall_distance(session_id: str) -> float:
    """Collect the manual session distance before the calibration window opens."""
    while True:
        raw_value = input(
            f"{session_id} player-to-wall distance "
            f"[{MIN_PLAYER_WALL_DISTANCE_M:.1f}-{MAX_PLAYER_WALL_DISTANCE_M:.1f} m]: "
        ).strip()
        try:
            return validate_player_wall_distance(float(raw_value))
        except (TypeError, ValueError) as error:
            print(f"Invalid distance: {error}")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def manifest_row(session_id: str) -> dict[str, str]:
    with MANIFEST.open(encoding="utf-8", newline="") as handle:
        rows = {row["session_id"]: row for row in csv.DictReader(handle)}
    if session_id not in rows:
        raise ValueError(f"Unknown session: {session_id}")
    return rows[session_id]


def output_path(session_id: str, split_name: str, allow_test: bool) -> Path:
    if split_name == "excluded":
        raise ValueError(f"{session_id} is excluded from the active experiment")
    if split_name == "test":
        if not allow_test:
            raise ValueError("The final test is sealed; pass --allow-test for independent calibration")
        return SEALED_TEST_DIR / f"{session_id}.wall.v1.json"
    return CALIBRATION_DIR / f"{session_id}.wall.v1.json"


def atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def run(
    session_id: str,
    calibrator: str,
    start_frame: int,
    allow_test: bool,
    replace: bool,
    player_wall_distance_m: float | None,
) -> None:
    row = manifest_row(session_id)
    destination = output_path(session_id, row["split"], allow_test)
    if destination.exists() and not replace:
        raise FileExistsError(f"Calibration already exists: {destination}; use --replace intentionally")
    video_path = RAW_DIR / row["active_filename"]
    if not video_path.exists():
        raise FileNotFoundError(video_path)
    if file_sha256(video_path) != row["sha256"]:
        raise ValueError("Video SHA256 does not match the manifest")

    distance_m = (
        prompt_player_wall_distance(session_id)
        if player_wall_distance_m is None
        else validate_player_wall_distance(player_wall_distance_m)
    )
    print(f"Using player-to-wall distance: {distance_m:.2f} m")

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open {video_path}")
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not 0 <= start_frame < total_frames:
        raise ValueError(f"--start-frame must be in 0..{total_frames - 1}")

    scale = min(1.0, 800 / width, 720 / height)
    display_size = (round(width * scale), round(height * scale))
    panel_height = 174
    frame_index = start_frame
    points: list[list[float]] = []
    redraw = True
    window = f"Wall Calibration | {session_id} | {row['split'].upper()}"
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)

    def seek(position: int) -> None:
        nonlocal frame_index, redraw
        frame_index = position
        redraw = True

    cv2.createTrackbar("Frame", window, frame_index, total_frames - 1, seek)

    def click(event_code: int, x: int, y: int, _flags: int, _param: object) -> None:
        nonlocal redraw
        if event_code != cv2.EVENT_LBUTTONDOWN or len(points) >= 4:
            return
        video_y = y - panel_height
        if video_y < 0:
            print("Click inside the video below the control panel")
            return
        points.append([round(x / scale, 3), round(video_y / scale, 3)])
        redraw = True

    cv2.setMouseCallback(window, click)
    try:
        while True:
            if redraw:
                capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
                ok, frame = capture.read()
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
                scaled_points = [
                    (round(point[0] * scale), panel_height + round(point[1] * scale))
                    for point in points
                ]
                for index, point in enumerate(scaled_points):
                    cv2.circle(image, point, 7, (0, 255, 255), -1)
                    cv2.putText(
                        image,
                        POINT_NAMES[index],
                        (point[0] + 8, point[1] - 8),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        (0, 255, 255),
                        2,
                    )
                for first, second in zip(scaled_points, scaled_points[1:]):
                    cv2.line(image, first, second, (0, 255, 255), 2)
                if len(scaled_points) == 4:
                    cv2.line(image, scaled_points[-1], scaled_points[0], (0, 255, 255), 2)
                next_point = POINT_NAMES[len(points)] if len(points) < 4 else "READY"
                rows = [
                    f"{session_id} | FRAME {frame_index}/{total_frames - 1} | NEXT: {next_point}",
                    f"PLAYER-WALL DISTANCE: {distance_m:.2f} m (manual user input)",
                    "Click the same physical references: TL, TR, BR, BL",
                    "A/D: +/-1 | J/L: +/-30 | R: reset | ENTER: validate and save | Q: exit",
                    "Geometry checks do not prove that the real-world references are correct",
                ]
                for row_index, text in enumerate(rows):
                    cv2.putText(
                        image,
                        text,
                        (10, 25 + row_index * 31),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.42 if row_index else 0.5,
                        (240, 245, 245),
                        1,
                        cv2.LINE_AA,
                    )
                cv2.imshow(window, image)
                redraw = False

            # Some OpenCV versions report a new window hidden until after imshow.
            if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break

            key = cv2.waitKeyEx(30)
            if key < 0:
                continue
            if key in (ord("q"), 27):
                break
            if key in (ord("a"), 2424832):
                cv2.setTrackbarPos("Frame", window, max(0, frame_index - 1))
            elif key in (ord("d"), 2555904):
                cv2.setTrackbarPos("Frame", window, min(total_frames - 1, frame_index + 1))
            elif key == ord("j"):
                cv2.setTrackbarPos("Frame", window, max(0, frame_index - 30))
            elif key == ord("l"):
                cv2.setTrackbarPos("Frame", window, min(total_frames - 1, frame_index + 30))
            elif key == ord("r"):
                points.clear()
                redraw = True
            elif key in (10, 13) and len(points) == 4:
                quality = WallHomography.assess_points(points, width, height)
                wall = WallHomography(points, (width, height))
                wall.validate_for_frame(width, height)
                payload = {
                    "schema_version": 1,
                    "protocol_version": "wall-four-point-v1",
                    "session_id": session_id,
                    "video_filename": row["active_filename"],
                    "video_sha256": row["sha256"],
                    "split": row["split"],
                    "frame_width": width,
                    "frame_height": height,
                    "calibration_frame": frame_index,
                    "point_order": ["top_left", "top_right", "bottom_right", "bottom_left"],
                    "points": points,
                    "calibrator": calibrator,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "quality": quality,
                    "player_wall_distance_m": distance_m,
                    "player_wall_distance_source": "manual_user_input",
                    "reference_width_m": None,
                    "reference_height_m": None,
                    "notes": "",
                }
                atomic_write(destination, payload)
                print(f"Saved {destination.relative_to(ROOT)}")
                print(json.dumps(quality, ensure_ascii=False, indent=2))
                break
    finally:
        capture.release()
        cv2.destroyAllWindows()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session_id", choices=[f"session{number:02d}" for number in range(1, 8)])
    parser.add_argument("--calibrator", required=True)
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument(
        "--wall-distance-m",
        type=float,
        help="Manual player-to-wall distance in meters (2.0-6.0); prompts if omitted",
    )
    parser.add_argument("--allow-test", action="store_true")
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    try:
        run(
            args.session_id,
            args.calibrator,
            args.start_frame,
            args.allow_test,
            args.replace,
            args.wall_distance_m,
        )
    except (ValueError, FileNotFoundError, FileExistsError, RuntimeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
