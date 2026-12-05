"""Find the steady one-direction stretch of each drone clip, grade it to Rec.709 and render it."""
import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import hlg

W, H, FPS = 384, 216, 5
MIN_LEN, MAX_LEN = 5.0, 20.0
VIDEO = {".mp4", ".mov"}


def frames(path):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-vf", f"fps={FPS},scale={W}:{H}",
           "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def motion(path):
    """Per-step camera motion as (pan_x px, pan_y px, zoom %)."""
    out = []
    fr = frames(path)
    for a, b in zip(fr[:-1], fr[1:]):
        pa = cv2.goodFeaturesToTrack(a, 300, 0.01, 8)
        m = None
        if pa is not None and len(pa) >= 6:
            pb, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pa, None)
            ok = st.ravel() == 1
            if ok.sum() >= 6:
                m, _ = cv2.estimateAffinePartial2D(pa[ok], pb[ok])
        # A featureless frame (plain sky) gives no estimate; count it as no motion.
        out.append((0.0, 0.0, 0.0) if m is None else (m[0, 2], m[1, 2], (np.hypot(m[0, 0], m[1, 0]) - 1) * 100))
    return np.array(out)


def select(m, static_speed=0.3, max_jerk=0.4, min_cos=0.85):
    """Longest run that moves one way without jerks; a clip that never moves counts as a static shot."""
    v = m * [1, 1, 2]
    k = np.ones(FPS) / FPS
    v = np.stack([np.convolve(v[:, i], k, "same") for i in range(3)], -1)
    speed = np.linalg.norm(v, axis=1)
    if speed.max() < static_speed:
        n = len(m)
        trim = max(0, (n - MAX_LEN * FPS) / 2)
        return trim / FPS, (n - trim) / FPS
    moving = speed > max(static_speed, 0.25 * np.percentile(speed, 90))
    best, start = (0, 0), None
    for i in range(len(v) + 1):
        if start is not None and i < len(v) and moving[i]:
            ref = v[start:i].mean(0)
            same_way = v[i] @ ref / (np.linalg.norm(ref) * speed[i] + 1e-9) > min_cos
            prev = speed[max(start, i - FPS)]
            smooth = abs(speed[i] - prev) / (prev + 1e-9) < max_jerk
            if same_way and smooth:
                continue
        if start is not None and i - start > best[1] - best[0]:
            best = (start, i)
        start = i if i < len(v) and moving[i] else None
    a, b = best[0] / FPS, min(best[1] / FPS, best[0] / FPS + MAX_LEN)
    return (a, b) if b - a >= MIN_LEN else None


def render(src, dst, start, length, lut):
    vf = (f"scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp16le,"
          f"lut3d=file={lut}:interp=tetrahedral,scale=out_color_matrix=bt709:in_range=pc:out_range=tv,format=yuv420p,"
          # Frames keep the source HLG tags otherwise, and players would decode SDR pixels as HDR.
          f"setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709")
    subprocess.run(["ffmpeg", "-hide_banner", "-stats", "-loglevel", "error", "-y", "-ss", f"{start:.2f}",
                    "-t", f"{length:.2f}", "-i", str(src), "-map", "0:v:0", "-an", "-vf", vf,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-profile:v", "high",
                    "-movflags", "+faststart", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-colorspace", "bt709", str(dst)], check=True)


def is_hlg(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_transfer", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return "arib-std-b67" in r.stdout


def run(shoot: Path, out: Path, dry_run=False):
    out.mkdir(parents=True, exist_ok=True)
    lut = out / "hlg709.cube"
    hlg.write_cube(lut)
    for src in sorted(p for p in shoot.iterdir() if p.suffix.lower() in VIDEO):
        seg = select(motion(src))
        if seg is None:
            print(f"skip {src.name}: no steady one-direction stretch of {MIN_LEN:.0f} s")
            continue
        a, b = seg
        print(f"{src.name}: {a:.1f}-{b:.1f} s ({b - a:.1f} s)", flush=True)
        if dry_run:
            continue
        if not is_hlg(src):
            print(f"  {src.name} is not HLG; rendering without the LUT is not supported yet, skipped")
            continue
        render(src, out / f"{src.stem}.mp4", a, b - a, lut)
    lut.unlink()
