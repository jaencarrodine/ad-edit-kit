# The pipeline — nine stages

Turns a raw vertical talking-head recording into a finished paid-social master.
Built from one ad (a1) and hardened across ten (a1–a10, five review rounds).

**Read `01_TRAPS.md` before starting and again before shipping.** Almost every
failure mode in this pipeline is silent — the output looks plausible and is
wrong. That file is the single most valuable thing in this kit.

## Setup

```bash
./check_env.sh          # once
./new_ad.sh myad /path/to/raw.mov
cd ads/myad
```

Then edit `ad.json`. **Nothing else holds per-ad constants** — if you find
yourself editing a tool or a comp because a timing is wrong, that value belongs
in the config.

## The one habit that matters

**Verify by measuring the rendered file, not by reading the config.** Nearly
every defect here is silent and plausible-looking, and almost all of them were
found by measuring an output and comparing it to what the settings claimed. The
intended seam gap was 0.26s; the delivered gaps were 0.30–0.74s, hiding five
separate causes. A doubled phrase survived three review passes because whisper
concealed it in both directions. An anchor detector was confidently wrong three
different ways.

When a reviewer says something feels off, do not guess at a fix — measure the
thing they are describing and let the number tell you which cause it is.

---

## 1 · Transcribe & measure

```bash
ffmpeg -i <name>_source.mov -vn -ac 1 -ar 16000 audio/src.wav
uvx --from openai-whisper whisper audio/src.wav --model small --language en \
    --word_timestamps True --output_format json --output_dir tools/
python3 -c "import json;d=json.load(open('tools/src.json'));\
json.dump([w for s in d['segments'] for w in s.get('words',[])],open('tools/words.json','w'))"
```

Measure and write into `ad.json`:

- **VO loudness** — `ffmpeg -i audio/src.wav -af loudnorm=print_format=summary -f null -`.
  Drives the whole audio plan, and it is **per ad**: across a2–a10 it spanned
  12 dB (−29.7 to −41.3 LUFS). A denoise-before-gain chain suits the quiet end
  only; copied onto a hot take it over-denoises. Never share one `audio.vo`
  block between ads.
- **eye_y / face_x** — per speaker, per setup, measured in stage 4 once the cut
  exists. Never copy between ads: a2–a10 were not one setup — three were
  recorded wearing headphones, on a different wall, with the chair back in frame.

## 2 · Clean the rough cut → `cut.keeps`

**This is the stage that decides whether the ad feels tight.** A raw take carries
three separate problems and they need separate treatment:

```bash
python3 tools/find_seams.py audio/src.wav tools/words.json [--drop A:B ...]
```

| Problem | How it's found |
|---|---|
| **Dead air** between sentences | gaps > 0.35s, boundary at the true decay floor + breath |
| **Retakes / false starts** | repeated word-stems — the speaker begins, stops, restarts with the same opening |
| **Content to drop** | `--drop 63.88:67.43` — a line the client cuts, a tangent |

The tool prints a ready-to-paste `keeps` array, flags every retake it found,
shows how each `--drop` snapped to the nearest acoustic edge, and reports the
micro-cuts it skipped.

`--keep <t>` **rejects** a flagged retake. Roughly half of them are rhetoric, not
false starts — *"The money isn't even the real cost. **The real cost** is…"* and
*"Has your **personal** output tripled… Has your **team's** output tripled…"*
both trip the matcher, and cutting either destroys the line. Read every flag in
context (`python3 tools/wordgaps.py <t0> <t1>`) before trusting it.

**The matcher only sees exact 3-word stem repeats within 14 words.** It misses
reworded retakes entirely, and whisper hides them further (traps #22, #23).

**Treat the output as a starting point, not a final cut.** a1 took three review
rounds; a2–a10 took five. Do not skip the review — but review by MEASURING.

## 3 · Cut → `<name>_cut.mov`

```bash
python3 tools/cut.py
python3 tools/check_seams.py    # level at every seam, in the OUTPUT
python3 tools/gaps.py           # silence around every seam, in the OUTPUT
python3 tools/starts.py         # what each segment OPENS on
python3 tools/motion.py         # body movement the audio cannot see
```

**All four gates must pass before stage 4.** They exist because the parameters
that build a cut describe intent, not result.

| Gate | Target | Catches |
|---|---|---|
| `check_seams` | every seam below −55 dBFS | clipped word tails |
| `gaps` | median ~0.20s, none over 0.30s | slack pacing, buried silence |
| `starts` | zero fragments | throat clears, stray syllables, opening on removed speech |
| `motion` | no spike at a boundary | reaching for the laptop on screen |

Then **frame-check both sides of every seam** (trap #4) — a contact sheet of the
frame either side of each cut. Waveforms cannot see blinks or head turns.

Re-transcribe the cut, because captions live on the cut's timeline:

```bash
ffmpeg -i <name>_cut.mov -vn -ac 1 -ar 16000 audio/cut.wav
uvx --from openai-whisper whisper audio/cut.wav --model small --language en \
    --word_timestamps True --output_format json --output_dir tools/
python3 -c "import json;d=json.load(open('tools/cut.json'));\
json.dump([w for s in d['segments'] for w in s.get('words',[])],open('tools/cut_words.json','w'))"
```

## 4 · Reframe → `<name>_reframed.mov`

```bash
python3 tools/anchor.py        # measure eye_y / face_x -> ad.json, THEN VERIFY IT
python3 tools/seam_jump.py     # how much the subject moves across each cut
python3 tools/reframe_plan.py  # build reframe.segments
python3 tools/reframe.py       # render   (--trace prints the curve)
```

**Cut between static sizes. Do not drift.** This is the part most likely to be
got wrong, so it is worth being blunt about it.

a1's segments drift +0.06 over 4–9 seconds — about 1% of zoom per second, below
the threshold of noticing. **Do not copy those numbers and assume the result is
right.** Copying them produces near-static shots with a step at each cut, and
reviewers call it repetitive. a1 survives it because cards, captions and music
carry the energy on top; the plate was never meant to be watched bare.

Putting *more* movement on every segment is the wrong correction and reads worse
— a continuous push/pull is a filter applied to footage, not an edit. The note it
earns is "too much zoom in zoom out repeatedly."

What actually works on a locked-off single angle:

- **Shots are static** (`z0 == z1`). The frame holds, like a camera on sticks.
- **The energy is the size change at the cut.** Four discrete sizes — 1.12 wide /
  1.30 medium / 1.48 close / 1.66 tight — and neighbours differ by **at least two
  steps**, so every jump cut lands as a real change of shot. That is what sells a
  jump cut as a second angle.
- **Long shots get a hard cut inside them.** Holding one size for 12s is dead air
  and there is no B-camera — so change size *instantaneously* (a snap with
  `dur=0.03`) on a word. It reads as a cut, not a zoom.
- **Movement is rationed** — two slow pushes in the whole ad, both earned: one
  building through the last beat before the offer, one on the close.
- **Never ping-pong.** Forcing "jump two steps from the last size" alternates
  between the same pair, which is the same metronome in a new costume.
  `reframe_plan.py` scores every size — must differ from the previous shot,
  penalised if used recently, pulled toward what the beat needs.

**Prioritise hiding the exposed cuts.** `seam_jump.py` measures how far the
subject moves across each seam. Where that jump is large the cut is visible, and
the fix is the *largest available size change*. Seams that stay exposed are the
first candidates for a card on top in stage 5; the list is in
`tools/seam_jumps.json`.

Sizes also follow content: widest through the curriculum, where lower-thirds and
the chapter rail need room; tightest on the CTA.

Keep peak zoom under 2.0× (traps #6–8) — on a 4K vertical source (2160×3840) a
crop to 1080×1920 at up to 2.0× is lossless, which is what replaces B-roll.
Verify the anchors visually before rendering; `anchor.py` prints the exact
command, and it has been wrong three separate ways (trap #35).

## 5 · Graphics

Author or configure comps, then render each timeline entry. Full mechanics in
`03_ASSEMBLY_RECIPE.md`; the motion vocabulary is in `02_MOTION_GRAMMAR.md`.

```bash
ALPHA=1 python3 tools/render_comp.py comps/overlays.html <dur> \
       renders/frames/overlay<n> 30 10 "" <t0>
```

`ALPHA=1` for overlays and captions; omit it for opaque full-frame cards. `<t0>`
matters only for comps authored against absolute output time (overlays,
captions). ~0.6s/frame at 10 jobs. **Wait on the `.rendering` sentinel, never a
frame count** (trap #12).

In practice you write `tools/fill_frames.sh` — one block per timeline item — and
run that. See `examples/a4/fill_frames.sh` for a real one.

## 6 · Captions

```bash
python3 tools/captions.py tools/cut_words.json
ALPHA=1 python3 tools/render_comp.py comps/_captions_built.html <dur> \
        renders/frames/caption<n> 30 10 "style=accent" <t0>
```

Chunk from a re-transcribe of the CUT, not source timings mapped forward — the
cut is the timeline captions live on.

**`style` is a QUERY PARAM, not something `captions.py` inlines.** Omit it and
the comp falls back to `plain`: captions still render, correctly placed and
timed, with no keyword accenting at all. Nothing errors. The only way to catch it
is to look at a frame — check one before committing to a full render, which for
ten ads is ~25,000 frames and most of a working day.

**`accents` are `[UNTIL, hue]`, not `[FROM, hue]`** — each entry is the time its
hue stops applying. Emitting section START times shifts every section by one and
makes the first hue unreachable. Valid hues are only the nine in
`comps/tokens.css`: lava, oceanic, rosegold, burst, arctic, aurora, nebula,
voltage, vaporwave. An invented name resolves to nothing and the highlight
silently renders white.

Verify the reported residual-artifact list is empty (trap #13). Measure `y_low`
against every card before rendering (trap #14).

## 7 · Composite → `<name>_assembly.mov`

```bash
python3 tools/assemble.py          # --print shows the graph without running
```

The filter graph is **generated** from `ad.json`'s timeline — never hand-write
it. Hand-wiring fifteen inputs with matching setpts offsets and enable windows is
exactly where offset bugs hide.

## 8 · Audio → `audio/<name>_master.wav`

```bash
python3 tools/sfx.py
bash    tools/mix.sh
ffmpeg -i <name>_assembly.mov -i audio/<name>_master.wav -map 0:v -map 1:a \
       -c:v copy -c:a pcm_s24le -ar 48000 <name>_master.mov
```

Confirm video and audio durations match exactly (traps #16–20).

Stages 5–8 are wrapped by `./build_ad.sh <name>` once the timeline is wired.

## 9 · QA

Re-run the stage-3 gates on the master — they are cheap and they catch
regressions:

```bash
python3 tools/check_seams.py && python3 tools/gaps.py && python3 tools/starts.py
```

Then sample frames across every card boundary and presenter section. Check: no
plate flash between cards, captions clear all card copy, durations match, master
at target LUFS.

**Diff the master's transcript against the source** to prove no speech was lost —
0.98+ similarity, and every apparent deletion should resolve to either whisper
tokenisation variance ("workweek"/"work week") or a word you can show sits inside
a keep. This is the only check that catches an over-aggressive silence sweep.

Container A/V durations can differ by ~100ms+ on a long ad without anything being
wrong. Do not chase it from the container alone: re-transcribe the cut and
compare word positions against those predicted from `cut.keeps` at several
points. Flat ±20ms across the runtime is whisper's own quantisation, not drift.

---

## Delivery

Vertical 9:16 (1080×1920) is the master. Meta serves 9:16 in Reels/Stories but
**4:5 (1080×1350) in Feed**, so build both. 1920→1350 removes 570px and the
offset is **per ad and measured** — the plate was reframed for a 1920 frame, so a
centred crop takes his chin or leaves dead headroom. Hard rule: burned captions
must survive whole; the top brandbar strip is an acceptable loss.

Anything bottom-pinned in your footage (an app's composer, a button at the
bottom of a screen recording) must be **re-rendered at 4:5, never cropped** — the
crop cuts exactly the beat you were showing.

## Honesty

Rendering a stat next to a company's logo is a visually attributable claim in a
paid ad; the bar is higher than for voiceover. Card copy should assert only what
is verifiable. a1's end card reads `Thursday · 1:00 PM ET` with no date and
`200 SEATS · FILLING FAST` rather than a remaining count, because neither could
be stood behind.

## Music

Pick beds by measurement, not vibe: **LRA under ~5** sits steady under a
voiceover, and low **200Hz–4kHz energy** means less masking and less ducking.
a1's bed measured LRA 4.0 / 22% VO-band. `tools/es_mcp.py` is an Epidemic Sound
helper and needs an entitled account (trap #21); any licensed library works —
the mix chain does not care where the bed came from.
