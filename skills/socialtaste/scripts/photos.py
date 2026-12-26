#!/usr/bin/env python3
"""Find and download public-domain photos (CC0 or public domain) from Wikimedia Commons.

    python3 photos.py search "espresso" [--limit 12] [--sheet work/photo-options.jpg]
    python3 photos.py get "File:Some photo (Unsplash).jpg" --dir photos [--name cup.jpg]

Use it only when the person has no photos of their own and is happy with stock photography; their
own photos always come first. search prints numbered candidates whose licence Commons reports as
CC0 or public domain, at least 1,600 px wide, and with --sheet writes a contact sheet to look at.
get downloads one file (long edge at most 2,400 px) and appends its source and licence to
<dir>/SOURCES.md. Check every chosen photo for visible brand logos, readable faces of private people
and text before using it. Needs network access; Pillow.
"""
import argparse
import io
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

UA = {"User-Agent": "socialtaste-skill/1.0 (photo search)"}
API = "https://commons.wikimedia.org/w/api.php?"


def fetch(url, tries=5):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise
            time.sleep(3 * 2 ** i)
    raise SystemExit(f"gave up after {tries} tries (rate limited): {url[:100]}")


def api(params):
    return json.loads(fetch(API + urllib.parse.urlencode({**params, "format": "json"})))


def free(md):
    lic = md.get("LicenseShortName", {}).get("value", "")
    return lic if ("CC0" in lic or "public domain" in lic.lower()) else None


def query(q, limit, seen):
    r = api({"action": "query", "generator": "search", "gsrsearch": f"{q} filetype:bitmap",
             "gsrnamespace": 6, "gsrlimit": 50, "prop": "imageinfo",
             "iiprop": "url|size|extmetadata", "iiurlwidth": 400})
    hits = []
    for p in sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        if "imageinfo" not in p:
            continue
        ii = p["imageinfo"][0]
        lic = free(ii.get("extmetadata", {}))
        if lic and ii.get("thumburl") and ii["width"] >= 1600 and p["title"] not in seen:
            seen.add(p["title"])
            hits.append((p["title"], ii, lic))
        if len(hits) >= limit:
            break
    return hits


def search(a):
    # Commons search needs every word to match, so widen step by step: the exact words, then the
    # words among Unsplash uploads (a large CC0 set), then each word on its own.
    words = a.query.split()
    tries = [a.query, a.query + " Unsplash"] + ([w + " Unsplash" for w in words] if len(words) > 1 else [])
    hits, seen = [], set()
    for q in tries:
        hits += query(q, a.limit - len(hits), seen)
        if len(hits) >= a.limit:
            break
    for i, (t, ii, lic) in enumerate(hits):
        print(f"{i:>2}  {ii['width']}x{ii['height']}  {lic:<16} {t}")
    if not hits:
        print("no CC0 / public-domain matches; try simpler or different words")
    if a.sheet and hits:
        tiles = []
        for t, ii, _ in hits:
            im = Image.open(io.BytesIO(fetch(ii["thumburl"]))).convert("RGB")
            im.thumbnail((300, 300))
            tiles.append(im)
        cols = 4
        rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 310 + 10, rows * 310 + 10), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for i, im in enumerate(tiles):
            x, y = 10 + (i % cols) * 310, 10 + (i // cols) * 310
            sheet.paste(im, (x, y))
            d.rectangle((x, y, x + 34, y + 26), fill=(0, 0, 0))
            d.text((x + 6, y + 6), str(i), fill=(255, 255, 0))
        Path(a.sheet).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(a.sheet, quality=85)
        print(f"contact sheet: {a.sheet}")


def get(a):
    title = a.title if a.title.startswith("File:") else "File:" + a.title
    p = next(iter(api({"action": "query", "titles": title, "prop": "imageinfo",
                       "iiprop": "url|extmetadata", "iiurlwidth": 2400})["query"]["pages"].values()))
    if "imageinfo" not in p:
        raise SystemExit(f"not found on Commons: {title}")
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata", {})
    lic = free(md)
    if not lic:
        raise SystemExit(f"{title} is not CC0 / public domain ({md.get('LicenseShortName', {}).get('value')})")
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(fetch(ii.get("thumburl") or ii["url"])))).convert("RGB")
    im.thumbnail((2400, 2400), Image.LANCZOS)
    d = Path(a.dir)
    d.mkdir(parents=True, exist_ok=True)
    name = a.name if a.name and a.name.lower().endswith((".jpg", ".jpeg")) else (a.name + ".jpg" if a.name else None)
    name = name or title[5:].rsplit(".", 1)[0].replace(" ", "-").replace("(", "").replace(")", "").lower()[:60] + ".jpg"
    im.save(d / name, quality=88)
    page = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
    src = d / "SOURCES.md"
    if not src.exists():
        src.write_text("# Photo sources\n\n| File | Source | Licence |\n|---|---|---|\n", encoding="utf-8")
    with src.open("a", encoding="utf-8") as f:
        f.write(f"| {name} | [{title[5:]}]({page}) | {lic} |\n")
    print(f"{d / name}  {im.size[0]}x{im.size[1]}  {lic}  (logged in {src})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=12)
    s.add_argument("--sheet")
    g = sub.add_parser("get")
    g.add_argument("title")
    g.add_argument("--dir", default="photos")
    g.add_argument("--name")
    a = ap.parse_args()
    search(a) if a.cmd == "search" else get(a)


if __name__ == "__main__":
    main()
