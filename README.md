# Adobe Stock Uploader

Turn a folder of photos and clips into Adobe Stock submissions.

[![License: MIT](https://img.shields.io/github/license/thevangelist/adobe-stock-uploader)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![macOS](https://img.shields.io/badge/platform-macOS-lightgrey)

![Adobe Stock Uploader](brand/banner.png)

One command grades the photos, cuts each clip to its usable stretch, writes titles and keywords into the files
and the portal CSV, and sends everything to the contributor SFTP. Unofficial, not affiliated with Adobe.

## Install

Run without installing:

```sh
uvx --from git+https://github.com/thevangelist/adobe-stock-uploader asu --help
```

Install the `asu` command:

```sh
pipx install git+https://github.com/thevangelist/adobe-stock-uploader
```

Needs macOS, Python 3.11+, `ffmpeg` and `exiftool` (`brew install ffmpeg exiftool`). Raw files also need
[darktable](https://www.darktable.org/).

## SFTP login

Generate the SFTP password in the Contributor portal, then copy [.env.sample](.env.sample) to
`~/.config/adobe-stock-uploader/.env` (or `.env` in the folder you run from) and fill in both lines.
Environment variables of the same name win over the file. Without either, the login is read from the macOS
keychain item `adobe-stock-sftp`:

```sh
security add-generic-password -s adobe-stock-sftp -a <sftp username> -w
```

## Usage

```sh
asu all ~/Pictures/2026-12-05-lake          # grade photos, cut clips, write shoot.json
$EDITOR ~/Pictures/2026-12-05-lake/shoot.json
asu tag ~/Pictures/2026-12-05-lake          # titles and keywords into files and CSV
asu upload ~/Pictures/2026-12-05-lake --dry-run
asu upload ~/Pictures/2026-12-05-lake
```

Each step also runs on its own: `asu photos`, `asu videos`, `asu tag`, `asu upload`. `asu videos --dry-run`
prints the chosen time ranges without rendering. Upload is never part of `all`.

`shoot.json` holds keywords shared by the shoot and a title and keywords per file. See
[examples/shoot.example.json](examples/shoot.example.json).

## Output

```
<shoot>/stock-photos/           graded JPEGs with IPTC/XMP title and keywords, a .txt per file, adobe-stock.csv
<shoot>/stock-photos/similar/   near-duplicates kept out of the upload
<shoot>/stock-videos/           H.264 MP4 clips, Rec.709, no audio, a .txt per file, adobe-stock.csv
```

The CSV matches Adobe's sample upload file: `Filename,Title,Keywords,Category,Releases`. Photos carry their
metadata inside. For clips, import the CSV in the portal after the upload.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done |
| 1 | Failed: missing folder, tool or login, or a tool returned an error |
| 2 | Bad arguments |
| 3 | `shoot.json` needs titles or keywords; fill it in and run `tag` again |

## How it works

Photos: raw files go through `darktable-cli`. JPEG and TIFF are read as they are. Shadows are lifted where the
frame is dark, so a backlit sky keeps its detail. Frames that look almost the same move to `similar/`, keeping
the sharpest.

Clips: optical flow measures pan, tilt and zoom five times a second. The tool keeps the longest stretch that
moves one way without jerks, 5 to 20 seconds. A clip that never moves stays a static shot. HLG footage from
phones and drones is converted to Rec.709 through a 3D LUT.

Upload: files go flat to `sftp.contributor.adobestock.com`, as Adobe requires. Files already on the server are
skipped.

## Limitations

Category, releases and the "recognizable people or property" answer are still set in the portal. The grade is
one look for all photos; it does not replace a manual edit for hero shots. Titles and keywords are yours to
write; the tool only checks the limits (title up to 200 characters, 5 to 49 keywords).

Upload only work you own and have the rights and releases for.

## License

MIT. Development notes are in [DEVELOPMENT.md](DEVELOPMENT.md), changes in [CHANGELOG.md](CHANGELOG.md).
