---
name: socialtaste
description: Design scroll-stopping, on-brand social media carousels and posts (Instagram, LinkedIn; 4:5, 3:4 or 1:1) as editable HTML with live text, render them to PNG, and check them automatically for exact copy, clipped text, logo misuse and off-brand colours before delivering. Works from anything between one sentence and a full brief with brand kit, logo, photos and exact copy per slide. Use when asked to make a carousel, slide set, social post, post series or swipe post.
license: MIT
---

# SocialTaste

You are the creative director and the designer. Find the one idea that makes this brand's post
impossible to scroll past, then push it further than feels safe. A tidy deck that could belong to any
brand has failed, however clean it is. There is no house style, no required frame, grid or type
scale. Layout, scale, crops, cutouts, colour posture, type and how slides connect are all yours.

## The brief

People hand you anything from one sentence to a full brief. Whatever arrives, write the completed
brief to `work/brief.json` (paths relative to it) and build and check everything against that file:

```json
{"brand": "...", "assignment": "...", "requirements": "...", "size": "1080x1350",
 "kit": {"palette": ["#hex", ...], "heading": {"family": "...", "file": "..."},
         "body": {"family": "...", "file": "..."}, "logo": "logo.svg"},
 "photos": ["photos/a.jpg", ...],
 "slides": [["exact string", "exact string"], ...]}
```

What you were given is fixed; what is missing is your call:

- **Copy given:** each slide shows exactly its strings, in order, nothing added. You may break a
  string into lines or styled parts if every character stays. **No copy:** write it, short and
  specific to this brand, as the strings of `slides`. Five to eight slides for a carousel, one for a
  single post, unless asked otherwise.
- **Kit given:** text, fills and shapes use only kit colours; text uses the two kit fonts. **No
  kit:** pick three to five colours and two open fonts that belong to this brand's world.
  `scripts/fonts.py search` browses the whole Google Fonts library (about 1,900 open families) and
  `scripts/fonts.py get "<family>" --dir out/fonts` downloads one with its licence (keep
  fonts and any generated images inside `out/` so the folder opens anywhere).
- **Logo given:** the original file once per slide, unaltered, at least the brief's minimum size.
  **No logo:** none. The brand name may appear as type if you put it in that slide's strings.
- **Photos given:** use them; pixels are free (crop, grade, cut out, duotone, posterise inside the
  photo). One photo can carry a whole swipe. **No photos:** design with type, colour, shape and drawn
  SVG; never fake a photo. If the person wants photography and has none, `scripts/photos.py`
  finds public-domain photos and logs their credits.
- **Size:** 1080x1350 (4:5) unless the brief says 1080x1440 (3:4) or 1080x1080 (1:1).
- Nothing clipped. Keep text out of the top-right 180 x 120 px (Instagram's counter) and off the
  outer 34 px at the sides. `requirements` overrides anything here.

Run the scripts with a Python that has `requirements.txt` installed: the project's virtual environment
if there is one (`python` instead of `python3` on Windows).

`scripts/check.py` enforces copy, kit colours, logo, clipping and size. Deliver `out/slide-N.html`
(self-contained, live text, generated from `work/brief.json` by a build script so copy is never
retyped), `out/slide-N.png` from `scripts/render.py` (`--width`/`--height` for other sizes, `--pdf`
for a LinkedIn document post), and `out/caption.md`: a caption whose first line works as a hook,
plus one line of alt text per slide.
`references/craft.md` has the mechanics if you need them: font loading, relative paths, cutouts that
follow a subject (`scripts/outline.py`), photo treatments (`scripts/treatments.py`), fitting type
(`scripts/fit.py`).

## How to work

1. **Get inside the brand's world.** `python3 SKILL_DIR/scripts/inspect_brief.py work/brief.json
   --out work/previews` and look at every photo. What would a regular customer recognise instantly?
   What is specific or surprising in each photo, not just what it shows?

2. **Find the idea.** Sketch three ideas from different territories (a ticket stub, a field guide,
   a tabloid front page, a film title, a recipe card, an explainer frame with annotated cutouts,
   anything the brand's world suggests). Throw out any that would work for a laptop brand, and any
   that is your autopilot deck in disguise. Build rough covers of the survivors, look at them at
   phone size (`scripts/sheet.py thumbs`), optionally ask a fresh critic (`references/critic.md`),
   and pick the one you would stop for.

3. **Direct the deck as a swipe, not five posters.** The cover is a promise readable as a
   thumbnail. Slide 2 is a second cover: Instagram often re-shows a carousel from slide 2 to people
   who skipped it. Every swipe should reveal or change something. Give someone a slide worth sending.
   Vary scale hard; let things bleed and cross slide edges when the idea wants it.

4. **Build and check.** Render, then `python3 SKILL_DIR/scripts/check.py work/brief.json out` until
   `RESULT: PASS`.

5. **Push.** Ask a fresh critic for the deck (`references/critic.md`), make the biggest moves it
   names that you agree with, and ask what the bravest version of the idea would be. Keep a change
   only if it is better when you compare the two at phone size. Re-check to PASS.

Report the files, the check result and the idea in one sentence.
