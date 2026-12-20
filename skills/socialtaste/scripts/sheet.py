#!/usr/bin/env python3
"""Review sheets for looking at slides the way a feed shows them.

    python3 sheet.py strip <deck_dir> -o work/strip.png [--w 390]
        every slide-N.png in a row at phone width (judge rhythm and the arc)
    python3 sheet.py thumbs <a.png> <b.png> ... -o work/covers.png
        each image at feed-thumbnail size (180x225) and as the 3:4 profile-grid crop, labelled A, B, ...
    python3 sheet.py compare --row LABEL DIR [--row LABEL DIR ...] -o work/compare.jpg [--w 300]
        labelled rows of decks, one row per deck (pairwise reviews, before/after)
    python3 sheet.py grid <image.png> -o work/grid.png [--step 90]
        a pixel grid with coordinates over a slide or photo, for placing seams and clip-path points
"""
import argparse
import re
import string
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (34, 34, 34)


def font(size):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    return ImageFont.load_default()


def slides(deck):
    found = []
    for p in Path(deck).glob("slide-*.png"):
        m = re.fullmatch(r"slide-(\d+)\.png", p.name)
        if m:
            found.append((int(m.group(1)), p))
    if not found:
        raise SystemExit(f"no slide-N.png in {deck}")
    return [p for _, p in sorted(found)]


def fit(path, w):
    im = Image.open(path).convert("RGB")
    return im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)


def strip(a):
    ims = [fit(p, a.w) for p in slides(a.deck)]
    gap = 16
    out = Image.new("RGB", (len(ims) * (a.w + gap) + gap, ims[0].height + 2 * gap), BG)
    for i, im in enumerate(ims):
        out.paste(im, (gap + i * (a.w + gap), gap))
    return out


def thumbs(a):
    gap, tw = 24, 180
    first = Image.open(a.images[0])
    th = round(tw * first.height / first.width)
    out = Image.new("RGB", (len(a.images) * (2 * tw + 3 * gap) + gap, th + 3 * gap + 20), BG)
    d = ImageDraw.Draw(out)
    f = font(22)
    for i, p in enumerate(a.images):
        x = gap + i * (2 * tw + 3 * gap)
        im = Image.open(p).convert("RGB")
        out.paste(im.resize((tw, th), Image.LANCZOS), (x, gap + 20))
        cw = round(im.height * 3 / 4)
        crop = im.crop(((im.width - cw) // 2, 0, (im.width - cw) // 2 + cw, im.height))
        out.paste(crop.resize((round(th * 3 / 4), th), Image.LANCZOS), (x + tw + gap // 2, gap + 20))
        d.text((x, 4), string.ascii_uppercase[i] + "   feed | profile grid", fill=(255, 255, 255), font=f)
    return out


def compare(a):
    gap, lab = 16, 150
    rows = [(r[0], [fit(p, a.w) for p in slides(r[1])]) for r in a.row]
    n = max(len(r[1]) for r in rows)
    th = rows[0][1][0].height
    out = Image.new("RGB", (lab + n * (a.w + gap) + gap, len(rows) * (th + gap) + gap), BG)
    d = ImageDraw.Draw(out)
    f = font(28)
    for j, (label, ims) in enumerate(rows):
        y = gap + j * (th + gap)
        d.text((12, y + th // 2 - 14), label, fill=(255, 255, 255), font=f)
        for i, im in enumerate(ims):
            out.paste(im, (lab + i * (a.w + gap), y))
    return out


def grid(a):
    im = Image.open(a.image).convert("RGB")
    d = ImageDraw.Draw(im)
    f = font(max(14, im.width // 60))
    for x in range(a.step, im.width, a.step):
        d.line(((x, 0), (x, im.height)), fill=(255, 0, 255), width=1)
        d.text((x + 3, 3), str(x), fill=(255, 0, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    for y in range(a.step, im.height, a.step):
        d.line(((0, y), (im.width, y)), fill=(0, 255, 255), width=1)
        d.text((3, y + 3), str(y), fill=(0, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("strip"); s.add_argument("deck"); s.add_argument("-o", required=True); s.add_argument("--w", type=int, default=390)
    t = sub.add_parser("thumbs"); t.add_argument("images", nargs="+"); t.add_argument("-o", required=True)
    c = sub.add_parser("compare"); c.add_argument("--row", nargs=2, action="append", required=True, metavar=("LABEL", "DIR"))
    c.add_argument("-o", required=True); c.add_argument("--w", type=int, default=300)
    g = sub.add_parser("grid"); g.add_argument("image"); g.add_argument("-o", required=True); g.add_argument("--step", type=int, default=90)
    a = ap.parse_args()
    out = {"strip": strip, "thumbs": thumbs, "compare": compare, "grid": grid}[a.cmd](a)
    Path(a.o).resolve().parent.mkdir(parents=True, exist_ok=True)
    out.save(a.o, quality=88) if a.o.lower().endswith((".jpg", ".jpeg")) else out.save(a.o)
    print(f"wrote {a.o} ({out.width}x{out.height})")


if __name__ == "__main__":
    main()
