#!/usr/bin/env python3
"""Per-frame motion curve for the source, cached. Run from the ad directory.

    python3 tools/motion.py            # motion in the 1.2s before each out-point
    python3 tools/motion.py t0 t1      # motion across an arbitrary window

Every acoustic check in this pipeline is blind to what the body is doing. The recording
is usually paused and resumed between takes, so a take often OPENS with the speaker's
hands still on the keyboard, head down, withdrawing — motion, not sound, so the seam
audit and the gap report both pass it happily.

Motion is mean |frame - prevframe| on a 48x85 gray downscale, in 0-255 units. A talking
head idles around 1-3; a reach for the laptop spikes well above that.
"""
import json, os, subprocess, sys

W, H, FPS = 48, 85, 30


def curve():
    """cached motion curve for <name>_source.mov, one value per frame"""
    cache = "tools/motion.json"
    if os.path.exists(cache):
        return json.load(open(cache))
    name = json.load(open("ad.json"))["name"]
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", "%s_source.mov" % name,
                        "-vf", "scale=%d:%d,format=gray" % (W, H),
                        "-r", str(FPS), "-f", "rawvideo", "-"],
                       capture_output=True)
    raw, n = p.stdout, W * H
    out, prev = [], None
    for i in range(len(raw) // n):
        f = raw[i * n:(i + 1) * n]
        out.append(0.0 if prev is None
                   else sum(abs(a - b) for a, b in zip(f, prev)) / n)
        prev = f
    json.dump(out, open(cache, "w"))
    return out


def window(c, t0, t1):
    return [(i / FPS, c[i]) for i in range(max(0, int(t0 * FPS)),
                                           min(len(c), int(t1 * FPS)))]


if __name__ == "__main__":
    c = curve()
    base = sorted(c)[len(c) // 2]
    print("median motion %.2f over %d frames" % (base, len(c)))

    if len(sys.argv) > 2:
        for t, v in window(c, float(sys.argv[1]), float(sys.argv[2])):
            print("  %7.2f  %6.2f  %s" % (t, v, "#" * int(v * 4)))
        sys.exit()

    keeps = json.load(open("ad.json"))["cut"]["keeps"]
    hot = base * 3.0
    print("flagging motion > %.2f (3x median) in the 1.2s before each out-point" % hot)
    for i, (a, b) in enumerate(keeps):
        seg = window(c, max(a, b - 1.2), b)
        spikes = [(t, v) for t, v in seg if v > hot]
        if spikes:
            print("  seg %2d out %8.3f  MOTION from %.2f (peak %.2f)"
                  % (i + 1, b, spikes[0][0], max(v for _, v in spikes)))
        else:
            print("  seg %2d out %8.3f    ok" % (i + 1, b))
