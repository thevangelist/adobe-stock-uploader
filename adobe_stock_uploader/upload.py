"""Upload media files flat to the Adobe Stock contributor SFTP.

Credentials, first match wins: environment, ./.env, ~/.config/adobe-stock-uploader/.env, macOS keychain.
"""
import os
import re
import subprocess
from pathlib import Path

from .metadata import media

HOST = "sftp.contributor.adobestock.com"
KEYCHAIN_SERVICE = "adobe-stock-sftp"
USER_VAR, PASSWORD_VAR = "ADOBE_STOCK_SFTP_USER", "ADOBE_STOCK_SFTP_PASSWORD"
ENV_FILES = [Path(".env"), Path.home() / ".config/adobe-stock-uploader/.env"]


def read_env(path: Path):
    values = {}
    if path.is_file():
        for line in path.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                values[key.strip()] = value.strip().strip("'\"")
    return values


def credentials():
    for source in [dict(os.environ)] + [read_env(p) for p in ENV_FILES]:
        if source.get(USER_VAR) and source.get(PASSWORD_VAR):
            return source[USER_VAR], source[PASSWORD_VAR]
    return keychain()


def keychain():
    item = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE],
                          capture_output=True, text=True)
    if item.returncode:
        raise SystemExit(f"No SFTP credentials. Set {USER_VAR} and {PASSWORD_VAR} in .env (see .env.sample),\n"
                         f"or add a keychain item: security add-generic-password -s {KEYCHAIN_SERVICE} -a <user> -w")
    user = re.search(r'"acct"<blob>="([^"]*)"', item.stdout).group(1)
    pw = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
                        capture_output=True, text=True, check=True).stdout.strip()
    return user, pw


def run(folders, dry_run=False):
    files = [p for f in folders for p in media(f)]
    if dry_run:
        for p in files:
            print("would upload", p.name)
        return
    import paramiko
    user, pw = credentials()
    with paramiko.Transport((HOST, 22)) as t:
        t.connect(username=user, password=pw)
        sftp = paramiko.SFTPClient.from_transport(t)
        remote = set(sftp.listdir("."))
        for p in files:
            if p.name in remote:
                print("already there", p.name)
                continue
            sftp.put(str(p), p.name, callback=lambda done, total, n=p.name: print(
                f"\r{n} {done * 100 // total}%", end="", flush=True))
            print()
