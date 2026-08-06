#!/usr/bin/env python3
"""Measure how much the subject MOVES across each cut.

    python3 tools/seam_jump.py

A jump cut is exposed by discontinuity: if his head is 200px left and his shoulders are
in a different place either side of the seam, the eye reads a glitch. The same cut is
invisible when the shot SIZE changes enough that the brain accepts it as a new angle —
so the seams with the biggest positional jump are the ones that must get the biggest
size change, and are the first candidates for a card on top in stage 5.

Two numbers per seam:
  head   how far the head centre moves, in source px
  frame  mean absolute pixel difference over the whole frame (0-255), which catches
         hands, posture and body lean that a head centroid alone misses

Writes tools/seam_jumps.json for reframe_plan.py to consume.
"""
import json, math, subprocess, sys, os

SW, SH, SCALE = 270, 480, 8


def gray(path, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % max(0, t), "-i", path,
                          "-frames:v", "1", "-vf", "scale=%d:%d,format=gray" % (SW, SH),
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    return raw[:SW * SH] if len(raw) >= SW * SH else None


def profile(px):
    """per-column darkness over the head/torso band, mean-removed.

    A head-centroid comparison turned out to be unreliable across a seam — on a6 it
    reported a 1524px move, more than half the frame width, because the headphone band
    and the chair read as the topmost blob in one frame and not the other. A column
    profile needs no head to be found at all: it just asks where the dark mass is.
    """
    lo, hi = int(SH * 0.10), int(SH * 0.60)
    col = []
    for c in range(SW):
        v = 0
        for r in range(lo, hi, 2):
            v += 255 - px[r * SW + c]
        col.append(v)
    m = sum(col) / len(col)
    return [v - m for v in col]


def shift_px(pa, pb, lim=40):
    """horizontal displacement that best aligns two profiles, in SOURCE px"""
    best, bestv = 0, -1e18
    for d in range(-lim, lim + 1):
        v = n = 0
        for c in range(SW):
            c2 = c + d
            if 0 <= c2 < SW:
                v += pa[c] * pb[c2]; n += 1
        if n:
            v /= n
            if v > bestv:
                best, bestv = d, v
    return abs(best) * SCALE


def head(px):
    """(cx, cy) of the topmost sustained dark blob — same method as anchor.py"""
    bg = sorted(px)[int(len(px) * 0.90)]
    thr = bg - 45

    def widest(r):
        best, s = (0, 0), None
        row = px[r * SW:(r + 1) * SW]
        for c in range(SW):
            if row[c] < thr:
                if s is None:
                    s = c
            else:
                if s is not None and s > 2 and c < SW - 2 and c - s > best[1]:
                    best = (s, c - s)
                s = None
        return best

    top, ws, cs = None, [], []
    for r in range(int(SH * 0.03), int(SH * 0.60)):
        s, w = widest(r)
        if top is None:
            if w > 14 and sum(1 for q in range(r, min(r + 20, SH))
                              if widest(q)[1] > 10) >= 15:
                top = r
                ws.append(w); cs.append(s + w / 2)
        else:
            recent = sorted(ws[-5:])[len(ws[-5:]) // 2]
            if len(ws) > 6 and w > recent * 1.8:
                break
            ws.append(w); cs.append(s + w / 2)
    if top is None or len(ws) < 6:
        return None
    return (sorted(cs)[len(cs) // 2], top + 0.5 * max(ws) * 1.35)


cfg0 = json.load(open("ad.json"))
ads = [cfg0["name"]]
out = {}
for ad in ads:
    keeps = cfg0["cut"]["keeps"]
    src = "%s_cut.mov" % ad
    rows, t = [], 0.0
    for i in range(len(keeps) - 1):
        t += keeps[i][1] - keeps[i][0]
        a = gray(src, t - 0.05)          # last frame of the outgoing shot
        b = gray(src, t + 0.05)          # first frame of the incoming shot
        if a is None or b is None:
            continue
        # brightness-insensitive: these takes drift in exposure, and a global lift
        # would otherwise read as movement
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        fd = sum(abs((x - ma) - (y - mb)) for x, y in zip(a, b)) / len(a)
        hd = shift_px(profile(a), profile(b))
        rows.append({"seam": i + 1, "t": round(t, 3),
                     "head_px": round(hd) if hd is not None else None,
                     "frame": round(fd, 2)})
    out[ad] = rows
    print("%s — %d seams" % (ad, len(rows)))
    for r in rows:
        h = r["head_px"]
        tag = "BIG " if (h is not None and h > 90) or r["frame"] > 14 else "    "
        print("   %s seam %2d  t %7.2f   head %-6s frame %5.2f"
              % (tag, r["seam"], r["t"], h if h is not None else "-", r["frame"]))

json.dump(out[ads[0]], open("tools/seam_jumps.json", "w"), indent=1)
print("\n-> tools/seam_jumps.json")
