"""An ablation must change one setting at a time and retain its baseline."""

from dataclasses import asdict

from scripts.experiment_tracking import configurations
from tennis_ai_coach.tracking.kalman import TrackerConfig


def test_variants_change_exactly_one_factor_and_preserve_confidence():
    baseline = TrackerConfig()
    variants = configurations(baseline)
    assert variants["baseline"] == baseline
    for name, config in variants.items():
        if name == "baseline":
            continue
        changes = [key for key, value in asdict(config).items()
                   if value != asdict(baseline)[key]]
        assert len(changes) == 1
        assert config.minimum_confidence == baseline.minimum_confidence
