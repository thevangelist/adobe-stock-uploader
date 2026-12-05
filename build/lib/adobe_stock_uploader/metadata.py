"""Titles and keywords from shoot.json into sidecars, embedded IPTC/XMP and the Adobe Stock CSV."""
import csv
import json
import subprocess
from pathlib import Path

MEDIA = {".jpg", ".jpeg", ".mp4", ".mov"}
# Limits from Adobe's sample upload CSV.
MAX_TITLE, MAX_KEYWORDS = 200, 49
LANDSCAPES = 11


def media(folder: Path):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in MEDIA)


def template(folders):
    return {"base_keywords": [], "category": LANDSCAPES,
            "assets": {p.name: {"title": "", "keywords": []} for f in folders for p in media(f)}}


def keywords(own, base):
    seen, out = set(), []
    for k in own + base:
        k = k.strip()
        if k and k.lower() not in seen:
            seen.add(k.lower())
            out.append(k)
    return out[:MAX_KEYWORDS]


def problems(shoot_json):
    errs = []
    for name, a in shoot_json["assets"].items():
        if not a.get("title"):
            errs.append(f"{name}: title missing")
        elif len(a["title"]) > MAX_TITLE:
            errs.append(f"{name}: title is {len(a['title'])} chars, max {MAX_TITLE}")
        if len(keywords(a.get("keywords", []), shoot_json.get("base_keywords", []))) < 5:
            errs.append(f"{name}: fewer than 5 keywords")
    return errs


def embed(path: Path, title, kw):
    subprocess.run(["exiftool", "-q", "-m", "-overwrite_original", "-codedcharacterset=utf8",
                    f"-XMP-dc:Title={title}", f"-XMP-dc:Description={title}", f"-IPTC:Headline={title}",
                    f"-IPTC:Caption-Abstract={title}", *[f"-IPTC:Keywords={k}" for k in kw],
                    *[f"-XMP-dc:Subject={k}" for k in kw], str(path)], check=True)


def run(shoot: Path, folders):
    cfg_path = shoot / "shoot.json"
    if not cfg_path.exists():
        cfg_path.write_text(json.dumps(template(folders), indent=2, ensure_ascii=False))
        print(f"wrote {cfg_path}; fill in titles and keywords, then run tag again")
        return False
    cfg = json.loads(cfg_path.read_text())
    if errs := problems(cfg):
        print("\n".join(errs))
        return False
    for folder in folders:
        rows = []
        for p in media(folder):
            a = cfg["assets"].get(p.name)
            if a is None:
                print(f"{p.name}: not in shoot.json, left untagged")
                continue
            kw = keywords(a.get("keywords", []), cfg.get("base_keywords", []))
            p.with_suffix(".txt").write_text(f"Title: {a['title']}\nKeywords: {', '.join(kw)}\n")
            if p.suffix.lower() in {".jpg", ".jpeg"}:
                embed(p, a["title"], kw)
            rows.append([p.name, a["title"], ", ".join(kw), a.get("category", cfg.get("category", LANDSCAPES)), ""])
        with open(folder / "adobe-stock.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["Filename", "Title", "Keywords", "Category", "Releases"])
            w.writerows(rows)
    return True
