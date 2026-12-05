"""Develop raw photos with darktable (or read JPEG/TIFF), grade them for stock and drop near-duplicates."""
import os
import subprocess
import tempfile
from pathlib import Path

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
import cv2  # noqa: E402
import numpy as np
from PIL import Image

DARKTABLE = "/Applications/darktable.app/Contents/MacOS/darktable-cli"
RAW = {".dng", ".arw", ".cr2", ".cr3", ".nef", ".raf", ".orf", ".rw2"}
RASTER = {".jpg", ".jpeg", ".tif", ".tiff"}
LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def develop(raw, tiff, configdir):
    subprocess.run([DARKTABLE, str(raw), str(tiff), "--core", "--configdir", str(configdir),
                    "--conf", "plugins/imageio/format/tiff/bpp=16"], check=True, capture_output=True)


def to_linear(s):
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)


def to_srgb(l):
    l = np.clip(l, 0, 1)
    return np.where(l <= 0.0031308, l * 12.92, 1.055 * l ** (1 / 2.4) - 0.055)


def grade(rgb16, target=0.10, max_gain=2.8, wb_strength=0.35, vibrance=0.18, contrast=0.12):
    lin = to_linear(rgb16.astype(np.float32) / 65535)
    y = lin @ LUM
    gain = min(max_gain, target / np.exp(np.log(y + 1e-4).mean()))
    # Lift only what is dark around it, so a backlit sky keeps its detail.
    t = np.clip((cv2.GaussianBlur(y, (0, 0), y.shape[1] / 250) - 0.04) / 0.31, 0, 1)
    lin *= (1 + (gain - 1) * (1 - t * t * (3 - 2 * t)))[..., None]
    # Pull midtones part way toward neutral; dusk light leaves a blue cast.
    mid = (y >= np.percentile(y, 20)) & (y <= np.percentile(y, 80))
    means = lin[mid].mean(0) if mid.any() else lin.reshape(-1, 3).mean(0)
    lin *= (1 - wb_strength) + wb_strength * means.mean() / means
    k = 0.75
    lin = np.where(lin <= k, lin, k + (1 - k) * (1 - np.exp(-(lin - k) / (1 - k))))
    s = to_srgb(lin)
    s = s + contrast * (s - 0.5) * (1 - np.abs(2 * s - 1))
    y2 = s @ LUM
    sat = s.max(-1) - s.min(-1)
    s = y2[..., None] + (s - y2[..., None]) * (1 + vibrance * (1 - sat))[..., None]
    s = s + 0.35 * (s - cv2.GaussianBlur(s, (0, 0), 1.2))
    return np.clip(s, 0, 1)


def thumb(path):
    im = np.asarray(Image.open(path).convert("L").resize((64, 36))).astype(np.float32)
    return (im - im.mean()) / (im.std() + 1e-6)


def sharpness(path):
    g = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    return cv2.Laplacian(g, cv2.CV_32F).var()


def drop_similar(paths, threshold=0.93):
    """Keep the sharpest of each run of near-identical frames; Adobe Stock rejects similars."""
    keep = []
    for p in sorted(paths):
        if keep and float((thumb(p) * thumb(keep[-1])).mean()) > threshold:
            if sharpness(p) > sharpness(keep[-1]):
                keep[-1] = p
            continue
        keep.append(p)
    return keep


def sources(shoot: Path):
    """Raw files, plus JPEG/TIFF that have no raw twin (camera RAW+JPEG pairs use the raw)."""
    files = [p for p in shoot.iterdir() if p.is_file()]
    raw_stems = {p.stem for p in files if p.suffix.lower() in RAW}
    return sorted(p for p in files if p.suffix.lower() in RAW
                  or (p.suffix.lower() in RASTER and p.stem not in raw_stems))


def read16(path):
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    img = img[..., :3][..., ::-1]
    return img.astype(np.uint16) * 257 if img.dtype == np.uint8 else img


def run(shoot: Path, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for src in sources(shoot):
            path = src
            if src.suffix.lower() in RAW:
                path = tmp / f"{src.stem}.tif"
                develop(src, path, tmp / "dtconf")
            out_jpg = out / f"{src.stem}.jpg"
            img = grade(read16(path))
            Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(out_jpg, quality=95, subsampling=0)
            if path != src:
                path.unlink()
            print("graded", out_jpg.name, flush=True)
    graded = sorted(out.glob("*.jpg"))
    # Adobe only reads files at the top level, so a subfolder keeps rejects out of the upload.
    for p in sorted(set(graded) - set(drop_similar(graded))):
        (out / "similar").mkdir(exist_ok=True)
        p.rename(out / "similar" / p.name)
        print("moved to similar/", p.name)
