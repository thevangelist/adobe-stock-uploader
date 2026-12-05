import numpy as np

from adobe_stock_uploader.video import FPS, select


def clip(*parts):
    """parts: (seconds, dx, dy, zoom) held constant for that long."""
    return np.concatenate([np.tile([dx, dy, z], (int(s * FPS), 1)) for s, dx, dy, z in parts]).astype(float)


def test_steady_pan_is_chosen_whole():
    a, b = select(clip((2, 0, 0, 0), (12, 2, 0, 0), (2, 0, 0, 0)))
    assert 1.5 <= a <= 2.5 and 13.5 <= b <= 14.5


def test_direction_reversal_splits_and_longer_side_wins():
    a, b = select(clip((6, 2, 0, 0), (10, -2, 0, 0)))
    assert a >= 5.5 and b - a >= 9


def test_jerk_splits_the_run():
    a, b = select(clip((6, 1, 0, 0), (1, 8, 0, 0), (9, 1, 0, 0)))
    assert a >= 6.5 and b - a >= 8


def test_static_clip_is_a_static_shot():
    a, b = select(clip((7, 0.02, 0.01, 0)))
    assert a == 0 and abs(b - 7) < 0.3


def test_long_static_clip_is_trimmed_to_max_length_around_the_middle():
    a, b = select(clip((30, 0.02, 0, 0)))
    assert abs((b - a) - 20) < 0.3 and abs(a - 5) < 0.3


def test_too_short_move_gives_nothing():
    assert select(clip((5, 0, 0, 0), (3, 3, 0, 0), (5, 0, 0, 0))) is None


def test_push_in_counts_as_movement():
    a, b = select(clip((2, 0, 0, 0), (10, 0, 0, 1.0), (2, 0, 0, 0)))
    assert b - a >= 9


def test_run_is_capped_at_twenty_seconds():
    a, b = select(clip((30, 2, 0, 0)))
    assert abs((b - a) - 20) < 0.3
