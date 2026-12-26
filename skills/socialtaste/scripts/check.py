#!/usr/bin/env python3
"""Check a rendered carousel against its brief.json.

    python3 check.py <brief.json> <deck_dir>                    # deck_dir holds slide-N.html (+ slide-N.png)
    python3 check.py <brief.json> <deck.html> --selector .slide # one HTML file, one element per slide
    python3 check.py <brief.json> x --slides a.html b.html ...  # explicit per-slide HTML files

Every check runs on the live HTML in Chromium after fonts and images load.

HARD checks (any failure makes the exit code 1):
  copy      the visible text of each slide equals that slide's copy in the brief, word for word,
            in order, ignoring only whitespace and soft wrap characters. Text that is in the DOM but
            not visible (opacity 0, transparent colour, outside the slide) and generated text
            (::before/::after content, SVG text) count as differences.
  clipping  no line box of any text node crosses the slide edge or the box of an ancestor that
            clips overflow (overflow hidden/clip/scroll/auto, contain: paint).
  logo      when the kit has a logo: the original logo file appears exactly once per slide, fully
            visible, opacity 1, no filter or blend mode, painted aspect ratio within 1.5% of the
            original, and at least the minimum size the brief states (default 96x48 px). Skipped
            when the kit has no logo.
  palette   text colours and solid fills (background colours, gradient stops, borders, outlines,
            SVG fills and strokes) use only kit colours; translucent text is off-kit. Flat regions of
            the rendered PNG outside photos and the logo must also be kit colours (antialiasing and
            photo pixels are excluded).
DELIVERABLE (also hard): one PNG per brief slide, at the brief's "size" (default 1080x1350).
ADVISORY (reported, never fails): contrast, safe zones, margins, minimum type size, fonts,
            photo use and distortion, occluded text, PNG matching the HTML render.

Options: --png-dir DIR, --png-pattern 'slide-{n}.png', --json report.json, --quiet.
Requires: pip install playwright pillow numpy && python3 -m playwright install chromium
"""
import argparse
import base64
import difflib
import hashlib
import io
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

W, H = 1080, 1350
GRID_SIDE = 34          # Instagram profile grid shows a centred 3:4 crop: about 1012 px of the 1080 width
MARGIN = 64             # recommended outer margin for text and logo
COUNTER_ZONE = (900, 0, 1080, 120)  # top-right corner where the carousel counter pill sits in the feed
PHONE_W = 390           # typical phone viewport width in CSS px, used to judge on-phone type size

COLLECT_JS = r"""
(args) => {
  const {selector, index, W, H} = args;
  let root, sr;
  if (selector) {
    const els = [...document.querySelectorAll(selector)];
    root = els[index];
    if (!root) return {error: 'selector matched ' + els.length + ' element(s), slide ' + (index + 1) + ' missing'};
    root.scrollIntoView({block: 'start', inline: 'start'});
    const r = root.getBoundingClientRect();
    sr = {x: r.left, y: r.top, w: r.width, h: r.height};
  } else {
    root = document.body;
    sr = {x: 0, y: 0, w: W, h: H};
  }
  const cs = (e, p) => getComputedStyle(e, p || null);
  const rel = r => ({x: r.left - sr.x, y: r.top - sr.y, w: r.width, h: r.height});

  const cv = document.createElement('canvas'); cv.width = cv.height = 1;
  const cx = cv.getContext('2d', {willReadFrequently: true});
  function rgba(c) {
    if (!c) return null;
    const m = c.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/);
    if (m) {
      let a = m[4] === undefined ? 1 : (m[4].endsWith('%') ? parseFloat(m[4]) / 100 : parseFloat(m[4]));
      return [Math.round(+m[1]), Math.round(+m[2]), Math.round(+m[3]), a];
    }
    if (c === 'transparent') return [0, 0, 0, 0];
    cx.clearRect(0, 0, 1, 1); cx.fillStyle = 'rgba(1,2,3,0.5)'; cx.fillStyle = c;
    cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], Math.round(d[3] / 255 * 1000) / 1000, c];
  }
  const COLOR_RE = /(rgba?\([^)]*\)|hsla?\([^)]*\)|oklch\([^)]*\)|oklab\([^)]*\)|lab\([^)]*\)|lch\([^)]*\)|hwb\([^)]*\)|color\([^)]*\)|#[0-9a-fA-F]{3,8}\b|\btransparent\b)/g;
  function effOpacity(el) { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(cs(e).opacity); return o; }
  function effects(el) {
    const out = [];
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
      const s = cs(e);
      if (s.filter !== 'none') out.push('filter:' + s.filter);
      if (s.mixBlendMode !== 'normal') out.push('mix-blend-mode:' + s.mixBlendMode);
    }
    return out;
  }
  function clipBoxes(start) {
    const boxes = [];
    for (let e = start; e && e !== document.documentElement; e = e.parentElement) {
      const s = cs(e);
      if (s.display === 'inline' || s.display === 'contents') continue;
      const paint = /paint|strict|content/.test(s.contain);
      const cxp = paint || s.overflowX !== 'visible', cyp = paint || s.overflowY !== 'visible';
      if (!cxp && !cyp) continue;
      const r = e.getBoundingClientRect();
      boxes.push({tag: e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).join('.') : ''),
        x0: cxp ? r.left + e.clientLeft - sr.x : -1e9, x1: cxp ? r.left + e.clientLeft + e.clientWidth - sr.x : 1e9,
        y0: cyp ? r.top + e.clientTop - sr.y : -1e9, y1: cyp ? r.top + e.clientTop + e.clientHeight - sr.y : 1e9});
    }
    return boxes;
  }
  function clipPathAncestor(start) {
    for (let e = start; e && e !== document.documentElement; e = e.parentElement) if (cs(e).clipPath !== 'none') return e.tagName.toLowerCase();
    return null;
  }
  function label(e) {
    let s = e.tagName.toLowerCase();
    if (e.id) s += '#' + e.id;
    if (e.className && typeof e.className === 'string' && e.className.trim()) s += '.' + e.className.trim().split(/\s+/).join('.');
    return s;
  }

  // ---- text ----
  const texts = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'TITLE', 'HEAD']);
  const svgTexts = [];
  let n;
  while ((n = tw.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    const p = n.parentElement;
    if (!p || SKIP.has(p.tagName)) continue;
    if (p.closest('svg')) {
      const r = p.getBoundingClientRect();
      let top = p.closest('svg'); while (top.parentElement && top.parentElement.closest('svg')) top = top.parentElement.closest('svg');
      if (r.width > 0 && cs(p).visibility === 'visible') svgTexts.push({text: n.nodeValue.trim(), svg: top});
      continue;
    }
    const s = cs(p);
    const range = document.createRange(); range.selectNodeContents(n);
    const rects = [...range.getClientRects()].filter(r => r.width > 0.5 && r.height > 0.5);
    if (!rects.length || s.visibility !== 'visible') continue;
    const lh = parseFloat(s.lineHeight);
    const lines = rects.map(r => {
      const R = rel(r);
      let occ = null;
      const mx = r.left + r.width / 2, my = r.top + r.height / 2;
      if (mx >= 0 && my >= 0 && mx < innerWidth && my < innerHeight) {
        const hit = document.elementFromPoint(mx, my);
        if (hit && !(p.contains(hit) || hit.contains(p))) occ = label(hit);
      }
      return {...R, occ};
    });
    texts.push({
      text: n.nodeValue, el: label(p),
      color: rgba(s.color), fill: rgba(s.webkitTextFillColor),
      stroke: parseFloat(s.webkitTextStrokeWidth) > 0 ? rgba(s.webkitTextStrokeColor) : null,
      deco: s.textDecorationLine !== 'none' ? rgba(s.textDecorationColor) : null,
      shadow: s.textShadow !== 'none' ? (s.textShadow.match(COLOR_RE) || []).map(rgba) : [],
      opacity: effOpacity(p), family: s.fontFamily, size: parseFloat(s.fontSize), weight: parseInt(s.fontWeight),
      lineHeight: isNaN(lh) ? null : lh, clips: clipBoxes(p), clipPath: clipPathAncestor(p), lines,
    });
  }
  const pseudo = [];
  for (const e of [root, ...root.querySelectorAll('*')]) {
    for (const ps of ['::before', '::after']) {
      const c = cs(e, ps).content;
      if (c && c !== 'none' && c !== 'normal') {
        const lit = c.replace(/^["']|["']$/g, '');
        if (lit.trim() && !/^(counter|attr|url)\(/.test(c)) pseudo.push(label(e) + ps + ' ' + c);
        else if (/^(counter|attr)\(/.test(c)) pseudo.push(label(e) + ps + ' ' + c);
      }
    }
  }

  // ---- images (logo and photo candidates) ----
  const images = [];
  const all = [root, ...root.querySelectorAll('*')];
  if (!selector) all.unshift(document.documentElement);
  let k = 0;
  for (const e of all) {
    const s = cs(e);
    const r = e.getBoundingClientRect();
    const base = () => ({idx: k++, el: label(e), rect: rel(r), opacity: effOpacity(e), effects: effects(e),
      visibility: s.visibility, display: s.display, transform: s.transform,
      offsetW: e.offsetWidth || r.width, offsetH: e.offsetHeight || r.height,
      pad: [s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft].map(parseFloat),
      border: [s.borderTopWidth, s.borderRightWidth, s.borderBottomWidth, s.borderLeftWidth].map(parseFloat)});
    if (e.tagName === 'IMG') {
      images.push({...base(), kind: 'img', url: e.currentSrc || e.src, nw: e.naturalWidth, nh: e.naturalHeight,
        fit: s.objectFit, pos: s.objectPosition, clips: clipBoxes(e.parentElement)});
    } else if (e.tagName === 'svg' && !e.parentElement.closest('svg')) {
      images.push({...base(), kind: 'svg', markup: e.outerHTML.slice(0, 200000), svgText: [...e.querySelectorAll('text')].map(t => t.textContent).join(' '),
        par: e.getAttribute('preserveAspectRatio') || 'xMidYMid meet', viewBox: e.getAttribute('viewBox'),
        clips: clipBoxes(e.parentElement)});
    } else if (e.tagName === 'image' || e.tagName === 'OBJECT' || e.tagName === 'EMBED') {
      const url = e.tagName === 'image' ? (e.href && e.href.baseVal ? new URL(e.href.baseVal, document.baseURI).href : null) : e.data || e.src;
      images.push({...base(), kind: e.tagName.toLowerCase(), url, par: e.getAttribute('preserveAspectRatio') || 'xMidYMid meet',
        clips: clipBoxes(e.parentElement)});
    } else if (e.tagName === 'VIDEO' || e.tagName === 'CANVAS' || e.tagName === 'IFRAME') {
      images.push({...base(), kind: e.tagName.toLowerCase(), url: e.currentSrc || e.src || null, clips: clipBoxes(e.parentElement)});
    }
    if (s.backgroundImage && s.backgroundImage.includes('url(')) {
      const urls = [...s.backgroundImage.matchAll(/url\(["']?(.*?)["']?\)/g)].map(m => m[1]);
      for (const u of urls) images.push({...base(), kind: 'background', url: u, size: s.backgroundSize, bpos: s.backgroundPosition,
        repeat: s.backgroundRepeat, clips: clipBoxes(e.parentElement)});
    }
  }

  // ---- fills ----
  const fills = [];
  for (const e of all) {
    const s = cs(e);
    const r = e.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0) || s.visibility !== 'visible') continue;
    const inSvg = e instanceof SVGElement;
    const svgRoot = inSvg ? (e.tagName === 'svg' && !e.parentElement.closest('svg') ? e : e.closest('svg:not(svg svg)') || e.ownerSVGElement) : null;
    const f = {el: label(e), rect: rel(r), tag: e.tagName, opacity: effOpacity(e), items: []};
    const add = (what, c) => { const v = rgba(c); if (v && v[3] > 0.004) f.items.push([what, v]); };
    if (!inSvg || e.tagName === 'svg') {
      add('background-color', s.backgroundColor);
      if (s.backgroundImage.includes('gradient')) for (const c of (s.backgroundImage.match(COLOR_RE) || [])) add('gradient', c);
      for (const side of ['Top', 'Right', 'Bottom', 'Left'])
        if (parseFloat(s['border' + side + 'Width']) > 0 && !['none', 'hidden'].includes(s['border' + side + 'Style'])) add('border', s['border' + side + 'Color']);
      if (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) add('outline', s.outlineColor);
      if (s.boxShadow !== 'none') for (const c of (s.boxShadow.match(COLOR_RE) || [])) add('box-shadow', c);
    }
    if (inSvg && ['path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line', 'text', 'tspan', 'use'].includes(e.tagName)) {
      if (e.tagName !== 'line' && s.fill && s.fill !== 'none' && !s.fill.startsWith('url(')) add('svg-fill', s.fill);
      if (s.stroke && s.stroke !== 'none' && !s.stroke.startsWith('url(') && parseFloat(s.strokeWidth) > 0) add('svg-stroke', s.stroke);
    }
    if (f.items.length) { f.svgRootIdx = svgRoot ? all.indexOf(svgRoot) : null; f.allIdx = all.indexOf(e); fills.push(f); }
  }
  // map images to indexes in `all` so Python can exclude fills that belong to the logo or photos
  const imgAllIdx = [];
  for (const e of all) {
    if (e.tagName === 'IMG' || (e.tagName === 'svg' && !e.parentElement.closest('svg')) || ['image', 'OBJECT', 'EMBED', 'VIDEO', 'CANVAS', 'IFRAME'].includes(e.tagName)) imgAllIdx.push(all.indexOf(e));
    const s = cs(e);
    if (s.backgroundImage && s.backgroundImage.includes('url(')) for (const _ of s.backgroundImage.matchAll(/url\(/g)) imgAllIdx.push(all.indexOf(e));
  }
  for (const t of svgTexts) t.svg = all.indexOf(t.svg);
  // innerText again with each top-level SVG's text replaced by a marker, so Python can drop the
  // text of an inlined logo at its exact position
  const saved = [];
  for (const svg of all.filter(e => e.tagName === 'svg' && !e.parentElement.closest('svg'))) {
    [...svg.querySelectorAll('text')].forEach((t, q) => { saved.push([t, t.innerHTML]);
      t.textContent = q === 0 ? ' \u2063S' + all.indexOf(svg) + '\u2063 ' : ''; });
  }
  const markedText = saved.length ? root.innerText : null;
  for (const [t, h] of saved) t.innerHTML = h;
  const fonts = [...document.fonts].map(f => ({family: f.family.replace(/["']/g, ''), weight: f.weight, status: f.status}));
  return {slideRect: sr, innerText: root.innerText, markedText, texts, pseudo, svgTexts, images, imgAllIdx, fills, fonts};
}
"""

WAIT_JS = """
async () => {
  await document.fonts.ready;
  await Promise.all([...document.images].map(i => i.complete ? (i.decode ? i.decode().catch(() => {}) : null)
    : new Promise(r => { i.onload = i.onerror = r; })));
  await document.fonts.ready;
}
"""

SOFT = dict.fromkeys(map(ord, "­​‌⁠﻿"), None)


def tokens(s):
    s = s.translate(SOFT)
    return re.sub(r"[\s  -   　]+", " ", s).strip().split(" ") if s.strip() else []


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def is_kit(rgb, kit, tol=1):
    return any(max(abs(a - b) for a, b in zip(rgb[:3], k)) <= tol for k in kit)


def fmt(c):
    return "#%02X%02X%02X" % tuple(c[:3]) + ("" if len(c) < 4 or c[3] >= 0.999 else " a=%.2f" % c[3])


# ---------------------------------------------------------------- files and logos

def url_bytes(url, base_dir):
    if not url:
        return None
    try:
        if url.startswith("data:"):
            head, _, data = url.partition(",")
            return base64.b64decode(data) if ";base64" in head else urllib.parse.unquote_to_bytes(data)
        if url.startswith("file:"):
            p = Path(urllib.request.url2pathname(urllib.parse.urlparse(url).path))
        elif re.match(r"^[a-z]+://", url):
            return None
        else:
            p = (base_dir / urllib.parse.unquote(url)).resolve()
        return p.read_bytes() if p.is_file() else None
    except Exception:
        return None


def _num(v):
    try:
        return "%g" % round(float(v), 3)
    except Exception:
        return re.sub(r"\s+", " ", v.strip())


def svg_signature(data):
    """Structural fingerprint of an SVG: viewBox, root paint, and every child element with its attributes."""
    try:
        txt = data.decode("utf-8") if isinstance(data, bytes) else data
        root = ET.fromstring(txt)
    except Exception:
        return None
    if not root.tag.endswith("svg"):
        return None
    loc = lambda t: t.split("}")[-1]
    norm = lambda v: re.sub(r"-?\d*\.?\d+(?:e-?\d+)?", lambda m: _num(m.group(0)), re.sub(r"[\s,]+", " ", v.strip()))
    vb = root.get("viewBox") or ("0 0 %s %s" % (root.get("width"), root.get("height")))
    sig = [("viewBox", norm(vb)), ("fill", root.get("fill")), ("stroke", root.get("stroke"))]
    for el in root.iter():
        if el is root:
            continue
        attrs = tuple(sorted((loc(k), norm(v)) for k, v in el.attrib.items() if loc(k) not in ("id", "class")))
        sig.append((loc(el.tag), attrs, re.sub(r"\s+", " ", (el.text or "").strip())))
    return tuple(sig)


def intrinsic(data):
    """(width, height) of an image file in CSS px, from SVG width/height or viewBox, or raster pixels."""
    sig_root = None
    try:
        sig_root = ET.fromstring(data.decode("utf-8"))
    except Exception:
        pass
    if sig_root is not None and sig_root.tag.endswith("svg"):
        w, h = sig_root.get("width"), sig_root.get("height")
        try:
            return float(re.sub(r"px$", "", w)), float(re.sub(r"px$", "", h))
        except Exception:
            vb = [float(x) for x in re.split(r"[\s,]+", sig_root.get("viewBox", "").strip()) if x]
            return (vb[2], vb[3]) if len(vb) == 4 else None
    try:
        return Image.open(io.BytesIO(data)).size
    except Exception:
        return None


class Asset:
    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.sha = hashlib.sha256(self.data).hexdigest()
        self.sig = svg_signature(self.data) if self.path.suffix.lower() == ".svg" else None
        self.size = intrinsic(self.data)
        self.pixels = None
        if self.sig is None:
            try:
                self.pixels = np.asarray(Image.open(io.BytesIO(self.data)).convert("RGBA"))
            except Exception:
                pass

    def matches(self, data):
        if data is None:
            return False
        if hashlib.sha256(data).hexdigest() == self.sha:
            return True
        if self.sig is not None:
            return svg_signature(data) == self.sig
        if self.pixels is not None:
            try:
                other = np.asarray(Image.open(io.BytesIO(data)).convert("RGBA"))
                return other.shape == self.pixels.shape and np.array_equal(other, self.pixels)
            except Exception:
                return False
        return False


def contain(bw, bh, iw, ih):
    s = min(bw / iw, bh / ih)
    return iw * s, ih * s


def cover(bw, bh, iw, ih):
    s = max(bw / iw, bh / ih)
    return iw * s, ih * s


def parse_len(v, ref):
    v = v.strip()
    if v.endswith("%"):
        return float(v[:-1]) / 100 * ref
    if v.endswith("px"):
        return float(v[:-2])
    if v == "auto":
        return None
    try:
        return float(v)
    except Exception:
        return None


def painted_box(c, iw, ih):
    """Return (x, y, w, h, cropped, note) of where an image is actually painted, relative to the slide."""
    r = c["rect"]
    sx = r["w"] / c["offsetW"] if c.get("offsetW") else 1.0
    sy = r["h"] / c["offsetH"] if c.get("offsetH") else 1.0
    t, rt, b, lf = [p + q for p, q in zip(c["pad"], c["border"])]
    bx, by = r["x"] + lf * sx, r["y"] + t * sy
    bw, bh = max(0.0, r["w"] - (lf + rt) * sx), max(0.0, r["h"] - (t + b) * sy)
    kind = c["kind"]
    if kind == "background":
        bx, by = r["x"] + c["border"][3] * sx, r["y"] + c["border"][0] * sy
        bw, bh = r["w"] - (c["border"][1] + c["border"][3]) * sx, r["h"] - (c["border"][0] + c["border"][2]) * sy
        size = c.get("size", "auto").split(",")[0].strip()
        if size == "contain":
            w, h = contain(bw, bh, iw, ih)
        elif size == "cover":
            w, h = cover(bw, bh, iw, ih)
        else:
            parts = (size.split() + ["auto"])[:2]
            w, h = parse_len(parts[0], bw), parse_len(parts[1], bh)
            if w is None and h is None:
                w, h = iw * sx, ih * sy
            elif w is None:
                w = h * iw / ih
            elif h is None:
                h = w * ih / iw
        pos = (c.get("bpos", "0% 0%").split(",")[0].split() + ["50%"])[:2]
        def place(p, box, img):
            p = p.strip()
            if p.endswith("%"):
                return (box - img) * float(p[:-1]) / 100
            return parse_len(p, box) or 0.0
        x, y = bx + place(pos[0], bw, w), by + place(pos[1], bh, h)
        tiled = c.get("repeat", "").split(",")[0].strip() not in ("no-repeat", "no-repeat no-repeat") and (w < bw - 1 or h < bh - 1)
        cropped = x < bx - 1 or y < by - 1 or x + w > bx + bw + 1 or y + h > by + bh + 1
        return x, y, w, h, cropped, "background tiles the logo" if tiled else None
    if kind == "img":
        fit = c.get("fit", "fill")
        if fit == "fill":
            return bx, by, bw, bh, False, None
        nat_w, nat_h = (c.get("nw") or iw) * sx, (c.get("nh") or ih) * sy
        if fit == "contain":
            w, h = contain(bw, bh, iw, ih)
        elif fit == "scale-down":
            w, h = contain(bw, bh, iw, ih)
            if nat_w < w:
                w, h = nat_w, nat_h
        elif fit == "cover":
            w, h = cover(bw, bh, iw, ih)
        else:  # none
            w, h = nat_w, nat_h
        x, y = bx + (bw - w) / 2, by + (bh - h) / 2
        cropped = w > bw + 1 or h > bh + 1
        return x, y, w, h, cropped, None
    par = (c.get("par") or "xMidYMid meet").strip()
    if par.startswith("none"):
        return bx, by, bw, bh, False, None
    if "slice" in par:
        w, h = cover(bw, bh, iw, ih)
        return bx + (bw - w) / 2, by + (bh - h) / 2, w, h, w > bw + 1 or h > bh + 1, None
    w, h = contain(bw, bh, iw, ih)
    return bx + (bw - w) / 2, by + (bh - h) / 2, w, h, False, None


# ---------------------------------------------------------------- per-slide checks

def check_copy(data, expected, logo_svgs=()):
    want = tokens(" ".join(expected))
    text = data["innerText"]
    if data.get("markedText") is not None:
        logo_roots = {c.get("allIdx") for c in logo_svgs}
        svg_text = {c.get("allIdx"): c.get("svgText", "") for c in data["images"] if c["kind"] == "svg"}
        # text inside an inlined original logo is artwork, not copy
        text = re.sub(r"\u2063S(\d+)\u2063", lambda m: " " if int(m.group(1)) in logo_roots
                      else svg_text.get(int(m.group(1)), ""), data["markedText"])
    got = tokens(text)
    problems = []
    if got != want:
        sm = difflib.SequenceMatcher(a=want, b=got, autojunk=False)
        for op, a0, a1, b0, b1 in sm.get_opcodes():
            if op == "equal":
                continue
            exp, rend = " ".join(want[a0:a1]), " ".join(got[b0:b1])
            if op == "delete":
                problems.append(f"missing: {exp!r}")
            elif op == "insert":
                problems.append(f"extra: {rend!r}")
            else:
                problems.append(f"expected {exp!r}, rendered {rend!r}")
    for t in data["texts"]:
        why = t.get("hidden")
        if not why:
            if t["opacity"] < 0.05:
                why = "opacity 0"
            elif t["color"] and t["color"][3] < 0.05 and (not t["fill"] or t["fill"][3] < 0.05):
                why = "transparent colour"
            elif t["size"] < 4:
                why = "font-size under 4px"
            elif all(l["x"] + l["w"] <= 0 or l["y"] + l["h"] <= 0 or l["x"] >= data["slideRect"]["w"] or l["y"] >= data["slideRect"]["h"] for l in t["lines"]):
                why = "outside the slide"
        if why:
            problems.append(f"text in the HTML but not visible ({why}): {t['text'].strip()[:60]!r}")
    for p in data["pseudo"]:
        problems.append(f"generated text not in the copy: {p}")
    logo_roots = {c.get("allIdx") for c in logo_svgs}
    for s in data["svgTexts"]:
        if s["svg"] not in logo_roots:
            problems.append(f"text drawn in SVG (not checked as live copy): {s['text'][:60]!r}")
    return problems


def check_clipping(data):
    problems, notes = [], []
    sw, sh = data["slideRect"]["w"], data["slideRect"]["h"]
    for t in data["texts"]:
        if t.get("hidden"):
            continue
        boxes = [{"tag": "slide edge", "x0": 0, "x1": sw, "y0": 0, "y1": sh}] + t["clips"]
        for l in t["lines"]:
            tolx = 1.5
            toly = 1.5
            if t["lineHeight"]:
                toly = max(1.5, (l["h"] - t["lineHeight"]) / 2 + 1.5)
            for b in boxes:
                over = max(b["x0"] - l["x"] - tolx, l["x"] + l["w"] - b["x1"] - tolx,
                           b["y0"] - l["y"] - toly, l["y"] + l["h"] - b["y1"] - toly)
                if over > 0:
                    problems.append(f"{t['el']} line at ({l['x']:.0f},{l['y']:.0f},{l['w']:.0f}x{l['h']:.0f}) "
                                    f"crosses {b['tag']} by {over:.0f}px: {t['text'].strip()[:40]!r}")
                    break
        if t["clipPath"]:
            notes.append(f"{t['el']} sits inside a clip-path ({t['clipPath']}); check it by eye")
    return sorted(set(problems)), sorted(set(notes))


def classify_images(data, base_dir, logo, photos):
    logos, used_photos, photo_rects, other = [], set(), [], []
    for c in data["images"]:
        if c["kind"] == "svg":
            raw = c["markup"].encode("utf-8")
        elif c["kind"] in ("video", "canvas", "iframe"):
            photo_rects.append(c["rect"])
            other.append(c)
            continue
        else:
            raw = url_bytes(c.get("url"), base_dir)
        if logo is not None and logo.matches(raw):
            logos.append(c)
            continue
        for i, ph in enumerate(photos):
            if ph.matches(raw):
                used_photos.add(i)
                c["photo"] = i
                break
        if c["kind"] != "svg":
            photo_rects.append(c["rect"])
            other.append(c)
    return logos, used_photos, photo_rects, other


def check_logo(data, logos, logo, min_w, min_h, min_long=0):
    problems, boxes = [], []
    iw, ih = logo.size
    want = iw / ih
    sw, sh = data["slideRect"]["w"], data["slideRect"]["h"]
    visible = []
    for c in logos:
        if c["display"] == "none" or c["visibility"] != "visible" or c["rect"]["w"] < 1 or c["rect"]["h"] < 1:
            continue
        x, y, w, h, cropped, note = painted_box(c, iw, ih)
        boxes.append((x, y, w, h))
        issues = []
        if note:
            issues.append(note)
        if cropped:
            issues.append("cropped by its own box (object-fit/background-size)")
        ratio = w / h if h else 0
        if abs(ratio / want - 1) > 0.015:
            issues.append(f"aspect {ratio:.3f}, original {want:.3f} ({(ratio / want - 1) * 100:+.1f}%)")
        if w + 0.5 < min_w or h + 0.5 < min_h:
            issues.append(f"painted {w:.0f}x{h:.0f}px, minimum {min_w}x{min_h}")
        if max(w, h) + 0.5 < min_long:
            issues.append(f"painted {w:.0f}x{h:.0f}px, minimum {min_long}px on the long side")
        if c["opacity"] < 0.99:
            issues.append(f"opacity {c['opacity']:.2f}")
        if c["effects"]:
            issues.append("altered by " + ", ".join(c["effects"]))
        if c["transform"] not in ("none", "") and re.search(r"matrix\(\s*[-\d.e]+,\s*([-\d.e]+),\s*([-\d.e]+)", c["transform"]):
            m = re.search(r"matrix\(\s*[-\d.e]+,\s*([-\d.e]+),\s*([-\d.e]+)", c["transform"])
            if abs(float(m.group(1))) > 1e-3 or abs(float(m.group(2))) > 1e-3:
                issues.append("rotated or skewed")
        for b in [{"tag": "slide edge", "x0": 0, "x1": sw, "y0": 0, "y1": sh}] + c["clips"]:
            if x < b["x0"] - 1 or y < b["y0"] - 1 or x + w > b["x1"] + 1 or y + h > b["y1"] + 1:
                issues.append(f"not fully visible: crosses {b['tag']}")
                break
        visible.append((c, issues))
    if not visible:
        problems.append("original logo not found on this slide")
    elif len(visible) > 1:
        problems.append(f"original logo appears {len(visible)} times; the brief asks for once")
    for c, issues in visible:
        for i in issues:
            problems.append(f"logo ({c['el']}): {i}")
    return problems, boxes


def check_palette(data, kit, logo_idx_all, image_idx_all, png, excluded_rects):
    problems, advisory = [], []
    if not kit:
        return problems, ["no kit palette in the brief; colours not checked"]
    for t in data["texts"]:
        if t.get("hidden") or t["opacity"] < 0.05:
            continue
        col = t["fill"] if t["fill"] and t["fill"][3] > 0.004 else t["color"]
        if col is None or col[3] < 0.05:
            continue
        snippet = t["text"].strip()[:40]
        if not is_kit(col, kit):
            problems.append(f"text colour {fmt(col)} is not a kit colour: {snippet!r}")
        elif col[3] < 0.999 or t["opacity"] < 0.999:
            problems.append(f"text is translucent (alpha {col[3] * t['opacity']:.2f}), so it renders off-kit: {snippet!r}")
        for what, c in (("text stroke", t["stroke"]), ("text decoration", t["deco"])):
            if c and c[3] > 0.004 and not is_kit(c, kit):
                problems.append(f"{what} {fmt(c)} is not a kit colour: {snippet!r}")
        for c in t["shadow"]:
            if c and c[3] > 0.004 and not is_kit(c, kit):
                advisory.append(f"text-shadow colour {fmt(c)} is off-kit: {snippet!r}")
    for f in data["fills"]:
        if f["svgRootIdx"] is not None and f["svgRootIdx"] in logo_idx_all:
            continue
        if f["allIdx"] in logo_idx_all:
            continue
        for what, c in f["items"]:
            if f["allIdx"] in image_idx_all and what == "background-color":
                continue
            if is_kit(c, kit):
                continue
            msg = f"{what} {fmt(c)} on {f['el']} is not a kit colour"
            (advisory if what == "box-shadow" else problems).append(msg)
    # flat interiors of the rendered PNG, outside photos and the logo
    arr = png.astype(np.int16)
    hgt, wid = arr.shape[:2]
    pad = np.pad(arr, ((2, 2), (2, 2), (0, 0)), mode="edge")
    flat = np.ones((hgt, wid), bool)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dx == 0 and dy == 0:
                continue
            sh = pad[2 + dy:2 + dy + hgt, 2 + dx:2 + dx + wid]
            flat &= np.abs(sh - arr).max(axis=2) <= 2
    mask = np.ones((hgt, wid), bool)
    for r in excluded_rects:
        x0, y0 = max(0, int(r[0]) - 2), max(0, int(r[1]) - 2)
        x1, y1 = min(wid, int(np.ceil(r[0] + r[2])) + 2), min(hgt, int(np.ceil(r[1] + r[3])) + 2)
        if x1 > x0 and y1 > y0:
            mask[y0:y1, x0:x1] = False
    kitarr = np.array(kit, np.int16)
    dist = np.abs(arr[:, :, None, :] - kitarr[None, None, :, :]).max(axis=3).min(axis=2)
    off = flat & mask & (dist > 6)
    count = int(off.sum())
    if count > 600:
        cols, n = np.unique(png[off].reshape(-1, 3), axis=0, return_counts=True)
        top = sorted(zip(n.tolist(), [tuple(c) for c in cols.tolist()]), reverse=True)[:3]
        ys, xs = np.nonzero(off)
        problems.append(f"PNG has {count} px of flat off-kit colour outside photos (e.g. "
                        + ", ".join(f"{fmt(c)} x{k}" for k, c in top)
                        + f") within ({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
    elif count:
        advisory.append(f"{count} px of flat off-kit colour outside photos (below the 600 px threshold)")
    return problems, advisory


def luminance(rgb):
    c = np.asarray(rgb, float) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def advisories(data, png, logo_boxes, families):
    out = []
    sw, sh = data["slideRect"]["w"], data["slideRect"]["h"]
    worst = {}
    for t in data["texts"]:
        if t.get("hidden") or not t["color"]:
            continue
        snippet = t["text"].strip()[:40]
        col = t["fill"] if t["fill"] and t["fill"][3] > 0.004 else t["color"]
        phone = t["size"] * PHONE_W / sw
        if t["size"] < 28:
            out.append(f"type size {t['size']:.0f}px (about {phone:.0f}px on a phone) is small: {snippet!r}")
        fam = t["family"].split(",")[0].strip().strip("\"'")
        if families and fam not in families:
            out.append(f"font {fam!r} is not a kit font: {snippet!r}")
        large = phone >= 24 or (phone >= 18.66 and t["weight"] >= 700)
        need = 3.0 if large else 4.5
        tl = luminance(col[:3])
        for l in t["lines"]:
            x0, y0 = max(0, int(l["x"])), max(0, int(l["y"]))
            x1, y1 = min(png.shape[1], int(l["x"] + l["w"])), min(png.shape[0], int(l["y"] + l["h"]))
            if x1 - x0 < 2 or y1 - y0 < 2:
                continue
            reg = png[y0:y1, x0:x1].reshape(-1, 3).astype(float)
            d = np.abs(reg - np.array(col[:3], float)).max(axis=1)
            bg = reg[d > 60]
            if len(bg) < 20:
                continue
            bl = luminance(bg)
            ratios = (np.maximum(bl, tl) + 0.05) / (np.minimum(bl, tl) + 0.05)
            r10 = float(np.percentile(ratios, 10))
            if r10 < need and (snippet not in worst or r10 < worst[snippet][0]):
                worst[snippet] = (r10, need)
        for l in t["lines"]:
            if l["x"] < GRID_SIDE or l["x"] + l["w"] > sw - GRID_SIDE:
                out.append(f"text inside the {GRID_SIDE}px strip the profile grid crops: {snippet!r}")
                break
            if l["x"] < MARGIN - 1 or l["y"] < MARGIN - 1 or l["x"] + l["w"] > sw - MARGIN + 1 or l["y"] + l["h"] > sh - MARGIN + 1:
                out.append(f"text closer than {MARGIN}px to the edge: {snippet!r}")
                break
        for l in t["lines"]:
            cz = COUNTER_ZONE
            if l["x"] + l["w"] > cz[0] and l["y"] < cz[3]:
                out.append(f"text under the carousel counter (top-right {cz[2] - cz[0]}x{cz[3]}): {snippet!r}")
                break
        occ = [l["occ"] for l in t["lines"] if l.get("occ")]
        if occ:
            out.append(f"text may be covered by {occ[0]}: {snippet!r}")
    for s, (r, need) in worst.items():
        out.append(f"contrast about {r:.1f}:1 (needs {need}:1) for {s!r}")
    for (x, y, w, h) in logo_boxes:
        if x < MARGIN - 1 or y < MARGIN - 1 or x + w > sw - MARGIN + 1 or y + h > sh - MARGIN + 1:
            out.append(f"logo closer than {MARGIN}px to the edge")
    return sorted(set(out))


# ---------------------------------------------------------------- driver

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief")
    ap.add_argument("deck")
    ap.add_argument("--selector")
    ap.add_argument("--slides", nargs="+")
    ap.add_argument("--png-dir")
    ap.add_argument("--png-pattern", default="slide-{n}.png")
    ap.add_argument("--viewport", default=None, help="WxH; default 1080x1350, or 2400x1600 with --selector")
    ap.add_argument("--json")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    brief_path = Path(a.brief).resolve()
    brief = json.loads(brief_path.read_text(encoding="utf-8"))
    bdir = brief_path.parent
    global W, H, COUNTER_ZONE
    if brief.get("size"):
        W, H = (int(v) for v in str(brief["size"]).lower().split("x"))
        COUNTER_ZONE = (W - 180, 0, W, 120)
    expected = brief["slides"]
    kit_d = brief.get("kit") or {}
    kit = [hex_rgb(h) for h in kit_d.get("palette") or []]
    families = [kit_d[k]["family"] for k in ("heading", "body") if k in kit_d]
    logo = Asset(bdir / kit_d["logo"]) if kit_d.get("logo") else None
    photos = [Asset(bdir / p) for p in brief.get("photos", [])]
    m = re.search(r"at least (\d+)\s*px wide and (\d+)\s*px high", brief.get("requirements", ""))
    m1 = re.search(r"at least (\d+)\s*px", brief.get("requirements", ""))
    min_w, min_h = (int(m.group(1)), int(m.group(2))) if m else ((0, 0) if m1 else (96, 48))
    min_long = int(m1.group(1)) if m1 and not m else 0

    deck = Path(a.deck).resolve()
    if a.slides:
        files = [Path(s).resolve() for s in a.slides]
    elif a.selector:
        files = [deck] * len(expected)
    else:
        found = {}
        for p in deck.glob("slide-*.html"):
            mm = re.fullmatch(r"slide-(\d+)\.html", p.name)
            if mm:
                found[int(mm.group(1))] = p
        files = [found.get(i) for i in range(1, len(expected) + 1)]
        extra = sorted(k for k in found if k > len(expected))
        if extra:
            print(f"warning: extra slides beyond the brief: {extra}")
    vw, vh = (int(v) for v in (a.viewport or ("2400x1600" if a.selector else f"{W}x{H}")).split("x"))
    png_dir = Path(a.png_dir).resolve() if a.png_dir else (deck if deck.is_dir() else deck.parent)

    report = {"brief": str(brief_path), "deck": str(deck), "slides": [], "deck_advisory": []}
    used_photos = set()
    fonts_loaded = set()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1)
        page_cache = {}
        for i, exp in enumerate(expected):
            n = i + 1
            res = {"slide": n, "hard": {}, "advisory": []}
            report["slides"].append(res)
            f = files[i] if i < len(files) else None
            if f is None or not f.exists():
                for k in ("copy", "clipping", "logo", "palette"):
                    res["hard"][k] = ["slide HTML missing"]
                res["hard"]["deliverable"] = ["slide HTML missing"]
                continue
            if a.selector:
                if f not in page_cache:
                    pg = ctx.new_page()
                    pg.goto(f.as_uri(), wait_until="load")
                    pg.evaluate(WAIT_JS)
                    pg.wait_for_timeout(300)
                    page_cache[f] = pg
                pg = page_cache[f]
            else:
                pg = ctx.new_page()
                pg.goto(f.as_uri(), wait_until="load")
                pg.evaluate(WAIT_JS)
                pg.wait_for_timeout(150)
            data = pg.evaluate(COLLECT_JS, {"selector": a.selector, "index": i, "W": vw, "H": vh})
            if data.get("error"):
                for k in ("copy", "clipping", "logo", "palette"):
                    res["hard"][k] = [data["error"]]
                continue
            sr = data["slideRect"]
            if a.selector:
                shot = pg.locator(a.selector).nth(i).screenshot()
                if (round(sr["w"]), round(sr["h"])) != (W, H):
                    res["advisory"].append(f"slide element is {sr['w']:.0f}x{sr['h']:.0f}, not {W}x{H}")
            else:
                shot = pg.screenshot(clip={"x": 0, "y": 0, "width": W, "height": H})
                pg.close()
            png = np.asarray(Image.open(io.BytesIO(shot)).convert("RGB"))
            for fo in data["fonts"]:
                if fo["status"] == "loaded":
                    fonts_loaded.add(fo["family"])
                elif fo["status"] == "error":
                    res["advisory"].append(f"font face {fo['family']} {fo['weight']} failed to load")

            clip_problems, clip_notes = check_clipping(data)
            res["hard"]["clipping"] = clip_problems
            res["advisory"] += clip_notes
            logos, used, photo_rects, others = classify_images(data, f.parent, logo, photos)
            for c, ai in zip(data["images"], data["imgAllIdx"]):
                c["allIdx"] = ai
            res["hard"]["copy"] = check_copy(data, exp, [c for c in logos if c["kind"] == "svg"])
            used_photos |= used
            if logo is not None:
                res["hard"]["logo"], logo_boxes = check_logo(data, logos, logo, min_w, min_h, min_long)
            else:
                res["hard"]["logo"], logo_boxes = [], []
            all_idx_imgs = data["imgAllIdx"]
            logo_idx_all = set()
            image_idx_all = set(all_idx_imgs)
            # logo images come first in data["images"] order matching imgAllIdx order
            for c, ai in zip(data["images"], all_idx_imgs):
                if c in logos:
                    logo_idx_all.add(ai)
            excluded = [(r["x"], r["y"], r["w"], r["h"]) for r in photo_rects] + logo_boxes + \
                       [(c["rect"]["x"], c["rect"]["y"], c["rect"]["w"], c["rect"]["h"]) for c in logos]
            pal, pal_adv = check_palette(data, kit, logo_idx_all, image_idx_all, png, excluded)
            res["hard"]["palette"] = pal
            res["advisory"] += pal_adv
            for c in others:
                if c["kind"] == "img" and c.get("photo") is not None and c.get("fit") == "fill" and c["nw"] and c["nh"]:
                    rr = c["rect"]
                    ratio = (rr["w"] / rr["h"]) / (c["nw"] / c["nh"]) if rr["h"] else 1
                    if abs(ratio - 1) > 0.02:
                        res["advisory"].append(f"photo {c['el']} is stretched {(ratio - 1) * 100:+.0f}% (use object-fit: cover)")
                if c["kind"] in ("canvas", "iframe"):
                    res["advisory"].append(f"{c['kind']} element present; its content is not checked")
            res["advisory"] += advisories(data, png, logo_boxes, families)

            pngf = png_dir / a.png_pattern.format(n=n)
            deliver = []
            if not pngf.exists():
                deliver.append(f"{pngf.name} missing")
            else:
                got = Image.open(pngf)
                if got.size != (W, H):
                    deliver.append(f"{pngf.name} is {got.size[0]}x{got.size[1]}, expected {W}x{H}")
                elif png.shape[:2] == (H, W):
                    diff = np.abs(np.asarray(got.convert("RGB")).astype(np.int16) - png.astype(np.int16)).max(axis=2)
                    changed = float((diff > 24).mean())
                    if changed > 0.002:
                        res["advisory"].append(f"{pngf.name} differs from the live HTML render ({changed:.1%} of pixels); re-render")
            res["hard"]["deliverable"] = deliver
            res["advisory"] = sorted(set(res["advisory"]))
        browser.close()

    for i, ph in enumerate(photos):
        if i not in used_photos:
            report["deck_advisory"].append(f"photo {ph.path.name} is not used on any slide")
    for fam in families:
        if fam not in fonts_loaded:
            report["deck_advisory"].append(f"kit font {fam} never loaded (check @font-face src and that it is used)")
    keys = ("copy", "clipping", "logo", "palette")
    report["four_checks_pass_all_slides"] = all(not s["hard"].get(k) for s in report["slides"] for k in keys)
    report["deliverable_pass"] = all(not s["hard"].get("deliverable") for s in report["slides"])
    report["pass"] = report["four_checks_pass_all_slides"] and report["deliverable_pass"]

    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for s in report["slides"]:
        flags = " ".join(f"{k}:{'FAIL' if s['hard'].get(k) else 'ok'}" for k in keys + ("deliverable",))
        print(f"slide {s['slide']}  {flags}")
        for k in keys + ("deliverable",):
            for p in s["hard"].get(k, []):
                print(f"   FAIL {k}: {p}")
        if not a.quiet:
            for p in s["advisory"]:
                print(f"   note: {p}")
    for p in report["deck_advisory"]:
        print(f"deck note: {p}")
    print("RESULT:", "PASS" if report["pass"] else "FAIL",
          f"(four hard checks on all slides: {'yes' if report['four_checks_pass_all_slides'] else 'no'}; "
          f"PNGs: {'ok' if report['deliverable_pass'] else 'problems'})")
    sys.exit(0 if report["pass"] else 1)


if __name__ == "__main__":
    main()
