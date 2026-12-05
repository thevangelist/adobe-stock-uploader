import numpy as np

from adobe_stock_uploader import video


def textured(h=video.H, w=video.W, seed=0):
    rng = np.random.default_rng(seed)
    img = rng.integers(0, 255, (h // 4, w // 4), dtype=np.uint8)
    return np.kron(img, np.ones((4, 4), np.uint8))


def test_pan_right_is_measured_as_positive_x(monkeypatch):
    base = textured(video.H, video.W + 40)
    fr = np.stack([base[:, 20 - i * 2: 20 - i * 2 + video.W] for i in range(6)])
    monkeypatch.setattr(video, "frames", lambda p: fr)
    m = video.motion("x")
    assert np.allclose(m[:, 0], 2, atol=0.3) and np.allclose(m[:, 1], 0, atol=0.3)


def test_blank_frames_count_as_no_motion(monkeypatch):
    monkeypatch.setattr(video, "frames", lambda p: np.zeros((4, video.H, video.W), np.uint8))
    assert np.array_equal(video.motion("x"), np.zeros((3, 3)))
