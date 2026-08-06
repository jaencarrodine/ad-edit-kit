#!/usr/bin/env python3
"""Generate and run the composite from ad.json's timeline.

The filter graph is GENERATED, not hand-written. Hand-wiring 15 inputs with
matching setpts offsets and enable windows is where offset bugs hide — they look
plausible and fail silently (a card one frame short lets the presenter flash
through for a single frame; see traps.md #7).

    python3 tools/assemble.py            # build a1_assembly.mov
    python3 tools/assemble.py --print    # show the graph without running

Every timeline entry expects its frames at renders/frames/<kind><n>/f%04d.png.
"""
import json, os, subprocess, sys

cfg = json.load(open("ad.json"))
FPS = cfg["fps"]
DUR = cfg["duration"]
PLATE = "%s_reframed.mov" % cfg["name"]
OUT = "%s_assembly.mov" % cfg["name"]

# cards first, then overlays, then captions on top
ORDER = {"card": 0, "overlay": 1, "caption": 2}
items = sorted(enumerate(cfg["timeline"]), key=lambda kv: ORDER[kv[1]["kind"]])

inputs, shifts, chain = [], [], []
prev = "[base]"

for slot, (orig_i, it) in enumerate(items, start=1):
    d = "renders/frames/%s%d" % (it["kind"], orig_i)
    if not os.path.isdir(d):
        sys.exit("missing frames: %s  (render it first)" % d)
    inputs += ["-framerate", str(FPS), "-i", os.path.join(d, "f%04d.png")]
    tag = "x%d" % slot
    shifts.append("[%d:v]setpts=PTS-STARTPTS+%.3f/TB[%s];" % (slot, it["at"], tag))
    # `until: null` means hold to the end of the file — use gte, never a
    # between() with an upper bound, or the last frames fall through (traps.md #7)
    gate = ("gte(t,%.3f)" % it["at"] if it.get("until") is None
            else "between(t,%.3f,%.3f)" % (it["at"], it["until"]))
    nxt = "[v%d]" % slot
    # eof_action=repeat, ALWAYS. `pass` lets the plate show through whenever a
    # render lands a few frames shorter than its window.
    chain.append("%s[%s]overlay=eof_action=repeat:enable='%s'%s;"
                 % (prev, tag, gate, nxt))
    prev = nxt

chain[-1] = chain[-1].replace(prev, "[vout]").rstrip(";")
prev = "[vout]"

plate_dur = float(subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
     "format=duration", "-of", "csv=p=0", PLATE],
    capture_output=True, text=True).stdout.strip())
pad = max(0.0, DUR - plate_dur) + 0.05

graph = ("[0:v]tpad=stop_mode=clone:stop_duration=%.2f[base];[0:a]apad=pad_dur=%.2f[aout];"
         % (pad, pad)) + "".join(shifts) + "".join(chain)

cmd = (["ffmpeg", "-y", "-v", "warning", "-stats", "-i", PLATE] + inputs
       + ["-filter_complex", graph, "-map", "[vout]", "-map", "[aout]",
          "-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le",
          "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
          # -t pins the output to exactly `duration`. tpad deliberately
          # overshoots so the last card frame is never short; without -t that
          # overshoot ships as extra frames past the audio.
          "-t", "%.3f" % DUR, OUT])

if "--print" in sys.argv:
    print(graph.replace(";", ";\n"))
    sys.exit()

print("compositing %d layers over %s -> %s" % (len(items), PLATE, OUT))
subprocess.run(cmd, check=True)
print("done")
