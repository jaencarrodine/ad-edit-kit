#!/usr/bin/env python3
"""Measure where the head sits horizontally, per shot, and write it into ad.json.

    python3 _plan/track_x.py <ad> [...]

reframe.py takes ONE face_x for the whole ad, so the crop is fixed while the speaker is
not. At a 1.66x punch that shows: a9 and a10 drift 400px across their runtime, and the
head slides off centre in the tight shots.

Measuring it by head-blob detection does not work here — on a6 it returned 146, 128,
150, 164 px for four consecutive shots, i.e. hard against the left edge of a 2160px
frame, because the headphone band and chair back defeat the blob search (traps #34-35).

Instead: take a horizontal band centred on the KNOWN eyeline and compute the
darkness-weighted centroid across it. There is no blob to find and nothing to
misidentify — it just asks where the dark mass is on the line the face is already on.
Sampled at the start and end of each shot so slow drift within a long shot is tracked
too, not just stepped at the cut.
"""
import json, statistics, subprocess, sys

SW, SH, SCALE = 540, 960, 4


def centroid(path, t, eye_y, expect):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(0, t), "-i", path,
                          "-frames:v", "1", "-vf", "scale=%d:%d,format=gray" % (SW, SH),
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    if len(raw) < SW * SH:
        return None
    px = raw[:SW * SH]
    band = int(eye_y / SCALE)
    # A wide band around the eyeline pulls in the mic body and the chair back, which
    # dragged a6's centroid ~110px right of the face. Stay tight to the eyes, and take
    # the dark RUN nearest the expected position rather than a centroid of everything
    # dark in the row — the chair sits at the sides and would still bias an average.
    lo, hi = max(0, band - 22), min(SH, band + 22)       # ~180 src px around the eyeline
    bg = sorted(px)[int(len(px) * 0.90)]
    thr = bg - 40
    want = expect / SCALE
    mids = []
    for r in range(lo, hi, 2):
        row = px[r * SW:(r + 1) * SW]
        runs, s0 = [], None
        for c in range(SW):
            if row[c] < thr:
                if s0 is None:
                    s0 = c
            else:
                if s0 is not None and c - s0 > 12:       # ~50 src px: hair/face, not trim
                    runs.append((s0, c))
                s0 = None
        if s0 is not None and SW - s0 > 12:
            runs.append((s0, SW))
        if runs:
            a, b = min(runs, key=lambda q: abs((q[0] + q[1]) / 2 - want))
            mids.append((a + b) / 2)
    return statistics.median(mids) * SCALE if mids else None


for ad in sys.argv[1:]:
    cfg = json.load(open("%s/ad.json" % ad))
    r = cfg["reframe"]
    src = "%s/%s_cut.mov" % (ad, ad)
    segs, xs = r["segments"], []
    for seg in segs:
        s0, s1 = seg[0], seg[1]
        a = centroid(src, s0 + 0.30, r["eye_y"], r["face_x"])
        b = centroid(src, max(s0 + 0.30, s1 - 0.30), r["eye_y"], r["face_x"])
        xs.append((a, b))
    good = [v for p in xs for v in p if v]
    med = statistics.median(good) if good else r["face_x"]
    # a centroid more than ~430 src px off the ad's own median is the frame being read,
    # not the speaker — fall back rather than swing the crop onto nothing
    out = []
    for a, b in xs:
        a = a if (a and abs(a - med) < 430) else med
        b = b if (b and abs(b - med) < 430) else med
        out.append((round(a), round(b)))
    for s, (a, b) in zip(segs, out):
        if len(s) < 7:
            s.extend([a, b])
        else:
            s[5], s[6] = a, b
    cfg["reframe"]["segments"] = segs
    json.dump(cfg, open("%s/ad.json" % ad, "w"), indent=2)
    print("%-4s median %d   per-shot x: %s"
          % (ad, round(med), " ".join("%d>%d" % (a, b) for a, b in out)))
