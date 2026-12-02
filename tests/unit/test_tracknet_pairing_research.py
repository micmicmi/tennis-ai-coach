"""TrackNet may select real detections but must not invent a box."""

import importlib.util
import sys
from pathlib import Path

from tennis_ai_coach.detection import Detection, FrameDetections

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "scripts"))
spec = importlib.util.spec_from_file_location("tracknet_pairing_research", root / "scripts/evaluate_tracknet_pairing_research.py")
research = importlib.util.module_from_spec(spec)
spec.loader.exec_module(research)


def test_agreement_selects_existing_lower_confidence_ball_and_preserves_racket():
    shoe = Detection("tennis_ball", .95, 300, 300, 30, 30)
    ball = Detection("tennis_ball", .65, 10, 10, 8, 8)
    racket = Detection("tennis_racket", .7, 50, 50, 20, 30)
    frame = FrameDetections(0, 400, 400, (shoe, ball, racket))
    chosen, reason = research.select_ball(frame, [12, 10], fallback=True)
    assert reason == "agreement"
    assert chosen.detections == (racket, ball)
    assert ball.confidence == .65


def test_missing_tracknet_point_uses_fallback_or_removes_ball():
    ball = Detection("tennis_ball", .9, 10, 10, 8, 8)
    frame = FrameDetections(0, 400, 400, (ball,))
    assert research.select_ball(frame, None, fallback=True) == (frame, "fallback")
    gated, reason = research.select_ball(frame, None, fallback=False)
    assert reason == "no_agreement"
    assert gated.detections == ()
