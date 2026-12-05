import subprocess
from types import SimpleNamespace

import pytest
from PIL import Image

from adobe_stock_uploader import upload


def test_dry_run_lists_media_only(tmp_path, capsys):
    Image.new("RGB", (8, 8)).save(tmp_path / "a.jpg")
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "adobe-stock.csv").write_text("x")
    upload.run([tmp_path], dry_run=True)
    assert capsys.readouterr().out.strip() == "would upload a.jpg"


def test_credentials_read_account_and_password_from_keychain(monkeypatch):
    def fake(cmd, **kw):
        if "-w" in cmd:
            return SimpleNamespace(returncode=0, stdout="s3cret\n")
        return SimpleNamespace(returncode=0, stdout='    "acct"<blob>="123456"\n    "svce"<blob>="adobe-stock-sftp"\n')
    monkeypatch.setattr(subprocess, "run", fake)
    assert upload.credentials() == ("123456", "s3cret")


def test_missing_keychain_item_explains_how_to_add_it(monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: SimpleNamespace(returncode=44, stdout=""))
    with pytest.raises(SystemExit, match="add-generic-password"):
        upload.credentials()
