import numpy as np
from PIL import Image, ImageFilter

from adobe_stock_uploader.photos import LUM, drop_similar, grade


def scene(seed):
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(0, 255, (90, 160, 3), dtype=np.uint8)).resize((640, 360), Image.NEAREST)


def test_drop_similar_keeps_the_sharpest_of_a_pair(tmp_path):
    a = scene(1)
    a.filter(ImageFilter.GaussianBlur(3)).save(tmp_path / "1.jpg")
    a.save(tmp_path / "2.jpg")
    scene(2).save(tmp_path / "3.jpg")
    kept = [p.name for p in drop_similar(sorted(tmp_path.glob("*.jpg")))]
    assert kept == ["2.jpg", "3.jpg"]


def test_different_frames_are_all_kept(tmp_path):
    for i in range(3):
        scene(i).save(tmp_path / f"{i}.jpg")
    assert len(drop_similar(sorted(tmp_path.glob("*.jpg")))) == 3


def test_grade_lifts_dark_ground_but_keeps_bright_sky():
    img = np.zeros((400, 600, 3), np.uint16)
    img[:200] = int(0.85 * 65535)
    img[200:] = int(0.08 * 65535)
    out = grade(img)
    sky, ground = out[:150] @ LUM, out[250:] @ LUM
    assert ground.mean() > 0.085
    assert 0.8 < sky.mean() < 0.9


def test_grade_lifts_an_underexposed_frame_strongly():
    img = np.full((300, 400, 3), int(0.08 * 65535), np.uint16)
    assert (grade(img) @ LUM).mean() > 0.13


def test_grade_output_is_in_range_and_shape():
    img = np.random.default_rng(0).integers(0, 65535, (100, 150, 3)).astype(np.uint16)
    out = grade(img)
    assert out.shape == (100, 150, 3) and out.min() >= 0 and out.max() <= 1


def test_sources_prefer_raw_over_its_jpeg_twin(tmp_path):
    from adobe_stock_uploader.photos import sources
    for n in ("a.DNG", "a.JPG", "b.jpg", "c.tif", "d.mp4", "notes.txt"):
        (tmp_path / n).write_bytes(b"x")
    assert [p.name for p in sources(tmp_path)] == ["a.DNG", "b.jpg", "c.tif"]


def test_read16_scales_8bit_jpeg_to_16bit_rgb(tmp_path):
    from adobe_stock_uploader.photos import read16
    Image.new("RGB", (4, 4), (255, 0, 0)).save(tmp_path / "r.png")
    img = read16(tmp_path / "r.png")
    assert img.dtype == np.uint16 and tuple(img[0, 0]) == (65535, 0, 0)
