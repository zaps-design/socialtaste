#!/usr/bin/env python3
"""Search and download open-licence fonts from the Google Fonts library (about 1,900 families).

    python3 fonts.py search [words] [--category serif|sans|display|handwriting|mono] [--variable] [--limit 25]
    python3 fonts.py get "Family Name" --dir <folder>

search  lists families matching the words (name, designer or classification) with category, weight
        axes and popularity rank (1 = most used). Popular is not a virtue: a rank in the thousands
        is often the font nobody else in the feed is using.
get     downloads the family's font files and its licence (OFL, Apache or UFL) from
        github.com/google/fonts into <folder>/<slug>/ and prints a ready @font-face rule and the
        "kit" entry for brief.json (path relative to --brief, default work/brief.json).

Metadata is cached in ~/.cache/socialtaste/. Needs network access; standard library only.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

UA = {"User-Agent": "socialtaste-skill/1.0"}
META_URL = "https://fonts.google.com/metadata/fonts"
RAW = "https://raw.githubusercontent.com/google/fonts/main/{lic}/{slug}/{name}"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "socialtaste"
CATS = {"serif": "Serif", "sans": "Sans Serif", "display": "Display", "handwriting": "Handwriting",
        "mono": "Monospace"}


def fetch(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                raise
            time.sleep(2 ** i)
        except urllib.error.URLError:
            time.sleep(2 ** i)
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def families():
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / "google-fonts.json"
    if not f.exists() or time.time() - f.stat().st_mtime > 7 * 86400:
        raw = fetch(META_URL).decode("utf-8")
        f.write_text(raw[raw.index("{"):], encoding="utf-8")
    return json.loads(f.read_text(encoding="utf-8"))["familyMetadataList"]


def search(a):
    words = [w.lower() for w in a.words]
    rows = []
    for fam in families():
        if fam.get("isNoto") and not words:
            continue
        cat = fam.get("category", "")
        if a.category and cat != CATS[a.category]:
            continue
        axes = fam.get("axes") or []
        if a.variable and not axes:
            continue
        hay = " ".join([fam["family"], cat, " ".join(fam.get("classifications") or []),
                        " ".join(fam.get("designers") or [])]).lower()
        if words and not all(w in hay for w in words):
            continue
        weights = sorted({k.rstrip("i") for k in (fam.get("fonts") or {})}, key=int)
        ax = ", ".join(f"{x['tag']} {x['min']:g}-{x['max']:g}" for x in axes)
        rows.append((fam.get("popularity", 9999), fam["family"], cat, ax or "weights " + " ".join(weights),
                     ",".join(fam.get("classifications") or [])))
    rows.sort()
    for pop, name, cat, ax, cl in rows[:a.limit]:
        print(f"{pop:>5}  {name:<32} {cat:<12} {ax}" + (f"  [{cl}]" if cl else ""))
    print(f"{len(rows)} match(es); showing {min(len(rows), a.limit)}")


def get(a):
    fam = next((f for f in families() if f["family"].lower() == a.family.lower()), None)
    if fam is None:
        sys.exit(f"no family named {a.family!r}; try: fonts.py search {a.family.split()[0]}")
    slug = re.sub(r"[^a-z0-9]", "", fam["family"].lower())
    meta, lic = None, None
    for lic in ("ofl", "apache", "ufl"):
        try:
            meta = fetch(RAW.format(lic=lic, slug=slug, name="METADATA.pb")).decode("utf-8")
            break
        except urllib.error.HTTPError:
            continue
    if meta is None:
        sys.exit(f"{fam['family']}: not found in github.com/google/fonts under ofl/, apache/ or ufl/")
    files = sorted(set(re.findall(r'filename:\s*"([^"]+)"', meta)))
    dest = Path(a.dir) / slug
    dest.mkdir(parents=True, exist_ok=True)
    for name in files:
        (dest / name).write_bytes(fetch(RAW.format(lic=lic, slug=slug, name=urllib.request.quote(name))))
    for name in {"ofl": ["OFL.txt"], "apache": ["LICENSE.txt"], "ufl": ["UFL.txt", "LICENCE.txt"]}[lic]:
        try:
            (dest / name).write_bytes(fetch(RAW.format(lic=lic, slug=slug, name=name)))
            break
        except urllib.error.HTTPError:
            continue
    else:
        print(f"warning: no licence text found for {fam['family']}; add it before sharing the font files")
    print(f"{fam['family']} ({lic.upper()}) -> {dest}/")
    for name in files:
        print(f"  {name}")
    upright = [n for n in files if "Italic" not in n] or files
    upright.sort(key=lambda n: ("[" not in n and "-Regular." not in n, n))
    axes = {x["tag"]: x for x in fam.get("axes") or []}
    weight = f"{axes['wght']['min']:g} {axes['wght']['max']:g}" if "wght" in axes else "400"
    print("\n@font-face rule (path relative to the slide HTML; adjust):")
    print(f"  @font-face {{ font-family: '{fam['family']}'; src: url('{slug}/{upright[0]}'); "
          f"font-weight: {weight}; font-style: normal; }}")
    print("\nbrief.json kit entry:")
    rel = Path(os.path.relpath(dest / upright[0], Path(a.brief).resolve().parent)).as_posix()
    print(f'  {{"family": "{fam["family"]}", "file": "{rel}"}}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("words", nargs="*")
    s.add_argument("--category", choices=sorted(CATS))
    s.add_argument("--variable", action="store_true", help="only families with variable axes")
    s.add_argument("--limit", type=int, default=25)
    g = sub.add_parser("get")
    g.add_argument("family")
    g.add_argument("--dir", default="fonts")
    g.add_argument("--brief", default="work/brief.json", help="kit path is printed relative to this file")
    a = ap.parse_args()
    search(a) if a.cmd == "search" else get(a)


if __name__ == "__main__":
    main()
