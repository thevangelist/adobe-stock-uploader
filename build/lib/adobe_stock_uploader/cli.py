import argparse
import subprocess
import sys
from pathlib import Path

from . import metadata, photos, upload, video

TAGLINE = "Turn a folder of photos and clips into Adobe Stock submissions."
OK, FAILED, USAGE, NEEDS_METADATA = 0, 1, 2, 3


def main(argv=None):
    ap = argparse.ArgumentParser(prog="asu", description=f"{TAGLINE} Unofficial, not affiliated with Adobe.")
    ap.add_argument("command", choices=["photos", "videos", "tag", "upload", "all"])
    ap.add_argument("shoot", type=Path, help="folder with the photos and clips")
    ap.add_argument("--dry-run", action="store_true", help="videos: only print the chosen ranges; upload: only list")
    args = ap.parse_args(argv)
    shoot = args.shoot.expanduser().resolve()
    if not shoot.is_dir():
        print(f"asu: {shoot} is not a folder", file=sys.stderr)
        return FAILED
    out_photos, out_videos = shoot / "stock-photos", shoot / "stock-videos"
    existing = lambda: [f for f in (out_photos, out_videos) if f.exists()]
    try:
        if args.command in ("photos", "all"):
            photos.run(shoot, out_photos)
        if args.command in ("videos", "all"):
            video.run(shoot, out_videos, dry_run=args.dry_run)
        if args.command in ("tag", "all") and not metadata.run(shoot, existing()):
            return NEEDS_METADATA
        if args.command == "upload":
            upload.run(existing(), dry_run=args.dry_run)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"asu: {e}", file=sys.stderr)
        return FAILED
    return OK


if __name__ == "__main__":
    sys.exit(main())
