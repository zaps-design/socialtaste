<p align="center">
  <img src="assets/icon.svg" width="88" alt="SocialTaste">
</p>

<h1 align="center">SocialTaste</h1>

<p align="center">
  On-brand Instagram and LinkedIn carousels from your coding agent.<br>
  <b>No image model. No API key. No design tool.</b>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Claude_Code-D97757?style=flat-square" alt="Claude Code">
  <img src="https://img.shields.io/badge/Codex-111111?style=flat-square" alt="Codex">
  <img src="https://img.shields.io/badge/Cursor-1E1E1E?style=flat-square" alt="Cursor">
  <img src="https://img.shields.io/badge/Gemini_CLI-4285F4?style=flat-square" alt="Gemini CLI">
  <img src="https://img.shields.io/badge/Antigravity-34A853?style=flat-square" alt="Antigravity">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2F6BFF?style=flat-square" alt="MIT"></a>
</p>

<p align="center">
  <img src="assets/readme/00-launch.jpg" width="920" alt="SocialTaste launch carousel">
  <br><sub>SocialTaste made this carousel from a short request with its logo, colours and copy. <a href="examples/00-launch">Source</a></sub>
</p>

SocialTaste is an agent skill. Give your agent a sentence, a brand kit or a folder of photos, and it
writes and designs the carousel as HTML with live text, renders PNG and PDF in a headless browser,
and checks copy, colours, logo and clipping before handing it over.

It runs entirely on the agent subscription you already have. There is no image-generation model,
no Nano Banana or Midjourney, and no extra API key: slides are real type, shapes and your own photos.
Change a word or swap a photo and the deck rebuilds in seconds.

[Install](#install) · [Examples](#examples) · [Sample PDF](examples/03-linkedin-type-only/out/shipwright-state-of-ci-2026.pdf)

## Install

**Claude Code**

```
/plugin marketplace add zaps-design/socialtaste
/plugin install socialtaste@socialtaste
```

**Codex**

```bash
codex plugin marketplace add zaps-design/socialtaste
codex plugin add socialtaste@socialtaste
```

**Other agents** (Cursor, OpenCode, Gemini CLI and more) with the [`skills` CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add zaps-design/socialtaste
```

<details>
<summary>Antigravity, Gemini CLI, GitHub CLI, 16 agents in one command, manual</summary>

```bash
agy plugin install https://github.com/zaps-design/socialtaste          # Antigravity
gemini extensions install https://github.com/zaps-design/socialtaste   # Gemini CLI
gh skill install zaps-design/socialtaste skills/socialtaste            # GitHub CLI
npx github:zaps-design/socialtaste init --ai claude,codex,cursor       # any of 16 agents; --ai all, --global
```

Manual: copy `skills/socialtaste/` into your agent's skills folder, for example `~/.claude/skills/`.

</details>

**Requirements:** Python 3.9+ and a headless Chromium for rendering and checks:

```bash
python3 -m pip install playwright pillow numpy
python3 -m playwright install chromium
```

On Windows use `python` instead of `python3`. On Linux add `--with-deps` to the second command. If pip
says the environment is externally managed, install into a virtual environment and tell your agent to use it.

**Try it**

```
Make a five-slide Instagram carousel for a neighbourhood bakery that now opens on Sundays, 8am to 2pm.
```

## What you can ask

| Ask | You get |
|---|---|
| "Make an Instagram carousel for my bakery's new Sunday hours" | Copy, palette, fonts and a finished deck from one sentence |
| "Use exactly this copy, one group per slide: …" | Your words untouched, verified in the rendered slide |
| "Here are our logo, colours and fonts" | Kit colours and fonts only; the original logo on every slide |
| "We only have one photo" | One photo carrying the whole swipe |
| "Cut the products out of their photos" | Cutouts that follow the subject's outline |
| "Keep the photos whole, no cutouts" | Photos shown uncropped, no text over them |
| "Write the copy from these facts" | Short, hook-first copy, with slide 2 working as a second cover |
| "One post, not a carousel" | A single slide |
| "Square for LinkedIn, and give me the PDF" | 1080x1080 slides plus a PDF for a document post |
| "We have no photos, find some" | Public-domain photos, credited in `SOURCES.md` |

Sizes: 4:5, 3:4 or 1:1, one slide or many. Every deck ships as editable HTML, a PNG per slide, and
`caption.md` with a caption and alt text for each slide.

## Examples

Each example ran once, unattended, from the request in its folder. The brands are fictional and the
photos are CC0 ([credits](CREDITS.md)).

| Example | Input | Format |
|---|---|---|
| [Crumb Theory](#crumb-theory) | One sentence | 4:5, 6 slides |
| [Quiet Hours](#quiet-hours) | Copy only | 4:5, 6 slides |
| [Shipwright](#shipwright) | Copy, kit, logo; no photos | 1:1, 6 slides + PDF |
| [Ridgeline Huts](#ridgeline-huts) | Copy, kit, logo, one photo | 4:5, 5 slides |
| [Prickle & Pot](#prickle--pot) | Copy, kit, logo, three photos to cut out | 4:5, 5 slides |
| [Third Pour](#third-pour) | Copy, kit, logo, three photos kept whole | 3:4, 5 slides |
| [Saudade Walks](#saudade-walks) | Copy, kit, six photos; no logo | 4:5, 7 slides |
| [Hush One](#hush-one) | Facts, kit, logo, three photos; no copy | 4:5, 6 slides |
| [Fogline Run Club](#fogline-run-club) | One sentence, one photo | 4:5, single post |
| [Spoke & Chain](#spoke--chain) | Copy, kit, logo, three photos | 4:5, 10 slides |

### Crumb Theory

> Make an Instagram carousel for Crumb Theory, a small sourdough bakery in Leeds. We're now open on Sundays, 8am to 2pm, starting this weekend.

<img src="assets/readme/01-one-sentence.jpg" alt="Crumb Theory">

The opening hours as a maths proof, with a slice of sourdough eaten as you swipe. Copy, palette and fonts chosen by the skill. [Folder](examples/01-one-sentence)

### Quiet Hours

> Carousel for Quiet Hours, a meditation app. I don't have a logo, photos or brand colours yet, just this copy.

<img src="assets/readme/02-copy-only.jpg" alt="Quiet Hours">

One line that leaves the clock and runs through every slide: a phone laid down, a long breath out, three sounds, dropped shoulders. [Folder](examples/02-copy-only)

### Shipwright

> Make the LinkedIn carousel described in input/brief.json. No photos for this one. I also need it as a PDF for a LinkedIn document post.

<img src="assets/readme/03-linkedin-type-only.jpg" alt="Shipwright">

A time ruler, one tick per minute, that each statistic cuts, hatches or splits. Square, with a six-page PDF. [Folder](examples/03-linkedin-type-only)

### Ridgeline Huts

> We only have this one photo, so make it carry the whole swipe.

<img src="assets/readme/04-one-photo-swipe.jpg" alt="Ridgeline Huts">

One photo, from sunset to lights-out, with a pin marking the hut. [Folder](examples/04-one-photo-swipe)

### Prickle & Pot

> Cut the plants out of their photos so they sit on our colours instead of the original backgrounds.

<img src="assets/readme/05-cutouts.jpg" alt="Prickle and Pot">

Each plant cut out, potted in the logo's pot, with the answer written on a plant tag. [Folder](examples/05-cutouts)

### Third Pour

> In 3:4. Keep every photo whole: no cutouts and no shapes cut into the photos. It should feel like a quiet photo essay.

<img src="assets/readme/06-photos-whole.jpg" alt="Third Pour">

Photos shrink as the type grows, from a full-width opener to a small reprise of it at closing time. [Folder](examples/06-photos-whole)

### Saudade Walks

> No logo yet. Six photos in input/photos; use as many as earn their place.

<img src="assets/readme/07-many-photos.jpg" alt="Saudade Walks">

A dotted walking route through every photo, along the handrail, the tram rails and the fountain's rim. Five of the six photos used. [Folder](examples/07-many-photos)

### Hush One

> 40-hour battery, folds flat, ships 15 January, €249. Make the launch carousel and write the copy yourself.

<img src="assets/readme/08-no-copy.jpg" alt="Hush One">

A sound wave that gets quieter with every swipe until it is a flat line under the price. Copy by the skill. [Folder](examples/08-no-copy)

### Fogline Run Club

> One Instagram post, not a carousel: Saturday's hill run moves to 7am because of the fog forecast. Meet at the north car park. Use this photo.

<p><img src="assets/readme/09-single-post.jpg" width="400" alt="Fogline Run Club"></p>

The summit cut out of the photo and placed in front of the time. [Folder](examples/09-single-post)

### Spoke & Chain

> Ten-slide Instagram carousel for Spoke & Chain, our community bike workshop.

<img src="assets/readme/10-long-carousel.jpg" alt="Spoke and Chain">

Round close-ups of each part, linked by a chain that crosses every slide edge. [Folder](examples/10-long-carousel)

### Full brand kits

Six briefs with a logo, palette, two fonts, photos and exact copy, used in the evaluation below.
Each folder has the `brief.json` and its files.

<img src="assets/readme/tallyform.jpg" alt="Tallyform">
<img src="assets/readme/null-pointer.jpg" alt="Null Pointer Social">
<img src="assets/readme/ember-bun.jpg" alt="Ember and Bun">
<img src="assets/readme/hollow-oak.jpg" alt="Hollow Oak">
<img src="assets/readme/sixpence.jpg" alt="Sixpence">
<img src="assets/readme/linnet.jpg" alt="Linnet">

## Principles

- **No image model.** Slides are HTML, CSS and SVG rendered by Chromium. The only model involved is the agent you already run.
- **Exact copy.** Copy you supply is never rewritten, and `check.py` verifies it in the rendered slide.
- **Your brand, not a house style.** No templates. Each deck starts from an idea found in the brand's own world.
- **Built for the feed.** Covers that read as thumbnails, slide 2 as a second cover, text clear of Instagram's counter and grid crop.
- **Editable output.** Slides are generated from a brief, so a change is a rebuild, not a redraw.

## Evaluation

Six full-kit briefs, each skill run once with the same model and settings. A judge model compares
two decks side by side at phone size without knowing which skill made which, in both orders; a vote
counts only when it picks the same deck both times.

| SocialTaste wins | GPT (gpt-6.3-astra) | Gemini Neon | Both judges |
|---|---|---|---|
| vs [Guizang Social Card Skill](https://github.com/op7418/guizang-social-card-skill) | 6 of 6 | 6 of 6 | 6 of 6 |

The [full brand kit decks](examples/kits) are the ones that were judged. We used the same six briefs while
building the skill. The judges' [picks and reasons](evaluation/verdicts.json) and their
[prompt](evaluation/judge-prompt.txt) are in `evaluation/`.

<details>
<summary>Brief format</summary>

Optional. Every field except `brand` and `assignment` can be left out.

```json
{
  "brand": "Shipwright",
  "assignment": "LinkedIn carousel with the headline numbers from our State of CI report.",
  "requirements": "Logo on every slide, at least 96 px.",
  "size": "1080x1080",
  "kit": {
    "palette": ["#0E1116", "#F4F1EA", "#FF5A1F", "#2F6BFF"],
    "heading": {"family": "Space Grotesk", "file": "fonts/spacegrotesk/SpaceGrotesk[wght].ttf"},
    "body": {"family": "JetBrains Mono", "file": "fonts/jetbrainsmono/JetBrainsMono[wght].ttf"},
    "logo": "logo.svg"
  },
  "photos": [],
  "slides": [
    ["Your CI is slower than you think", "We timed 4,812 pipelines in 2026."],
    ["14 min 06 s", "Median pipeline, push to green"]
  ]
}
```

</details>

## Repository layout

```
skills/socialtaste/SKILL.md      the skill
skills/socialtaste/scripts/      check, render, fonts, photos, cutouts, treatments, fit, sheets
skills/socialtaste/references/   craft notes and the critic's brief
examples/                        requests, inputs and outputs for every example above
.claude-plugin/                  Claude Code plugin and marketplace
.codex-plugin/, .agents/         Codex plugin and marketplace
.cursor-plugin/, .antigravity-plugin/, gemini-extension.json   other agents
bin/socialtaste.js               npx installer for 16 agents
evaluation/                      judge prompt, picks and reasons
tools/                           regenerate the examples and README images
```

## License

MIT, by [Zaps](https://zaps.design). Example photos are CC0 and fonts are SIL OFL; see [CREDITS.md](CREDITS.md).
