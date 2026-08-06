#!/usr/bin/env python3
"""Check what each segment OPENS on — a fragment, a throat clear, or a real word.

    python3 _plan/starts.py <ad>

Three of Jaen's notes were the same defect wearing different clothes: a6 0:34 opened on
a 0.12s throat clear, a7 0:10 opened inside the stray "outleveraged", a10 0:48 opened on
a clipped "for" before the real "First". All three passed every gap and seam check,
because the noise IS above the silence threshold — it looks like speech to them.

The tell is an isolated short burst: a voiced run under MINVOICE that is followed by a
gap before the real line starts. A genuine short opening word ("The", "And") is followed
by more speech within ~0.12s.
"""
import json, math, statistics, struct, subprocess, sys

cfg0 = json.load(open("ad.json"))
ad = cfg0["name"]
MINVOICE, ISOLATED = 0.20, 0.12

keeps = json.load(open("ad.json"))["cut"]["keeps"]
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "audio/src.wav",
                      "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = struct.unpack("<%dh" % (len(raw) // 2), raw)
SR, W = 16000, 320


def db(t):
    ch = pcm[int(t * SR):int(t * SR) + W]
    if len(ch) < W:
        return -99
    return 20 * math.log10(math.sqrt(sum(x * x for x in ch) / W + 1e-9) / 32768)


bad = 0
t_out = 0.0
print("%s — %d segments" % (ad, len(keeps)))
for i, (a, b) in enumerate(keeps):
    # first voiced run at or after the in-point
    tt = a
    while tt < a + 1.0 and db(tt) <= -55:
        tt += 0.02
    run = tt
    while run < tt + 1.0 and db(run) > -55:
        run += 0.02
    nxt = run
    while nxt < run + 0.4 and db(nxt) <= -55:
        nxt += 0.02
    length, gap, lead = run - tt, nxt - run, tt - a
    flag = ""
    if length < MINVOICE and gap > ISOLATED:
        flag = "FRAGMENT"
        bad += 1
    elif lead > 0.22:
        flag = "late-lead"
    print("  seg %2d  out %8.3f  src %8.3f  lead %.3f  run %.2fs  gap-after %.2fs  %s"
          % (i + 1, t_out, a, lead, length, gap, flag))
    t_out += b - a
print("  -> %d segments open on an isolated fragment" % bad)
