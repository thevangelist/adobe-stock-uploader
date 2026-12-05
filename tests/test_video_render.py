import shutil
import subprocess

import pytest

from adobe_stock_uploader import hlg, video

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def probe(path):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                           "stream=color_transfer,color_primaries,color_space", "-of", "csv=p=0", str(path)],
                          capture_output=True, text=True, check=True).stdout.strip()


def test_rendered_clip_is_tagged_rec709_not_hlg(tmp_path):
    src, out, lut = tmp_path / "hlg.mp4", tmp_path / "out.mp4", tmp_path / "x.cube"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=1",
                    "-vf", "setparams=color_primaries=bt2020:color_trc=arib-std-b67:colorspace=bt2020nc",
                    "-pix_fmt", "yuv420p10le", "-c:v", "libx265", "-x265-params", "log-level=error",
                    str(src)], check=True)
    assert video.is_hlg(src)
    hlg.write_cube(lut)
    video.render(src, out, 0, 0.5, lut)
    assert probe(out) == "bt709,bt709,bt709"
    assert not video.is_hlg(out)


def test_sdr_clip_is_trimmed_without_the_lut_and_tagged_rec709(tmp_path):
    src, out = tmp_path / "sdr.mp4", tmp_path / "out.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=25:duration=1",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", str(src)], check=True)
    assert not video.is_hlg(src)
    video.render(src, out, 0, 0.5)
    assert probe(out) == "bt709,bt709,bt709"
