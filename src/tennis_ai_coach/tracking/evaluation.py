# מטרת הקובץ: השוואת מיקומי מסלול כדור למדידות אמת מסומנות.
"""Evaluate pixel errors against explicit manual labels, per sampling stratum."""

import math
import statistics


def evaluate_centers(labels: list[dict], tracks: list[dict], width: int, height: int) -> dict:
    """Compare raw and tracked centers with manual labels in source pixels.

    Errors use visible labels, grouped by sampling stratum; missing positions
    and tracks present on absent frames are counted separately. Pending labels
    are rejected so the sample must be fully reviewed."""
    if width <= 0 or height <= 0:
        raise ValueError("Positive source dimensions are required")
    timeline = {int(r["frame_index"]): r for r in tracks}
    if len(timeline) != len(tracks):
        raise ValueError("Duplicate track frame indices")
    seen = set()
    for label in labels:
        index = label["frame_index"]
        if index in seen or index not in timeline:
            raise ValueError("Duplicate annotation or frame outside track timeline")
        seen.add(index)
        status = label["status"]
        if status not in {"visible", "absent", "unlabelable", "pending"}:
            raise ValueError("Unknown annotation status")
        if status == "pending":
            raise ValueError("Finish the frozen sample before computing metrics")
        if status == "visible":
            x, y = label.get("x"), label.get("y")
            if x is None or y is None or not (math.isfinite(x) and math.isfinite(y)):
                raise ValueError("Visible ball requires finite coordinates")
            if not (0 <= x < width and 0 <= y < height):
                raise ValueError("Annotation coordinates outside source image")
        elif label.get("x") is not None or label.get("y") is not None:
            raise ValueError("Absent or unlabelable ball must not have coordinates")

    def error(record, label, prefix):
        """Return Euclidean error, or None when both coordinates are missing."""
        x, y = record.get(prefix + "x"), record.get(prefix + "y")
        if x in (None, "") and y in (None, ""):
            return None
        if x in (None, "") or y in (None, ""):
            raise ValueError("Track coordinate pair is incomplete")
        x, y = float(x), float(y)
        if not math.isfinite(x) or not math.isfinite(y):
            raise ValueError("Track coordinates must be finite")
        return math.hypot(x - label["x"], y - label["y"])

    def summary(errors):
        """Summarize the count, mean, median and maximum of pixel errors."""
        return {"count": len(errors),
                "mean_error_px": statistics.fmean(errors) if errors else None,
                "median_error_px": statistics.median(errors) if errors else None,
                "max_error_px": max(errors) if errors else None}

    results = {}
    for stratum in ("uniform", "raw_not_associated"):
        selected = [label for label in labels if stratum in label["strata"]]
        visible = [l for l in selected if l["status"] == "visible"]
        raw_errors, filtered_errors, prediction_errors = [], [], []
        # Paired errors compare both methods on exactly the same visible frames.
        paired_raw, paired_track = [], []
        for label in visible:
            record = timeline[label["frame_index"]]
            raw = error(record, label, "raw_")
            filtered = error(record, label, "")
            if raw is not None:
                raw_errors.append(raw)
            if filtered is not None:
                filtered_errors.append(filtered)
                if str(record["observed"]).lower() == "false":
                    prediction_errors.append(filtered)
            if raw is not None and filtered is not None:
                paired_raw.append(raw)
                paired_track.append(filtered)
        results[stratum] = {
            "sampled_frames": len(selected), "visible_frames": len(visible),
            "absent_frames": sum(l["status"] == "absent" for l in selected),
            "unlabelable_frames": sum(l["status"] == "unlabelable" for l in selected),
            "raw": summary(raw_errors), "kalman": summary(filtered_errors),
            "predictions_only": summary(prediction_errors),
            "paired_raw": summary(paired_raw), "paired_kalman": summary(paired_track),
            "raw_missing_on_visible": len(visible) - len(raw_errors),
            "kalman_missing_on_visible": len(visible) - len(filtered_errors),
            "kalman_present_on_absent": sum(
                timeline[l["frame_index"]].get("x") not in (None, "")
                for l in selected if l["status"] == "absent"
            ),
        }
    return {"units": "source_pixels", "strata": results,
            "scope": "sampled_train_position_error_not_generalization"}
