# מטרת הקובץ: התאמת MediaPipe לממשק Pose המקומי ועיבוד פריימים עם חותמות זמן.
"""MediaPipe Tasks adapter for frame-aligned single-player pose estimation."""

from __future__ import annotations

import math
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from .models import Landmark, PoseFrame

POSE_LANDMARK_NAMES = (
    "nose",
    "left_eye_inner",
    "left_eye",
    "left_eye_outer",
    "right_eye_inner",
    "right_eye",
    "right_eye_outer",
    "left_ear",
    "right_ear",
    "mouth_left",
    "mouth_right",
    "left_shoulder",
    "right_shoulder",
    "left_elbow",
    "right_elbow",
    "left_wrist",
    "right_wrist",
    "left_pinky",
    "right_pinky",
    "left_index",
    "right_index",
    "left_thumb",
    "right_thumb",
    "left_hip",
    "right_hip",
    "left_knee",
    "right_knee",
    "left_ankle",
    "right_ankle",
    "left_heel",
    "right_heel",
    "left_foot_index",
    "right_foot_index",
)


def video_timestamp_ms(frame_index: int, fps: float) -> int:
    """המרת מספר פריים המתחיל באפס לזמן הסרטון במילישניות לפי FPS."""
    if frame_index < 0:
        raise ValueError("frame_index must be non-negative")
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be a positive finite number")
    return round(frame_index * 1000.0 / fps)


def _float_or(value: Any, default: float) -> float:
    """המרה למספר עשרוני, או החזרת ברירת מחדל אם ההמרה אינה אפשרית."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def pose_frame_from_result(
    result: Any,
    *,
    frame_index: int,
    timestamp_ms: int,
    frame_width: int,
    frame_height: int,
) -> PoseFrame:
    """המרת תוצאת MediaPipe למבני הנתונים המקומיים, ללא תלות בטיפוסי ה־SDK."""
    poses = getattr(result, "pose_landmarks", None) or []
    # החוזה תומך בשחקנית אחת: משתמשים בתנוחה הראשונה, אם קיימת.
    raw_landmarks = poses[0] if poses else []
    landmarks = {
        name: Landmark(
            x=_float_or(getattr(point, "x", None), math.nan),
            y=_float_or(getattr(point, "y", None), math.nan),
            z=_float_or(getattr(point, "z", None), math.nan),
            visibility=_float_or(getattr(point, "visibility", None), 0.0),
            presence=_float_or(getattr(point, "presence", None), 0.0),
        )
        for name, point in zip(POSE_LANDMARK_NAMES, raw_landmarks, strict=False)
    }
    return PoseFrame(
        frame_index=frame_index,
        timestamp_ms=timestamp_ms,
        frame_width=frame_width,
        frame_height=frame_height,
        landmarks=landmarks,
    )


class MediaPipePoseEstimator:
    """הפעלת Pose Landmarker על רצף פריימים מסודר במצב VIDEO של MediaPipe."""

    def __init__(
        self,
        model_path: str | Path,
        *,
        min_pose_detection_confidence: float = 0.5,
        min_pose_presence_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        """Load the pose model in single-player video mode."""
        model_path = Path(model_path)
        if not model_path.is_file():
            raise FileNotFoundError(f"Missing MediaPipe pose model: {model_path}")
        try:
            import cv2
            import mediapipe as mp
        except ImportError as error:
            raise RuntimeError(
                "MediaPipe Pose dependencies are missing; install the project with the 'pose' extra"
            ) from error

        self._cv2 = cv2
        self._mp = mp
        self._model_path = model_path
        self._min_pose_detection_confidence = min_pose_detection_confidence
        self._min_pose_presence_confidence = min_pose_presence_confidence
        self._last_timestamp_ms: int | None = None
        self._image_landmarker: Any = None
        # מגדירים את קובץ המשקולות, מצב הווידאו והספים למודל של שחקנית יחידה.
        options = mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=min_pose_detection_confidence,
            min_pose_presence_confidence=min_pose_presence_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._landmarker = mp.tasks.vision.PoseLandmarker.create_from_options(options)

    def predict(self, frame_bgr: Any, *, frame_index: int, fps: float) -> PoseFrame:
        """אומדן נקודות גוף בפריים; חותמות הזמן חייבות לעלות ממש בין הקריאות."""
        timestamp_ms = video_timestamp_ms(frame_index, fps)
        if self._last_timestamp_ms is not None and timestamp_ms <= self._last_timestamp_ms:
            raise ValueError("MediaPipe VIDEO timestamps must be strictly increasing")
        self._last_timestamp_ms = timestamp_ms

        frame_height, frame_width = frame_bgr.shape[:2]
        # OpenCV מספק BGR ואילו MediaPipe מקבל כאן תמונת RGB.
        rgb = self._cv2.cvtColor(frame_bgr, self._cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        return pose_frame_from_result(
            result,
            frame_index=frame_index,
            timestamp_ms=timestamp_ms,
            frame_width=frame_width,
            frame_height=frame_height,
        )

    def predict_image(self, frame_bgr: Any, *, frame_index: int, fps: float) -> PoseFrame:
        """אומדן נקודות גוף לפריים בודד במצב IMAGE (ללא תלות בסדר חותמות זמן, למשל Backfill ברגעי מגע)."""
        if self._image_landmarker is None:
            options = self._mp.tasks.vision.PoseLandmarkerOptions(
                base_options=self._mp.tasks.BaseOptions(model_asset_path=str(self._model_path)),
                running_mode=self._mp.tasks.vision.RunningMode.IMAGE,
                num_poses=1,
                min_pose_detection_confidence=self._min_pose_detection_confidence,
                min_pose_presence_confidence=self._min_pose_presence_confidence,
            )
            self._image_landmarker = self._mp.tasks.vision.PoseLandmarker.create_from_options(options)

        timestamp_ms = video_timestamp_ms(frame_index, fps)
        frame_height, frame_width = frame_bgr.shape[:2]
        rgb = self._cv2.cvtColor(frame_bgr, self._cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        result = self._image_landmarker.detect(image)
        return pose_frame_from_result(
            result,
            frame_index=frame_index,
            timestamp_ms=timestamp_ms,
            frame_width=frame_width,
            frame_height=frame_height,
        )

    def close(self) -> None:
        """Release the pose model resources."""
        self._landmarker.close()
        if self._image_landmarker is not None:
            self._image_landmarker.close()
            self._image_landmarker = None

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()
