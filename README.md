<p align="center">
  <img src="assets/icon.svg" width="96" alt="SocialTaste icon">
</p>

<h1 align="center">SocialTaste</h1>

<p align="center">
  <b>Carousels with an idea, not a template.</b><br>
  An agent skill that designs scroll-stopping, on-brand Instagram and LinkedIn carousels,<br>
  then checks every slide before it hands anything over.
</p>

<p align="center">
  <a href="#install"><img src="https://img.shields.io/badge/Claude_Code-plugin-D97757?style=flat-square" alt="Claude Code"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Codex-plugin-111111?style=flat-square" alt="Codex"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Cursor-skill-1E1E1E?style=flat-square" alt="Cursor"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Gemini_CLI-extension-4285F4?style=flat-square" alt="Gemini CLI"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Antigravity-plugin-34A853?style=flat-square" alt="Antigravity"></a>
  <a href="#install"><img src="https://img.shields.io/badge/+11_more_agents-npx_socialtaste-FF5A1F?style=flat-square" alt="More agents"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2F6BFF?style=flat-square" alt="MIT"></a>
</p>

<p align="center">
  <img src="assets/readme/hero.jpg" width="900" alt="Covers of carousels made by SocialTaste">
  <br><sub>Every slide in this README was designed by the skill from the request shown with it. Nothing was retouched.</sub>
</p>

<p align="center">
  <a href="#30-second-start">Start</a> ·
  <a href="#gallery-give-it-whatever-you-have">Gallery</a> ·
  <a href="#what-it-can-do">Features</a> ·
  <a href="#install">Install</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#how-we-test-it">Blind tests</a> ·
  <a href="#faq">FAQ</a>
</p>

---

## 30-second start

```bash
npx skills add turnip-agentic/socialtaste
```

Then ask your agent in plain words:

```text
Make an Instagram carousel for Crumb Theory, a sourdough bakery in Leeds.
We're now open on Sundays, 8am to 2pm, starting this weekend.
```

That sentence is the whole input. The skill writes the copy, picks colours and open fonts that suit
a bakery, finds an idea, builds the slides as editable HTML, renders the PNGs, checks them and writes
the caption and alt text. Give it more (logo, brand colours, fonts, photos, exact copy) and it uses
exactly what you gave it, word for word.

Prefer not to type commands? Paste this to any agent that can run a shell:

```text
Install the SocialTaste skill: clone https://github.com/turnip-agentic/socialtaste and copy its
skills/socialtaste folder into this agent's skills folder (for Claude Code: ~/.claude/skills/socialtaste).
Then run: python3 -m pip install playwright pillow numpy && python3 -m playwright install chromium
Tell me when SKILL.md is in place.
```

## Why it looks different

Most carousel skills ship a house style: a set of templates, a type scale, a grid, a palette list.
Every brand comes out looking like the same deck in a different colour. SocialTaste gives the agent
**creative direction instead of rules**:

- **One idea per deck, drawn from the brand's own world.** The agent sketches three ideas from
  different territories, throws out any that would work unchanged for an unrelated brand, and builds
  the one it would stop scrolling for. A CI tool gets a time ruler that the numbers cut up. A
  meditation app gets one line that breathes across the swipe. A burger spot gets fire.
- **Built for how the feed works now.** The cover has to read as a thumbnail. Slide 2 is designed as
  a second cover, because Instagram re-shows carousels from slide 2 to people who skipped them.
  Every swipe reveals something, and at least one slide is worth sending to a friend.
- **The client's rules are code, not vibes.** Exact copy, brand colours only, the real logo
  untouched, nothing clipped, the right size: `check.py` verifies all of it in a real browser and the
  agent does not hand over until it passes.
- **Real files, not a picture.** Editable HTML with live text, PNG per slide, a PDF for LinkedIn
  document posts, and a caption with alt text.

## Gallery: give it whatever you have

People rarely have a full brand book. These ten requests cover the range, from one sentence to a
complete kit. Each one ran once, unattended, in a clean project with only this skill installed.
The folder for each example holds the exact request, the input files, the finished HTML and PNGs,
and `work/brief.json`, the brief the agent completed for itself.

| # | Example | Words only | Exact copy | Brand colours + fonts | Logo | Photos | Format |
|---|---|:-:|:-:|:-:|:-:|:-:|---|
| 1 | [One sentence](#1-one-sentence-nothing-else) | ✅ | · | · | · | · | 4:5 |
| 2 | [Copy, nothing else](#2-exact-copy-no-brand-no-photos) | | ✅ | · | · | · | 4:5 |
| 3 | [LinkedIn, type only, PDF](#3-linkedin-square-type-only-with-pdf) | | ✅ | ✅ | ✅ | · | 1:1 + PDF |
| 4 | [One photo for the whole swipe](#4-one-photo-carries-the-whole-swipe) | | ✅ | ✅ | ✅ | 1 | 4:5 |
| 5 | [Cut the subjects out](#5-cut-the-subjects-out) | | ✅ | ✅ | ✅ | 3, cut out | 4:5 |
| 6 | [Keep the photos whole](#6-keep-every-photo-whole) | | ✅ | ✅ | ✅ | 3, uncut | 3:4 |
| 7 | [Six photos, no logo](#7-six-photos-no-logo) | | ✅ | ✅ | · | 6 | 4:5 |
| 8 | [Facts in, copy out](#8-facts-in-the-agent-writes-the-copy) | ✅ | · | ✅ | ✅ | 3 | 4:5 |
| 9 | [A single post](#9-a-single-post-not-a-carousel) | ✅ | · | · | · | 1 | 4:5, 1 slide |
| 10 | [Ten slides](#10-a-ten-slide-guide) | | ✅ | ✅ | ✅ | 3 | 4:5, 10 slides |

All brands in the examples are invented. Photos are public domain (CC0) from Wikimedia Commons, see
[CREDITS.md](CREDITS.md).

<!-- GALLERY -->
### 1. One sentence, nothing else

> Make an Instagram carousel for Crumb Theory, a small sourdough bakery in Leeds. We're now open on Sundays, 8am to 2pm, starting this weekend.

<img src="assets/readme/01-one-sentence.jpg" alt="Crumb Theory carousel">

**What it did:** read the name "Crumb Theory" and set the opening hours as a maths proof in a squared exercise book: *Theorem, Given, Lemma, Fig. 1, Proof, Therefore*, with red-pen margin notes. One slice of sourdough is the only picture and gets eaten as you swipe; on *Fig. 1* the 8am to 2pm window is exactly half the clock face, so half the slice is left. It wrote all the copy and chose the palette and fonts (STIX Two Text with Covered By Your Grace for the handwriting) itself. [Folder](examples/01-one-sentence)

### 2. Exact copy, no brand, no photos

> Carousel for Quiet Hours, a meditation app. I don't have a logo, photos or brand colours yet, just this copy. *(six slides of exact copy)*

<img src="assets/readme/02-copy-only.jpg" alt="Quiet Hours carousel">

**What it did:** one amber line leaves a clock face on the cover, where four minutes of the hour are lit, and runs unbroken across every slide, acting out each minute. It becomes the table a phone is laid on, then a short in-breath and a long out-breath, then rings of sound, then dropping shoulders, and finally comes to rest in a dot. Your words are untouched; the palette (night navy and amber) and fonts (Newsreader, Hanken Grotesk) are its own picks. [Folder](examples/02-copy-only)

### 3. LinkedIn, square, type only, with PDF

> Make the LinkedIn carousel described in input/brief.json. No photos for this one. I also need it as a PDF for a LinkedIn document post.

<img src="assets/readme/03-linkedin-type-only.jpg" alt="Shipwright LinkedIn carousel">

**What it did:** drew the pipeline as a time ruler, one tick per minute, at the same height on every slide. The cover's ruler is too long to fit and runs off the edge; *14 min 06 s* fills exactly one slide; *38%* hatches the waiting part; *6 min saved* cuts a piece out and lets it fall; *2.7x faster* splits the bar into parallel lanes. Delivered at 1080x1080 with a six-page PDF. [Folder](examples/03-linkedin-type-only)

### 4. One photo carries the whole swipe

> We only have this one photo, so make it carry the whole swipe. *(logo, four colours, two fonts, five slides of exact copy)*

<img src="assets/readme/04-one-photo-swipe.jpg" alt="Ridgeline Huts carousel">

**What it did:** turned the one photo into an evening at the hut, from sunset to lights-out. An orange pin marks the same spot on the ridge on every slide. Slide 2 crops in for the altitude, slide 3 puts the peak in a four-pane hut window, slide 4 splits the summit into dusk and night for "Dinner at six. Lights out at nine.", and slide 5 is the same view at full night with only the hut's glow left. [Folder](examples/04-one-photo-swipe)

### 5. Cut the subjects out

> Instagram carousel for Prickle & Pot, a plant shop in Bristol. Cut the plants out of their photos so they sit on our colours instead of the original backgrounds. *(logo, four colours, two fonts, three photos, five slides of exact copy)*

<img src="assets/readme/05-cutouts.jpg" alt="Prickle and Pot carousel">

**What it did:** cut each real plant out of its photo with a soft mask that follows the leaves, potted it in the coral pot from the logo, and wrote the deadpan answer on a plant tag stuck in the soil: *Echeveria: fine.* The cover splits its line so "forgive you" is on the first tag, the jade is too big for its frame and spills off the edges for "honestly, thriving.", and the last slide hangs £24 on a coral price tag in the middle of the trio. [Folder](examples/05-cutouts)

### 6. Keep every photo whole

> Instagram carousel for Third Pour, our coffee bar, in 3:4 (1080x1440). Keep every photo whole: no cutouts and no shapes cut into the photos. It should feel like a quiet photo essay. *(logo, three colours, two fonts, three photos, five slides of exact copy)*

<img src="assets/readme/06-photos-whole.jpg" alt="Third Pour carousel">

**What it did:** the opposite of example 5. Every photo is shown whole, never cropped into a shape and never under text. The deck is one morning winding down: each photo is smaller than the last (1080, 936, 720, then 432 px wide) while the type grows, ending at closing time. Slide 2 has no photo at all and works as a second cover. Delivered at 1080x1440. [Folder](examples/06-photos-whole)

### 7. Six photos, no logo

> Seven-slide Instagram carousel for Saudade Walks, a Lisbon walking-tour company. No logo yet. Six photos in input/photos; use as many as earn their place. *(four colours, two fonts, seven slides of exact copy)*

<img src="assets/readme/07-many-photos.jpg" alt="Saudade Walks carousel">

**What it did:** a dotted walking route runs unbroken across all seven slides and through each photo: up the stair handrail, along the tram rails, round the fountain's rim, along the shopfront's top edge, across the sand to the boat. Numbered pins mark the stops, and the last slide zooms out to the whole walk as one line ending at the booking pin. It used five of the six photos and left out the one that did not earn a stop. [Folder](examples/07-many-photos)

### 8. Facts in, the agent writes the copy

> We're launching the Hush One, our first over-ear noise-cancelling headphones. 40-hour battery, folds flat, ships 15 January, €249. Make the Instagram launch carousel and write the copy yourself, short and confident. *(logo, four colours, two fonts, three photos)*

<img src="assets/readme/08-no-copy.jpg" alt="Hush One carousel">

**What it did:** wrote six slides of copy ("Turn the world down." … "Start the year quieter.") and drew one sound wave across the whole swipe. It is loud and jagged on the cover and quieter on every slide until it is a flat dotted line under the price, so swiping works like turning the noise down. The photos are black and white so the lime only ever means Hush One, and "flat." is squashed flat. [Folder](examples/08-no-copy)

### 9. A single post, not a carousel

> One Instagram post, not a carousel, for Fogline Run Club: Saturday's hill run moves to 7am because of the fog forecast. Meet at the north car park. Use this photo. *(one photo, nothing else)*

<p align="center"><img src="examples/09-single-post/out/slide-1.png" width="420" alt="Fogline Run Club post"></p>

**What it did:** cut the summit out of the photo so the mountain rises in front of a giant "7am", then let the fog fade into a pale panel with the meeting point. It wrote the four lines of copy itself and picked Big Shoulders and Space Grotesk from the font library. [Folder](examples/09-single-post)

### 10. A ten-slide guide

> Ten-slide Instagram carousel for Spoke & Chain, our community bike workshop. *(logo, four colours, two fonts, three photos, ten slides of exact copy)*

<img src="assets/readme/10-long-carousel.jpg" alt="Spoke and Chain carousel">

**What it did:** walked around one bike. Each step is a round close-up of that part, shaped like the wheel in the logo, and a yellow chain runs through every close-up and across every slide edge, so swiping feels like following the chain until it ends at the big logo on the last slide. The circles swap between top and bottom and change size so seven similar steps never look the same, and *Lights* flips to yellow to break the run of navy. [Folder](examples/10-long-carousel)

## Full brand kits from the blind test

The six decks from the [blind test](#how-we-test-it): each brief came with a logo, a palette, two
fonts, photos and the exact copy for every slide. The folders hold each `brief.json` and its files,
so you can rerun them.

**Tallyform**, finance automation, *three-way invoice matching*: three documents lined up and
matched, tolerance sliders for "±2% price · ±1 unit · $50 cap".
<img src="assets/readme/tallyform.jpg" alt="Tallyform carousel">

**Null Pointer Social**, a developer meetup: a circuit trace runs from slide to slide and wires the
date, the talks and the RSVP together.
<img src="assets/readme/null-pointer.jpg" alt="Null Pointer Social carousel">

**Ember & Bun**, a burger spot's Fire Week: the burger cut out of its photo and set in flames that
carry through the deck; the prices read from across the room.
<img src="assets/readme/ember-bun.jpg" alt="Ember and Bun carousel">

**Hollow Oak Animal Rescue**, a winter appeal: tally marks count Pepper's 41 nights, and a
thermometer drops to 3°C.
<img src="assets/readme/hollow-oak.jpg" alt="Hollow Oak carousel">

**Sixpence**, money tips for a first job: coin stacks grow across the swipe and spill past the slide
edges as the habits add up.
<img src="assets/readme/sixpence.jpg" alt="Sixpence carousel">

**Linnet**, a fragrance-free barrier cream: calm, quiet and premium, the way the brief asked.
<img src="assets/readme/linnet.jpg" alt="Linnet carousel">

## What it can do

| | |
|---|---|
| 🎯 **Any amount of input** | One sentence, a page of copy, a full `brief.json`, or anything between. Whatever is missing (copy, palette, fonts, logo, photos) it decides; whatever you give it stays exactly as given. |
| ✍️ **Writes the copy when you don't** | Hook-first cover, a second cover on slide 2, one idea per slide, a closing slide that says what to do next. |
| 🔤 **Font library** | `scripts/fonts.py` searches the whole Google Fonts library (about 1,900 open families) by name, style or category, and downloads a family with its licence. |
| 🖼️ **Photo finder** | No photos? If you want photography, `scripts/photos.py` finds public-domain (CC0) photos on Wikimedia Commons, shows a contact sheet and logs credits. Your own photos always come first. |
| ✂️ **Cutouts and treatments** | Traces a subject's outline into a clip-path (`outline.py`), contour seams, panoramas across slides, and brand-safe duotone, gradient map, posterise, halftone, plate and torn-edge treatments (`treatments.py`). |
| 📐 **Formats** | Instagram 4:5 (1080x1350), 3:4 (1080x1440), square 1:1 (1080x1080). One slide or ten. |
| 📦 **Deliverables** | Editable HTML with live text per slide, PNG per slide, a multi-page PDF for LinkedIn document posts, `caption.md` with a hook line and alt text per slide. |
| ✅ **Brand-safety checker** | `check.py` renders each slide in Chromium and fails on any copy difference, off-brand colour, clipped text, missing or distorted logo, or wrong size. It also reports contrast, safe zones, minimum type size and photo stretching. |
| 📱 **Feed-aware** | Keeps text out of Instagram's carousel counter and off the profile-grid crop; previews every slide at thumbnail and phone size before choosing. |
| 🧑‍🎨 **Fresh-eyes critic** | Optionally spawns a critic subagent that has never seen the HTML, only the slides, and names the one to three structural moves that would make the deck better. |
| 🔁 **Repeatable** | The slides are generated from the brief by a build script, so you can change a word or a colour and rebuild without retyping anything. |

## Example prompts

```text
Make an Instagram carousel for <brand> about <topic>.
Turn this blog post into a 7-slide LinkedIn carousel, square, and give me the PDF.
Here are our logo, colours and 4 product photos. Make a launch carousel; write the copy yourself.
Use exactly this copy, one line group per slide: ...
We only have one photo. Make it carry the whole swipe.
Cut the products out of their photos and put them on our brand colours.
Keep the photos whole, no cutouts. It should feel like a photo essay.
One post, not a carousel: the event moved to Saturday.
Make it 3:4 for Instagram.
```

## Install

SocialTaste is one folder, `skills/socialtaste/`, following the open [Agent Skills](https://agentskills.io)
format, plus a manifest for each agent's plugin system. Pick whichever route your agent supports.

> **This repo is private for now.** Every route below works for anyone with read access to
> `turnip-agentic/socialtaste` and Git credentials on their machine (for example after
> `gh auth login`).

### Any agent: `npx skills`

```bash
npx skills add turnip-agentic/socialtaste            # this project
npx skills add turnip-agentic/socialtaste -g         # all projects
```

### Claude Code

```text
/plugin marketplace add turnip-agentic/socialtaste
/plugin install socialtaste@socialtaste
```

### Codex

```bash
codex plugin marketplace add turnip-agentic/socialtaste
codex plugin add socialtaste@socialtaste
```

### Antigravity

```bash
agy plugin install https://github.com/turnip-agentic/socialtaste
```

### Gemini CLI

```bash
gemini extensions install https://github.com/turnip-agentic/socialtaste
```

While the repo is private, Gemini CLI's installer cannot clone it; use
`npx github:turnip-agentic/socialtaste init --ai gemini` instead.

### GitHub CLI

```bash
gh skill install turnip-agentic/socialtaste skills/socialtaste
```

### Cursor, Windsurf, OpenCode and 13 more: `npx socialtaste`

The repo ships its own installer, which copies the skill into the right folder for each agent:

```bash
npx github:turnip-agentic/socialtaste init --ai claude,codex,cursor
npx github:turnip-agentic/socialtaste init --ai all --global --deps   # every agent, all projects, plus Python deps
npx github:turnip-agentic/socialtaste agents                          # list supported agents
```

| Agent | Folder |
|---|---|
| Claude Code | `.claude/skills/` |
| Codex CLI | `.codex/skills/` |
| Cursor | `.cursor/skills/` |
| Gemini CLI | `.gemini/skills/` |
| Antigravity, and any agent that reads `.agents/skills/` | `.agents/skills/` |
| OpenCode, Windsurf, Factory Droid, Roo Code, Kilo Code, Trae, Augment, Continue, CodeBuddy, Warp | their own `.<agent>/skills/` |

Add `--global` to install in your home folder instead of the current project.

### Manual

```bash
git clone https://github.com/turnip-agentic/socialtaste
cp -r socialtaste/skills/socialtaste ~/.claude/skills/        # or your agent's skills folder
```

### Requirements

The agent renders and checks slides with Python and a headless Chromium:

```bash
python3 -m pip install -r skills/socialtaste/requirements.txt   # playwright, pillow, numpy
python3 -m playwright install chromium
```

Python 3.9 or newer. Node 18 or newer only if you use an `npx` route. The font library and photo
finder need network access; everything else runs offline.

## How it works

```mermaid
flowchart LR
    A[Request<br/>one sentence to full brief] --> B[Complete the brief<br/>work/brief.json]
    B --> C[Get inside the brand's world<br/>inspect photos and kit]
    C --> D[Three ideas<br/>brand-swap test<br/>thumbnail covers]
    D --> E[Direct the swipe<br/>cover, second cover,<br/>reveal, sendable slide]
    E --> F[Build HTML<br/>from the brief]
    F --> G{check.py}
    G -- fails --> F
    G -- passes --> H[Fresh critic<br/>bravest version]
    H --> I[out/<br/>HTML · PNG · PDF · caption]
```

1. **Complete the brief.** Whatever arrived becomes `work/brief.json`. What you gave is fixed; what is
   missing (copy, palette, fonts, logo, photos, size) the agent decides.
2. **Get inside the brand's world.** `inspect_brief.py` prints the kit's colour roles and contrast
   pairs and the real axes of each font, and makes gridded previews of every photo.
3. **Find the idea.** Three ideas from different territories, a brand-swap test, rough covers checked
   at thumbnail size.
4. **Direct the deck as a swipe.** Cover as a promise, slide 2 as a second cover, every swipe reveals
   something, one slide worth sending.
5. **Build and check.** A build script generates every slide from the brief, `render.py` renders it,
   `check.py` verifies it. Repeat until it passes.
6. **Push.** A fresh critic sees only the slides and names the biggest structural moves; a change is
   kept only if it is better at phone size.

### The brief format

You never have to write one, but if you want full control:

```json
{
  "brand": "Shipwright",
  "assignment": "LinkedIn carousel sharing the headline numbers from our State of CI report.",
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

Every field except `brand` and `assignment` is optional. `slides` holds each slide's exact strings
in reading order; the agent may break a string into lines or styled parts but never changes a
character.

### What's in the folder

```text
skills/socialtaste/
├── SKILL.md              the creative direction the agent follows (about 80 lines)
├── references/
│   ├── craft.md          optional mechanics: font loading, copy in parts, cutouts, panoramas
│   └── critic.md         the fresh-eyes critic's brief
├── scripts/
│   ├── check.py          brand-safety checker (exact copy, colours, logo, clipping, size)
│   ├── render.py         HTML to PNG (and PDF) in headless Chromium
│   ├── inspect_brief.py  kit colour roles, contrast pairs, font axes, gridded photo previews
│   ├── fonts.py          search and download from the Google Fonts library
│   ├── photos.py         find public-domain photos with credits
│   ├── outline.py        trace a subject into a clip-path cutout
│   ├── treatments.py     brand-safe photo filters
│   ├── fit.py            size a headline by its measured line breaks
│   └── sheet.py          contact sheets at feed and profile-grid size
└── requirements.txt
```

## How we test it

We judge decks blind and in pairs, because no automatic beauty score we tried agreed with designers.

- **Six test briefs** with full brand kits (logo, palette, two fonts, photos, exact copy), written
  for the test and never used to tune the skill's wording.
- **Each skill runs once per brief**, unattended, same model, same settings, same tools.
- **A judge model sees two decks side by side at phone size**, without knowing which skill made
  which, and picks the one a demanding client would post. Each pair is shown in both orders; a vote
  counts only if the judge picks the same deck both times.

| Comparison | Judge | Result |
|---|---|---|
| SocialTaste vs [Guizang Social Card Skill](https://github.com/op7418/guizang-social-card-skill), the most-starred carousel skill we found | GPT (gpt-6.3-astra) | **SocialTaste 6 of 6** |
| SocialTaste vs the previous, rule-heavy version of itself | GPT (gpt-6.3-astra) | **SocialTaste 5 of 6**, 1 tie |
| Both comparisons | Gemini (second judge) | running |

Those six decks are in the [full brand kits](#full-brand-kits-from-the-blind-test) section below.

## FAQ

**Does it generate images with AI?**
No. It designs with your photos, type, colour, shapes and drawn SVG. With no photos it either
designs without them or, if you want photography, finds public-domain photos and credits them. Your
own images never pass through an image model, so nothing gets an "AI generated" look.

**Will it change my copy?**
Never. Copy you give it is checked character by character in the rendered slide. It only writes
copy when you give none.

**Can I edit the result?**
Yes. Every slide is a self-contained HTML file with live text. Change it by hand, or change the
brief and ask the agent to rebuild.

**Which model works best?**
The examples here were made with Claude Opus 5.5 in Claude Code. The skill is plain instructions and
Python scripts, so any capable agent that can run a shell and look at images can use it.

**How long does a carousel take?**
The examples took between three and twenty minutes each, unattended, including the checks and
critic pass. Cutouts and long decks take longest.

**Instagram or LinkedIn?**
Both. Use 4:5 or 3:4 for Instagram and 1:1 or 4:5 for LinkedIn; ask for the PDF for a LinkedIn
document post.

**How do I regenerate the examples?**
`tools/run_examples.sh examples/01-one-sentence ...` runs each request in a clean temporary
project with only this skill installed, then `python3 tools/make_readme_assets.py` rebuilds the
README images.

## Credits and license

Made by [Zaps](https://zaps.design). MIT licensed, see [LICENSE](LICENSE). Example photos are CC0
from Wikimedia Commons and example fonts are SIL Open Font License, see [CREDITS.md](CREDITS.md).
Example brands and their logos are invented for this README.
