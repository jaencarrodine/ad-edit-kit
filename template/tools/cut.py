#!/usr/bin/env python3
"""Cut pass — strip dead air and retakes, keeping the source resolution.

Single-pass select/aselect: one encode, and A/V sync is guaranteed structurally
rather than by trimming two streams in parallel and hoping they agree.

    python3 tools/cut.py

Boundaries come from ad.json `cut.keeps` and must be set ACOUSTICALLY. Use
tools/find_seams.py to derive them — whisper's word timings run 0.27-0.40s early
on onsets, so trimming to them clips word tails (traps.md #1, #2).
"""
import json, subprocess

cfg = json.load(open("ad.json"))
keeps = cfg["cut"]["keeps"]
src, name, fps = cfg["source"], cfg["name"], cfg["fps"]

sel = "+".join("between(t\\,%.3f\\,%.3f)" % (a, b) for a, b in keeps)
out = "%s_cut.mov" % name

subprocess.run([
    "ffmpeg", "-y", "-v", "warning", "-stats", "-i", src,
    "-filter_complex",
    "[0:v]select='%s',setpts=N/FRAME_RATE/TB[v];"
    "[0:a]aselect='%s',asetpts=N/SR/TB[a]" % (sel, sel),
    "-map", "[v]", "-map", "[a]",
    "-c:v", "hevc_videotoolbox", "-b:v", "55M", "-tag:v", "hvc1",
    "-r", str(fps), "-fps_mode", "cfr",
    "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", out,
], check=True)

kept = sum(b - a for a, b in keeps)
print("%s — %d segments, %.2fs kept" % (out, len(keeps), kept))
print("VERIFY: re-transcribe and confirm no word tails are clipped, then")
print("        frame-check both sides of each seam — an acoustically clean cut")
print("        can still land on a head turn or blink (traps.md #4).")
