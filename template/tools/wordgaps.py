#!/usr/bin/env python3
"""Print words in a time window, with the inter-word gaps, for seam review.

    python3 tools/wordgaps.py <t0> <t1>

NOT named inspect.py: tools/ is on sys.path for every script in it, so an
inspect.py there shadows the STDLIB inspect module and breaks render_comp.py.

Used to verify every retake find_seams.py flags. Repeated stems are also just
how people speak — "The money isn't even the real cost. The real cost is..."
is rhetoric, not a false start, and cutting it destroys the line.
"""
import json, sys

t0, t1 = float(sys.argv[1]), float(sys.argv[2])
words = json.load(open("tools/words.json"))

prev_end = None
for w in words:
    if w["end"] < t0 or w["start"] > t1:
        continue
    gap = "" if prev_end is None else "  <%.2fs gap>" % (w["start"] - prev_end)
    if prev_end is not None and w["start"] - prev_end < 0.005:
        gap = ""
    print("%7.2f %7.2f  %-18s%s" % (w["start"], w["end"], w["word"].strip(), gap))
    prev_end = w["end"]
