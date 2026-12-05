import json

import pytest
from PIL import Image

from adobe_stock_uploader import cli


def test_missing_folder_fails(tmp_path):
    assert cli.main(["tag", str(tmp_path / "nope")]) == cli.FAILED


def test_bad_command_is_a_usage_error(tmp_path):
    with pytest.raises(SystemExit) as e:
        cli.main(["explode", str(tmp_path)])
    assert e.value.code == cli.USAGE


def test_tag_without_titles_asks_for_metadata(tmp_path):
    (tmp_path / "stock-photos").mkdir()
    Image.new("RGB", (8, 8)).save(tmp_path / "stock-photos" / "a.jpg")
    assert cli.main(["tag", str(tmp_path)]) == cli.NEEDS_METADATA
    assert json.loads((tmp_path / "shoot.json").read_text())["assets"] == {"a.jpg": {"title": "", "keywords": []}}


def test_upload_dry_run_succeeds(tmp_path, capsys):
    (tmp_path / "stock-photos").mkdir()
    Image.new("RGB", (8, 8)).save(tmp_path / "stock-photos" / "a.jpg")
    assert cli.main(["upload", str(tmp_path), "--dry-run"]) == cli.OK
    assert "would upload a.jpg" in capsys.readouterr().out
