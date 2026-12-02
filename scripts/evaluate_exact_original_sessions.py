"""Evaluate exact-original and combined-weight detections using current streaming events."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from experiment_wall_shortflight import reference_pairs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tennis_ai_coach.analytics.pairing import match_pairs
from tennis_ai_coach.calibration import WallHomography
from tennis_ai_coach.detection import load_roboflow_frames
from tennis_ai_coach.events.contact import match_events
from tennis_ai_coach.streaming import StreamingSessionAnalyzer

ORIGINAL = ROOT / "outputs/exact_original_sessions_20261129"
COMBINED = ROOT / "outputs/session_comparison_new_detector_20261127"
OUT = ORIGINAL / "events.json"
ORIGINAL_HASH = "71f7d65cae32ef0f3175e7dc1134de89607aef9487345a860cf647cfd51351a9"
COMBINED_HASH = "595f07e5fc15061b34a242e99bd46af150b2d223e445e1647a66f778b206b2e2"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    original = json.loads((ORIGINAL / "manifest.json").read_text(encoding="utf-8"))
    if original["model_sha256"].lower() != ORIGINAL_HASH:
        raise ValueError("Original checkpoint identity mismatch")
    report = {"scope": "Previous training/validation data; streaming event replay without Pose; not independent",
              "models": {"exact_original": ORIGINAL_HASH, "combined": COMBINED_HASH}, "sessions": {}}
    for session in ("session01", "session02", "session03"):
        ann_path = ROOT / "data/annotations" / f"{session}.annotations.v2.json"
        wall_path = ROOT / "data/calibration" / f"{session}.wall.v1.json"
        labels = json.loads(ann_path.read_text(encoding="utf-8"))
        metadata = original["videos"][session]
        combined_path = COMBINED / session / "new/detections.jsonl"
        combined_manifest = json.loads((combined_path.parent / "manifest.json").read_text(encoding="utf-8"))
        sources = {"exact_original": (ORIGINAL / f"{session}.jsonl", metadata["detections_sha256"]),
                   "combined": (combined_path, combined_manifest["detections_sha256"])}
        if (metadata["video_sha256"].lower() != labels["video_sha256"].lower()
                or combined_manifest["video_sha256"].lower() != labels["video_sha256"].lower()
                or combined_manifest["model_sha256"].lower() != COMBINED_HASH):
            raise ValueError(f"Video or model mismatch: {session}")
        wall_doc = json.loads(wall_path.read_text(encoding="utf-8"))
        if wall_doc["video_sha256"].lower() != labels["video_sha256"].lower():
            raise ValueError(f"Calibration video mismatch: {session}")
        wall = WallHomography.from_json(wall_path)
        refs = reference_pairs(labels, 0)
        expected = {kind: [e["frame"] for e in labels["events"]
                            if e["event_type"] == kind and e["certainty"] == "certain"]
                    for kind in ("contact", "wall_impact")}
        results = {}
        for model, (path, digest) in sources.items():
            if sha(path).lower() != digest.lower():
                raise ValueError(f"Detection hash mismatch: {session} {model}")
            frames = load_roboflow_frames(path)
            if len(frames) != labels["total_frames"]:
                raise ValueError(f"Frame count mismatch: {session}")
            analyzer = StreamingSessionAnalyzer(wall, labels["fps"],
                        wall_doc["player_wall_distance_m"], "left" if session == "session03" else "right")
            for i, frame in enumerate(frames):
                analyzer.ingest(frame)
                if i % 16 == 15:
                    analyzer.poll_updates()
            output = analyzer.finalize()
            contacts, walls = output["debug"]["accepted_contact_frames"], output["debug"]["wall_impact_frames"]
            pairs = [(s["contact_frame"], s["wall_impact_frame"]) for s in output["shots"]
                     if s["wall_impact_status"] == "paired"]
            results[model] = {"detections_sha256": sha(path), "contact_frames": contacts,
                              "wall_frames": walls, "pairs": pairs,
                              "by_tolerance": {str(t): {
                                  "contacts": match_events(contacts, expected["contact"], t),
                                  "walls": match_events(walls, expected["wall_impact"], t),
                                  "pairs": match_pairs(pairs, refs, contact_tolerance=t, wall_tolerance=t)}
                                  for t in (3, 5)}}
            print(session, model, "pairs TP/FP/FN ±3", *(results[model]["by_tolerance"]["3"]["pairs"][k]
                                                          for k in ("tp", "fp", "fn")), flush=True)
        report["sessions"][session] = {"video_sha256": labels["video_sha256"],
                                       "annotations_sha256": sha(ann_path),
                                       "calibration_sha256": sha(wall_path), "models": results}
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
