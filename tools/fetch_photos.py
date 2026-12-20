#!/usr/bin/env python3
"""Download chosen CC0 Commons photos into example folders (long edge 2400 px) and log their sources.

  python3 tools/fetch_photos.py   # reads tools/photos.json, writes examples/<id>/input/photos/ and CREDITS.md rows
"""
import io, json, os, time, urllib.error, urllib.parse, urllib.request
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "socialtaste-examples/1.0 (research script)"}


def fetch(url):
    for i in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(5 * 2 ** i)
    raise SystemExit("rate limited: " + url)


def api(params):
    return json.loads(fetch("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})))


rows = []
for ex, items in json.load(open(os.path.join(ROOT, "tools/photos.json"))).items():
    d = os.path.join(ROOT, "examples", ex, "input", "photos")
    os.makedirs(d, exist_ok=True)
    for name, title in items.items():
        p = next(iter(api({"action": "query", "titles": title, "prop": "imageinfo",
                            "iiprop": "url|extmetadata", "iiurlwidth": 2400})["query"]["pages"].values()))
        ii = p["imageinfo"][0]
        md = ii["extmetadata"]
        lic = md.get("LicenseShortName", {}).get("value", "")
        assert "CC0" in lic, (title, lic)
        out = os.path.join(d, name)
        if os.path.exists(out):
            im = Image.open(out)
        else:
            raw = fetch(ii.get("thumburl") or ii["url"])
            time.sleep(10)
            im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
            im.thumbnail((2400, 2400), Image.LANCZOS)
            im.save(out, quality=88)
        page = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
        rows.append(f"| `examples/{ex}/input/photos/{name}` | [{title[5:]}]({page}) | {lic} |")
        print(f"{ex}/{name}  {im.size}  {lic}")
with open(os.path.join(ROOT, "CREDITS.md"), "w") as f:
    f.write("# Credits\n\nEvery example photo is from Wikimedia Commons, released under CC0 1.0 (public domain"
            " dedication). Each licence was checked through the Commons API when the file was downloaded."
            " Photos are resized to 2400 px on the long edge.\n\n| File | Source | Licence |\n|---|---|---|\n")
    f.write("\n".join(rows) + "\n")
