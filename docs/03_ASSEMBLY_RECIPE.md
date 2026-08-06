# Assembly recipe — how graphics become timeline items

Read with `02_MOTION_GRAMMAR.md` (what to make) and `00_PIPELINE.md` (the
stages). Nothing here modifies `tools/assemble.py` — **the frames directory is
the interface.**

## The one contract

`tools/assemble.py` composites every `ad.json` timeline item from

```
renders/frames/<kind><timeline-index>/f%04d.png
```

at the ad's fps. It does not care how those PNGs got there. That is the whole
extension point: anything that can write a numbered PNG sequence is a valid
producer.

Three producers, in order of how often you will use them:

**1 · Comps** — the HTML/CSS animations in `comps/` (shared library) and
`ads/<name>/comps/` (per-ad). Rendered by:

```bash
python3 tools/render_comp.py <comp.html> <dur> renders/frames/<kind><i> 30 5 "cfg=<key>&accent=<hue>" [t0]
```

`ALPHA=1` in the environment for overlay-kind items. This is how you make
essentially every graphic in the ad.

**2 · Your own footage** — a screen recording, a phone capture, an export from
anything. Trim and fit it to 1080×1920 with ffmpeg:

```bash
# full-bleed punch-in from a landscape screen recording
ffmpeg -y -v error -ss <in> -i assets/screen.mov -t <dur> -r 30 \
  -vf "crop=1120:1800:880:0,scale=1080:1736,pad=1080:1920:0:92:0x04050C" \
  -start_number 0 renders/frames/card<i>/f%04d.png
```

Two rules that cost real time to learn:

- **Reading content must end by y≈1460** in the final 1080×1920 frame. Captions
  burn at y=1500 whenever a card is on screen, so anything below that band is
  covered. Keep only low-information chrome down there.
- **No page padding / no letterbox bars.** A 12px page padding shows up as
  near-black bands the moment an ad snap-zooms toward a frame edge.

**3 · Alpha footage** — a capture with transparency (a phone frame, a floating
panel). The frames already carry alpha: copy them straight into an `overlay`
item, no `ALPHA=1` needed since you are not re-rendering them.

To place footage *inside* a comp's frame (a device tile, a split-panel slot):
scale your crop to the comp's exported `FOOTAGE_RECT` (each comp header lists
one), pad-position it onto a transparent canvas
(`pad=…:color=0x00000000`), and put the **footage item BEFORE the comp item** in
timeline order — composite order is `card` → `overlay` → `caption` by kind, so
the footage goes in as a `card` and the tile chrome as an `overlay` above it.

## Timeline item shape

```json
{ "kind": "card", "comp": "stat_math", "at": 12.13, "until": 25.58, "dur": 13.45 }
```

| Field | Meaning |
|---|---|
| `kind` | `card` (opaque takeover) · `overlay` (alpha, over the presenter) · `caption` |
| `at` | when it appears, in OUTPUT time |
| `until` | when it stops — `null` holds to the end of the ad |
| `dur` | how many frames to render (`dur × fps`) |
| `comp` | documentation only; `fill_frames.sh` holds the real render args |

**APPEND items, never insert.** `assemble.py` derives the frames directory from
the timeline INDEX, so inserting an entry ahead of an existing one renames the
directory every later item looks for — silently, since a stale directory full of
the previous item's frames is a perfectly valid PNG sequence. Composite order is
set by `kind`, not by index, so appending never reorders layers (trap #42).

## Item budget

`assemble.py` has no cap, but every item is another ffmpeg input. Keep a timeline
at **≤ 22 items** (a1 shipped 14). Merge adjacent chips that share a VO window
into one render rather than adding items.

## Placement rules

- **`at` lands 2–4 frames EARLY** relative to the VO word — the card covers its
  own cut (trap #10). Word times come from `tools/cut_words.json` (whisper on the
  cut, not the source).
- **`until` must be ≥ the comp's resolve time.** Every comp header documents when
  its beats settle. Never window a count-up mid-roll.
- **Every comp render gets `accent=<the ad's proof accent>`**, except footage
  (which keeps its own colours) and any deliberate warning beat.
- **The `accents` list in `ad.json` switches at card boundaries** so captions
  inherit the card's colour. Entries are `[UNTIL, hue]` — the time each hue stops
  applying, not where it starts (trap #38).
- **SFX cue times come from the item's `at`** (or from the exact frame of an
  in-footage beat), never from eyeballing the video:

| Sample | Where | Level |
|---|---|---|
| impact | card lands | −14 … −17 dB |
| whoosh | hairline sweep, full-frame enter | −16 … −18 dB |
| tick | chip lands | −18 dB |
| sweep | draw-ons | −22 dB |
| paper | article/newsprint reveals only | −13 dB |

## fill_frames.sh

One block per timeline index, each block `rm -rf`ing **only its own** frames
directory. That makes the whole graphics pass idempotent and lets you re-render a
single card without spending twenty minutes on the other nineteen.

Keep it in sync with `ad.json` by hand — the index in the directory name is the
contract. `examples/a4/fill_frames.sh` is a real, shipped one.

## Two clocks, and mixing them up is silent

| Comp | Clock | `t0` argument |
|---|---|---|
| `comps/cards.html`, `comps/article_reveal.html`, everything in `comps/` (shared) | relative to the item's own start | `0` (or omit) |
| `comps/overlays.html`, `comps/_captions_built.html` | absolute OUTPUT time | the item's `at` |

Get this wrong on an overlay and you render the right comp with the wrong events
on screen — no error, and it looks like a design problem rather than an argument
problem.
