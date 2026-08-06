#!/usr/bin/env python3
"""Measure eye_y / face_x per ad from the plate itself.

    python3 tools/anchor.py [n_samples]

The skill is explicit that these are per-speaker, per-setup and must never be copied
between ads — and these ten are not one setup (a6/a7/a8 wear headphones, framing and
head size differ). Eyeballing a grid is not accurate enough for a 1.5x punch-in, and
there is no OpenCV here, so measure it off the pixels.

The shot makes this easy: plain light wall, dark hair and dark shirt. Per row, find the
widest dark run; the head is the topmost sustained one. Track it down until the run
balloons into shoulders. face_x is the median centre of the head rows; head height is
inferred from head width (heads are ~1.35x taller than wide) and the eyeline sits ~0.44
down from the crown.

Samples several frames and takes the median so a gesture or a head turn cannot skew it.
ALWAYS verify visually — the command is printed at the end. This detector has been
wrong three separate ways (trap #35); do not trust it unverified.
"""
import json, statistics, subprocess, sys

cfg0 = json.load(open("ad.json"))
ad = cfg0["name"]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 9
SW, SH = 540, 960          # analysis scale; source is 2160x3840, so multiply by 4
SCALE = 4

dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nw=1:nk=1", "%s_cut.mov" % ad],
                           capture_output=True, text=True).stdout)

res = []
for i in range(N):
    t = dur * (i + 0.5) / N
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.2f" % t, "-i",
                          "%s_cut.mov" % ad, "-frames:v", "1",
                          "-vf", "scale=%d:%d,format=gray" % (SW, SH),
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    if len(raw) < SW * SH:
        continue
    px = raw[:SW * SH]
    bg = sorted(px)[int(len(px) * 0.90)]          # the wall
    thr = bg - 45

    def widest(r):
        """(start, length) of the widest dark run in row r that does NOT touch a frame
        edge. On a2 a shadow band down the right-hand wall ran from column 456 to the
        edge for the whole top of the frame; it is wider than the noise floor, so the
        head search locked onto it and reported a 1748px 'head'. Anything reaching an
        edge is background, not the subject."""
        best = (0, 0)
        s = None
        row = px[r * SW:(r + 1) * SW]
        for c in range(SW):
            if row[c] < thr:
                if s is None:
                    s = c
            else:
                if s is not None and s > 3 and c < SW - 3 and c - s > best[1]:
                    best = (s, c - s)
                s = None
        return best

    def persists(r0):
        """A head widens as you descend into it. a7 had a dark patch at the top of frame
        that went 70 -> 50 -> 26 -> 0 px over 60 rows; the search locked onto it and put
        the eyeline up in the wall. Require the run to survive and thicken."""
        live = 0
        for r in range(r0, min(r0 + 40, SH)):
            if widest(r)[1] > 20:
                live += 1
        return live >= 30 and max(widest(r)[1] for r in range(r0, min(r0 + 40, SH))) > 40

    top = None
    widths, centres = [], []
    for r in range(int(SH * 0.03), int(SH * 0.60)):
        s, w = widest(r)
        if top is None:
            if w > 28 and persists(r):              # ~112 src px: a head, not noise
                top = r
                widths.append(w); centres.append(s + w / 2)
        else:
            # Break on the jump into shoulders. Comparing against a running MAX never
            # fires, because the shoulders widen the max as they arrive; compare against
            # the recent rolling median instead. On a2 the head runs 99-176 px wide and
            # the shoulders arrive at 345.
            recent = sorted(widths[-10:])[len(widths[-10:]) // 2]
            if len(widths) > 12 and w > recent * 1.8:
                break
            widths.append(w); centres.append(s + w / 2)
    if top is None or len(widths) < 12:
        continue
    head_w = max(widths)
    head_h = head_w * 1.35
    # eyes sit ~half way from crown to chin; 0.44 landed on the forehead
    res.append((statistics.median(centres[:int(len(centres) * 0.7)]),
                top + 0.50 * head_h, head_w))

if not res:
    print("%s: no measurement" % ad)
    sys.exit(1)
fx = statistics.median(r[0] for r in res) * SCALE
ey = statistics.median(r[1] for r in res) * SCALE
hw = statistics.median(r[2] for r in res) * SCALE
cfg0.setdefault("reframe", {})
cfg0["reframe"].update({"face_x": round(fx), "eye_y": round(ey), "eye_frac": 0.34})
json.dump(cfg0, open("ad.json", "w"), indent=2)
print("%s  face_x %d  eye_y %d  (head %dpx, %d frames) -> ad.json"
      % (ad, round(fx), round(ey), round(hw), len(res)))
print("VERIFY before rendering — the detector has been wrong three separate ways:")
print("  ffmpeg -ss <t> -i %s_cut.mov -frames:v 1 -vf \\" % ad)
print("    drawbox=x=%d:y=0:w=6:h=3840:color=red@0.9:t=fill,\\" % (round(fx) - 3))
print("    drawbox=x=0:y=%d:w=2160:h=6:color=lime@0.9:t=fill,scale=300:-1 chk.jpg"
      % (round(ey) - 3))
print("  the green line must sit on the EYES, the red line through the face.")
