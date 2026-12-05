import csv
import json
import shutil
import subprocess

import pytest
from PIL import Image

from adobe_stock_uploader import metadata


def shoot(tmp_path):
    photos = tmp_path / "stock-photos"
    photos.mkdir()
    Image.new("RGB", (64, 36), "gray").save(photos / "a.jpg")
    (photos / "notes.txt").write_text("ignored")
    return tmp_path, photos


def test_keywords_dedupe_case_insensitively_own_first_and_cap_at_49():
    kw = metadata.keywords(["Lake", "lake", " forest "], ["Forest", "aerial"] + [f"k{i}" for i in range(60)])
    assert kw[:3] == ["Lake", "forest", "aerial"] and len(kw) == 49


def test_problems_flag_missing_long_titles_and_few_keywords():
    cfg = {"base_keywords": [], "assets": {
        "a.jpg": {"title": "", "keywords": ["a", "b", "c", "d", "e"]},
        "b.jpg": {"title": "x" * 201, "keywords": ["a", "b", "c", "d", "e"]},
        "c.jpg": {"title": "ok", "keywords": ["a"]},
        "d.jpg": {"title": "ok", "keywords": ["a", "b", "c", "d", "e"]}}}
    errs = metadata.problems(cfg)
    assert len(errs) == 3 and not any(e.startswith("d.jpg") for e in errs)


def test_first_run_writes_template_with_media_only(tmp_path):
    root, photos = shoot(tmp_path)
    assert metadata.run(root, [photos]) is False
    cfg = json.loads((root / "shoot.json").read_text())
    assert list(cfg["assets"]) == ["a.jpg"]


@pytest.mark.skipif(not shutil.which("exiftool"), reason="exiftool not installed")
def test_tag_writes_sidecar_csv_and_embedded_keywords(tmp_path):
    root, photos = shoot(tmp_path)
    (root / "shoot.json").write_text(json.dumps({
        "base_keywords": ["aerial", "Finland"], "category": 11,
        "assets": {"a.jpg": {"title": "Lake from above", "keywords": ["lake", "forest", "dusk"]}}}))
    assert metadata.run(root, [photos]) is True
    assert "Lake from above" in (photos / "a.txt").read_text()
    raw = (photos / "adobe-stock.csv").read_bytes()
    assert raw.startswith(b"Filename,Title,Keywords,Category,Releases\n") and b"\r" not in raw
    rows = list(csv.reader(open(photos / "adobe-stock.csv")))
    assert rows[1] == ["a.jpg", "Lake from above", "lake, forest, dusk, aerial, Finland", "11", ""]
    out = subprocess.run(["exiftool", "-s3", "-Keywords", "-Title", str(photos / "a.jpg")],
                         capture_output=True, text=True).stdout
    assert "lake, forest, dusk, aerial, Finland" in out and "Lake from above" in out
