# Traps — the 42 silent failure modes

Every one of these was hit building a1. **Almost all fail silently** — the output
looks plausible and is wrong. Check against this list before shipping.

---

## Cutting

**1. Whisper word timings are not cut points.**
Measured on a1, whisper's word *starts* run **0.27–0.40s early**. A "0.15s
breath" trimmed to them is really ~0.45s of dead air. The lead-in read as a
sluggish open until it was cut acoustically instead.
→ Find boundaries by scanning 20ms RMS windows. `tools/find_seams.py`.

**2. A -55 dBFS threshold clips word tails.**
It lands while the vowel is still sounding. On a1 one cut sat at **-38.6 dB —
mid-vowel** — and read as a clipped word, not a tight cut. An audit found the
same fault at 6 of 11 seams.
→ Walk forward to where the level stays **below -70 dBFS for 60ms**, then add
the breath.

**3. Bound the decay search by the next keep-in.**
A naive forward-walk with a fixed fallback ran *into* a retake (level at +0.38s
was -28 dBFS — full voice) and pushed the cut inside it.

**4. An acoustically perfect cut can be visually wrong.**
a1's segment 9 started in a window that was entirely silent — and entirely a
head-turn. The cut landed on ~0.25s of the speaker facing away.
→ Frame-check **both sides of every seam**. Waveforms cannot see blinks, head
turns or glances down.

**5. `silencedetect` is often useless.**
Room tone above -20 dBFS means it reports nothing at any threshold. Drive cuts
from word timings + RMS scanning instead.

**5b. Retakes hide in plain sight — search for them explicitly.**
A false start is a repeated stem: the speaker begins a sentence, stops, and
restarts with the same opening words. a1's was *"I'll start by teaching you the
basics."* immediately followed by *"I'll start by teaching you what agents
actually are…"*. Nothing in the waveform marks it — the gap either side is
normal. `find_seams.py` flags repeated n-grams, but **verify each one**: people
also repeat themselves for emphasis, and deleting that flattens the delivery.

**5c. Once boundaries are acoustically correct, some cuts vanish.**
With the seam already at the true decay floor plus a breath, a "gap" can have
under 100ms left to remove. Cutting it buys nothing and adds a seam that has to
be frame-checked. Skip micro-cuts and let the natural pause play.

---

## Motion

**6. A compositing layer drops at `opacity: 1.0`.**
Below 1, Chrome composites the element and rasterises its 3D transform in that
layer. At *exactly* 1.0 it drops the layer and rasterises directly — landing on
different pixels. On a1 the panel snapped **+20px right / +36px down in one
frame**, at the exact frame opacity reached 1.
→ `will-change` on every element whose opacity animates to 1. **This is
correctness, not a perf hint — do not strip it.** Elements topping out below 1
are unaffected.

**7. Do not gate rotation behind the entrance.**
If translate/scale finish before rotation starts, total motion hits zero and the
handoff reads as a second, separate move. Overlap the phases so motion never
stops mid-entrance.

**8. Diagnose motion by measuring, not by reading the easing.**
A layer snap is invisible in the maths — the curve is perfectly smooth. Measure
the rendered element's bounding box per frame and diff consecutive frames.
Renders are bit-identical for a given `t`, so any step is real.

---

## Compositing

**9. `eof_action=repeat`, never `pass`.**
Renders land a few frames shorter than their enable windows (151 frames = 5.033s
against a 5.030s window). With `pass` the overlay runs out and the plate shows
through for a **single frame between cards**. With `until: null`, gate on
`gte(t,...)` — a `between()` upper bound falls through at the end.

**10. Start a card BEFORE its beat, not on it.**
A takeover that begins exactly at a jump cut *is* the cut. Start it early so the
card is already on screen when the cut lands and the cut hides underneath.

**11. Feed compositing from PNG sequences, not intermediate mp4s.**
a1's first assembly used CRF-18 mp4s of the cards. Rebuilt from the source PNGs
it came out **5.5× closer to the original** (mean abs diff 2.62 vs 14.43).

**12. Never wait on frame COUNT when re-rendering into a populated directory.**
The count is already satisfied by the previous run, so the wait returns instantly
and you assemble a mix of old and new. This shipped once: an assembly built at
15:49 used frames still being written until 16:02.
→ `render_comp.py` writes a `.rendering` sentinel. Wait on **its absence**.

---

## Captions

**13. Fix whisper compounds BEFORE chunking.**
Whisper splits hyphenated and punctuated compounds into separate tokens
(`day`/`-to`/`-day`, `4`/`,000`). Correcting the joined chunk text misses any
pair a chunk boundary splits — exactly how `day -to` survived a1's first pass.

**14. Measure the caption row against every card.**
On a1: article panels end y1427, offer card y1245, end card y1857 *but* with a
clear band 1392–1841. Only **y1500** clears all three.

**15. Measure highlight boxes by ink analysis.**
A 2% guess reads as visibly off-register. Column-ink scanning gives exact word
boundaries. Also: verify which line band you have — a1's first scan was **off by
one line** and would have highlighted the wrong phrase.

---

## Audio

**16. Measure the VO before planning anything.**
a1's was **-39.3 LUFS — 25dB under target**. A flat gain to -14 clipped
(+0.1 dBTP) *and* lifted -72 dBFS room tone to audible hiss.
→ Condition first: highpass → denoise → compress → gain → limit. Leave headroom
so the final loudnorm does the lift rather than double-limiting.

**17. `amix` averages, it does not sum.**
Even `normalize=0`, on this machine, costs ~6dB and makes bus level depend on
input count. Use `amerge`+`pan`, or sum in Python.

**18. A stream feeding two consumers needs an explicit `asplit`.**
The VO feeds both the sidechain key and the merge. Auto fan-out desyncs the
branches and the graph ends **0.2s early**, silently truncating the CTA.

**19. loudnorm trims a content-dependent 0–160ms.**
It varies with every bed and SFX change. And **pinning the length in the same
filter chain does not work** — loudnorm's trim happens downstream of the pad, so
the padding is applied then cut off again. Re-read the file and pad in its **own
pass**. This took three attempts on a1.

**20. Licensed SFX often download at 96kHz.**
Resample on decode, before the sum — never after a combine. loudnorm emits 96k
too, so force `-ar 48000` on the master.

**21. Epidemic downloads need the entitled account.**
Search works on any token; downloads return `FORBIDDEN` without the paid plan.
Public track URLs are `/music/tracks/<uuid>/` — the `slug` field is a *different*
identifier and `/track/<slug>/` is a different route.

---

## Measuring (added from a2–a10)

**22. The parameters describe intent, not result — measure the OUTPUT.**
BREATH + LEAD came to 0.26s; the delivered seam gaps measured **0.30–0.74s**. Every
boundary derived from whisper word times runs 0.10–0.50s longer than the setting says.
Five separate causes hid behind that one number, and none was visible from the config.
→ `tools/gaps.py`, `tools/check_seams.py`, `tools/starts.py`. Run them on the rendered
file after every cut. A cut is not done because the numbers looked right.

**23. A repeat can be invisible in BOTH transcripts.**
Whisper smears a false start into abnormally long neighbouring tokens, so the word list
shows no gap (a3: `how`=1.38s, `to`=0.84s hid a doubled *"First, I'll show you"*); and
it *collapses* the repeat when transcribing the finished cut, so the full-file text
reads clean. It survived three review passes.
→ Transcribe the two fragments **separately** — that is the only way it shows. Scan for
tokens >0.55s as the tell.

**24. Whisper zero-length words are fiction.**
`start == end` means no position at all. On a9 *"liberate."* came back as `36.74–36.74`;
the phantom 0.64s "gap" made the cut remove 160ms from **inside** the word, mangling
"Define, eliminate, automate, liberate". Silent — only the output-side seam audit caught
it, at −33 dB.

**25. The word-gap loop cannot see silence INSIDE a token.**
a9: whisper heard "month 3" as two zero-length tokens plus `hours.` spanning 56.70–59.54,
burying 2.3s of silence in one "word".
→ `find_seams.py` now runs an acoustic silence sweep that ignores word timings entirely.
That sweep is the robust backstop for every whisper timing failure; keep it.

**26. Thresholds are room- and speaker-relative, never absolute.**
The −70 dBFS decay floor was tuned to a1's −72 room tone and overshoots by 0.65s in a
noisier room. Worse, noise floors across a2–a10 are all −73 to −78 but *speech level*
varies 6–9 dB, so a louder word takes longer to decay past any fixed threshold — which
is exactly why the loud ads carried 0.36s gaps while the quiet ones sat at 0.24s.
→ Derive from the file: `max(FLOOR+8, P75−24)`.

**27. `onset()` must scan backwards, and must require sustained voicing.**
Two distinct faults:
- Forward-only search starts *inside* the word when whisper is late. Trap #1 says starts
  run early — true for vowels, false for a fricative. a2's "Registering" lost 80ms.
- Accepting the first frame over −55 dBFS opens the segment on a throat clear, a lip
  smack, or a stray syllable. **Run length cannot separate these** — a7's real word
  "The" (0.08s) is *shorter* than a6's throat clear (0.12s). Use a duty cycle: require
  ~0.20s voiced out of the next 0.30s.

**28. Bound every backward walk, and make its floor room-relative.**
A hardcoded −63 dBFS sat below a7's inter-word silence, so the walk never found a floor
and reversed straight **through** the stray word it was meant to remove. Bound it by the
previous out-point, by any rejected burst, and by ~0.25s.

**29. A hand-picked `--drop` says WHICH audio to remove, not where the breath goes.**
Manual drop endpoints were used verbatim and so never benefited from any onset fix —
a5's 0:16 seam carried a 0.42s gap with the entire gap *after* the cut. Snap both sides
of a drop to acoustic edges exactly like an automatic gap.

**30. Cumulative keep durations drift about a frame against the encoded file.**
Measuring 0.02s before a nominal seam can land *inside* the next segment and read its
first speech frame as a clipped tail. Leave ~2 frames of margin in any output-side audit.

---

## Reframing (added from a2–a10)

**31. Do not copy a1's zoom numbers.**
Its +0.06 drift over 4–9s is ~1%/second — below the threshold of noticing. a1 works
because cards, captions and music sit on top. Copied onto a bare plate it reads as
static shots with a step at each cut, and the note back is "repetitive".
**And do not over-correct**: continuous push/pull on every segment reads as a filter,
not an edit — "too much zoom in zoom out". The answer is neither. Cut between STATIC
sizes; see `00_PIPELINE.md` stage 4.

**32. Any rule of the form "jump N steps from the last value" ping-pongs.**
Two sizes alternating is a metronome whether the transition is a drift or a cut. Score
candidates against recency and content instead, so the whole range gets spent.

**33. Hide the exposed cuts first.**
A cut is exposed by *discontinuity* — the subject's position changing across the seam.
Those need the largest available size change, ahead of whatever size the beat wants.
Measure it (`tools/seam_jump.py`); do not eyeball it.

**34. Head-detection comparisons across a seam are unreliable.**
Comparing head centroids reported a6 moving **1524px**, over half the frame width — the
headphone band and chair read as the topmost blob in one frame and not the other.
→ Cross-correlate a per-column darkness profile instead: it needs no head to be found,
so there is nothing to misidentify. And mean-normalise the frames first, or the
auto-exposure drift in these takes scores as movement.

**35. `eye_y` / `face_x` must be verified visually, every time.**
The detector was wrong three separate ways before it was right: it locked onto a shadow
band at the frame edge, then onto the shoulders (reporting a 1748px "head"), then onto a
dark patch that shrank away rather than widening into a head, putting a7's eyeline up in
the wall. Burn a crosshair onto the frame and look. `tools/anchor.py` prints the command.

**36. A punch-in does not crop out the hands.**
At 1.46× the keyboard and notebook are gone but the hands are not — that needs ~1.83×,
a severe head-and-shoulders that will not match the rest of the ad. The reframe reduces
a visible reach; it does not remove it. Long ones need a card over them in stage 5.

---

## Captions (added from a2–a10)

**37. `style` is a query param and silently defaults to `plain`.**
`captions.py` inlines the caption data but NOT the style. Render without
`"style=accent"` and you get correctly placed, correctly timed captions with zero
keyword accenting — no error, no warning. Caught only by looking at a rendered frame.
Ten ads is ~25,000 frames; check one frame first.

**38. `accents` entries are `[UNTIL, hue]`.**
Each pair is the time its hue STOPS applying, not where it starts. Emitting section
start times shifts every section by one and leaves the first hue unreachable.

**39. Only nine accent hues exist.**
`comps/tokens.css` defines lava, oceanic, rosegold, burst, arctic, aurora,
nebula, voltage, vaporwave. Any other name makes `var(--accent-<name>)` resolve to
nothing and the highlight renders white — indistinguishable from the style bug above.

**40. Never name a tool `tools/inspect.py`.**
`tools/` is on `sys.path` for every script run from it, so that file shadows the STDLIB
`inspect` module and breaks `render_comp.py` for every comp, not just captions.

**41. The template `ad.json` must ship an EMPTY timeline.**
It used to carry a1's card timings and its six-way caption split. Every ad scaffolded
from it inherited timings that look authoritative and belong to a different video.

**42. `assemble.py` derives each frame directory from the timeline INDEX.**
`renders/frames/<kind><index>`. Inserting an entry ahead of an existing one renames the
directory it looks for. APPEND. Composite order is set by kind, not index, so appending
never reorders layers.
