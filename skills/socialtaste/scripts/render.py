#!/usr/bin/env python3
"""Render carousel slides (one HTML file per slide) to PNG at exactly 1080x1350 (or --width/--height).

    python3 render.py <deck_dir> [--out <png_dir>] [--sheet <contact.png>] [--pdf <deck.pdf>]
                      [--width 1080] [--height 1350]

Renders every slide-N.html in <deck_dir> (numeric order) to <png_dir>/slide-N.png.
<png_dir> defaults to <deck_dir>. --sheet also writes every slide side by side at phone
size (360 px wide each) into one image, for reviewing the deck as a set; keep it
outside the delivery folder. Each page is loaded at a 1080x1350 viewport with
deviceScaleFactor 1, then the script waits for document.fonts.ready, for every
<img> to decode and for every declared @font-face to finish loading. A font face
that fails to load, a broken image, or a page that scrolls beyond the canvas is
reported and makes the exit code non-zero, because the PNG would not show what
the HTML says. --pdf also writes the slides as one multi-page PDF, which is what LinkedIn
takes for a document (carousel) post. Requires: pip install playwright && python3 -m playwright install chromium
"""
import argparse
import re
import struct
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

WAIT_JS = """
async () => {
  await document.fonts.ready;
  const imgs = [...document.images];
  await Promise.all(imgs.map(i => i.complete ? (i.decode ? i.decode().catch(() => {}) : null)
    : new Promise(r => { i.onload = i.onerror = r; })));
  await document.fonts.ready;
  const faces = [...document.fonts].map(f => ({family: f.family.replace(/["']/g, ''), weight: f.weight,
    style: f.style, status: f.status}));
  const broken = imgs.filter(i => !i.naturalWidth).map(i => i.getAttribute('src'));
  const se = document.scrollingElement || document.documentElement;
  return {faces, broken, scrollW: se.scrollWidth, scrollH: se.scrollHeight};
}
"""


def slide_files(deck: Path):
    files = []
    for p in deck.glob("slide-*.html"):
        m = re.fullmatch(r"slide-(\d+)\.html", p.name)
        if m:
            files.append((int(m.group(1)), p))
    return [p for _, p in sorted(files)]


def png_size(path: Path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    return struct.unpack(">II", head[16:24])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--out")
    ap.add_argument("--sheet")
    ap.add_argument("--pdf")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1350)
    a = ap.parse_args()

    deck = Path(a.deck).resolve()
    out = Path(a.out).resolve() if a.out else deck
    out.mkdir(parents=True, exist_ok=True)
    files = slide_files(deck)
    if not files:
        sys.exit(f"no slide-N.html files in {deck}")

    problems = []
    rendered = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": a.width, "height": a.height}, device_scale_factor=1)
        for f in files:
            page = ctx.new_page()
            page.goto(f.as_uri(), wait_until="load")
            info = page.evaluate(WAIT_JS)
            page.wait_for_timeout(150)
            target = out / (f.stem + ".png")
            page.screenshot(path=str(target), clip={"x": 0, "y": 0, "width": a.width, "height": a.height})
            page.close()
            rendered.append(target)
            w, h = png_size(target)
            notes = []
            if (w, h) != (a.width, a.height):
                problems.append(f"{target.name}: {w}x{h}, expected {a.width}x{a.height}")
            for face in info["faces"]:
                if face["status"] == "error":
                    problems.append(f"{f.name}: font {face['family']} {face['weight']} failed to load")
                elif face["status"] != "loaded":
                    notes.append(f"font {face['family']} {face['weight']} {face['status']} (declared, not used)")
            for src in info["broken"]:
                problems.append(f"{f.name}: image failed to load: {src}")
            if info["scrollW"] > a.width or info["scrollH"] > a.height:
                problems.append(f"{f.name}: page scrolls to {info['scrollW']}x{info['scrollH']}, content runs off the canvas")
            print(f"{target.relative_to(Path.cwd()) if target.is_relative_to(Path.cwd()) else target}  {w}x{h}"
                  + ("  [" + "; ".join(notes) + "]" if notes else ""))
        browser.close()

    if a.sheet:
        from PIL import Image
        tw, gap = 360, 24
        th = round(tw * a.height / a.width)
        sheet = Image.new("RGB", (len(rendered) * (tw + gap) + gap, th + 2 * gap), (128, 128, 128))
        for i, t in enumerate(rendered):
            sheet.paste(Image.open(t).convert("RGB").resize((tw, th), Image.LANCZOS), (gap + i * (tw + gap), gap))
        Path(a.sheet).resolve().parent.mkdir(parents=True, exist_ok=True)
        sheet.save(a.sheet)
        print(f"contact sheet: {a.sheet}")

    if a.pdf:
        from PIL import Image
        pages = [Image.open(t).convert("RGB") for t in rendered]
        Path(a.pdf).resolve().parent.mkdir(parents=True, exist_ok=True)
        pages[0].save(a.pdf, save_all=True, append_images=pages[1:], resolution=72)
        print(f"pdf: {a.pdf} ({len(pages)} pages)")

    if problems:
        print("\nRENDER PROBLEMS:")
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print(f"rendered {len(files)} slide(s) OK")


if __name__ == "__main__":
    main()
