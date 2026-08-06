# Vertical ad edit kit

Everything needed to cut a finished 1080×1920 paid-social ad from a raw
talking-head recording — the same pipeline that produced ten shipped ads.

There is no NLE and no timeline UI. **The edit is a JSON file**, the graphics are
HTML that renders as a pure function of time, and everything is assembled by
ffmpeg. That sounds austere and it buys three things: any frame is reproducible,
every claim about the edit is measurable, and the second ad costs a fraction of
the first.

What comes out: a cleaned cut with the dead air and false starts gone, a
1080×1920 motion pass whose punch-ins hide every jump cut, animated cards and
chips landing on their voiceover words, burned-in word-timed captions, and a
mixed master at −14 LUFS.

## Start here

```bash
./check_env.sh                       # verifies deps and renders a real test frame
./new_ad.sh myad ~/path/to/raw.mov   # scaffolds ads/myad
```

Then read, in order:

| | |
|---|---|
| **`docs/00_PIPELINE.md`** | the nine stages, start to finish — the main document |
| **`docs/01_TRAPS.md`** | 42 ways this fails **silently**. Read before starting and again before shipping |
| `docs/02_MOTION_GRAMMAR.md` | the constraint set that makes ten ads look like one campaign |
| `docs/03_ASSEMBLY_RECIPE.md` | how graphics become timeline items |
| `docs/04_BRAND.md` | palette, type, motifs — all of it tokenised |
| `docs/05_COMP_LIBRARY.md` | the twelve shared animations, and how to write more |
| `docs/06_WORKED_EXAMPLE.md` | one shipped ad taken apart, config and all |

If you read one file, make it `01_TRAPS.md`. The pipeline is not hard; it is
*quietly* unforgiving, and that file is the difference between an afternoon and a
week.

## The idea

**One config per ad.** `ad.json` holds every per-ad constant: the keep-ranges of
the cut, the reframe segments, the timeline of graphics, the caption settings,
the accent rotation, the audio chain. If you find yourself editing a tool or a
comp because a timing is wrong, that number belongs in the config.

**Verify by measuring the output, never by reading the config.** The parameters
describe intent, not result. The intended seam gap was 0.26s; the delivered gaps
measured 0.30–0.74s, and five separate causes hid behind that one number. Every
stage here ships a gate that measures the rendered file.

**Graphics are deterministic HTML.** A comp takes `?t=<seconds>` and returns that
frame — no CSS animations, no rAF, no clock. So frames render in parallel, in
isolation, and identically every time.

**Reframing replaces B-roll.** A 4K vertical source (2160×3840) cropped to
1080×1920 is lossless up to 2.0×, so punch-ins are a second camera you already
own. Static shots, cut between four sizes, at least two steps apart — that is
what sells a jump cut as a change of angle.

## Layout

```
check_env.sh          verify deps + smoke-test the renderer
new_ad.sh <name>      scaffold ads/<name>
build_ad.sh <name>    stages 5–8 in one command, once the timeline is wired

docs/                 the seven documents above, plus look/ reference stills
comps/                shared animation library + tokens.css + bundled fonts
template/             what new_ad.sh copies: ad.json, tools/, per-ad comps/
examples/             a4 (a full shipped config + its finished mp4), a1, CUT_LOG
ads/                  your ads land here
```

## Requirements

ffmpeg, python3 (stdlib only), chrome-headless-shell, and whisper for
transcription. `INSTALL.md` has the four commands; `./check_env.sh` tells you
what's missing.

## What is not in here

The product-UI capture engine that filmed the app footage in some of these ads.
Anywhere those ads used a captured screen, use a comp from `comps/` or drop in
your own screen recording — `docs/03_ASSEMBLY_RECIPE.md` covers fitting any
footage to a timeline item, and the frames directory is the only interface, so
nothing else changes.

## Where the graphics came from

The comp library is brand-specific: near-black canvas, one rationed accent per
section, mono/sans split, flat cards. Re-skinning it is a single file —
`comps/tokens.css` — plus the copy inside each comp's `cfg` block. The motion
grammar in `docs/02_MOTION_GRAMMAR.md` is the part worth keeping regardless of
palette.
