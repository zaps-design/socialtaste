"""Palette-safe photo treatments for SocialTaste slides, tested in Chromium with render.py + check.py.

Import from your build script:
    sys.path.insert(0, SKILL_DIR + "/scripts"); from treatments import posterize, halftone, ...
Each filter function returns a zero-size <svg> to paste once into the page; apply it with
`filter:url(#id)` on the photo <img> only, never on a wrapper that holds text. Kit colours are hex
strings ordered dark to light. check.py skips photo boxes when it scans for off-kit pixels, so a
treatment must stay inside the photo's box. `torn()` returns a clip-path for a kit-colour shape
or a photo <img>.

    python3 treatments.py "#342218" "#E97335" "#FEF1D2"   # prints every filter for those colours
"""
import math, random

LUM = "0.2126 0.7152 0.0722 0 0  0.2126 0.7152 0.0722 0 0  0.2126 0.7152 0.0722 0 0  0 0 0 1 0"
def rgb(h):
    h = h.lstrip("#")
    h = "".join(c * 2 for c in h) if len(h) == 3 else h
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def _tab(cols, kind):
    ch = list(zip(*[rgb(c) for c in cols]))
    return "".join(f'<feFunc{c} type="{kind}" tableValues="{" ".join(f"{v:.4f}" for v in ch[i])}"/>' for i, c in enumerate("RGB"))
def _svg(fid, body, box=""):
    return (f'<svg width="0" height="0" style="position:absolute"><filter id="{fid}" {box} '
            f'color-interpolation-filters="sRGB">{body}</filter></svg>')

def duotone(fid, dark, light):
    """Smooth 2-colour map (shadows->dark, highlights->light). Off-kit mid-tones, photo box only."""
    return _svg(fid, f'<feColorMatrix type="matrix" values="{LUM}"/><feComponentTransfer>{_tab([dark, light], "table")}</feComponentTransfer>')

def gradient_map(fid, cols):
    """Smooth tritone/quadtone through kit colours ordered dark to light."""
    return _svg(fid, f'<feColorMatrix type="matrix" values="{LUM}"/><feComponentTransfer>{_tab(cols, "table")}</feComponentTransfer>')

def posterize(fid, cols):
    """Screenprint: every photo pixel becomes exactly one kit colour (cols ordered dark to light)."""
    return _svg(fid, f'<feColorMatrix type="matrix" values="{LUM}"/><feComponentTransfer>{_tab(cols, "discrete")}</feComponentTransfer>')

def halftone(fid, ink, paper, cell=14):
    """Luminance-modulated dot screen, exactly two kit colours. cell = dot pitch in px (10-18)."""
    tile = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d'>"
            "<defs><radialGradient id='g'><stop offset='0' stop-color='black'/><stop offset='1' stop-color='white'/>"
            "</radialGradient></defs><rect width='%d' height='%d' fill='url(%%23g)'/></svg>") % (cell, cell, cell, cell)
    return _svg(fid, f'<feColorMatrix in="SourceGraphic" type="matrix" values="{LUM}" result="lum"/>'
                f'<feImage href="{tile}" x="0" y="0" width="{cell}" height="{cell}"/><feTile result="dots"/>'
                '<feComposite in="dots" in2="lum" operator="arithmetic" k2="1" k3="1" k4="-0.5"/>'
                f'<feComponentTransfer>{_tab([ink, paper], "discrete")}<feFuncA type="discrete" tableValues="1 1"/></feComponentTransfer>',
                'x="0" y="0" width="100%" height="100%"')

def plate(fid, ink, cut=0.5, n=20):
    """One riso/linocut plate: pixels darker than `cut` print in ink, the rest are transparent.
    Stack two plates of the same photo with mix-blend-mode:multiply and a 4-8 px offset."""
    r, g, b = rgb(ink)
    table = " ".join("1" if i / n >= 1 - cut else "0" for i in range(n))
    return _svg(fid, f'<feColorMatrix type="matrix" values="0 0 0 0 {r:.4f}  0 0 0 0 {g:.4f}  0 0 0 0 {b:.4f}  '
                f'-0.2126 -0.7152 -0.0722 0 1"/><feComponentTransfer><feFuncA type="discrete" tableValues="{table}"/></feComponentTransfer>')

def torn(w, h, seed, amp=9, step=22):
    """Seeded torn-paper clip-path polygon for a w x h box (same seed = same tear)."""
    rnd, pts = random.Random(seed), []
    def edge(ax, ay, bx, by):
        L = math.hypot(bx - ax, by - ay); k = max(2, int(L / step)); nx, ny = -(by - ay) / L, (bx - ax) / L
        for i in range(k):
            t, j = i / k, (rnd.random() * 2 - 1) * amp
            pts.append((ax + (bx - ax) * t + nx * j, ay + (by - ay) * t + ny * j))
    a = amp
    edge(a, a, w - a, a); edge(w - a, a, w - a, h - a); edge(w - a, h - a, a, h - a); edge(a, h - a, a, a)
    return "polygon(" + ",".join(f"{x:.1f}px {y:.1f}px" for x, y in pts) + ")"


if __name__ == "__main__":
    import sys
    cols = sys.argv[1:] or ["#111111", "#888888", "#EEEEEE"]
    dark, light = cols[0], cols[-1]
    print(duotone("duo", dark, light))
    print(gradient_map("gmap", cols))
    print(posterize("post", cols))
    print(halftone("dots", dark, light))
    print(plate("plateA", cols[1] if len(cols) > 2 else dark, 0.55))
    print("clip-path:", torn(600, 400, seed=7)[:80], "...")
