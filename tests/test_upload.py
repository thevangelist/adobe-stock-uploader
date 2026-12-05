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
    monkeypatch.setattr(upload, "ENV_FILES", [])
    monkeypatch.delenv(upload.USER_VAR, raising=False)
    def fake(cmd, **kw):
        if "-w" in cmd:
            return SimpleNamespace(returncode=0, stdout="s3cret\n")
        return SimpleNamespace(returncode=0, stdout='    "acct"<blob>="123456"\n    "svce"<blob>="adobe-stock-sftp"\n')
    monkeypatch.setattr(subprocess, "run", fake)
    assert upload.credentials() == ("123456", "s3cret")


def test_missing_keychain_item_explains_how_to_add_it(monkeypatch):
    monkeypatch.setattr(upload, "ENV_FILES", [])
    monkeypatch.delenv(upload.USER_VAR, raising=False)
    monkeypatch.setattr(subprocess, "run", lambda cmd, **kw: SimpleNamespace(returncode=44, stdout=""))
    with pytest.raises(SystemExit, match="env.sample"):
        upload.credentials()


def test_env_file_beats_keychain(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# login\nADOBE_STOCK_SFTP_USER=111\nADOBE_STOCK_SFTP_PASSWORD="p=w"\n')
    monkeypatch.setattr(upload, "ENV_FILES", [env])
    monkeypatch.delenv(upload.USER_VAR, raising=False)
    monkeypatch.delenv(upload.PASSWORD_VAR, raising=False)
    monkeypatch.setattr(upload, "keychain", lambda: pytest.fail("keychain should not be read"))
    assert upload.credentials() == ("111", "p=w")


def test_environment_beats_env_file(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("ADOBE_STOCK_SFTP_USER=file\nADOBE_STOCK_SFTP_PASSWORD=file\n")
    monkeypatch.setattr(upload, "ENV_FILES", [env])
    monkeypatch.setenv(upload.USER_VAR, "envuser")
    monkeypatch.setenv(upload.PASSWORD_VAR, "envpw")
    assert upload.credentials() == ("envuser", "envpw")


def test_half_filled_env_falls_back_to_keychain(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("ADOBE_STOCK_SFTP_USER=111\nADOBE_STOCK_SFTP_PASSWORD=\n")
    monkeypatch.setattr(upload, "ENV_FILES", [env])
    monkeypatch.delenv(upload.USER_VAR, raising=False)
    monkeypatch.delenv(upload.PASSWORD_VAR, raising=False)
    monkeypatch.setattr(upload, "keychain", lambda: ("k", "kpw"))
    assert upload.credentials() == ("k", "kpw")
