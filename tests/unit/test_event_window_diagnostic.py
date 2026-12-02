"""Check the research trace against the actual wall detector."""

import importlib.util
import sys
from pathlib import Path

from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import Detection, FrameDetections
from tennis_ai_coach.events.wall_impact import WallImpulseConfig, detect_wall_impulses

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "scripts"))
spec = importlib.util.spec_from_file_location("event_window_diagnostic", root / "scripts/diagnose_event_windows.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_trace_preserves_result_and_identifies_missing_or_flat_observations():
    frames = tuple(FrameDetections(i, 400, 200, (Detection("tennis_ball", .9, 100, 100, 10, 10),))
                   for i in range(5))
    tracks = [{"frame_index": i, "x": 100, "y": 100, "confidence": .9,
               "segment_id": 0, "observed": True} for i in range(5)]
    wall = WallHomography([[10, 10], [190, 10], [190, 190], [10, 190]], (400, 200))
    config = WallImpulseConfig()
    result, snapshot = module.wall_snapshot(frames, tracks, wall, config)
    assert result == detect_wall_impulses(frames, tracks, wall, config)
    assert module.wall_reason(2, snapshot, config) == "no_vertical_impulse"
    assert module.wall_reason(0, snapshot, config) == "missing_neighbors"
    tracks[2]["observed"] = False
    _, snapshot = module.wall_snapshot(frames, tracks, wall, config)
    assert module.wall_reason(2, snapshot, config) == "no_observed_ball"
