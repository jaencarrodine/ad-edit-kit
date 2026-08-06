# Stage 1–2 log — A2–A10 rough-cut cleanup

Run 2026-08-02. Content-preserving pass: dead air, retakes, false starts, pacing.
No scripted content dropped from any ad, A9 included.

(The original `seam_args.sh` driver is not in this kit — reproduce a seam derivation with `python3 tools/find_seams.py audio/src.wav tools/words.json`.)

---

## Result

## Revision 5 — fragments at segment starts

Three more of Jaen's notes turned out to be the **same defect** wearing different
clothes, and all three had passed every gap and seam check — because the noise sits
ABOVE the silence threshold, so it looks like speech to those tests:

| Note | What the segment opened on |
|---|---|
| a6 0:34 "gap too big, throat clear made it in" | a 0.12s throat clear, 0.46s before the line |
| a7 0:10 "transition not clean" | inside the stray "outleveraged" it was meant to remove |
| a10 0:48 "the first retake isn't fully cut out" | a clipped "for" before the real "First" |

`onset()` accepted the first frame above -55 dBFS, whatever made it. Fixed with a
**duty-cycle test**: from each candidate, measure how much of the next 0.30s is actually
voiced and require 0.20s of it. Run length alone cannot separate these — a7's real word
"The" (0.08s) is *shorter* than a6's throat clear (0.12s); only what follows tells them
apart. New `_plan/starts.py` checks what every segment opens on: **0 fragments across all ten.**

Two more faults surfaced while fixing it:
- **The backward walk's floor was hardcoded at -63 dBFS**, below a7's inter-word silence
  (its speech-anchored threshold is -59), so the walk never found a floor and reversed
  straight *through* the stray word. Now room-relative, and capped at 0.25s.
- **TAILCAP was anchored to whisper's word end.** When whisper called a word early —
  a9's "repetitive?" ended 0.30s later than reported — the cap fired against a wrong
  anchor and left 0.04s of breath, cutting almost on the vowel. Re-anchored to `true_end`.

`check_seams.py` also had a false positive of its own: cumulative keep durations drift
up to a frame against the encoded file, so measuring 0.02s before a seam could land
*inside* the next segment and read its first speech frame as a clipped tail.

## Revision 4 — a3's doubled "First, I'll show you"

Jaen flagged a repeat at 0:56 that survived three passes. It was invisible from both
directions: whisper **smeared** the hesitation into single long tokens (`how` = 1.38s,
`to` = 0.84s) so the word list showed no gap, and it **collapses** the repeat when
transcribing the assembled cut, so the full-file transcript read clean.

Only transcribing the two fragments *in isolation* showed it:

| fragment | transcribes as |
|---|---|
| 65.5s +1.6s | "First, I'll show you…" ← abandoned |
| 67.9s +1.9s | "First, I'll show you how to identify the parts" ← the keeper |

The rev-3 drop (`67.060:67.840`) removed the hesitation *between* the takes but kept
both. Replaced with `64.400:68.000`, dropping take 1 entirely. a3: 91.46s → **90.36s**.

### Swept the whole set for the same signature
An overlong whisper token is the tell for a smeared repeat — the same shape as a9's
`hours.` spanning 2.84s over 2.3s of buried silence. Scanned every ad for tokens >0.55s
and transcribed each survivor's region in isolation: **a6 "AISDRs" (0.98s) is a spelled
acronym, and the rest are ordinary emphasis. No further hidden repeats.**

Worth adding to `traps.md`:

> **A repeat can be invisible in both transcripts.** Whisper smears a false start into
> abnormally long neighbouring tokens, so the word list shows no gap; and it collapses
> the repeat when transcribing the finished cut, so the full-file text reads clean.
> Transcribe the two fragments *separately* to see it. Scan for tokens >0.55s.

---

## Revision 3 — pacing pass

Jaen: *"still not super clean on a lot of the cuts … a lot of the gaps are too long"*,
with a5 ~0:16 as the example.

Built `_plan/gaps.py`, which measures the silence around every seam **off the rendered
audio** rather than trusting the parameters that produced it. That distinction was the
whole problem: the intended gap was BREATH + LEAD = 0.26s, and the measured gaps were
0.30–0.74s.

| Ad | Rev 2 median | **Rev 3 median** | Rev 2 max | **Rev 3 max** | Length |
|---|---|---|---|---|---|
| a2 | 0.320s | **0.200s** | 0.440s | **0.220s** | 76.08s |
| a3 | 0.300s | **0.190s** | 0.380s | **0.240s** | 91.46s |
| a4 | 0.320s | **0.210s** | 0.320s | **0.240s** | 75.22s |
| a5 | 0.360s | **0.220s** | 0.420s | **0.280s** | 85.82s |
| a6 | 0.340s | **0.220s** | 0.480s | **0.280s** | 82.98s |
| a7 | 0.500s | **0.180s** | 0.540s | **0.200s** | 77.72s |
| a8a | 0.400s | **0.180s** | 0.720s | **0.360s** | 75.24s |
| a8b | 0.400s | **0.180s** | 0.620s | **0.380s** | 75.58s |
| a9 | 0.300s | **0.180s** | 0.620s | **0.220s** | 147.62s |
| a10 | 0.400s | **0.180s** | 0.740s | **0.220s** | 68.68s |

**115/115 seams still below −55 dBFS.** Transcript diff against source: 0.98–0.99
similarity, and every apparent deletion is whisper tokenisation variance
("workweek"/"work week") or a word verified to sit inside a keep. No speech lost.

### Five causes, all found by measuring the output

1. **Manual `--drop` endpoints were used verbatim.** They had been hand-computed with
   the old forward-only `onset()`, so a5's 0:16 seam sat 0.42s before the next word —
   the whole gap was *after* the cut. Drops are now snapped to acoustic edges exactly
   like automatic gaps. A hand-picked boundary says *which* audio to remove; it should
   not also decide the breath.
2. **Out-points came from whisper word-ends**, which sit anywhere from 0.15s inside a
   word to 0.3s past it. Added `true_end()` — walk to where the voice actually stops —
   so the breath is measured from real audio.
3. **A single quiet frame is not the end of a word.** A plosive release or the breath
   after it dips under threshold and comes back; four seams landed on the resurgence at
   −46 to −51 dB. `true_end` now requires the level to *stay* down for 100ms.
4. **The silence threshold was floor-relative, but the rooms differ in SPEECH level,
   not floor.** Noise floors are all −73 to −78 dB; a8/a9/a10 are 6–9 dB louder, so
   their word tails simply took longer to decay past a fixed threshold — which is why
   the loud ads carried 0.36s gaps while the quiet ones sat at 0.24s. Now
   `max(FLOOR+8, P75−24)`, anchored to speech level.
5. **The gap loop can only see BETWEEN words.** On a9, whisper heard "month 3" as
   "next"/"3" (both zero-length) plus **"hours." spanning 56.70–59.54**, burying 2.3s of
   silence inside a single token and shipping a 1.08s seam. Added an **acoustic silence
   sweep** that scans the audio directly and needs no word timings at all. It found the
   run immediately — but was rejected at first because I required *both* ends to be
   un-dropped, and this one ended inside an existing cut. Appending on any overlap and
   letting the merge take the union fixed it, and cut 3.7s of buried silence from a9.

Budget now `BREATH 0.10 + LEAD 0.08 = 0.18s`, and because both boundaries are measured
acoustically that is what actually lands.

The two remaining >300ms seams (a8a/a8b at 0.36–0.38s) are real breaths between
sentences in the noisiest room; cutting further would truncate an audible inhale.

---

## Revision 2 — 2026-08-02, after Jaen's review of the first cuts

| Ad | Raw | Rev 1 | **Rev 2** | Removed | Seams | Seam audit |
|---|---|---|---|---|---|---|
| a2 | 89.83s | 77.85s | **77.48s** | 12.35s | 8 | 8/8 clean |
| a3 | 106.99s | 98.19s | **92.74s** | 14.25s | 10 | 10/10 clean |
| a4 | 85.12s | 77.94s | **76.38s** | 8.74s | 6 | 6/6 clean |
| a5 | 132.54s | 88.32s | **87.96s** | 44.58s | 5 | 5/5 clean |
| a6 | 105.98s | 86.54s | **84.76s** | 21.22s | 8 | 8/8 clean |
| a7 | 94.80s | 81.06s | **79.53s** | 15.27s | 7 | 7/7 clean |
| a8a | 97.21s | 80.00s | **78.51s** | 18.70s | 7 | 7/7 clean |
| a8b | 97.21s | 80.30s | **78.91s** | 18.30s | 7 | 7/7 clean |
| a9 | 190.04s | 157.14s | **157.31s** | 32.73s | 13 | 13/13 clean |
| a10 | 82.58s | 72.88s | **72.03s** | 10.55s | 4 | 4/4 clean |

79/79 seams below −55 dBFS. a9 is 0.17s longer than rev 1 despite the tail trim, because
the corrected onset gives every in-point its full 0.10s lead instead of starting inside
the word.

### Rev 2 — what Jaen flagged, and the root cause of each

| Flagged | Root cause | Fix |
|---|---|---|
| a2 "part of *Registering* got cut off" | **`onset()` only ever scanned FORWARD** from whisper's word start. Whisper was 0.14s LATE here, so the search began *inside* the word and the cut took 80ms off the "R". Trap #1 says starts run early — true for vowels, false for a fricative onset. | Two-stage onset: forward to −55 dBFS, then **backward** to the room floor, bounded by the previous out-point. Fixed 8 clipped in-points across 6 ads. |
| a2 / a4 "trim the dead space at the end" | The gap loop only ever looked *between* words, so whatever followed the last word survived untouched. **Every ad** ended with 0.4–2.2s of him sitting there. | Explicit trailing-dead-air trim. |
| a4 "reaching to the computer at 0:12, 0:56, 1:08" | He pauses and resumes recording between takes, so a take opens with his hands still on the keyboard, head down. It is **motion, not sound** — every acoustic check passes it. | New `_plan/motion.py`. See `_plan/reach_points.txt`; not fixable in the cut (below). |
| a4 "retake of *first* at 0:48" | Whisper merged two separate "First,"s into one token, so the stray survived as its own 0.86s island and read as a doubled word. | Drop 48.200–51.180, joining straight into the complete take. |
| a3 "failed email section attempt" | Real retake the scanner missed — reworded, so no stem match. | Drop 23.520–29.180. |
| a3 "retake at 1:02" | Two hesitations on "how to"; whisper smeared them into single 1.38s and 0.84s tokens, hiding the gap. | Drop 67.060–67.840. |
| a3 "1:28 reaching for the computer" | Fast hand move to the keyboard — a **single-frame 18× motion spike** at 97.17, straddled by the filler "Like I said,". | Drop 96.400–97.420, losing only the filler. |
| a3 "first word cut off" | **Source defect** — recording starts mid-word. | Not fixable in the edit. See below. |
| general pacing | `decay_end` wants −70 dBFS for 60ms. That suited a1's −72 room tone but **overshoots in the noisier rooms**: a6 sits near −68, so the walk ran 0.65s past the end of the word. | `TAILCAP` bounds trailing silence at 0.45s. Recovered 1.5s on a6, 1.5s on a8. |

### Tool changes, all four worth upstreaming
1. `--keep <t>` — reject a false-positive retake (rhetoric, not a false start).
2. Zero-length-word guard — whisper `start == end` produced a phantom gap that cut 160ms out of the middle of "liberate".
3. **Bounded backward onset** — the a2 "Registering" fix.
4. **Trailing dead-air trim + `TAILCAP`** — pacing.

Plus three new audit tools that found what the acoustic passes could not:
`_plan/motion.py` (per-frame motion curve), `_plan/refine.py` (clipped onsets, reaches,
dead air per boundary), `_plan/check_seams.py` (level at every seam in the *output*).

### Two things the cut cannot fix

**1. The reaches.** Listed with output timestamps in `_plan/reach_points.txt` (29 across
the set). Speech starts ~0.10s after each in-point and the movement runs past it, so
removing it would clip words. Both remaining routes are stage 3/4:
open **tight** — a ≥1.4× punch-in crops the keyboard and hands out of frame entirely —
or cover with a card, per trap #10. The worst are a8a/a8b (four each, 20–24× median
motion) and a9 (six, up to 1.4s).

**2. a3's first word.** The source begins mid-utterance: −32.6 dBFS on frame 0 where
a2/a8 show −65 dB room tone, and frame 0 has him mouth-open with hands already moving.
Whisper gives "You're" 100ms. No edit recovers it — it needs a pickup re-record of the
opening line, or the ad starts on the second clause and loses the
"business owner or operator" qualifier. `_plan/a3_head_check.wav` is the first 2.2s.

**Seam audit** = `_plan/check_seams.py`, measures the level in the last 60ms before
every seam in the *output* file (trap #2 — a boundary that lands mid-vowel reads as a
clipped word). **84/84 seams below −55 dBFS.** Contact sheets in `_plan/seamframes/`.

**A/V sync** 0–47ms on every ad except a9 (180ms container difference). a9 was checked
properly rather than assumed: re-transcribing `a9_cut.mov` and comparing word positions
against those predicted from the keeps gives **±20ms at 7s, 41s, 80s, 119s and 149s** —
whisper's own quantisation, with no accumulation. The 180ms is a tail artifact of the
last audio frame, not lip-sync drift.

### a8 — two versions
Both cut, identical downstream treatment planned:
- **`a8a`** — take 1, *"These three AI agents run my business while I'm asleep."* Punchier.
- **`a8b`** — take 2, *"These are three **of the** AI agents that run my business…"* Reads
  as an accuracy correction; take 1 implies he has only three agents.

### a5 — opening take
Jaen's call: **take 2**, *"Quick question for you if you run a business and I actually
want you to answer this in your head"* — the hook a2, a4 and a9 share. (My earlier default
was take 3, the last complete take; overridden.)

---

## Retakes: what was cut, what was rejected

`find_seams.py` flags exact 3-word stem repeats. Roughly half its flags were rhetoric,
and it missed three genuine retakes that were worded differently. Every flag was read
in context (`_plan/inspect.py`) and every cut point measured acoustically before use.

### Rejected — rhetoric, not false starts (would have destroyed the line)
- **a4 25.08** — *"The money isn't even the real cost. **The real cost** is that
  opportunity cost…"* Anadiplosis with a 0.16s beat. The auto-cut deleted "the real
  cost" from the first sentence.
- **a5 16.66 / 27.12** — *"Has your **personal** output tripled… Has your **team's**
  output tripled…"* Parallelism inside a take that is being kept.
- **a2 73.92** — flagged span ran to 79.52 and would have deleted *"Registering takes
  less than a minute"*, real CTA content. Replaced with a drop covering only the stray.
- **a3 / a9 / a10** — the loose scanner's hits are all deliberate structure: a3's
  *"They have agents that…"* anaphora, a9's *"…never went out"* damage list, a10's
  *"First… Then… finally…"* curriculum. All kept.

### Cut — genuine retakes (three of these the tool did not flag)
- **a2** stray *"There are only 200 seats available."* + 2.96s pause, then a full restart.
- **a5** open recorded **3×** — take 1 abandoned mid-sentence (*"Is your personal
  output?"*), takes 2 and 3 both complete. Kept take 3. **Tool missed this** — the two
  openings are ~25 words apart, past its 14-word window.
- **a5** *"haven't adopted AI"* block recorded **2×**; kept take B (55.04+), which is the
  more complete read. **Tool missed this** — reworded, so no stem match.
- **a6** stray *"Thursday,"* at 62.00 between a 2.02s and a 1.32s pause, then the proper
  *"that's why on Thursday I'm hosting…"*. One drop swallows both gaps.
- **a7** trailing *"…AI-first companies **outleveraged**."* — the word repeated at the end
  of its own sentence. Sits between two clean decay floors, so the seam is safe.
- **a8** open recorded **2×**. **Tool missed this** — reworded opening. See decisions below.

### Tooling changes — both worth upstreaming to the skill template

**1. `--keep <t>` — reject a false-positive retake.** There was no way to do this.
Suppresses a flagged retake, reports it separately, and warns when a `--keep` time
matches no flag. Jaen's delivery leans hard on rhetorical repetition, so this recurs
on every ad.

**2. Zero-length-word guard — this one was shipping a broken cut.**
Whisper occasionally emits a word whose `start == end`. Its timing is fiction. On a9,
*"liberate."* came back as `36.74–36.74` when the word actually runs ~36.30–36.80, so the
"gap" after *"automate,"* measured 0.64s and **the cut sliced 160ms out of the middle of
the word** — mangling *"Define, eliminate, automate, liberate"*, which is the spine of the
whole A9 script. It passed silently; only the output-side seam audit caught it, at −33 dB
(a1's known-bad case was −38.6 dB).

`find_seams.py` now refuses to derive a boundary from a word with no duration. Zero-length
words also appear in a2 (`'business.'@1.80`, `'you'@12.00`, `'AI'@32.84`) and elsewhere in
a9 (`'next'/'3'@56.70`, `'And'@152.98`) — none of those happened to fall on a seam, so a2's
cut was unaffected, but the exposure was there.

Both patches are in all ten `tools/` copies. Suggested trap wording for
`references/traps.md`:

> **Whisper zero-length words are not timings.** A word with `start == end` has no real
> position. On a9 it produced a phantom 0.64s gap and the cut removed 160ms from inside
> the word. Never derive a boundary from one — skip the gap entirely.

### Pacing adjustments
- **a7 seam 6** — audit flagged −54.2 dB. Not a clipped word (*"doing."* ends 0.38s
  earlier); it was an audible **inhale** and the cut landed mid-breath. Moved the
  out-point 60.680 → 60.560, into the quiet trough. Removes the inhale and tightens
  the beat into *"On Thursday…"*.
- **a6 seam 5** — audit flagged −49.2 dB. The tail of *"plates."* does not reach the true
  floor until 60.20, so the manual drop at 60.140 was sitting inside the decay. Moved to
  60.360 (floor + breath). Costs 0.22s, removes the clipped edge.

---

## Findings that affect later stages

1. **⚠️ a3's source is clipped at the head.** Audio is at −32.6 dBFS on the very first
   frame (a2/a8 sit at −65 dB room tone before speech) and frame 0 shows him mid-word,
   mouth open, hands already in motion. Whisper gives the first word *"You're"* only
   100ms. The take begins mid-utterance. `_plan/a3_head_check.wav` is the first 2.2s —
   needs your ear. Options: pick up just the opening line, start the ad on the second
   clause (loses the *"business owner or operator"* qualifier), or ship it if the loss
   is only a few ms.

2. **The nine are not one setup.** Correcting what I said earlier: only a2–a5 match a1
   (warm wall, no headphones). **a6, a7 and a8 are recorded wearing headphones**, on a
   cooler wall with the chair back in frame; a9 and a10 differ again in head size and
   framing. Consequences: `eye_y`/`face_x` must be measured per ad (the skill already
   requires this, but it is now unavoidable), and if these run as a set they will need
   a grade pass to match.

3. **Auto-WB/exposure drift within takes.** a7 moves ~22/1023 luma and ~12 chroma across
   its own runtime; a4 ~19 luma. Modest, but visible at a cut. Needs a stabilising grade
   before the graphics pass — the reframe won't fix it.

4. **VO levels vary 12 dB across the set** — measured on the cut files:

   | a10 | a9 | a8a/b | a7 | a6 | a3 | a2 | a5 | a4 |
   |---|---|---|---|---|---|---|---|---|
   | −29.7 | −30.2 | −31.9 | −32.6 | −32.6 | −38.4 | −39.0 | −39.3 | **−41.3** |

   a1's chain was built for −39.3 (denoise *before* gain, trap #16). a3, a2 and a5 sit in
   that same band and can reuse it; **a4 is 2 dB below even that**, and a6–a10 are 7–11 dB
   hotter and will over-denoise if the a1 chain is copied verbatim.
   **Per-ad `audio.vo` settings, not a shared block.**

5. **a5 seam 3 needs a graphic over it, not just a punch-in.** It spans the dropped take,
   and his posture changes across it — arms crossed and leaning on the desk before,
   upright and gesturing after. Too big for a reframe change to disguise. Per trap #10,
   start a card *before* that beat so the cut lands underneath it.

---

## Settled

- **a5 opening** — take 2 (the shared "Quick question…" hook). Done.
- **a8 opening** — both versions built as `a8a` (take 1) and `a8b` (take 2). Done.
- **Disk** — resolved, 147 GB free. All ten cut.

## Decisions needed

**a3's clipped head** (finding 1 above) is the only one blocking a cut being called final.
`_plan/a3_head_check.wav` needs your ear.

Everything else on the list is a graphics-stage question and lives in
`ASSETS_NEEDED.md` §D — none of it blocks stage 3 (reframe), which can start now on all
ten. Note that a8a and a8b now make **ten** ads through the pipeline, not nine.
