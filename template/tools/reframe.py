#!/usr/bin/env python3
"""Reframe / motion pass — punch-ins and drift over a locked-off shot.

A 4K vertical source into a 1080x1920 target is an exact 2x ratio, so any zoom
from 1.0x to 2.0x is a native-resolution crop. That reframing is what replaces
B-roll variety when the camera never moves, and it covers every jump cut.

    python3 tools/reframe.py            # render
    python3 tools/reframe.py --trace    # print the zoom curve, no render

Only zoom is keyframed; x/y derive from it, so framing tracks automatically:
    w = SRC_W/z   x = face_x - w/2
    h = SRC_H/z   y = eye_y  - eye_frac*h
"""
import json, subprocess, sys

cfg = json.load(open("ad.json"))
R, FPS = cfg["reframe"], cfg["fps"]
SEGS = R["segments"]
W, H = cfg["width"], cfg["height"]


def smooth(p):
    p = max(0.0, min(1.0, p))
    return p * p * (3 - 2 * p)


def out_(p):
    return 1 - (1 - max(0.0, min(1.0, p))) ** 3


def zoom_at(t):
    # segments carry 5 or 7 elements (the last two are per-shot face_x, added by
    # track_x.py) — slice, do not unpack, or --trace and the peak-zoom report crash
    # AFTER the render has already been written
    for a, b, z0, z1, snaps in (s[:5] for s in SEGS):
        if a <= t < b or (b == SEGS[-1][1] and t >= b):
            z = z0 + (z1 - z0) * smooth((t - a) / (b - a))
            for st, zs, dur in snaps:
                if t >= st:
                    z = z + (zs - z) * smooth(min(1.0, (t - st) / dur))
            return z
    return SEGS[-1][3]


def fx_expr(a, b, x0, x1):
    """face_x across one shot, linearly. A single face_x for the whole ad leaves the
    head sliding off centre as the speaker shifts — visible at a 1.66x punch, and worst
    in a6. Per-shot, interpolated, so slow drift inside a long shot is tracked and the
    change at a cut lands on the cut."""
    T = "(on/%d)" % FPS
    P = "clip((%s-%.3f)/%.3f,0,1)" % (T, a, max(0.001, b - a))
    return "(%.1f+(%.1f)*%s)" % (x0, x1 - x0, P)


def seg_expr(a, b, z0, z1, snaps):
    T = "(on/%d)" % FPS
    P = "clip((%s-%.3f)/%.3f,0,1)" % (T, a, b - a)
    S = "(%s*%s*(3-2*%s))" % (P, P, P)
    z = "(%.4f+(%.4f)*%s)" % (z0, z1 - z0, S)
    for st, zs, dur in snaps:
        Ps = "clip((%s-%.3f)/%.3f,0,1)" % (T, st, dur)
        Ss = "(%s*%s*(3-2*%s))" % (Ps, Ps, Ps)
        z = "(%s*(1-%s)+%.4f*%s)" % (z, Ss, zs, Ss)
    return z


if "--trace" in sys.argv:
    print("%6s %7s %9s" % ("t", "zoom", "d/frame"))
    prev = None
    for i in range(0, int(SEGS[-1][1] * FPS), 3):
        t = i / FPS
        z = zoom_at(t)
        d = "" if prev is None else "%9.4f" % abs(z - prev)
        print("%6.2f %7.3f %s" % (t, z, d))
        prev = z
    sys.exit()

e = seg_expr(*SEGS[-1][:5])
for seg in reversed(SEGS[:-1]):
    a, b, z0, z1, sn = seg[:5]
    e = "if(lt(on/%d,%.3f),%s,%s)" % (FPS, b, seg_expr(a, b, z0, z1, sn), e)

# per-shot face_x, if track_x.py has written it (elements 5 and 6)
if all(len(s) >= 7 for s in SEGS):
    fx = fx_expr(SEGS[-1][0], SEGS[-1][1], SEGS[-1][5], SEGS[-1][6])
    for seg in reversed(SEGS[:-1]):
        fx = "if(lt(on/%d,%.3f),%s,%s)" % (FPS, seg[1],
                                           fx_expr(seg[0], seg[1], seg[5], seg[6]), fx)
else:
    fx = "%d" % R["face_x"]

src = "%s_cut.mov" % cfg["name"]
dst = "%s_reframed.mov" % cfg["name"]
x = "max(0,min(iw-iw/zoom,(%s)-iw/zoom/2))" % fx
y = "max(0,min(ih-ih/zoom,%d-%s*ih/zoom))" % (R["eye_y"], R["eye_frac"])

subprocess.run([
    "ffmpeg", "-y", "-v", "warning", "-stats", "-i", src,
    "-vf", "zoompan=z='%s':x='%s':y='%s':d=1:s=%dx%d:fps=%d" % (e, x, y, W, H, FPS),
    "-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le",
    "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", dst,
], check=True)
print("%s — peak zoom %.2fx" % (dst, max(zoom_at(i / FPS)
                                         for i in range(int(SEGS[-1][1] * FPS)))))
print("Keep peak zoom under 2.0x or the crop starts interpolating.")
