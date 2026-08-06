# The comps — what exists, and how to make more

A comp is a single self-contained HTML file that renders one graphic. It takes
`?t=<seconds>` and returns the frame at that time. That is the entire interface.

Two locations:

- **`comps/`** — the shared library. Used by every ad. Copied nowhere; ads
  reference it as `../../comps/<name>.html` from inside `ads/<name>/`.
- **`ads/<name>/comps/`** — the per-ad set (`cards`, `overlays`, `captions`,
  `article_reveal`), copied fresh by `new_ad.sh`. These carry ad-specific copy,
  so they are per-ad on purpose: editing one can never change an ad you shipped.

---

## Shared library (`comps/`)

Every one is deterministic, documents its own timeline in a header comment, and
takes `accent=<hue>`. Read the header before using one — it lists the exact
config keys, the beat times, and when the animation *settles* (which is the
minimum you may set `until` to).

| Comp | The beat | Kind |
|---|---|---|
| `task_list.html` | busy-work tasks type in as chips, then get struck through / flagged one by one | full-frame (or `bg=0` for alpha) |
| `stat_math.html` | count-up arithmetic — operand → operand → result, result lands hard | full-frame |
| `vs_split.html` | two-column contrast; left dims, right lights on the accent | full-frame |
| `step_strip.html` | horizontal 3–4 step strip where one step is flagged as the wall | full-frame |
| `gate_test.html` | three qualifying questions, each answered ✓ in sequence, then a verdict slam | full-frame |
| `pipeline.html` | SALE ✓ → dark middle → DELIVERY ✓, with a camera push into the middle | full-frame |
| `cards_v2.html` | the full-frame card family — giant numerals, rule cards, thesis splits | full-frame |
| `chart_rpe.html` | two-line chart where one line breaks flat and the other forks up | full-frame |
| `mech_hours.html` | hour-blocks routing into two terminals — a mechanism diagram | full-frame |
| `chatbox.html` | a question types in, a generic answer lands, then nothing happens | alpha overlay |
| `chips.html` | parameterised emphasis chip / eyebrow — five styles | alpha overlay |
| `agent_grid.html` | device-tile grid with transparent slots for footage underneath | alpha overlay |

`chips.html` is the workhorse: `style=eyebrow|strike|moon|glyph_clock|stat`,
`text=<url-encoded>`, `accent=`, `y=`. Most emphasis moments are a chip, not a
new comp.

### Configs

Each comp carries named `cfg=` presets holding the copy and beat times for a
specific ad — `stat_math.html` ships `a4_cost`, `a3_antihype`, `a5_ladder`,
`a7_perhead`. **Adding your own is the normal way to use this library**: copy the
nearest config in the file's `CFG` table, change the strings, keep the structure.

Beat *times* are query params (`m2=`, `late=`, `step=`, `draw=`, `q=`), so
re-timing a comp to your voiceover never means editing the file.

---

## Per-ad comps (`template/comps/`, copied into each ad)

| Comp | What it does |
|---|---|
| `cards.html` | full-frame offer card and end card (`?c=offer\|end`) — the spine of every ad |
| `overlays.html` | the alpha track: numbered lower-thirds, chapter rail, chips. **Authored in ABSOLUTE output time.** |
| `captions.html` | the burned-in caption track. `captions.py` inlines the chunks into `_captions_built.html`; never edit the built file |
| `article_reveal.html` | newsprint panel + highlighter sweep + push into a stat — for article/tweet screenshot reveals |

`article_reveal.html` is the only comp that needs an outside asset: put your
screenshot in the ad's `assets/` directory and add a config block naming it
(`img: '../assets/<file>.png'` plus its pixel dimensions). Without one it renders
the panel and treatment around an empty slot — no error, so check a frame.

---

## Writing a new comp

Copy the nearest existing one. The rules that matter:

**1 · Every animated value is a pure function of `t`.** Read `t` from the query
string, compute positions from it, write them into inline styles. No CSS
`animation`, no `transition`, no `requestAnimationFrame`, no `Date.now()`, no
`Math.random()`. Each frame is a separate browser process; anything stateful
renders differently every run.

```js
const t = parseFloat(new URLSearchParams(location.search).get("t") || 0);
const ease = x => 1 - Math.pow(1 - Math.min(Math.max(x, 0), 1), 3);
const p = ease((t - 0.30) / 0.42);              // a beat starting at 0.30, 420ms
el.style.opacity = p;
el.style.transform = `translateY(${(1 - p) * 24}px)`;
```

**2 · Clamp every curve, and hold forever.** Comps have no exit — the pipeline
cuts them. A curve that keeps going past its settle time will drift for as long
as the item is on screen.

**3 · `will-change` on every element whose opacity animates to exactly 1.0.**
This is correctness, not a perf hint. Below 1, Chrome composites the element in
its own layer and rasterises its 3D transform there; at *exactly* 1.0 it drops
the layer and rasterises directly — landing on different pixels. One comp jumped
+20px right / +36px down in the single frame where opacity reached 1 (trap #6).
Do not strip it.

**4 · Take colour from tokens.** `var(--accent)`, set from `?accent=` via the
nine `--accent-*` tokens. No literal hex.

**5 · Document the timeline in the file header** — beat start times, when the
comp settles, a suggested render duration, and any `FOOTAGE_RECT`. The person
wiring `until=` in six weeks reads that header, not the code.

**6 · Overlay comps must clear both `html` and `body` backgrounds.** `tokens.css`
paints both; an alpha render that leaves either painted composites a full-frame
near-black rectangle over your footage.

## Checking a comp before you commit 700 frames to it

```bash
# render four keyframes: entrance, mid, settle, hold
for T in 0.0 1.2 3.4 6.0; do
  python3 template/tools/render_comp.py comps/stat_math.html 0.034 /tmp/kf_$T 30 1 "cfg=a4_cost&accent=lava" $T
done
```

Look at them. A full render of one card is ~400 frames; the caption track for one
ad is a few thousand. Every silent failure in `01_TRAPS.md` that reached a
finished master would have been caught by looking at one frame first.
