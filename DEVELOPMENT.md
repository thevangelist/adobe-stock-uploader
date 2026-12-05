# Development

```sh
python3 -m venv .venv && .venv/bin/pip install -e . pytest
.venv/bin/pytest
```

The render and metadata tests call `ffmpeg` and `exiftool` and are skipped when those are missing.

Layout: `photos.py` develops and grades, `video.py` measures motion, picks the range and renders, `hlg.py`
builds the HLG to Rec.709 LUT, `metadata.py` writes sidecars, IPTC/XMP and the CSV, `upload.py` does the SFTP
transfer, `cli.py` ties them together and owns the exit codes.

The banner is built with `brand/make_banner.py` from two paper photos and the line drawing in `brand/`.
