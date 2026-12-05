"""Upload media files flat to the Adobe Stock contributor SFTP; credentials come from the macOS keychain."""
import re
import subprocess
from pathlib import Path

from .metadata import media

HOST = "sftp.contributor.adobestock.com"
KEYCHAIN_SERVICE = "adobe-stock-sftp"


def credentials():
    item = subprocess.run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE],
                          capture_output=True, text=True)
    if item.returncode:
        raise SystemExit(f"No keychain item '{KEYCHAIN_SERVICE}'. Add it with:\n"
                         f"  security add-generic-password -s {KEYCHAIN_SERVICE} -a <sftp username> -w")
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
