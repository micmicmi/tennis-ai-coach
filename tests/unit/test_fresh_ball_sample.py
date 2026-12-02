from scripts.annotate_ball_centers import fresh_sample_indices


def test_fresh_sample_excludes_prior_frames_and_preserves_fixed_schedule():
    excluded = set(range(0, 660, 30)) | {659, 345, 585}
    sample = fresh_sample_indices(660, excluded)
    assert not set(sample) & excluded
    assert sample == [i for i in range(15, 660, 30) if i not in excluded]
    assert len(sample) == len(set(sample))


def test_fresh_sample_can_be_exhausted():
    assert fresh_sample_indices(30, {15}) == []
