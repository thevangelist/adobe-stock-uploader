# Changelog

## Unreleased

### Added
- Exit codes, so the tool can run inside scripts and CI.
- JPEG and TIFF input, and SDR clips, so any camera works, not only drone raw and HLG.

### Fixed
- Installing from GitHub failed because setuptools picked up `brand/` and `examples/` as packages.
- Rendered clips were tagged HLG while holding Rec.709 pixels, so players showed them with wrong colours.

## 0.1.0

### Added
- Photo grading, clip range selection, HLG to Rec.709, titles and keywords, CSV, SFTP upload.
