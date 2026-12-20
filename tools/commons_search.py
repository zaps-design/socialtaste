#!/usr/bin/env python3
"""Search Wikimedia Commons for CC0 Unsplash photos and print licence-verified candidates.

  python3 tools/commons_search.py "mountain ridge" [N]
"""
import json, sys, urllib.parse, urllib.request

UA = {"User-Agent": "socialtaste-examples/1.0 (research script)"}


def api(params):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))


q, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8
r = api({"action": "query", "generator": "search", "gsrsearch": f"{q} Unsplash filetype:bitmap",
         "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo",
         "iiprop": "url|size|extmetadata", "iiurlwidth": 400})
out = 0
for p in sorted(r.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata", {})
    lic = md.get("LicenseShortName", {}).get("value", "")
    if "CC0" not in lic or ii["width"] < 1800:
        continue
    print(json.dumps({"title": p["title"], "lic": lic, "w": ii["width"], "h": ii["height"],
                      "url": ii["url"], "thumb": ii["thumburl"],
                      "artist": urllib.parse.unquote(md.get("Artist", {}).get("value", ""))[:80]}))
    out += 1
    if out >= n:
        break
