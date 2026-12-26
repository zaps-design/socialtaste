#!/usr/bin/env python3
"""Facts about a brief before you design: kit colour roles, every text/ground contrast pair, the
axes each kit font really has, and each photo's size, orientation, tone and a gridded preview.

    python3 inspect_brief.py <brief.json> [--out work/previews]

Writes <out>/<photo>.jpg (EXIF applied, long side 900 px) and <out>/<photo>-grid.jpg with a
10 % grid labelled in percent. Percent coordinates map straight onto `object-position` and onto
clip-path points inside a photo box, so read subject edges off the grid preview.
"""
import argparse
import colorsys
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rel_lum(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(c[0] * 0.2126 + c[1] * 0.7152 + c[2] * 0.0722)


def contrast(a, b):
    la, lb = sorted((rel_lum(a), rel_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def lab_stats(img):
    a = np.asarray(img.convert("RGB").resize((200, 200)), float) / 255
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    L = 116 * f[..., 1] - 16
    A = 500 * (f[..., 0] - f[..., 1])
    B = 200 * (f[..., 1] - f[..., 2])
    return float(L.mean()), float(B.mean()), float(np.hypot(A, B).mean()), float(np.percentile(L, 95) - np.percentile(L, 5))


def grid_preview(img, path):
    g = img.copy()
    d = ImageDraw.Draw(g)
    w, h = g.size
    try:
        f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", max(12, w // 45))
    except OSError:
        f = ImageFont.load_default()
    for i in range(1, 10):
        x, y = w * i / 10, h * i / 10
        for line in (((x, 0), (x, h)), ((0, y), (w, y))):
            d.line(line, fill=(255, 0, 255), width=1)
        d.text((x + 3, 3), f"{i * 10}", fill=(255, 0, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
        d.text((3, y + 3), f"{i * 10}", fill=(0, 255, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0))
    g.save(path, quality=85)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief")
    ap.add_argument("--out", default="work/previews")
    a = ap.parse_args()
    bp = Path(a.brief).resolve()
    b = json.loads(bp.read_text(encoding="utf-8"))
    b.setdefault("kit", {})
    kit = b["kit"].get("palette", [])

    if not kit:
        print("KIT: no palette in this brief; choose one and write it to work/brief.json")
    print("KIT ROLES (by lightness and saturation; rename them if the brand says otherwise)")
    info = []
    for h in kit:
        r, g, bl = hex_rgb(h)
        _, li, s = colorsys.rgb_to_hls(r / 255, g / 255, bl / 255)
        hue = colorsys.rgb_to_hsv(r / 255, g / 255, bl / 255)[0] * 360
        info.append({"hex": h.upper(), "lum": rel_lum((r, g, bl)), "sat": s * (1 - abs(2 * li - 1)), "hue": hue})
    by_lum = sorted(info, key=lambda c: c["lum"])
    roles = {"ink": by_lum[0], "paper": by_lum[-1]} if by_lum else {}
    rest = sorted(by_lum[1:-1], key=lambda c: -c["sat"])
    if rest:
        roles["acc"] = rest[0]
    for i, c in enumerate(rest[1:]):
        roles["alt" if i == 0 else f"alt{i + 1}"] = c
    for k, c in roles.items():
        print(f"  --{k:<6} {c['hex']}  luminance {c['lum']:.3f}  hue {c['hue']:.0f}")
    if "acc" in roles and "alt" in roles:
        gap = abs(roles["acc"]["hue"] - roles["alt"]["hue"]) % 360
        gap = min(gap, 360 - gap)
        if gap < 20:
            print(f"  note: acc and alt are only {gap:.0f} degrees apart in hue; treat them as one colour family")
    pl = roles.get("paper")
    r, g, bl = hex_rgb(pl["hex"]) if pl else (0, 0, 0)
    if pl and pl["lum"] > 0.75 and r > bl + 12:
        print("  note: paper is a cream/beige. A cream ground with a big serif headline is the 2026 default look;"
              " use it only if the chosen style needs paper, not as the ground of most slides.")

    print("\nCONTRAST (text on ground). body needs 4.5, display (96 px+) needs 3.0")
    for t in kit:
        for g_ in kit:
            if t == g_:
                continue
            c = contrast(hex_rgb(t), hex_rgb(g_))
            verdict = "body+display" if c >= 4.5 else ("display only" if c >= 3 else "no text")
            print(f"  {t.upper()} on {g_.upper()}: {c:5.2f}  {verdict}")

    print("\nFONTS (axes the files really have)")
    for k in ("heading", "body"):
        if k not in b["kit"]:
            continue
        fp = (bp.parent / b["kit"][k]["file"]).resolve()
        if not fp.exists():
            print(f"  {k}: {b['kit'][k]['family']}  [MISSING FILE {fp}; paths are relative to the brief]")
            continue
        try:
            axes = ImageFont.truetype(str(fp), 40).get_variation_axes()
            ax = ", ".join(f"{(x['name'].decode() if isinstance(x['name'], bytes) else x['name'])} {x['minimum']}-{x['maximum']}" for x in axes)
        except Exception:
            ax = "static font (one weight; do not ask for other weights, the browser fakes them)"
        print(f"  {k}: {b['kit'][k]['family']}  [{ax}]")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"\nPHOTOS (previews in {out}/, EXIF applied the way the browser shows them)")
    stats = []
    for p in b.get("photos", []):
        fp = (bp.parent / p).resolve()
        raw = Image.open(fp)
        orient = raw.getexif().get(274, 1)
        img = ImageOps.exif_transpose(raw)
        w, h = img.size
        L, B, C, spread = lab_stats(img)
        stats.append((fp.name, L, B))
        prev = img.convert("RGB")
        prev.thumbnail((900, 900))
        prev.save(out / (fp.stem + ".jpg"), quality=85)
        grid_preview(prev, out / (fp.stem + "-grid.jpg"))
        shape = "portrait" if h > w * 1.05 else ("landscape" if w > h * 1.05 else "square")
        print(f"  {fp.name}: {w}x{h} as displayed ({shape}{', EXIF-rotated' if orient not in (1, None) else ''}); "
              f"mean L* {L:.0f}, warmth b* {B:+.0f}, chroma {C:.0f}, L* spread {spread:.0f}; "
              f"max crop width at 1.5x upscale: {int(w * 1.5)} px")
    if len(stats) > 1:
        Ls, Bs = [s[1] for s in stats], [s[2] for s in stats]
        if max(Ls) - min(Ls) > 12 or max(Bs) - min(Bs) > 8:
            mL, mB = sum(Ls) / len(Ls), sum(Bs) / len(Bs)
            print("  photos sit in different grades; nudge them together with a mild filter on each <img>:")
            for n, L, B in stats:
                br = max(0.85, min(1.15, (mL + 2) / (L + 2)))
                warm = "" if B >= mB - 3 else f" sepia({min(0.15, (mB - B) / 60):.2f})"
                print(f"    {n}: filter: brightness({br:.2f}){warm} saturate(0.95);")
        else:
            print("  photos already sit in one grade (L* and b* within range)")


if __name__ == "__main__":
    main()
