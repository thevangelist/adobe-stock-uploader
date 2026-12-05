import argparse
from pathlib import Path

from . import metadata, photos, upload, video


def main():
    ap = argparse.ArgumentParser(prog="asu", description="Adobe Stock uploader for a folder of photos and clips (unofficial)")
    ap.add_argument("command", choices=["photos", "videos", "tag", "upload", "all"])
    ap.add_argument("shoot", type=Path, help="folder with the photos and clips")
    ap.add_argument("--dry-run", action="store_true", help="videos: only print the chosen ranges; upload: only list")
    args = ap.parse_args()
    shoot = args.shoot.expanduser().resolve()
    out_photos, out_videos = shoot / "stock-photos", shoot / "stock-videos"
    folders = [f for f in (out_photos, out_videos) if f.exists()]
    if args.command in ("photos", "all"):
        photos.run(shoot, out_photos)
    if args.command in ("videos", "all"):
        video.run(shoot, out_videos, dry_run=args.dry_run)
    if args.command in ("photos", "videos", "all"):
        folders = [f for f in (out_photos, out_videos) if f.exists()]
    if args.command in ("tag", "all"):
        if not metadata.run(shoot, folders):
            return
    if args.command == "upload":
        upload.run(folders, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
