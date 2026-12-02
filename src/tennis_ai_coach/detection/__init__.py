# מטרת הקובץ: ממשק משותף למבני זיהוי, ספקים וטעינת פלטי זיהוי.
"""Object-detector adapters with a provider-independent output contract."""

from .cloud import RoboflowCloudDetector, load_detection_cache, save_detection_cache
from .models import Detection, FrameDetections
from .roboflow import load_roboflow_frames

__all__ = [
    "Detection",
    "FrameDetections",
    "RoboflowCloudDetector",
    "load_detection_cache",
    "load_roboflow_frames",
    "save_detection_cache",
]
