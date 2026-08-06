# a1 — Edit Plan

**Source:** `a1_source.mov` — 2160×3840 HEVC, 30fps, 88.80s, static single-angle talking head
**Target:** 1080×1920, 30fps, H.264, ~77s — paid social (Meta/IG/TikTok)
**Reference style:** Perspective scaling-workshop ad (breakdown in session notes)
**CTA:** free live masterclass, Thursday, 200 seats, link below

---

## 1. What the source gives us

Single locked-off shot: desk, Shure-style mic, laptop bottom-right, notebook bottom-left,
plain warm-greige wall. No cutaways, no second angle. Every bit of visual variety has to
come from the edit.

**The one big advantage:** source is 4K vertical (2160×3840) and the target is 1080×1920 —
identical 9:16 aspect, exact 2× ratio. So **any punch-in between 1.0× and 2.0× is lossless**.
We can reframe, drift, and snap-zoom at native resolution for the whole video. This is what
replaces the reference's B-roll variety.

**Caption zone caution:** the mic body and laptop lid occupy the 50–70% band where the
reference parks its captions. At a ~1.25× punch-in the composition tightens enough that
captions land on chest/mic and stay legible with the drop shadow. Validate on a test render
before committing the whole caption pass.

---

## 2. Cut list — dead air + retake

Room tone sits above -20dB, so `silencedetect` finds nothing. All cuts are driven off
word-level whisper timings instead.

| Gap start | Gap end | Length | Between |
|---|---|---|---|
| 6.22 | 8.98 | 2.76 | "…wake up." / "Cloudflare…" |
| 13.56 | 14.74 | 1.18 | "…with AI." / "Salesforce…" |
| 19.60 | 20.06 | 0.46 | "…of the work." / "Anthropic…" |
| 25.80 | 26.64 | 0.84 | "…AI agents." / "All three…" |
| 35.18 | 36.06 | 0.88 | "…AI native." / "Now here's…" |
| 44.70 | 45.40 | 0.70 | "…how to use it." / "That's why…" |
| 50.50 | 51.00 | 0.50 | "…the basics." / "I'll start…" |
| 56.70 | 58.56 | 1.86 | "…to an agent." / "Then I'll…" |
| 63.70 | 64.06 | 0.36 | "…off of your plate." / "Don't worry…" |
| 66.26 | 67.26 | 1.00 | "…skills required." / "After that…" |
| 72.88 | 73.62 | 0.74 | "…AI first." / "My goal…" |
| 80.88 | 81.40 | 0.52 | "…more profitable." / "There are only…" |

**Total dead air: 11.80s.** Trim each gap to ~0.15s breath → recover ~10.0s.

**Retake to remove:** `49.38–50.50` — "I'll start by teaching you the basics."
He immediately restarts with "I'll start by teaching you what agents actually are…".
Same stem, clear false start. Removing it costs 1.12s.

**Result: 88.80s → ~77.5s.**

### ✅ Cut pass executed — `a1_cut.mov`

Single-pass `select`/`aselect` (one encode, A/V sync guaranteed structurally),
4K retained for the reframe pass.

| | |
|---|---|
| Output | `a1_cut.mov` — 2160×3840 HEVC, 30fps, **74.83s**, 485 MB |
| Audio | PCM s16le @ 48kHz stereo (no loudnorm yet — that stays last) |
| Removed | **13.97s** across 11 keep segments |
| A/V tail | video 74.833s / audio 74.795s — 38ms, ~1 frame, no drift |
| Boundaries | spot-checked either side of a cut: no black/garbage frames |

**Cut boundaries are set acoustically, not from whisper timestamps.** Whisper's
word-start times run 0.27–0.40s early on onsets, so a "0.15s breath" measured
from them is really ~0.45s of dead air. Boundaries are now found by scanning
20ms RMS windows for the first/last frame above -55 dBFS.

Removed, in order:
1. **Lead-in** — true speech onset is source `2.80` (whisper said `2.40`).
   Head trimmed to `2.70`, leaving a 0.10s pickup. Speech now starts at 0.10s in
   the cut, was 0.68s.
2. **Retake** `49.29–50.97` — "I'll start by teaching you the basics", restarted.
3. **"Don't worry, there's no technical skills required"** — source
   `63.88–67.43`, joining "…real work off of your plate." straight into
   "After that, I'll teach you my framework…".
4. Eleven inter-sentence gaps trimmed to a ~0.15–0.25s breath.

### Seam boundaries — let the word decay finish

A -55 dBFS threshold is **too aggressive for a word tail**. It lands while the
vowel is still sounding, which reads as a clipped word rather than a tight cut.
Two were audible on review (after "…with AI." and after "…more profitable.");
an audit of the level *at* every cut point found the same fault at 6 seams with
3 more marginal.

Correct method, now used for every seam: from the whisper word-end, walk forward
in 20ms windows until the level stays **below -70 dBFS for 60ms** — that is the
true decay floor — then add a 0.16s breath.

| Seam (source) | After | Extended by |
|---|---|---|
| 6.295 → 6.555 | "…time to wake up." | +0.26s |
| 13.635 → 13.935 | "…roles with AI." | +0.30s ⟵ flagged |
| 19.675 → 19.855 | "…30% of the work." | +0.18s |
| 25.875 → 26.155 | "…because of AI agents." | +0.28s |
| 35.255 → 35.475 | "…become AI native." | +0.22s |
| 44.775 → 44.935 | "…how to use it." | +0.16s |
| 49.290 | "…get caught up." | unchanged — see below |
| 56.775 → 57.015 | "…handed off to an agent." | +0.24s |
| 63.880 → 64.080 | "…off of your plate." | +0.20s |
| 72.955 → 73.235 | "…entire team AI first." | +0.28s |
| 80.955 | "…more profitable." | **merged** — see below |

**Two boundaries need special handling:**

- **49.290** — the retake starts immediately after, so there is no floor to find
  and a naive forward-walk runs *into* it (level at +0.38s is -28 dBFS, full
  voice). The original boundary was already correct: "up." ends at 49.06 and
  49.08–49.60 is breath, not speech. Left alone. Any future automated pass must
  bound the search by the next keep-in, not by a fixed fallback.
- **80.955** — extending to the decay floor (81.135) + breath lands at 81.275,
  only 0.05s before the next keep-in. That micro-cut is pointless, so the two
  segments are **merged** and the natural pause plays: 0.62s between "profitable"
  and "There are only 200 seats". Longer than the other seams, but it's the real
  performance beat before the CTA. Easy to trim if it drags.

Cuts are audio-driven; because the camera is locked off, every cut is a jump cut on a static
frame. Two options, decide at assembly:
- **(a)** Cover each cut with a punch-in change (reference does this) — cleanest.
- **(b)** Cover with a B-roll/card takeover where one is already scheduled.
Most cuts here already fall on a card boundary, so (b) covers ~8 of 13 for free.

---

### ✅ Reframe / motion pass — `a1_reframed.mov`

| | |
|---|---|
| Output | `a1_reframed.mov` — **1080×1920** ProRes 422, 30fps, 74.60s, 1.1 GB |
| Preview | `a1_reframed_preview.mp4` — H.264, 46 MB |
| Method | single `zoompan` pass, generated piecewise zoom expression |
| Quality | verified 1:1 at the tightest zoom (1.55×): skin texture and individual hairs intact, no upscale softness |

Crop geometry is driven off two measured anchors on the source: eyes at
`y=1160`, face centre at `x=1060`. Every frame places the eyes **34% down the
crop** and centres the face horizontally, so the framing tracks consistently as
the zoom changes:

```
w = 2160/z          x = 1060 − w/2        (clamped to frame)
h = 3840/z          y = 1160 − 0.34·h     (clamped to frame)
```

Only `z` is keyframed; `x`/`y` derive from it inside the filter expression.
Interpolation is smoothstep (`p²(3−2p)`); snap ease duration is per-snap.

**Track lives in `tools/`** — `crop_track.py` (the keyframes) and `gen_expr.py`
(emits the ffmpeg `zoompan` expression). Edit the track, re-run `gen_expr.py`,
re-render from `a1_cut.mov`. ~45s round trip; the cut pass does not need to
re-run.

**Zoom track** — alternates wide/tight across every cut so each jump reads as an
angle change:

| Seg | Out time | Beat | Zoom |
|---|---|---|---|
| 1 | 0.00–3.88 | hook | 1.34 → 1.42 |
| 2 | 3.88–8.91 | Cloudflare | 1.22 → 1.28 |
| 3 | 8.91–14.10 | Salesforce | 1.44 → 1.50 |
| 4 | 14.10–20.27 | Anthropic | 1.24 → 1.31 |
| 5 | 20.27–29.18 | all three / same moves | 1.46 → 1.54 |
| 6 | 29.18–38.13 | why you should be excited | 1.23 → 1.34 |
| 7 | 38.13–42.09 | Thursday masterclass | 1.52 → 1.58 |
| 8 | 42.09–48.14 | curriculum 01 | 1.30 → 1.37 |
| 9 | 48.14–53.50 | curriculum 02 | 1.24 → 1.30 |
| 10 | 53.50–59.30 | curriculum 03 | 1.42 → 1.48 |
| 11 | 59.30–74.56 | payoff → CTA | 1.26 → 1.34, **push 1.50** on "200 seats" (67.87) |

**Revision 2** (review notes):
- **Snap-zoom on "wake" removed.** It punched to 1.56 then hard-dropped to 1.22
  at the very next cut — too much movement in the first four seconds. Segment 1
  now just drifts 1.34 → 1.42 and the cut carries the change.
- **Head-turn at 0:48 fixed.** Segment 9 was starting at source `58.485`, which
  is mid-head-turn — he's looking down from 58.30 and doesn't come back up until
  58.69, so the cut landed on ~0.25s of him facing away, reading as a stutter.
  The whole window 58.485→58.88 is silent (true onset of "Then" is **58.88**),
  so the in-point moved to **58.72** at zero cost to the audio. Segment 9 is
  0.235s shorter; everything downstream shifts by the same amount.

**Revision 3** (review note): the **"200 seats" push ease cut from 0.45s →
0.22s**. At 0.45s it read as a glide rather than an emphasis. Now 1.31 → 1.50 in
0.22s, completing at 68.09 — landing on "200" (~68.00) and holding through
"seats" (~68.29) to the end.

**Lesson for later cuts:** an acoustically-correct seam can still be visually
wrong. Boundaries chosen from audio alone need a frame check on both sides —
head turns, blinks and glances-down don't show up in a waveform.

Max zoom 1.58× sits well inside the 2.0× lossless ceiling.

**Caption band — corrected.** Earlier notes said 54%, then ~48%. Both are wrong
for this framing: at 34% eye placement, 54% lands **on the jaw**. The clear band
is **62–65%** — across the mic body and chest, below the chin. Re-verify against
the reframed plate, not the original.

## 3. Graphics timeline

All times are **output** times in `a1_reframed.mov` (74.56s). Word timings for
cueing live in `tools/final_words.json` (294 words, regenerated against the final
cut).

| # | Out | Beat | Graphic | Accent |
|---|---|---|---|---|
| 01 | 0.00–3.88 | **Hook** — "…might be time to wake up." | Talking head only. Top chrome bar in from 0.4s. | — |
| 02 | 3.88–8.90 | **Proof 1** — Cloudflare | Full-frame stat card. Count-up → **1,100**, `roles cut · cloudflare`. TechCrunch article B-roll under it. | lava |
| 03 | 8.90–14.10 | **Proof 2** — Salesforce | Stat card, dual: **4,000** support roles + **30%** of the work. | lava |
| 04 | 14.10–20.27 | **Proof 3** — Anthropic | Stat card: **1** person. Biggest accent moment of the block. | lava |
| 05 | 20.27–29.18 | **Synthesis** — same two moves | Two-card reveal: `agents on the day-to-day` + `every team member AI-native`. | oceanic |
| 06 | 29.18–38.12 | **Turn** — available to you right now | Talking head. Single light card on "right now" (36.1). | rosegold |
| 07 | 38.12–42.09 | **Offer** — Thursday masterclass | Brand card: `FREE LIVE MASTERCLASS` + date badge. | burst |
| 08 | 42.09–48.13 | **Curriculum 01** — what agents are | Numbered card `01`. Index appears. | arctic |
| 09 | 48.13–53.49 | **Curriculum 02** — build your first agent | Numbered card `02` + agntdata UI capture. | arctic |
| 10 | 53.49–59.30 | **Curriculum 03** — team AI-first | Numbered card `03`. Index completes. | arctic |
| 11 | 59.30–67.80 | **Payoff** — you'll leave knowing… | Talking head, index holds in the rail. | arctic |
| 12 | 67.80–74.56 | **Scarcity + CTA** — 200 seats | End-card lockup: `200 SEATS`, date, white `Save your seat` pill. Lands on the 1.50× push. | burst |

**Accent rationing.** Five accents across the video, switching on **section**
change, not per card. The three proof cards share `lava` because they are one
section ("the stakes"), which also gives that block a single identity and makes
the switch to `oceanic` at the synthesis land harder. Mirrors the accent map on
`/masterclass` (`#mc-stakes` = lava, `#mc-final` = burst).

**Deltas from the reference:**
- No cold-open pattern-interrupt (ref used a clip of a different person). Option:
  open on the TechCrunch headline as a ~1.2s chyron before beat 01. Cheap, and it
  front-loads the tension. **Needs the screenshot on disk.**
- No testimonials (ref had three). We don't have them; the three company proof
  points carry that load instead.

---

## 4. Look — superagnt_ v2

Full spec: `docs/04_BRAND.md`.
Token layer: `comps/tokens.css` · reference stills: `docs/look/`.

> **The coral look is retired.** `DESIGN_CONTRACT.md` bans coral from the
> marketing palette. Near-black is `#04050C`, not the old warm `#0A0808`. No
> corner brackets, no glow, no scan-line glitch.

- Cards: `#151619` fill + **one** `#26282B` hairline + `rounded-lg`. Flat.
- Faint hairline grid behind full-frame cards, ~90px pitch, 0.55 opacity.
- **Primary CTA stays white** (`#FFFFFF` / `#04050C` text) — never the accent.
- JetBrains Mono for labels, eyebrows, numerals, CTAs; IBM Plex Sans for body
  and captions. Weights run light — numerals 300 with `tabular-nums`.
- Eyebrow format `01 // section name`, index in accent.

### ✅ Captions — `comps/captions.html`, data from `tools/build_captions.py`

**Style: `accent`.** IBM Plex Sans **600, 62px**, white, soft drop shadow, with
numerals and a short keyword list (`AI`, `agents`, `masterclass`, `Thursday`,
`free`, `live`, `now`, `200`, `seats`) in the **live section accent** — so
captions inherit lava through the proof block, oceanic at the synthesis,
rosegold on the turn, arctic through the curriculum.

- **78 chunks**, 2–4 words, hard cap 26 chars so it never wraps to two lines.
  Verified: the longest chunk fits on one line even at the 78px `bold` weight.
- Breaks forced at any pause > 0.28s, so a chunk never straddles a sentence.
- Each caption holds until the next begins (max +0.30s) — no flicker between.
- **Two positions.** Over the presenter: **top 1195px (≈62%)** — across the mic
  body and chest, below the chin. (Earlier notes said 54% then 48%; both land on
  the jaw at this framing.) Over a full-frame card: **top 1500px**.
- **Captions run over the cards too**, they just drop. 1500 is not arbitrary —
  it is the only row that clears all three card types:

  | Card | Content ends |
  |---|---|
  | article panels (deepest: anthropic) | y 1427 |
  | offer card | y 1245 |
  | end card | y **1857** — but has a clear band **1392–1841** between its seat meter and the "link below" footer |

  Anything lower collides with the end card's footer; anything higher collides
  with the anthropic tweet panel.
- Accent boundaries match the **card** accents exactly, so a caption over the
  offer/end cards picks up burst rather than the neighbouring beat's colour.
- Rendered as **six segments** — A/B/C over the presenter (1195), D/E/F over the
  cards (1500). Adding D/E/F did not invalidate A/B/C: their position and accent
  are unchanged, so only the 931 new frames needed rendering.

**Captions and lower-thirds coexist** — reviewed and accepted. At 23.5s and
through the curriculum they stack (caption at 1195, card at 1345). The bottom
chapter strip sits clear at 1790 and never conflicts.

**Whisper compound-word fix belongs BEFORE chunking, not after.** Whisper splits
hyphenated and punctuated compounds into separate tokens (`day` / `-to` / `-day`,
`4` / `,000`). Correcting the joined chunk text misses any pair a chunk boundary
happens to split — which is exactly what happened to `day-to-day`. Tokens
beginning with `-,.%'` are now merged into the preceding word first.

### Article reveal (beats 02–04)

**One config-driven comp** — `comps/article_reveal.html?a=<name>&t=<secs>`.
Each article is an entry in `CONFIGS`: image + dimensions, panel width, accent,
highlight rects, stat value, unit, source line. Adding a beat is a config entry,
not a new file.

| Config | Beat | Render | Status |
|---|---|---|---|
| `cloudflare` | 02, 5.02s | `renders/article_reveal_cloudflare.mp4` | ✅ |
| `salesforce` | 03, 5.19s | `renders/article_reveal_salesforce.mp4` | ✅ |
| `anthropic` | 04, 6.17s | `renders/article_reveal_anthropic.mp4` | ✅ |

**Anthropic is a tweet, not an article** — `bare: true` skips the whole newsprint
treatment (paper on a dark card just muddies it), keeps the postspark render's
own rounded card and alpha shadow, and switches the highlighter to
`mix-blend-mode: screen`. Multiply on a dark card goes black and disappears.

Its beat is 1.15s longer than the others, so `pushAt` moved 2.60 → 3.60: the
panel holds longer (a tweet has more to read) instead of the whole build
stretching. Every phase after the entrance keys off `pushAt`.

A count-up from 0 to 1 isn't a count-up, so `countUp: false` lands the numeral
with a scale instead.

Render: `python3 tools/render_comp.py comps/article_reveal.html <dur> <outdir> 30 5 "a=<name>"`

**Highlight rects are an array** — the Salesforce phrase "cut 4,000 customer
service jobs" wraps across two headline lines, so it takes two rects. The sweep
splits its 0.42s window proportional to each rect's width, so the marker crosses
the line break at constant speed rather than pausing.

| Phase | Time | What |
|---|---|---|
| Enter | 0.00–0.55 | Panel fades up, scale 0.90→1.0, y +60→0 |
| Rotation | 0.00–2.60 | **One** cubic-out curve, rotateY −18°→−2°, rotateX 8°→1.5° |
| Highlight | 1.20–1.62 | Accent band wipes L→R over the phrase, `mix-blend-mode: multiply` at 0.55 so the words stay readable |
| Push | 2.60–3.15 | Scale →1.42, rotate →0°, translated so the **highlighted phrase lands dead centre** |
| Veil | 3.05–3.45 | Panel dims to 7% behind a bg veil + 6px blur |
| Stat | 3.15–4.65 | Eyebrow, then numeral counts 0→1,100 with the colour ramping text→accent together |

### ⚠️ Two separate causes of the "card jumps on entrance" bug

Both were real; the second was the one that actually showed.

**1. Rotation gated behind the entrance.** First version drove rotation off a
`drift` phase starting at 0.40s, so the card flew in with rotation frozen at
−18°, came to a complete stop, then began rotating — two moves back to back.
Rotation now runs as a single cubic-out curve from t=0: fastest at the start so
it carries the fly-in, still moving at 0.8°/frame when the translate finishes.
Rule: **overlap phases so total motion never reaches zero mid-entrance.**

**2. Compositing-layer drop at `opacity: 1.0`** — the real culprit.
While opacity is below 1, Chrome composites the element into its own layer and
rasterises the 3D transform there. The instant opacity reaches *exactly* 1.0 it
drops the layer and rasterises directly, and the two paths land on different
pixels. Measured: the panel's right/bottom edges snapped **+20px / +36px in a
single frame** at t=0.567 — the exact frame `enter` hit 1.0 — while neighbouring
frames were moving 2–4px.

Fix: `will-change` on every element whose opacity animates to 1, which pins the
layer for the whole comp — `.panelwrap { will-change: opacity, transform }`,
`.panel { will-change: transform, filter }`, `.stat { will-change: opacity }`.
**This is correctness, not a perf hint. Do not strip it.**

Applies to any element that fades to full opacity over a transform. Elements
that top out below 1 (the veil at 0.93, the highlighter at 0.55) are unaffected.

After the fix the largest single-frame edge movement across the whole entrance
is **4px**.

**Diagnostic worth reusing:** measure the rendered panel's bounding box per
frame and diff consecutive frames. A layer snap is invisible in the easing math
— the numbers stay perfectly smooth — but shows immediately as a step in the
measured bbox. Renders are bit-identical for a given `t`, so any step is real,
not sampling noise.

### Newsprint treatment

The panel is styled as a newspaper clipping rather than a browser screenshot.
Strength is one dial — `?paper=` 0..1, default **0.85** — scaling five layers
together:

| Layer | At 0.85 |
|---|---|
| `img` filter | `sepia(.56) saturate(.26) contrast(1.13) brightness(1.06)` — kills the TechCrunch green links to ink |
| `.paper-tint` | `#E8DFC8` multiply @ 0.66 |
| `.grain` | feTurbulence `baseFrequency 0.55`, 260px tile, multiply @ 0.32 — coarse so it reads as fibre, not digital noise |
| `.halftone` | 3px radial dot screen, multiply @ 0.27 |
| `.paper-edge` | inset ink soak, ~130px @ 0.40 |

Plus square corners (2px) and an SVG-mask **torn bottom edge**, so it reads as a
clipping instead of a crop.

Check the grain at 1:1 — at fit-to-screen the fibre and halftone resample away
and every strength looks identical.

**Scope note:** the treatment is paper/ink/texture only. The screenshot itself
is untouched — masthead, byline, date and wording all remain the real TechCrunch
article. Restyling the body into serif columns would mean depicting a printed
edition that doesn't exist, so the type and layout stay as published.

**Highlight box is measured, not eyeballed.** Column-ink analysis on
`cloudflare_article.png` puts the phrase "which equates to 1,100 people," at
x 701–1218, line band y 532–566 → `left 41.24% / width 30.41% /
top 35.93% / height 3.14%`. Re-measure per article; a 2% guess reads as visibly
off-register.

The push translate must be the **negative** of the highlight's offset from panel
centre, scaled. Getting the sign wrong sends the panel off-frame instead of
centring the phrase.

### Overlays (beats 05, 06, 08–11) — `comps/overlays.html`

**Not every beat is a takeover.** Beats 02–04 are full-frame for 16.4s straight;
making 05–11 full-frame too would bury the presenter for most of a talking-head
ad. These beats overlay him instead, so he stays on screen while the graphics
carry structure.

Rendered as a **single alpha track** against absolute output time (`ALPHA=1`
env → `--default-background-color=00000000`), composited over
`a1_reframed.mov`. One file holds every overlay event, so timing is authored
against the same clock as the beat sheet.

| Event | Out | Kind | Accent |
|---|---|---|---|
| Agents on the day-to-day | 23.40–27.00 | lower-third | oceanic |
| Every team member AI-native | 27.10–29.10 | lower-third | oceanic |
| same technology · available now | 35.90–38.05 | chip | rosegold |
| 01 What agents actually are | 42.30–47.60 | lower-third | arctic |
| 02 Build your first agent | 48.30–53.00 | lower-third | arctic |
| 03 Make your team AI-first | 53.70–58.90 | lower-third | arctic |
| curriculum index | 42.10–67.40 | **bottom strip** | arctic |

Layout budget at 1080×1920 — worked out so nothing collides:

```
0–8%     top chrome
15–50%   face
62–65%   burned-in captions
70–86%   lower-third cards
93–97%   curriculum strip (bottom)
```

**The index moved from a right rail to a bottom strip.** As a vertical rail it
crowded the face and fought the framing. Along the bottom it reads as chapter
progress and clears the lower-thirds (which end ~1650). Labels had to shorten —
"build your first agent" wrapped to two lines in the strip, so the rows are
`spot the work / build an agent / team ai-first` with `white-space: nowrap`.

**It needs its own surface.** Bare mono text on the beige wall was unreadable.
Flat `rgba(21,22,25,0.90)` card with a hairline — not a glow, which the
contract bans.

### Full-frame cards (beats 07, 12) — `comps/cards.html?c=offer|end`

Opaque takeovers. Staggered 60ms entrance, `will-change` pinned on every
animated element (see the layer-drop note above). End card runs the seat meter
1.30–2.40s.

**Card copy asserts only what's verifiable.** It reads `Thursday · 1:00 PM ET`
with no date — `constants.ts` still says June 25, which is stale — and
`200 SEATS · FILLING FAST` rather than a remaining count, which would be a
number we can't stand behind. Both match the VO exactly.

### Animation

One easing token `cubic-bezier(0.16, 1, 0.3, 1)`, 60ms stagger. Calm, not punchy.

- Card entrance: fade up, y +16→0, ~400ms. Eyebrow → numeral → body at +60ms each.
- Count-ups: cubic ease-out ~1700ms, ramping **value and colour together**
  (text → accent) so the number arrives lit.
- Index rows light one at a time on their cue word.
- Exit: 260ms fade for alpha cards; full-frame covers hard-cut at their edge.
- No glitch flicker, no breathing glow, no bracket snap.

### ✅ Audio — `audio/a1_master.wav` → `a1_master.mov`

**Master: -14.4 LUFS, -1.0 dBTP, 48 kHz, 77.86s.**

**The VO was 25 dB under target** — -39.3 LUFS integrated, -16.8 dBTP. A flat
gain to reach -14 clipped (+0.1 dBTP) and lifted the -72 dBFS room tone to
audible hiss. Conditioning chain, applied *before* anything else:
`highpass 80Hz → afftdn nr=14 → acompressor 2.5:1 @ -26dB → +18dB → limiter`.
Result -21.8 LUFS / -3.9 dBTP / LRA 4.1 — headroom left so the final loudnorm
does the lift instead of double-limiting.

**Bed:** *Out There* (99 bpm). Picked by measurement, not vibe — LRA 4.0 and
only 22% of its energy in the 200Hz–4kHz VO band, so it needs the least ducking.
Sidechain-compressed against the VO at 8:1.

**SFX bus:** 18 cues, built by `tools/build_sfx.py`. Summed in **Python, not
`amix`** — `amix normalize=0` still averages (~-6dB) on this machine, so bus
level would depend on cue count.

| Cue | Sample | Times | Level |
|---|---|---|---|
| **paper** (article/tweet takeover) | Paper, Friction, Envelope, Slide | 3.55 · 8.58 · 13.78 | -13 dB |
| **whoosh** (brand card takeover) | Designed, Whoosh, Soft Airy | 37.85 · 67.80 | -18 / -16 dB |
| sweep (highlighter) | Marker Writing, Drag | 4.75 · 9.78 · 15.48 | -22 dB |
| impact (stat landing) | Designed, Boom, Low Hit | 8.20 · 13.23 · 19.43 · 68.20 | -14 dB |
| **confirm** (lower-third / chip) | UI Beep, Notification, Confirm | 23.40 · 27.10 · 35.90 · 42.30 · 48.30 · 53.70 | -18 dB |

**The takeover cue is split, not replaced.** Paper friction belongs with the
newsprint clippings; the offer and end cards aren't clippings, so paper there
would read as a mismatch. Those keep a whoosh.

The lower-third cue was originally -26 dB and simply inaudible under the bed.
Now -18 dB.

#### Three traps hit here

1. **Licensed SFX download at 96 kHz** while the bed and timeline are 48 kHz.
   `build_sfx.py` resamples on decode, so everything is at timeline rate
   *before* the sum — never after a combine.
2. **The VO feeds two consumers** (sidechain key + merge). Without an explicit
   `asplit` the branches desync and the graph ends **0.2s early**, silently
   truncating the end of the CTA.
   **Length has to be pinned in its own pass.** Chaining `apad` onto the
   loudnorm filter chain does *not* work — loudnorm's trim happens downstream of
   the pad, so the padding is applied and then cut off again. It took three
   attempts to land this: the master must be re-read from disk and padded as a
   separate ffmpeg invocation. Loudnorm trims a content-dependent 0–160ms, so
   this varies with every bed and SFX change — always verify against picture.
3. **Downloads need the paid account.** A personal-tier token searches fine but
   returns `FORBIDDEN` on every download — music *and* SFX. Point
   `tools/es_mcp.py` at a token from an entitled account (`ES_TOKEN_FILE`).

Per house rule: **loudnorm last, forced to 48 kHz**, two-pass (measure → apply).

---

## 5. Assets

**All three proof sources are now on disk** (`ads/a1/assets/`):

| File | What |
|---|---|
| `cloudflare_article.png` | 1700×1464. TechCrunch header + article body, browser chrome and sidebar ad removed (header and body cropped separately and stacked to drop the image-credits strip). Contains the "…equates to **1,100 people**…" sentence. **Panel source for beat 02.** |
| `rec_0104.mov` / `rec_0105.mov` | 2378×1822, 120fps, 12.8s / 7.8s. Cloudflare article with the phrase manually selected. Frame 0 of `rec_0104` is clean (pre-selection) — that's where `cloudflare_article.png` comes from. |
| `rec_0109.mov` | 2626×1322, 120fps, 4.8s. Fortune Salesforce article — headline *"…has cut 4,000 customer service jobs as AI steps in: 'I need less heads'"*. **Panel source for beat 03.** |
| `salesforce_hero.png` | Still pulled from `rec_0109` frame 0. |
| `anthropic_tweet.png` | Ole Lehmann tweet (postspark render), already carries a blue highlight on "As a non-technical team of one". **Panel source for beat 04.** |
| `techcrunch_highlight_screenrec.mov` | Original 6.4s Cloudflare capture (superseded by `rec_0104`, kept). |

The two hero screenshots pasted in chat were never written to disk — but the
screen recordings contain the same pages, so nothing is blocked. Company logos
are no longer needed either: each card shows the actual publication.

**Still open:**
- [ ] **Masterclass date/time.** `masterclass/constants.ts` still reads
      *Thursday, June 25 · 1:00 PM ET* — stale. End card can't be finalised without it.
- [ ] agntdata product UI capture for beat 09
- [ ] Music bed + 4–6 SFX. **The Epidemic Sound MCP is disconnected this session**
      — needs reconnecting before the audio pass.

---

## 6. ✅ Claims — resolved

Earlier note flagged the three company claims as unverified. Both sources now check out:

- **Cloudflare** — TechCrunch, Julie Bort, 8 May 2026: *"Cloudflare says AI made
  1,100 jobs obsolete, even as revenue hit a record high."* Confirms the figure
  and the "record quarter" framing. **Card reads 1,100, not "over 1,000".**
- **Salesforce / Anthropic** — `masterclass/constants.ts` `MASTERCLASS_STAKES_PROOF`
  carries vetted, citable phrasing for all three under an explicit honesty
  guardrail. Use that wording on the cards.

Two deltas the cards must respect: Salesforce is specifically **support roles**,
and the vetted copy does **not** claim Anthropic's "10 months" — the VO says it,
so the card should show `1 person` only and let the voiceover carry the duration.

---

## 7. Build order

1. ~~Cut pass~~ → `a1_cut.mov` ✅
2. ~~Reframe/motion pass~~ → `a1_reframed.mov` ✅
3. ~~Graphics — 3 article reveals, overlay track, 2 full-frame cards~~ ✅
4. ~~Composite~~ → `a1_assembly.mov` ✅ (`tools/assemble.sh`)
5. ~~Caption pass~~ ✅ — 78 chunks, accent style, three alpha segments
6. ~~Audio~~ ✅ — `audio/a1_master.wav`
7. **QA** — sync drift, caption collisions, CTA safe-area

### Deliverable

`a1_master.mov` — 1080×1920 ProRes 422, 30fps, **77.90s**, PCM s24 @ 48kHz,
**-14.6 LUFS / -1.0 dBTP**. Preview: `renders/a1_master_preview.mp4`.

Rebuild from scratch:
```
python3 tools/build_captions.py     # chunks + text fixes
python3 tools/build_sfx.py          # SFX bus
bash    tools/mix_audio.sh audio/bed_opt3.wav audio/a1_master.wav
bash    tools/assemble.sh           # picture
ffmpeg -i a1_assembly.mov -i audio/a1_master.wav -map 0:v -map 1:a \
       -c:v copy -c:a pcm_s24le -ar 48000 a1_master.mov
```
Comps re-render with `tools/render_comp.py` (see the `.rendering` sentinel note —
never wait on frame count).

### Assembly

`tools/assemble.sh` — one filter graph, one encode, no intermediate
generations. Base plate + 5 opaque card takeovers + 3 alpha overlay segments,
each gated with `overlay=enable='between(t,a,b)'` and time-shifted via
`setpts=PTS-STARTPTS+<offset>/TB`.

**`eof_action=repeat`, never `pass`.** The card renders land a few frames
shorter than their enable windows (151 frames = 5.033s against a 5.030s
window, etc). With `pass` the overlay runs out and the presenter shows through
for a single frame *between* two cards — a visible flash at 8.88s. `repeat`
holds the last frame until the window closes.

**Cards start before their beat, not on it.** A takeover that begins exactly at
a jump cut *is* the cut. Starting it early means the card is already on screen
when the cut lands, so the cut hides underneath:

| Card | Starts | Covers cut at | Runs to |
|---|---|---|---|
| cloudflare | 3.550 | 3.875 | 8.583 |
| salesforce | 8.583 | 8.905 | 13.783 |
| anthropic | 13.783 | 14.095 | 20.265 (holds 0.32s) |
| offer | 37.850 | 38.125 | 42.090 (holds 0.27s) |
| end | 67.800 | — | **77.800 (holds 10s)** |

**The end card holds to the end of the file — it never returns to the
presenter.** Its gate is `enable='gte(t,67.800)'` (not a `between`), so there is
no upper bound to fall through. The 10s hold runs past the plate's 74.56s, so
`tpad=stop_mode=clone` extends the video and `apad` adds matching silence; the
card covers all of it. Final duration **77.90s**.

The proof cards now run back-to-back off their own natural lengths rather than
the beat grid, so the presenter never reappears between them. Each start lands
in the breath before the next line, so nothing clips mid-word.

Output `a1_assembly.mov` — 1080×1920 ProRes 422, 74.60s, 921 MB.
Preview `renders/a1_assembly_preview.mp4`.

**Render cost note:** each frame is an isolated headless-Chrome screenshot
(~3.2s). At `jobs=10` that drops to ~0.65s/frame wall — worth using; `jobs=5`
is roughly half the speed. The overlay track alone is 1030 frames across three
segments. Segments exist so a tweak to one beat doesn't re-render the rest.

**⚠️ Never wait on frame COUNT when re-rendering into a populated directory.**
The count is already satisfied by the previous run's frames, so the wait returns
instantly and you assemble a mix of old and new. This actually shipped once —
an assembly built at 15:49 used frames that were still being written until
16:02, so the back half of the curriculum span carried the old right-rail
layout while the front half had the new bottom strip.

`render_comp.py` now writes a `.rendering` sentinel into the output directory at
start and removes it on completion. Wait on **its absence**, not on a file
count:

```bash
until [ ! -f /tmp/ar/ovC/.rendering ]; do sleep 5; done
```

**Working files** (`tools/`): `crop_track.py`, `gen_expr.py`, `final_words.json`,
`final_audio.json`. Kept in-project — the session scratchpad gets wiped.
