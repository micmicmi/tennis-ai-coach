"""Compare a completed one-based retrained checkpoint with the saved baseline."""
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

SHORT = ROOT / "outputs/retrained_exact_short_20261129"
SESSIONS = ROOT / "outputs/retrained_exact_sessions_20261129"
OUT = ROOT / "outputs/exact_original_youtube_train_20261129/final_event_results.json"


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def analyze(frames, wall, fps, distance, hand):
    analyzer = StreamingSessionAnalyzer(wall, fps, distance, hand)
    for i, frame in enumerate(frames):
        analyzer.ingest(frame)
        if i % 16 == 15:
            analyzer.poll_updates()
    result = analyzer.finalize()
    return {"contacts": result["debug"]["accepted_contact_frames"],
            "walls": result["debug"]["wall_impact_frames"],
            "pairs": [(s["contact_frame"], s["wall_impact_frame"]) for s in result["shots"]
                      if s["wall_impact_status"] == "paired"]}


def main():
    if OUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUT}")
    completed = json.loads((OUT.parent / "completed.json").read_text(encoding="utf-8"))
    short_manifest = json.loads((SHORT / "manifest.json").read_text(encoding="utf-8"))
    manifest = json.loads((SESSIONS / "manifest.json").read_text(encoding="utf-8"))
    if any(d["model_sha256"] != completed["checkpoint_sha256"] for d in (manifest, short_manifest)):
        raise ValueError("Trained checkpoint identity mismatch")
    report = {"checkpoint_sha256": completed["checkpoint_sha256"],
              "scope": "No Pose; previously exposed sessions; short has no event annotations", "sessions": {}}
    for name in ("session01", "session02", "session03"):
        path = SESSIONS / f"{name}.jsonl"
        meta = manifest["videos"][name]
        label_path = ROOT / "data/annotations" / f"{name}.annotations.v2.json"
        wall_path = ROOT / "data/calibration" / f"{name}.wall.v1.json"
        labels = json.loads(label_path.read_text(encoding="utf-8"))
        wall_data = json.loads(wall_path.read_text(encoding="utf-8"))
        if (sha(path) != meta["detections_sha256"]
                or labels["video_sha256"].lower() != meta["video_sha256"].lower()
                or wall_data["video_sha256"].lower() != labels["video_sha256"].lower()):
            raise ValueError(f"Input identity mismatch: {name}")
        frames = load_roboflow_frames(path)
        if len(frames) != labels["total_frames"]:
            raise ValueError(f"Frame count mismatch: {name}")
        output = analyze(frames, WallHomography.from_json(wall_path), labels["fps"],
                         wall_data["player_wall_distance_m"], "left" if name == "session03" else "right")
        expected = {kind: [e["frame"] for e in labels["events"]
                           if e["event_type"] == kind and e["certainty"] == "certain"]
                    for kind in ("contact", "wall_impact")}
        refs = reference_pairs(labels, 0)
        output["metrics"] = {str(t): {
            "contacts": match_events(output["contacts"], expected["contact"], t),
            "walls": match_events(output["walls"], expected["wall_impact"], t),
            "pairs": match_pairs(output["pairs"], refs, contact_tolerance=t, wall_tolerance=t)} for t in (3, 5)}
        output["detections_sha256"] = sha(path)
        report["sessions"][name] = output
        print(name, "pairs TP/FP/FN ±3", *(output["metrics"]["3"]["pairs"][k] for k in ("tp", "fp", "fn")), flush=True)
    protocol = json.loads((ROOT / "data/incoming/youtube_20261129_new/diagnostic_protocol.json").read_text(encoding="utf-8"))
    item = protocol["inputs"][short_manifest["video_id"]]
    short_path = SHORT / "detections.jsonl"
    if sha(short_path) != short_manifest["detections_sha256"] or item["sha256"] != short_manifest["video_sha256"]:
        raise ValueError("Short input identity mismatch")
    frames = load_roboflow_frames(short_path)
    wall = WallHomography(item["wall_points_approximate"], (item["frame_width"], item["frame_height"]))
    report["unlabelled_short"] = analyze(frames, wall, short_manifest["fps"], 4, "right")
    print("unlabelled short", report["unlabelled_short"], flush=True)
    with OUT.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
