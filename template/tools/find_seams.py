#!/usr/bin/env python3
"""Turn a rough take into a keep-list: dead air, retakes, and false starts.

    python3 tools/find_seams.py <audio.wav> <words.json> [--drop A:B ...]

Emits a ready-to-paste `cut.keeps` array plus a report of what it removed.
`--drop` removes content by hand (a line the client cut, a tangent).

Why not just trim to whisper's word timings: measured on a1 they run 0.27-0.40s
early on onsets, and trimming to a word's *end* lands mid-vowel and clips the
tail. Boundaries here come from 20ms RMS scanning instead (traps.md #1, #2).

ALWAYS frame-check both sides of every seam afterwards — an acoustically perfect
cut can still land on a head turn (traps.md #4).
"""
import json, math, re, struct, subprocess, sys

WAV, WORDS = sys.argv[1], sys.argv[2]
DROPS, KEEP = [], []
mode = None
for a in sys.argv[3:]:
    if a.startswith("--drop"):
        mode = "drop"
        continue
    if a.startswith("--keep"):
        mode = "keep"
        continue
    if ":" in a:
        s, e = a.split(":")
        DROPS.append((float(s), float(e)))
    elif mode == "keep":
        KEEP.append(float(a))

# The silence a viewer hears at a cut is BREATH + LEAD, but only if BOTH boundaries are
# measured from real audio. Derived from whisper word times they run 0.10-0.50s longer:
# measured on the first pass, seam gaps came out 0.30-0.74s against a 0.26s intent.
# Snap to acoustic edges (true_end / onset) and these become the actual gap.
BREATH, LEAD, TAILCAP, SR = 0.10, 0.08, 0.34, 16000
MINGAP = 0.30          # inter-word silence worth cutting at all
MINVOICE = 0.20        # shortest run that counts as a word rather than a throat clear
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", WAV, "-ac", "1",
                      "-ar", str(SR), "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = struct.unpack("<%dh" % (len(raw) // 2), raw)
WIN = int(SR * 0.02)
DUR = len(pcm) / SR


def db(t):
    i = int(t * SR)
    ch = pcm[i:i + WIN]
    if len(ch) < WIN:
        return -99
    r = math.sqrt(sum(x * x for x in ch) / len(ch)) + 1e-9
    return 20 * math.log10(r / 32768)


def onset(t, bound=0.0, fwd=1.2, floor=None):
    """True start of the word nearest t, bounded below by `bound`.

    Two-stage. Forward to the first frame above -55 dBFS, then BACKWARD to where the
    level last sat at the room floor. The backward stage is the important one: -55 is
    a vowel threshold, and a fricative or plosive onset ramps up under it. Whisper is
    usually early (traps #1) but on a2's "Registering" it was 0.14s LATE, so a purely
    forward search started inside the word and the cut took 80ms off the "R".

    `bound` must be the previous cut's out-point. Without it the backward walk crosses
    into a deliberately-removed take and lands the boundary inside dropped speech.
    """
    # Require SUSTAINED voicing, not just the first loud frame. A throat clear, lip
    # smack or breath clears -55 dBFS for a few frames and then stops; taking it as the
    # onset opens the segment on the noise and leaves the real dead air in front of the
    # line (a6 0:34 began 0.46s early, on a 0.12s throat clear). Accept the first run of
    # at least MINVOICE, and remember where any rejected burst ended so the backward
    # walk below cannot reverse into it.
    # The backward walk's floor must be room-relative. Hardcoded -63 dBFS was below the
    # inter-word silence in a7 (whose speech-anchored threshold is -59), so the walk
    # never found a floor to stop at and reversed straight THROUGH the stray
    # "outleveraged" it was supposed to remove, landing the in-point inside it.
    if floor is None:
        floor = SPEECH
    # DUTY CYCLE, not run length. Speech keeps going; noise does not. From each
    # candidate, measure how much of the next WINDOW is actually voiced and require
    # most of it. Run-length alone cannot separate these, which is why three of Jaen's
    # notes were the same defect:
    #   a6 0:34  throat clear    0.12s then silence      -> 0.12s voiced, reject
    #   a10 0:48 clipped "for"   0.08s + 0.08s           -> 0.16s voiced, reject
    #   a9  head lip noise       0.04 + 0.06 + 0.04      -> 0.14s voiced, reject
    #   a7  0:10 the word "The"  0.08s then straight on  -> 0.28s voiced, ACCEPT
    # A real opening word is shorter than a throat clear; only what follows tells them
    # apart. Rejected bursts also bound the backward walk so it cannot reverse into one.
    WINDOW, NEED = 0.30, 0.20
    tt, reject_end = t, bound
    while tt < t + fwd:
        if db(tt) > -55:
            run = tt
            while run < t + fwd + 0.6 and db(run) > -55:
                run += 0.02
            voiced = sum(0.02 for k in range(int(WINDOW / 0.02))
                         if db(tt + k * 0.02) > -55)
            if voiced >= NEED:
                break
            reject_end = run
            tt = run
        tt += 0.02
    # Only pull the boundary earlier if a floor is actually found close by. The walk
    # exists to catch a quiet consonant ramp (a2's "Registering" starts 0.14s before
    # whisper says); it is not licence to reverse 0.6s through a breath, which is how
    # a2 seg 6 ended up with 0.34s of lead.
    lo = max(bound, reject_end, tt - 0.25)
    quiet, back = 0.0, tt
    while back > lo:
        if db(back - 0.02) < floor:
            quiet += 0.02
            if quiet >= 0.06:
                tt = back
                break
        else:
            quiet = 0.0
        back -= 0.02
    return round(tt, 3)


# Room tone varies by 4-5 dB between these recordings, so the fixed -70 dBFS floor that
# suited a1 reads as "never silent" in the noisier rooms and every walk overshoots.
# Derive the floor from this file instead.
_lv = sorted(db(i * 0.02) for i in range(int(DUR / 0.02)))
FLOOR = _lv[max(0, int(len(_lv) * 0.05))]
P75 = _lv[min(len(_lv) - 1, int(len(_lv) * 0.75))]
# Room tone is similar across these takes (-73 to -78 dB) but SPEECH LEVEL is not:
# a8/a9/a10 run 6-9 dB hotter than a2-a5. Against a fixed floor-relative threshold a
# louder word simply takes longer to decay past it, which is why the loud ads carried
# 0.36s seam gaps while the quiet ones sat at 0.24s. Anchor to speech level so the
# decay window is comparable, but never go below the floor-relative value.
SPEECH = max(FLOOR + 8.0, P75 - 24.0)


def true_end(t_hint, lo, hi):
    """Frame just after the last speech at or around t_hint.

    Whisper's word `end` is only a hint — it can sit 0.15s inside the word or 0.3s past
    it. Walk forward while still speaking, then back to the final speaking frame, so the
    breath is measured from where the voice actually stops.

    A single quiet frame does not mean the word is over — a plosive release or the
    breath straight after it dips under the threshold and comes back up. Require the
    level to STAY down for `hold` before calling it the end, or the cut lands on the
    resurgence (four seams came out at -46 to -51 dB before this).
    """
    hold, tt, run, last = 0.10, t_hint, 0.0, t_hint
    while tt < hi:
        if db(tt) < SPEECH:
            run += 0.02
            if run >= hold:
                break
        else:
            run = 0.0
            last = tt + 0.02
        tt += 0.02
    tt = min(last, hi)
    while tt > lo and db(tt - 0.02) < SPEECH:
        tt -= 0.02
    return round(tt, 3)


def decay_end(t, limit):
    """where the tail actually floors, bounded by the next keep-in so it can
    never run into the following line (traps.md #3)"""
    tt, run = t, 0.0
    while tt < limit:
        if db(tt) < -70:
            run += 0.02
            if run >= 0.06:
                return round(tt - 0.04, 3)
        else:
            run = 0.0
        tt += 0.02
    return None


words = json.load(open(WORDS))
norm = [re.sub(r"[^a-z0-9]", "", w["word"].lower()) for w in words]


def find_retakes(min_run=3, window=14):
    """A false start is a repeated stem: the speaker begins a sentence, stops,
    and restarts with the same opening words. Flags span i..j for deletion."""
    hits, i = [], 0
    while i < len(words) - min_run:
        for j in range(i + min_run, min(i + window, len(words) - min_run + 1)):
            if norm[i:i + min_run] == norm[j:j + min_run] and norm[i]:
                hits.append((i, j))
                i = j
                break
        else:
            i += 1
            continue
        i += 1
    return hits


all_retakes = find_retakes()
# --keep T rejects a flagged retake. A repeated stem is just as often rhetoric as
# it is a false start: a4's "The money isn't even the real cost. The real cost is
# that opportunity cost" and a5's "Has your PERSONAL output tripled... Has your
# TEAM'S output tripled" both trip the matcher, and cutting either destroys the
# line. Every flag has to be read in context before it is trusted.
suppressed = [r for r in all_retakes if any(abs(words[r[0]]["start"] - t) < 0.06 for t in KEEP)]
retakes = [r for r in all_retakes if r not in suppressed]
unmatched = [t for t in KEEP
             if not any(abs(words[r[0]]["start"] - t) < 0.06 for r in all_retakes)]
cuts = []

# head
cuts.append((0.0, max(0.0, onset(words[0]["start"], bound=0.0) - LEAD)))

# retakes — drop the FIRST attempt, keep the restart
for i, j in retakes:
    a = round(words[i]["start"] - 0.05, 3)
    b = round(onset(words[j]["start"], bound=a) - LEAD, 3)
    if b > a:
        cuts.append((a, b))

# manual drops — snapped to acoustic edges exactly like the automatic gaps.
# Taking them verbatim was why a5's 0:16 seam carried a 0.42s gap with ALL of it after
# the cut: the drop's end had been hand-computed with the old forward-only onset() and
# so sat ~0.4s before the next word actually began. A hand-picked boundary says WHICH
# audio to remove; it should not also decide the breath.
snapped = []
for a, b in DROPS:
    # Anchor the out-side on the last WORD before the drop, exactly as the gap loop
    # does. Measuring from the drop position instead let a stray breath in a8's noisier
    # room (floor -64 dB, so the speech threshold sits at -58) read as speech 0.5s after
    # "asleep." had finished, and the head seam came out at 0.68s.
    prev = [w for w in words if w["end"] <= a + 0.02]
    pe = prev[-1]["end"] if prev else max(0.0, a - 0.60)
    te = true_end(pe, pe - 0.30, min(pe + 0.9, a))
    a2 = min(a, round(te + BREATH, 3), round(te + TAILCAP, 3))
    b2 = round(onset(min(b, DUR), bound=a2) - LEAD, 3)
    b2 = max(b2, a2 + 0.02)
    snapped.append((a, b, a2, b2))
    cuts.append((a2, min(b2, DUR)))

# inter-sentence gaps
dropped = lambda t: any(a <= t <= b for a, b in cuts)
# Whisper sometimes emits a ZERO-LENGTH word (start == end). Its timing is fiction:
# on a9 "liberate." came back as 36.74-36.74 when the word actually runs ~36.30-36.80,
# so the "gap" after "automate," measured 0.64s and the cut sliced 160ms out of the
# MIDDLE of the word. Never derive a boundary from a word with no duration.
degenerate = lambda w: w["end"] - w["start"] < 0.005
for w, nxt in zip(words, words[1:]):
    if nxt["start"] - w["end"] <= MINGAP:
        continue
    if degenerate(w) or degenerate(nxt):
        continue
    if dropped(w["end"]) or dropped(nxt["start"]):
        continue
    te = true_end(w["end"], w["end"] - 0.30, min(w["end"] + 0.9, nxt["start"]))
    # Anchor the breath to the TRUE end, never to whisper's. TAILCAP used to be measured
    # from w["end"], so when whisper called a word early — "repetitive?" on a9 ended
    # 0.30s later than reported — the cap fired against a wrong anchor and left only
    # 0.04s of breath, cutting almost on the vowel. true_end is reliable now, so the
    # cap only needs to guard against true_end itself overshooting.
    out = min(te + BREATH, te + TAILCAP)
    nin = onset(nxt["start"], bound=out) - LEAD
    if nin > out:
        cuts.append((round(out, 3), round(nin, 3)))

# Acoustic silence sweep — the backstop for everything the word list gets wrong.
# The gap loop can only see BETWEEN words, so silence swallowed INSIDE a token is
# invisible to it: on a9, whisper heard "month 3" as "next"/"3" (both zero-length) plus
# "hours." spanning 56.70-59.54, burying 2.3s of silence in one "word" and leaving a
# 1.08s gap at the next seam. Scanning the audio itself needs no word timings at all.
sweep, run_start, tt = [], None, 0.0
while tt < DUR:
    if db(tt) < SPEECH:
        if run_start is None:
            run_start = tt
    else:
        if run_start is not None and tt - run_start >= MINGAP:
            sweep.append((run_start, tt))
        run_start = None
    tt += 0.02
if run_start is not None and DUR - run_start >= MINGAP:
    sweep.append((run_start, DUR))
extra = 0
for s0, s1 in sweep:
    ca, cb = round(s0 + BREATH, 3), round(s1 - LEAD, 3)
    # Append on any overlap and let the merge take the union. Requiring BOTH ends to be
    # un-dropped rejected exactly the case this exists for: on a9 the run 56.76-59.68
    # ended inside a cut the gap loop had already made, so the 2.7s of silence in front
    # of it was kept and the seam shipped a 1.08s gap.
    if cb - ca >= 0.10 and not (dropped(ca) and dropped(cb)):
        cuts.append((ca, cb))
        extra += 1

cuts.sort()
merged = []
for a, b in cuts:
    if merged and a <= merged[-1][1]:
        merged[-1] = (merged[-1][0], max(merged[-1][1], b))
    else:
        merged.append((a, b))

# Drop micro-cuts. Once a boundary is set to the true decay floor plus a breath,
# some "gaps" have almost nothing left to remove. Cutting 40ms buys nothing and
# costs a seam that has to be frame-checked — let the natural pause play.
MICRO = 0.10
skipped = [c for c in merged if c[1] - c[0] < MICRO and c[0] > 0.1]
merged = [c for c in merged if c[1] - c[0] >= MICRO or c[0] <= 0.1]

# Trailing dead air. The gap loop only ever looks BETWEEN words, so whatever follows
# the last one survives untouched — every ad ended with 0.6-2.2s of the speaker sitting
# there, and on most of them reaching for the laptop to stop the recording.
lastw = words[-1]["end"]
_te = true_end(lastw, lastw - 0.30, min(lastw + 1.2, DUR))
tail_out = min(_te + BREATH, _te + TAILCAP)
if tail_out < DUR - 0.05:
    # merge into `merged`, not `cuts` — `cuts` still holds the micro-cuts that were
    # deliberately filtered out above, and re-merging from it would resurrect them.
    tail = [(round(tail_out, 3), round(DUR, 3))]
    merged = merged + tail
    merged.sort()
    out2 = []
    for a, b in merged:
        if out2 and a <= out2[-1][1]:
            out2[-1] = (out2[-1][0], max(out2[-1][1], b))
        else:
            out2.append((a, b))
    merged = out2

keeps, t = [], 0.0
for a, b in merged:
    if a > t:
        keeps.append((round(t, 3), round(a, 3)))
    t = max(t, b)
if t < DUR - 0.02:
    keeps.append((round(t, 3), round(DUR, 3)))
# `t` is rounded to 3dp while DUR is not, so a trimmed tail left `t < DUR` true by a
# fraction of a millisecond and emitted a zero-length final keep.
keeps = [k for k in keeps if k[1] - k[0] >= 0.02]

print("source %.2fs -> %.2fs   (removed %.2fs across %d cuts)"
      % (DUR, sum(b - a for a, b in keeps), DUR - sum(b - a for a, b in keeps), len(merged)))
if retakes:
    print()
    print("RETAKES / FALSE STARTS detected — verify each before trusting it:")
    for i, j in retakes:
        stem = " ".join(w["word"].strip() for w in words[i:j])
        print("  %.2f-%.2f  %r" % (words[i]["start"], words[j]["start"], stem[:60]))
if suppressed:
    print()
    print("RETAKES REJECTED by --keep (kept as speech, not cut):")
    for i, j in suppressed:
        stem = " ".join(w["word"].strip() for w in words[i:j])
        print("  %.2f-%.2f  %r" % (words[i]["start"], words[j]["start"], stem[:60]))
if unmatched:
    print()
    print("!! --keep times matching NO flagged retake — check them: "
          + ", ".join("%.2f" % t for t in unmatched))
if DROPS:
    print()
    print("manual drops (given -> snapped to acoustic edges):")
    for a, b, a2, b2 in snapped:
        print("  %.2f-%.2f -> %.3f-%.3f" % (a, b, a2, b2))
if skipped:
    print()
    print("micro-cuts skipped (<%.0fms left to remove, natural pause kept):" % (MICRO * 1000))
    for a, b in skipped:
        print("  %.2f-%.2f  (%.0fms)" % (a, b, (b - a) * 1000))
print()
print("This is a STARTING POINT, not a final cut. Listen through, then adjust")
print("individual seams by hand — a1 took three review rounds after this stage.")
print()
print('"keeps": [')
for i in range(0, len(keeps), 3):
    print("  " + ", ".join("[%.3f, %.3f]" % k for k in keeps[i:i + 3]) + ",")
print("]")
