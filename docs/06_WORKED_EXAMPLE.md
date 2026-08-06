# Worked example — a4, end to end

`examples/a4/` holds the real, shipped configuration for one 75-second ad:

| File | What it is |
|---|---|
| `ad.json` | the complete config — cut, reframe, timeline, captions, accents, audio |
| `fill_frames.sh` | the graphics pass, one block per timeline item |
| `transcript.txt` | the raw whisper transcript of the source, retakes and all |
| `a4_finished.mp4` | the delivered master, so you can see what the config produced |

Watch the finished ad with `ad.json` open beside it. Everything below is
readable in those two files.

---

## What the numbers say

**Source → cut.** 85.1s of raw take became **9 keeps** and a 75.4s cut. The
removals were dead air, two false starts and one dropped tangent — set
acoustically, not from whisper's word times.

**Reframe.** `eye_y 1023 / face_x 1112` were measured on this speaker, in this
setup, and verified visually. Nine segments, seven of them completely static
(`z0 == z1`) and exactly two moves in the whole ad — one building into the offer
(1.48→1.60), one on the close (1.12→1.24). Each row is
`[t0, t1, z0, z1, snaps, anchor_x0, anchor_x1]`:

```json
[0.0,  12.2,  1.3,  1.3,  [[5.14, 1.66, 0.03]], 1153, 1157]
[12.2, 20.84, 1.66, 1.66, [[16.12, 1.3, 0.03]], 1192, 1160]
[20.84,25.54, 1.12, 1.12, [], 1066, 1060]
[25.54,33.02, 1.48, 1.6,  [], 1115, 1101]      <- one of the two earned moves
```

The fifth element is the snap list: at 5.14s the size changes from 1.30 to 1.66
over 0.03s. That is a hard cut *inside* a 12-second shot, and it is what keeps a
long take alive without any drift. Note the sizes across segments: 1.30 → 1.66 →
1.12 → 1.48 → 1.12 → 1.66 → 1.30 → 1.66 → 1.12. Never two neighbours one step
apart, and the whole range gets spent instead of alternating between a pair.

**Timeline — 9 items.** Five cards, four overlays, captions appended by
`build_ad.sh`:

| # | kind | comp | at → until |
|---|---|---|---|
| 0 | card | `task_list` (`cfg=a4_hook`) | 6.24 → 12.13 |
| 1 | card | `stat_math` (`cfg=a4_cost`) | 12.13 → 25.58 |
| 2 | card | `cards` (`c=offer`) | 32.96 → 36.55 |
| 3 | card | footage — a 1.85s screen-capture micro-clip | 58.45 → 60.30 |
| 4 | card | `cards` (`c=end`) | 66.16 → end |
| 5 | overlay | `overlays` — curriculum lower-thirds + rail | 44.20 → 65.95 |
| 6–8 | overlay | `chips` — three emphasis chips | 54.02 → 60.30 |

Density check: a graphic lands at 6.2, 12.1, 33.0, 44.2, 54.0, 56.9, 58.5, 66.2
— roughly one every 8 seconds, exactly as `02_MOTION_GRAMMAR.md` asks.

**Accents.** `[[32.96,"lava"],[36.55,"burst"],[66.16,"lava"],[999,"burst"]]` —
each pair is the time its hue **stops**. The boundaries are card `at`/`until`
values, so a caption sitting over a card inherits that card's colour.

**Audio.** `gain_db 20.2` with `denoise_nr 16` before it — this take was quiet,
and the denoise runs before the gain so the room tone never gets lifted into
audible hiss. **These numbers are wrong for your recording.** Measure yours.

**18 SFX cues**, every time taken from an item's `at` or from a comp's own beat
maths — none eyeballed against the video.

---

## The graphics pass

`fill_frames.sh` is the whole of stage 5 for this ad. One block per item:

```bash
# ── item 1 · card1 — stat_math a4_cost (12.13–25.58) ── m2/m3 re-timed to VO:
#    slam 15.53, fraction label 19.72, THE REAL COST 22.80, white line 23.40
rm -rf renders/frames/card1
python3 tools/render_comp.py ../../comps/stat_math.html 13.45 renders/frames/card1 30 5 \
        'cfg=a4_cost&accent=lava&m2=6.09&m3=10.17'
```

Three things to copy from that block:

1. **The comment carries the beat times in OUTPUT seconds** — so six weeks later
   you can check the card against the voiceover without re-deriving anything.
2. **`m2` / `m3` re-time the comp's beats to this voiceover** via query params.
   The comp file was never edited.
3. **`rm -rf` touches only this item's directory**, so re-rendering one card is
   cheap.

One note if you run this file as-is: item 3 pulls from a pre-composed footage
pool that is not in this kit (`$FOOTAGE/wizard_typing_%04d.png`). Point it at
your own PNG sequence, or swap the item for a comp — `template/fill_frames.sh`
shows the ffmpeg form for turning any video into a frames directory.

Then, in this kit's layout:

```bash
./build_ad.sh a4          # stages 5–8: frames → captions → composite → mix → mux
```

## What this ad cost

Roughly: half a day on the cut and its review rounds, half a day on graphics and
wiring, an hour on audio, and an hour of QA. The cut is the expensive part and
the part that decides whether the ad works. The graphics pass is fast **because**
the comps are shared and configured rather than rebuilt.

## Also in `examples/`

- **`a1/ad.json` + `a1/EDIT_PLAN.md`** — the original ad this whole pipeline was
  derived from, with a long build log. The article-reveal treatment lives here.
- **`CUT_LOG.md`** — every cut decision across a2–a10 and, more usefully, what
  was wrong with each first attempt and how it was found. If you want to know why
  a rule in `01_TRAPS.md` exists, it is in here.
