#!/usr/bin/env python3
"""Measure the real silence around every cut, in the OUTPUT file.

    python3 _plan/gaps.py <ad> [silence_threshold_ms]

The parameters that build a cut (BREATH, LEAD, TAILCAP) describe intent, not result.
What the viewer hears is one continuous silence spanning the seam: the tail left on
the outgoing segment plus the lead on the incoming one, and both are measured from
whisper word times that are themselves loose. This measures the gap directly off the
rendered audio.

Silence is level below (noise floor + 6 dB), where the noise floor is this ad's own
5th-percentile frame level — the -70 dBFS constant in find_seams is tuned to a1's room
and reads as "never silent" in the noisier ones.

Reports every silence over the threshold, marks which contain a seam, and prints how
much of each gap sits before vs after the cut.
"""
import json, math, statistics, struct, subprocess, sys

cfg0 = json.load(open("ad.json"))
ad = cfg0["name"]
LONG = (float(sys.argv[2]) / 1000.0) if len(sys.argv) > 2 else 0.30

keeps = json.load(open("ad.json"))["cut"]["keeps"]
seams, t = [], 0.0
for a, b in keeps[:-1]:
    t += b - a
    seams.append(round(t, 3))

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "%s_cut.mov" % ad,
                      "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                     capture_output=True).stdout
pcm = struct.unpack("<%dh" % (len(raw) // 2), raw)
SR, W = 16000, 320
N = len(pcm) // W

lv = []
for i in range(N):
    ch = pcm[i * W:(i + 1) * W]
    lv.append(20 * math.log10(math.sqrt(sum(x * x for x in ch) / W + 1e-9) / 32768))

floor = sorted(lv)[max(0, int(len(lv) * 0.05))]
thr = floor + 6.0

runs, start = [], None
for i, v in enumerate(lv):
    if v < thr:
        if start is None:
            start = i
    else:
        if start is not None and (i - start) * 0.02 >= 0.10:
            runs.append((start * 0.02, i * 0.02))
        start = None
if start is not None:
    runs.append((start * 0.02, N * 0.02))

print("%s — noise floor %.1f dB, silence threshold %.1f dB, %d seams"
      % (ad, floor, thr, len(seams)))
print("%-6s %-9s %-9s %-8s %-8s %-8s %s"
      % ("kind", "from", "to", "length", "before", "after", "seam"))

flagged = []
for s0, s1 in runs:
    hit = [s for s in seams if s0 - 0.05 <= s <= s1 + 0.05]
    length = s1 - s0
    if hit:
        s = hit[0]
        before, after = s - s0, s1 - s
        mark = "CUT" if length >= LONG else "cut"
        print("%-6s %-9.3f %-9.3f %-8.3f %-8.3f %-8.3f seam@%.2f"
              % (mark, s0, s1, length, before, after, s))
        if length >= LONG:
            flagged.append(("seam", s, length, before, after))
    elif length >= max(LONG, 0.45):
        print("%-6s %-9.3f %-9.3f %-8.3f %-8s %-8s pause"
              % ("PAUSE", s0, s1, length, "-", "-"))
        flagged.append(("pause", s0, length, 0, 0))

seam_gaps = [f for f in flagged if f[0] == "seam"]
print()
print("  %d/%d seams over %.0fms" % (len(seam_gaps), len(seams), LONG * 1000))
if seam_gaps:
    print("  worst: " + ", ".join("%.2fs@%.1f" % (g[2], g[1])
                                  for g in sorted(seam_gaps, key=lambda g: -g[2])[:5]))
allg = [s1 - s0 for s0, s1 in runs if any(s0 - 0.05 <= s <= s1 + 0.05 for s in seams)]
if allg:
    print("  seam gaps: median %.3fs  mean %.3fs  max %.3fs"
          % (statistics.median(allg), sum(allg) / len(allg), max(allg)))
