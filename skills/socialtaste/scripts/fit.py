#!/usr/bin/env python3
"""Size a headline by its measured line breaks, in the same Chromium that renders the slide.

    python3 fit.py --font F.ttf --width 936 --text "Pick a pumpkin, paint a face" \
        [--sizes 96:300:8] [--weight 800] [--tracking -0.03] [--lh 0.9] [--wrap balance] \
        [--keep "10 am" --keep "or noon"] [--css "font-variation-settings:'opsz' 144"]

`|` in --text forces a break there (put each part in its own block span in the slide and keep the
space characters exactly as in the brief). For every size it prints the lines as they break, the
widest line in px and the block height, flagged when a word overflows the width, a --keep group
is split across lines, or the last line is a short widow. The summary gives the largest clean
size for each line count: pick the cadence you want, then use that size.
"""
import argparse
import base64
import html
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

JS = r"""
() => [...document.querySelectorAll('.cand')].map(c => {
  const spans = [...c.querySelectorAll('.w')];
  const lines = [];
  for (const s of spans) {
    const r = s.getBoundingClientRect();
    let line = lines.find(l => Math.abs(l.top - r.top) < r.height * 0.4);
    if (!line) { line = {top: r.top, left: r.left, right: r.right, words: []}; lines.push(line); }
    line.left = Math.min(line.left, r.left); line.right = Math.max(line.right, r.right);
    line.words.push(+s.dataset.i);
  }
  lines.sort((a, b) => a.top - b.top);
  const box = c.getBoundingClientRect();
  return {size: +c.dataset.size, height: box.height,
          lines: lines.map(l => ({words: l.words, width: l.right - box.left}))};
})
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--font", required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--width", type=float, required=True)
    ap.add_argument("--sizes", default="96:300:8", help="min:max:step in px")
    ap.add_argument("--weight", default="700")
    ap.add_argument("--tracking", type=float, default=-0.02, help="letter-spacing in em")
    ap.add_argument("--lh", type=float, default=0.95)
    ap.add_argument("--wrap", default="balance", choices=["balance", "wrap", "pretty"])
    ap.add_argument("--keep", action="append", default=[], help="phrase that must stay on one line")
    ap.add_argument("--css", default="", help="extra CSS for the text, e.g. font-variation-settings")
    ap.add_argument("--max-lines", type=int, default=5)
    ap.add_argument("--json")
    a = ap.parse_args()

    lo, hi, step = (int(v) for v in a.sizes.split(":"))
    parts = [p.split() for p in a.text.split("|")]
    words = [w for p in parts for w in p]
    idx, blocks = 0, []
    for p in parts:
        spans = []
        for w in p:
            spans.append(f'<span class="w" data-i="{idx}">{html.escape(w)}</span>')
            idx += 1
        blocks.append('<span style="display:block">' + " ".join(spans) + "</span>")
    inner = "".join(blocks)
    # set_content pages cannot read file:// fonts, so the font travels inside the page
    font = "data:font/ttf;base64," + base64.b64encode(Path(a.font).read_bytes()).decode("ascii")
    cands = "".join(f'<div class="cand" data-size="{s}" style="font-size:{s}px">{inner}</div>'
                    for s in range(lo, hi + 1, step))
    page = f"""<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: F; src: url("{font}"); font-weight: 100 900; font-display: block; }}
body {{ margin: 0; }}
.cand {{ font-family: F; width: {a.width}px; font-weight: {a.weight}; letter-spacing: {a.tracking}em;
  line-height: {a.lh}; text-wrap: {a.wrap}; margin-bottom: 40px; {a.css} }}
</style><body>{cands}</body>"""

    keeps = []
    for k in a.keep:
        kw = k.split()
        for i in range(len(words) - len(kw) + 1):
            if words[i:i + len(kw)] == kw:
                keeps.append((k, list(range(i, i + len(kw)))))
                break
        else:
            print(f"warning: --keep {k!r} not found in the text")

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": int(a.width) + 400, "height": 1000})
        pg.set_content(page)
        pg.evaluate("Promise.all([...document.fonts].map(f => f.load())).then(() => 1)")
        pg.wait_for_timeout(100)
        res = pg.evaluate(JS)
        br.close()

    best = {}
    for r in res:
        lines = r["lines"]
        flags = []
        if any(l["width"] > a.width + 0.5 for l in lines):
            flags.append("overflow")
        for k, ids in keeps:
            owners = {next(n for n, l in enumerate(lines) if i in l["words"]) for i in ids}
            if len(owners) > 1:
                flags.append(f"splits '{k}'")
        widest = max(l["width"] for l in lines)
        if len(lines) > 1 and len(lines[-1]["words"]) == 1 and lines[-1]["width"] < 0.3 * widest:
            flags.append("widow")
        r["flags"] = flags
        text = " / ".join(" ".join(words[i] for i in l["words"]) for l in lines)
        mark = "  " if not flags else "x "
        if len(lines) <= a.max_lines:
            print(f"{mark}{r['size']:>4}px  {len(lines)} lines  widest {widest:6.0f}  height {r['height']:5.0f}  {text}"
                  + (f"   [{', '.join(flags)}]" if flags else ""))
        if not flags:
            best[len(lines)] = (r["size"], text, r["height"])
    print("\nLargest clean size per line count:")
    for n in sorted(best):
        s, t, h = best[n]
        print(f"  {n} lines: {s}px (block height {h:.0f})  {t}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
