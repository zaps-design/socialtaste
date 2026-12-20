#!/usr/bin/env python3
"""Build the README images from the rendered examples.

    python3 tools/make_readme_assets.py

Writes assets/readme/<example>.jpg: every slide in order, one row for up to six slides, two rows
for more. Run after tools/run_examples.sh.
"""
import glob
import os
import re

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "readme")
BG = (236, 234, 229)
GAP, H = 28, 540


def slides(d):
    files = glob.glob(os.path.join(d, "out", "slide-*.png"))
    return sorted(files, key=lambda p: int(re.search(r"slide-(\d+)", p).group(1)))


def rounded(im, r=18):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), r, fill=255)
    out = Image.new("RGBA", im.size)
    out.paste(im, (0, 0), m)
    return out


def strip(files, path):
    per_row = len(files) if len(files) <= 6 else -(-len(files) // 2)
    ims = []
    for f in files:
        im = Image.open(f).convert("RGB")
        w = round(im.width * H / im.height)
        ims.append(rounded(im.resize((w, H), Image.LANCZOS)))
    rows = [ims[i:i + per_row] for i in range(0, len(ims), per_row)]
    width = max(sum(i.width for i in r) + GAP * (len(r) + 1) for r in rows)
    canvas = Image.new("RGB", (width, len(rows) * (H + GAP) + GAP), BG)
    y = GAP
    for r in rows:
        x = GAP
        for im in r:
            canvas.paste(im, (x, y), im)
            x += im.width + GAP
        y += H + GAP
    canvas.thumbnail((2400, 2400), Image.LANCZOS)
    canvas.save(path, quality=86, optimize=True)



def main():
    os.makedirs(OUT, exist_ok=True)
    dirs = sorted(glob.glob(os.path.join(ROOT, "examples", "[0-9]*"))) + \
        sorted(glob.glob(os.path.join(ROOT, "examples", "kits", "*")))
    for d in dirs:
        fs = slides(d)
        if not fs:
            print(f"skip {os.path.basename(d)} (no slides)")
            continue
        name = os.path.basename(d)
        strip(fs, os.path.join(OUT, f"{name}.jpg"))
        print(f"{name}: {len(fs)} slides")


if __name__ == "__main__":
    main()
