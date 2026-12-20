# Craft reference

Optional building blocks. Snippets use `{{...}}` placeholders that your
`work/build.py` fills: `{{HEAD}}` and `{{BODY}}` are the slide's copy strings (html-escaped from
brief.json, never retyped), `{{PHOTO1}}`, `{{PHOTO2}}` and `{{LOGO}}` are relative paths, and
`{{posterize(...)}}`-style calls are functions from `scripts/treatments.py` with kit roles as arguments.

## Shared page CSS

```css
@font-face { font-family: "{{HEADING_FAMILY}}"; src: url("{{HEADING_FONT}}"); font-weight: 100 900; font-display: block; }
@font-face { font-family: "{{BODY_FAMILY}}"; src: url("{{BODY_FONT}}"); font-weight: 100 900; font-display: block; }
:root { --ink: {{INK}}; --paper: {{PAPER}}; --acc: {{ACC}}; --alt: {{ALT}};
        --hf: "{{HEADING_FAMILY}}", serif; --bf: "{{BODY_FAMILY}}", sans-serif; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1080px; height: 1350px; overflow: hidden; }
body { position: relative; font-family: var(--bf); font-size: 44px; line-height: 1.28; }
h1, h2 { font-family: var(--hf); font-weight: 800; text-wrap: balance; }
p { text-wrap: pretty; }
.a { position: absolute; }
.ph { position: absolute; overflow: hidden; }
.ph img { width: 100%; height: 100%; object-fit: cover; display: block; }
.logo { position: absolute; width: 120px; height: auto; object-fit: contain; }
.tile { position: absolute; padding: 14px; }
.tile .logo { position: static; display: block; }
```

Use the kit's family names exactly (check.py compares them). `font-weight: 100 900` is only right for variable fonts; for a static font declare its one weight
and never ask for another (`inspect_brief.py` prints what each file has).


## Copy in parts

Stack a slide's copy in one positioned container in DOM reading order (headline, then body) and let
it flow, instead of giving each string its own absolute `top`: copy length then cannot make blocks
collide. DOM order must match the brief's order for each slide.

You may split one brief string into lines or styled parts as long as every character, every space
and the order stay identical: `<span class="l1">$8</span> <span class="l2">per painter</span>` with
`display:block` on the spans (keep the literal space between them). Never add characters, never use
`::before`/`::after` content, never `text-transform`. Slice the escaped source string in build.py,
do not retype it.

## Sizing type by line breaks

```bash
python3 SKILL_DIR/scripts/fit.py --font <heading.ttf> --width 936 --weight 850 --tracking -0.035 --lh 0.88 \
  --text "Pick the one|that looks back" --keep "the one" --sizes 120:300:8
```

`|` forces a break (one block span per part). Read the table: choose the cadence first (which
words share a line, which phrase lands alone), then take the largest clean size for that line
count. Keep phrase groups intact: a price with its unit, a time pair, a clause ending in a comma.
Leading and tracking stay fixed while you search. Repeat for the body if it sits in a narrow column.

## Photos

- `object-fit: cover` plus an explicit `object-position` from the gridded preview. Never upscale a
  photo past 1.5x its pixels (`inspect_brief.py` prints the limit). Crop out stickers, labels and
  third-party text: words inside a photo read as extra copy.
- **Ratios:** full bleed, edge bleed (touching 2 or 3 edges), or a rectangle at 4:5, 1:1, 3:2 or 2:3.
  One corner radius for the deck, normally 0.
- **Grade:** one mild filter per photo so the set reads as one shoot, e.g.
  `filter: brightness(1.04) contrast(1.04) saturate(.94)`. Never grain or noise.
- **Contour seam or cutout:** a `clip-path` on the `<img>` itself (never on a parent of copy) that
  follows the subject's real edge. A *seam* keeps the photo above the subject's lower edge; a
  *cutout* keeps only the subject (use it when the subject is whole in frame and its background is
  busy or off-brand). Do not write your own segmentation; use `scripts/outline.py`:

```bash
# subject on a contrasting ground: give a rough box (percent, from the grid preview)
python3 SKILL_DIR/scripts/outline.py <photo> --box 12 4 50 41 --fit 1080 820 --pos 30 20 -o work/outline-1.jpg
# subject close in colour to its ground: eyeball 8 to 20 points in order around it
python3 SKILL_DIR/scripts/outline.py <photo> --rough "45,11 53,30 80,44 97,62 78,80 30,80 10,60 30,42" \
  --fit 1080 900 --pos 50 40 --seam -o work/outline-2.jpg
```

  `--fit` takes the `<img>` box size and its `object-position`, so the printed `clip-path:
  polygon(...)` pastes straight onto that `<img>`. Open the overlay every time; where the line
  leaves the subject, add rough points there and rerun. Thin parts (stems, handles) follow your
  rough points, so place points on both sides of them. Then render and inspect the edge at full
  size (`sheet.py grid` helps); a seam can also be drawn by hand as `clip-path: path(...)`.
  Example of a hand seam for a 1080 x 820 box whose subject's lower rim dips to y 790:

```html
<div class="ph" style="left:0; top:0; width:1080px; height:820px">
  <img src="{{PHOTO1}}" style="object-position:50% 38%;
       clip-path:path('M0 0 H1080 V560 C980 560 940 790 610 790 C330 790 250 600 0 600 Z')"></div>
```

  The exposed corners show the page ground, so the ground must be a kit colour.
- **Treatments** (`scripts/treatments.py`): call once per page, paste the returned `<svg>` anywhere
  in the body, set `filter:url(#id)` on the `<img>`. Pixels outside the photo box must stay exact kit
  colours, so overlays and blends live inside the `.ph` wrapper.

| Function | Look | Pixels | Use when |
|---|---|---|---|
| `posterize(id, [INK, ALT, ACC, PAPER])` | screenprint, flat inks | exactly kit colours | busy, high-contrast photos |
| `halftone(id, INK, PAPER, cell=14)` | newsprint dot screen | exactly 2 kit colours | a magnified detail, a second photo used as texture |
| `duotone(id, INK, ACC)` | two-tone campaign | smooth blend, photo box only | mismatched photos that need unifying |
| `gradient_map(id, [INK, ALT, PAPER])` | calm tritone | smooth blend, photo box only | quiet styles |
| `plate(id, ACC, .55)` x2 + multiply | riso overprint | inks plus their overlap | playful print styles |
| `torn(w, h, seed)` | torn paper edge (clip-path) | kit fill | collage windows and paper layers |

  Never posterize, duotone or tone a photo whose real colour is what is being sold (a dish, a
  lipstick, a fabric) unless the treatment keeps that colour reading true; use it on the second,
  supporting photo instead.

## Logo

Original file once per slide via `<img class="logo">`, at least the brief's minimum size. No filter, opacity, rotation or crop. If its colours vanish on a ground,
put it on a `.tile` of one kit colour (same tile on every slide).

## Safe zones

Keep text off the outer 34 px at the left and right (profile grid crop). No copy in the top-right 180 x 120 px (carousel counter).
Photos, fields and shapes may bleed anywhere.

## Panorama (one canvas across the swipe)

Build the background once as a 5400 x 1350 strip and place it in every slide at
`left: calc(-1080px * (N - 1))`. Only shapes and photos live in the strip; each slide's copy is
outside it, so each slide still holds only its own text. Let one photo or band cross a seam at
about two thirds / one third so the swipe reveals it; no copy within 72 px of a seam.
