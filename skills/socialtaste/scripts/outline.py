#!/usr/bin/env python3
"""Trace a photo subject's outline and turn it into a ready clip-path for the <img>.

    python3 outline.py <photo> --box X0 Y0 X1 Y1   [--fit W H --pos PX PY] [--seam] [-o work/outline.jpg]
    python3 outline.py <photo> --rough "x,y x,y ..." [--fit W H --pos PX PY] [--seam] [-o work/outline.jpg]

--box   a rough box around ONE subject, in percent of the photo as displayed (read it off
        work/previews/<photo>-grid.jpg); keep a margin of background inside the box.
--rough 8 to 20 points you read off the grid preview, in order around the subject (percent). Each
        is snapped to the strongest colour edge within 14 % of its distance from the centre. Use it
        when the subject's colour is close to its background, or when --box traces badly.
--fit   the size of the <img> box on the slide and its object-position (percent), so the outline is
        printed as `clip-path: polygon(...)` in px for that box. Without --fit it prints percent.
--seam  instead of the cutout, keep everything ABOVE the subject's lower edge: the photo's bottom
        edge then follows the subject's real contour (the contour seam in craft.md).
-o      an overlay of the traced outline on the photo. Always look at it before using the path:
        --box separates subject from background by colour, so a subject that matches its background
        or a box holding two subjects traces badly. Then use --rough, or a plain crop.

The outline is star-shaped around the subject's centre (fine for fruit, bottles, heads, cups,
shoes; thin parts like a stem survive if they point away from the centre).
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps


def lab(a):
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = lin @ m.T / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def kmeans(x, k, it=10, seed=0):
    rng = np.random.default_rng(seed)
    c = x[rng.choice(len(x), min(k, len(x)), replace=False)]
    for _ in range(it):
        lab_ = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        c = np.array([x[lab_ == i].mean(0) if (lab_ == i).any() else c[i] for i in range(len(c))])
    return c


def nearest(x, c):
    return np.sqrt(((x[..., None, :] - c) ** 2).sum(-1)).min(-1)


def trace(img, box, n=96):
    w, h = img.size
    s = 640 / max(w, h)
    sm = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    sw, sh = sm.size
    a = lab(np.asarray(sm.filter(ImageFilter.GaussianBlur(1.6)), float) / 255) * np.array([0.5, 1.4, 1.4])
    x0, y0, x1, y1 = (round(min(100, max(0, v)) / 100 * d) for v, d in zip(box, (sw, sh, sw, sh)))
    if x1 - x0 < 8 or y1 - y0 < 8:
        raise SystemExit("--box is empty or too small; give X0 Y0 X1 Y1 in percent, X0 < X1 and Y0 < Y1")
    yy, xx = np.mgrid[0:sh, 0:sw]
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    core = ((xx - cx) / (rx * .45)) ** 2 + ((yy - cy) / (ry * .45)) ** 2 <= 1
    inbox = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    m = max(4, round(0.06 * max(rx, ry)))
    ring = ~inbox & (xx >= x0 - 3 * m) & (xx < x1 + 3 * m) & (yy >= y0 - 3 * m) & (yy < y1 + 3 * m)
    edge = inbox & ~((xx >= x0 + m) & (xx < x1 - m) & (yy >= y0 + m) & (yy < y1 - m))
    bg_seed = ring | edge
    fg = core.copy()
    for it in range(3):
        if fg.sum() < 5:
            raise SystemExit("nothing traced inside the box; check --box, or use --rough")
        cf = kmeans(a[fg], 5, seed=it)
        cb = kmeans(a[bg_seed if it == 0 else (bg_seed | (inbox & ~fg))], 6, seed=it)
        fg = inbox & (nearest(a, cf) < nearest(a, cb))
    mask = Image.fromarray((fg * 255).astype(np.uint8))
    mask = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(5))
    arr = np.asarray(mask) > 127
    if not arr[int(cy), int(cx)]:
        ys, xs = np.nonzero(arr)
        if not len(xs):
            raise SystemExit("nothing traced inside the box; check --box")
        i = ((xs - cx) ** 2 + (ys - cy) ** 2).argmin()
        cx, cy = xs[i], ys[i]
    comp = Image.fromarray(arr.astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(comp, (int(cx), int(cy)), 128)
    arr = np.asarray(comp) == 128
    holes = Image.fromarray(np.pad(arr, 1).astype(np.uint8) * 255).copy()
    ImageDraw.floodfill(holes, (0, 0), 128)
    arr = (np.asarray(holes) != 128)[1:-1, 1:-1]
    ys, xs = np.nonzero(arr)
    ox, oy = xs.mean(), ys.mean()
    angles = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    rmax = math.hypot(sw, sh)
    steps = np.arange(0, rmax, 0.5)
    radii = []
    for t in angles:
        px = np.clip(np.round(ox + np.cos(t) * steps).astype(int), 0, sw - 1)
        py = np.clip(np.round(oy + np.sin(t) * steps).astype(int), 0, sh - 1)
        inside = arr[py, px]
        out = np.nonzero(~inside)[0]
        gap = 6
        end = len(inside)
        for j in out:
            if j + gap * 2 <= len(inside) and not inside[j:j + gap * 2].any():
                end = j
                break
        radii.append(steps[max(end - 1, 0)])
    r = np.array(radii)
    k = 9
    pad = np.concatenate([r[-k:], r, r[:k]])
    med = np.array([np.median(pad[i:i + 2 * k + 1]) for i in range(len(r))])
    pad = np.concatenate([med[-3:], med, med[:3]])
    r = np.convolve(pad, np.ones(7) / 7, mode="valid")
    idx = np.linspace(0, len(r), n, endpoint=False).astype(int)
    pts = [((ox + math.cos(angles[i]) * r[i]) / sw * 100, (oy + math.sin(angles[i]) * r[i]) / sh * 100) for i in idx]
    return pts, (ox / sw * 100, oy / sh * 100), float(arr.mean() * 100)


def snap(img, rough, n=96, band=0.14):
    """Snap a rough eyeballed outline (percent points) to the strongest colour edge near it."""
    w, h = img.size
    s = 640 / max(w, h)
    sm = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    sw, sh = sm.size
    a = lab(np.asarray(sm.filter(ImageFilter.GaussianBlur(2.0)), float) / 255) * np.array([0.7, 1.2, 1.2])
    P = np.array([(x / 100 * sw, y / 100 * sh) for x, y in rough])
    ox, oy = P[:, 0].mean(), P[:, 1].mean()
    ang = np.arctan2(P[:, 1] - oy, P[:, 0] - ox)
    rad = np.hypot(P[:, 0] - ox, P[:, 1] - oy)
    o = np.argsort(ang)
    ang, rad = ang[o], rad[o]
    angles = np.linspace(-math.pi, math.pi, 720, endpoint=False)
    prior = np.interp(angles, np.concatenate([ang - 2 * math.pi, ang, ang + 2 * math.pi]), np.concatenate([rad, rad, rad]))
    d = 4
    radii = []
    for t, r0 in zip(angles, prior):
        rs = np.arange(max(d + 1, r0 * (1 - band)), r0 * (1 + band), 0.5)
        best, br = -1, r0
        for r in rs:
            pi = (ox + math.cos(t) * (r - d), oy + math.sin(t) * (r - d))
            po = (ox + math.cos(t) * (r + d), oy + math.sin(t) * (r + d))
            if not (0 <= po[0] < sw and 0 <= po[1] < sh):
                continue
            c = np.linalg.norm(a[int(pi[1]), int(pi[0])] - a[int(po[1]), int(po[0])])
            c *= 1 - 0.5 * abs(r - r0) / (r0 * band)
            if c > best:
                best, br = c, r
        radii.append(br)
    dev = np.array(radii) / prior - 1
    k = 6
    pad = np.concatenate([dev[-k:], dev, dev[:k]])
    dev = np.array([np.median(pad[i:i + 2 * k + 1]) for i in range(len(dev))])
    pad = np.concatenate([dev[-4:], dev, dev[:4]])
    r = prior * (1 + np.convolve(pad, np.ones(9) / 9, mode="valid"))
    idx = np.linspace(0, len(r), n * 2, endpoint=False).astype(int)
    pts = [((ox + math.cos(angles[i]) * r[i]) / sw * 100, (oy + math.sin(angles[i]) * r[i]) / sh * 100) for i in idx]
    return pts, (ox / sw * 100, oy / sh * 100), 0.0


def seam(pts, centre):
    lower = [p for p in pts if p[1] >= centre[1]]
    lower.sort(key=lambda p: math.atan2(p[1] - centre[1], p[0] - centre[0]))
    return [(0, 0), (100, 0), (100, lower[0][1])] + lower + [(0, lower[-1][1])]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo")
    ap.add_argument("--box", nargs=4, type=float, metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--rough", help='eyeballed outline in percent, "x,y x,y ..." (8 to 20 points, in order)')
    ap.add_argument("--fit", nargs=2, type=float, metavar=("W", "H"))
    ap.add_argument("--pos", nargs=2, type=float, default=(50, 50), metavar=("PX", "PY"))
    ap.add_argument("--seam", action="store_true")
    ap.add_argument("--points", type=int, default=96)
    ap.add_argument("-o", "--overlay")
    ap.add_argument("--json")
    a = ap.parse_args()

    img = ImageOps.exif_transpose(Image.open(a.photo)).convert("RGB")
    if a.rough:
        pts, centre, share = snap(img, [tuple(map(float, p.split(","))) for p in a.rough.split()], a.points)
    elif a.box:
        pts, centre, share = trace(img, a.box, a.points)
    else:
        raise SystemExit("give --box (automatic, for a subject on a contrasting ground) or --rough (eyeballed points)")
    if a.seam:
        pts = seam(pts, centre)
    iw, ih = img.size
    print(f"traced {len(pts)} points" + (f"; subject covers {share:.1f}% of the photo" if share else "")
          + f"; centre at {centre[0]:.1f}% {centre[1]:.1f}%")
    if a.fit:
        bw, bh = a.fit
        sc = max(bw / iw, bh / ih)
        dw, dh = iw * sc, ih * sc
        ox, oy = (bw - dw) * a.pos[0] / 100, (bh - dh) * a.pos[1] / 100
        if sc > 1.5:
            print(f"warning: this box upscales the photo {sc:.2f}x (limit 1.5x)")
        px = [(ox + x / 100 * dw, oy + y / 100 * dh) for x, y in pts]
        if a.seam:
            px[0], px[1] = (0, 0), (bw, 0)
            px[2], px[-1] = (bw, px[2][1]), (0, px[-1][1])
        print(f"<img> box {bw:.0f}x{bh:.0f}, object-position {a.pos[0]:g}% {a.pos[1]:g}%:")
        print("clip-path: polygon(" + ", ".join(f"{x:.1f}px {y:.1f}px" for x, y in px) + ");")
    else:
        print("clip-path (percent of the photo; use --fit for an object-fit box):")
        print("polygon(" + ", ".join(f"{x:.2f}% {y:.2f}%" for x, y in pts) + ")")
    if a.overlay:
        prev = img.copy()
        prev.thumbnail((900, 900))
        d = ImageDraw.Draw(prev)
        pw, ph = prev.size
        poly = [(x / 100 * pw, y / 100 * ph) for x, y in pts]
        d.line(poly + [poly[0]], fill=(255, 0, 255), width=3)
        if a.box:
            d.rectangle([v / 100 * s for v, s in zip(a.box, (pw, ph, pw, ph))], outline=(0, 255, 255), width=1)
        Path(a.overlay).resolve().parent.mkdir(parents=True, exist_ok=True)
        prev.save(a.overlay, quality=85)
        print(f"overlay: {a.overlay}")
    if a.json:
        Path(a.json).write_text(json.dumps({"points_pct": pts, "centre_pct": centre}))


if __name__ == "__main__":
    main()
