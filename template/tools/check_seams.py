#!/usr/bin/env python3
"""Audit the level AT every seam in a finished cut — the trap #2 check.

    python3 _plan/check_seams.py <ad>

A -55 dBFS boundary lands while the vowel is still sounding and reads as a
clipped word rather than a tight cut; on a1 six of eleven seams had this fault.
This measures the last 60ms before each seam in the OUTPUT file, so it catches a
clipped tail that the source-side maths said was fine.

  OK    tail is at the decay floor
  WARN  tail still above -55 dBFS -- listen to it, it is probably clipped
"""
import json, math, struct, subprocess, sys

cfg0 = json.load(open("ad.json"))
ad = cfg0["name"]
cfg = json.load(open("ad.json"))
keeps = cfg["cut"]["keeps"]

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "%s_cut.mov" % ad,
                      "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = struct.unpack("<%dh" % (len(raw) // 2), raw)
SR, W = 16000, 320


def db(t):
    ch = pcm[int(t * SR):int(t * SR) + W]
    if len(ch) < W:
        return -99
    r = math.sqrt(sum(x * x for x in ch) / len(ch)) + 1e-9
    return 20 * math.log10(r / 32768)


bad = 0
t = 0.0
print("%s — %d seams" % (ad, len(keeps) - 1))
for idx, (a, b) in enumerate(keeps[:-1]):
    t += b - a
    # Back off ~2 frames: cumulative keep durations drift up to a frame against the
    # encoded file, and measuring at t-0.02 can land INSIDE the next segment and read
    # its first speech frame as a clipped tail (a3 seam 11 reported -44.8 dB this way).
    tail = max(db(t - 0.10), db(t - 0.08), db(t - 0.06))
    flag = "OK  " if tail < -55 else "WARN"
    if tail >= -55:
        bad += 1
    print("  seam %2d  out %7.3f  src %8.3f  tail %6.1f dB  %s"
          % (idx + 1, t, b, tail, flag))
print("  -> %d clean, %d to review" % (len(keeps) - 1 - bad, bad))
