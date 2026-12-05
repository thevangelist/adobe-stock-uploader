"""Greyscale social preview banner: rough paper background, worn wide title inked from a second photo.

usage: python make_banner.py BACKGROUND OUT.png [--texture PHOTO] [--blend multiply|overlay|darken|difference]
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H = 1280, 640
FONT = Path.home() / "Library/Fonts/Saira_Expanded-Black.ttf"
TITLE = ("ADOBE STOCK", "UPLOADER")


def grey(path):
    im = ImageOps.fit(Image.open(path).convert("L"), (W, H), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def noise(seed, scales):
    """Fractal value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    for i, s in enumerate(scales):
        small = (rng.random((max(1, H // s), max(1, W // s))) * 255).astype(np.uint8)
        out += np.asarray(Image.fromarray(small).resize((W, H), Image.BICUBIC), np.float32) / 255 / 2**i
    return (out - out.min()) / (out.max() - out.min())


def fit_font(d, fill=0.88):
    probe = ImageFont.truetype(str(FONT), 100)
    widest = max(d.textlength(t, font=probe) for t in TITLE)
    return ImageFont.truetype(str(FONT), int(100 * fill * W / widest))


def text_mask(gap=22, seed=2):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    font = fit_font(d)
    boxes = [d.textbbox((0, 0), t, font=font) for t in TITLE]
    y = (H - sum(b[3] - b[1] for b in boxes) - gap) / 2
    for t, b in zip(TITLE, boxes):
        d.text(((W - (b[2] - b[0])) / 2 - b[0], y - b[1]), t, font=font, fill=255)
        y += b[3] - b[1] + gap
    a = np.asarray(m.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    # Rough edges: noise shifts the threshold, so the outline frays like a worn stamp.
    a = np.clip((a + (noise(seed, (2, 5, 12)) - 0.5) * 0.7 - 0.5) * 8 + 0.5, 0, 1)
    wear = noise(seed + 1, (3, 9, 40))
    return a * np.clip((wear - 0.12) * 6, 0, 1)


def press(mask, paper, texture):
    """Ink coverage of a printed impression on paper."""
    hp = lambda x, r: x - cv2.GaussianBlur(x, (0, 0), r)
    # Raised fibres take less ink; the second photo adds the plate's own grain.
    tooth = np.clip(0.95 - hp(paper, 3) * 3 - hp(texture, 2) * 2, 0.7, 1)
    # Squeeze: ink pools at the edges of each letter.
    inner = cv2.GaussianBlur(mask, (0, 0), 3)
    rim = np.clip((mask - inner) * 2.5, 0, 0.25)
    density = 0.85 + 0.15 * noise(7, (60, 160))
    return np.clip(mask * tooth * density + rim * mask, 0, 1)


BLENDS = {
    "multiply": lambda b, t: b * t,
    "darken": np.minimum,
    "overlay": lambda b, t: np.where(b < 0.5, 2 * b * t, 1 - 2 * (1 - b) * (1 - t)),
    "difference": lambda b, t: np.abs(b - t),
}


def make(background, out, texture=None, blend="multiply"):
    paper = grey(background)
    lo, hi = np.percentile(paper, [1, 99])
    # High key: paper sits near white with only its fibres left as texture.
    bg = white_vignette(0.86 + 0.13 * np.clip((paper - lo) / (hi - lo + 1e-6), 0, 1))
    src = grey(texture) if texture else np.ascontiguousarray(grey(background)[::-1, ::-1])
    ink = np.full_like(bg, 0.05)
    shape = text_mask()
    t = press(shape, paper, src)
    img = bg * (1 - t) + BLENDS[blend](bg, ink) * t
    # Debossed impression, light from top left: shadow inside the top-left edges,
    # a lit floor at the bottom-right inside, and the pressed paper rim catching light outside.
    soft = cv2.GaussianBlur(shape, (0, 0), 1.5)
    shift = lambda a, dx, dy: np.roll(np.roll(a, dy, 0), dx, 1)
    inner_shadow = np.clip(soft - shift(soft, 3, 3), 0, 1) * soft
    inner_light = np.clip(soft - shift(soft, -2, -2), 0, 1) * soft
    outer_rim = np.clip(shift(soft, 2, 2) - soft, 0, 1)
    img = img * (1 - 0.6 * inner_shadow) + 0.10 * inner_light + 0.07 * outer_rim
    img = np.clip(img, 0, 1)
    Image.fromarray((old_paper(img) * 255 + 0.5).astype(np.uint8), "RGB").save(out)


def white_vignette(g, strength=0.85):
    """Negative vignette: edges and corners fade toward white, the centre is untouched."""
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) / np.sqrt(2)
    k = strength * np.clip((r - 0.25) / 0.75, 0, 1) ** 1.5
    return g + (1 - g) * k


def old_paper(g, strength=0.12):
    """Very light aged-paper grade: faded blacks, softened whites, a hint of warm tone in the lights."""
    g = 0.07 + 0.89 * g
    warm = g[..., None] * np.array([1.0, 0.955, 0.86])
    return np.clip(g[..., None] * (1 - strength * g[..., None]) + warm * strength * g[..., None], 0, 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("background")
    ap.add_argument("out")
    ap.add_argument("--texture")
    ap.add_argument("--blend", default="multiply", choices=BLENDS)
    a = ap.parse_args()
    make(a.background, a.out, a.texture, a.blend)
