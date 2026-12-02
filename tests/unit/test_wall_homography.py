import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from tennis_ai_coach.calibration import (
    WallHomography,
    validate_player_wall_distance,
)


def test_mapping_round_trip() -> None:
    wall = WallHomography([[10, 20], [110, 20], [110, 120], [10, 120]], (200, 150))
    image_point = wall.wall_to_image((0.25, 0.75))
    assert np.allclose(wall.image_to_wall(image_point), (0.25, 0.75), atol=1e-5)


def test_rejects_non_convex_point_order() -> None:
    with pytest.raises(ValueError, match="convex polygon"):
        WallHomography.assess_points([[10, 10], [100, 100], [10, 100], [100, 10]], 200, 200)


def test_rejects_calibration_for_other_resolution() -> None:
    wall = WallHomography([[10, 10], [110, 10], [110, 110], [10, 110]], (200, 200))
    with pytest.raises(ValueError, match="Calibration is for"):
        wall.validate_for_frame(300, 200)


@pytest.mark.parametrize("distance", [2.0, 2.1, 4.0, 5.9, 6.0])
def test_accepts_supported_player_wall_distance(distance: float) -> None:
    assert validate_player_wall_distance(distance) == distance


@pytest.mark.parametrize("distance", [1.99, 6.01, float("inf"), float("nan")])
def test_rejects_unsupported_player_wall_distance(distance: float) -> None:
    with pytest.raises(ValueError, match="distance"):
        validate_player_wall_distance(distance)
