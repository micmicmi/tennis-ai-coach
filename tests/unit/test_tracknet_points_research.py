"""Research point adapter keeps proxy metadata distinct from model predictions."""

import importlib.util
import sys
from pathlib import Path

from tennis_ai_coach.detection import Detection, FrameDetections

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "scripts"))
spec = importlib.util.spec_from_file_location("tracknet_points_research", root / "scripts/evaluate_tracknet_points_research.py")
research = importlib.util.module_from_spec(spec)
spec.loader.exec_module(research)


def test_point_overrides_ball_with_explicit_proxy_and_preserves_racket():
    ball = Detection("tennis_ball", .9, 200, 200, 20, 20)
    racket = Detection("tennis_racket", .8, 100, 100, 40, 40)
    frame = FrameDetections(0, 400, 400, (ball, racket))
    adapted, reason = research.use_tracknet_point(frame, [20, 30], fallback=True)
    assert reason == "tracknet_point_proxy"
    assert adapted.detections == (racket, Detection("tennis_ball", .5, 20, 30, 8, 8))


def test_missing_point_falls_back_or_removes_ball():
    ball = Detection("tennis_ball", .9, 10, 10, 8, 8)
    frame = FrameDetections(0, 400, 400, (ball,))
    assert research.use_tracknet_point(frame, None, fallback=True) == (frame, "rf_fallback")
    adapted, reason = research.use_tracknet_point(frame, None, fallback=False)
    assert (adapted.detections, reason) == ((), "no_point")
