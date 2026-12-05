![Adobe Stock Uploader](brand/banner.png)

# Adobe Stock Uploader

Unofficial command line tool that turns a folder of photos and clips into Adobe Stock submissions:
developed photos, trimmed and graded clips, titles and keywords, and an SFTP upload.

Not affiliated with Adobe.

## What it does

- `asu photos SHOOT` develops raw files with darktable (JPEG and TIFF are read as they are), lifts shadows without blowing the sky, and moves
  near-duplicate frames to `stock-photos/similar/` (Adobe rejects similar submissions).
- `asu videos SHOOT` measures camera motion with optical flow, keeps the longest stretch that moves one way
  without jerks (5 to 20 s; a clip that never moves is kept as a static shot), converts HLG footage to Rec.709 and
  renders H.264 4K without audio to `stock-videos/`. `--dry-run` prints the chosen ranges only.
- `asu tag SHOOT` writes a `shoot.json` template on first run. Fill in titles (max 200 chars; under 70 reads best in search) and keywords
  (at least 5, max 49), run it again: it writes a `.txt` next to each file, embeds IPTC/XMP into photos and
  writes `adobe-stock.csv` per folder. See `examples/shoot.example.json`.
- `asu upload SHOOT` sends the media files flat to `sftp.contributor.adobestock.com`, skipping files already
  there. `--dry-run` lists them.
- `asu all SHOOT` runs photos, videos and tag. Upload is always a separate step.

After uploading, import the video CSV in the Contributor portal (photos carry their metadata inside).
Category and the "recognizable people or property" answer are still set in the portal.

## Setup

Needs macOS, Python 3.11+, ffmpeg, exiftool and darktable (for raw files).

```sh
python3 -m venv .venv && .venv/bin/pip install -e . pytest
security add-generic-password -s adobe-stock-sftp -a <your SFTP username> -w
```

The last command prompts for the SFTP password generated in the Contributor portal and keeps it in the
keychain; nothing is stored in the repo.

## Tests

```sh
.venv/bin/pytest
```

## License

MIT
