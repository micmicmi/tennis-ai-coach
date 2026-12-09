# מטרת הקובץ: הכנת נתוני שכבות תצוגה לשימוש בנגן ובכלי הרינדור.
"""Compact per-frame overlay payload serialization for browser canvas playback."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.pose import MIN_VISIBILITY, Landmark, PoseFrame
from tennis_ai_coach.pose.drawing import FACE_LANDMARKS, POSE_CONNECTIONS

BODY_JOINT_NAMES: tuple[str, ...] = tuple(
    sorted(
        {
            joint
            for pair in POSE_CONNECTIONS
            for joint in pair
            if joint not in FACE_LANDMARKS
        }
    )
)
_BODY_JOINT_INDEX: dict[str, int] = {name: idx for idx, name in enumerate(BODY_JOINT_NAMES)}
POSE_CONNECTION_INDICES: tuple[tuple[int, int], ...] = tuple(
    (_BODY_JOINT_INDEX[a], _BODY_JOINT_INDEX[b]) for a, b in POSE_CONNECTIONS
)


def encode_pose_joints(
    pose: PoseFrame | None,
    width: int,
    height: int,
) -> list[list[float] | None] | None:
    """Serialize visible body joints as `[x, y]` pixels matching `BODY_JOINT_NAMES`."""
    if pose is None:
        return None
    joints: list[list[float] | None] = []
    has_visible = False
    for name in BODY_JOINT_NAMES:
        landmark = pose.point(name)
        if (
            landmark is not None
            and landmark.visibility >= MIN_VISIBILITY
            and all(math.isfinite(v) for v in (landmark.x, landmark.y, landmark.visibility))
        ):
            px, py = landmark.pixel_xy(width, height)
            joints.append([round(float(px), 1), round(float(py), 1)])
            has_visible = True
        else:
            joints.append(None)
    return joints if has_visible else None


def build_overlay_payload(
    *,
    fps: float,
    width: int,
    height: int,
    total_frames: int,
    wall: WallHomography,
    poses: Mapping[int, PoseFrame],
    ball_xy_map: Mapping[int, tuple[float, float]],
) -> dict[str, Any]:
    """Build a compact JSON-serializable overlay payload for client rendering or re-export."""
    ball_xy: dict[str, list[float]] = {}
    for frame_idx, (bx, by) in sorted(ball_xy_map.items()):
        if math.isfinite(bx) and math.isfinite(by):
            ball_xy[str(int(frame_idx))] = [round(float(bx), 1), round(float(by), 1)]

    poses_out: dict[str, list[list[float] | None]] = {}
    for frame_idx, pose in sorted(poses.items()):
        joints = encode_pose_joints(pose, width, height)
        if joints is not None:
            poses_out[str(int(frame_idx))] = joints

    return {
        "version": 1,
        "fps": float(fps),
        "frame_width": int(width),
        "frame_height": int(height),
        "total_frames": int(total_frames),
        "wall_points": [[round(float(x), 2), round(float(y), 2)] for x, y in wall.points],
        "wall_inverse_matrix": [[float(v) for v in row] for row in wall.inverse_matrix.tolist()],
        "pose_joint_names": list(BODY_JOINT_NAMES),
        "pose_connections": [[a, b] for a, b in POSE_CONNECTION_INDICES],
        "ball_xy": ball_xy,
        "poses": poses_out,
    }


def poses_from_overlay_payload(
    payload: Mapping[str, Any],
) -> tuple[dict[int, PoseFrame], dict[int, tuple[float, float]]]:
    """Reconstruct PoseFrame map and ball_xy_map from an overlay.json payload."""
    width = max(1, int(payload.get("frame_width", 1)))
    height = max(1, int(payload.get("frame_height", 1)))
    fps = float(payload.get("fps") or 30.0)
    joint_names = list(payload.get("pose_joint_names") or BODY_JOINT_NAMES)

    poses: dict[int, PoseFrame] = {}
    raw_poses = payload.get("poses") or {}
    for frame_key, coords in raw_poses.items():
        frame_idx = int(frame_key)
        landmarks: dict[str, Landmark] = {}
        for name, xy in zip(joint_names, coords):
            if xy is None or len(xy) != 2:
                continue
            px, py = float(xy[0]), float(xy[1])
            if math.isfinite(px) and math.isfinite(py):
                landmarks[name] = Landmark(
                    x=px / width,
                    y=py / height,
                    z=0.0,
                    visibility=1.0,
                )
        if landmarks:
            poses[frame_idx] = PoseFrame(
                frame_index=frame_idx,
                timestamp_ms=round(1000.0 * frame_idx / max(fps, 1.0)),
                frame_width=width,
                frame_height=height,
                landmarks=landmarks,
            )

    ball_xy_map: dict[int, tuple[float, float]] = {}
    raw_ball = payload.get("ball_xy") or {}
    for frame_key, xy in raw_ball.items():
        if xy is not None and len(xy) == 2:
            bx, by = float(xy[0]), float(xy[1])
            if math.isfinite(bx) and math.isfinite(by):
                ball_xy_map[int(frame_key)] = (bx, by)

    return poses, ball_xy_map
