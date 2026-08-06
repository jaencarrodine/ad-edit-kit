#!/usr/bin/env python3
"""Build the SFX bus as one 48kHz stereo WAV from ad.json's cue list.

Cues are summed in PYTHON, not with ffmpeg's amix: on this machine
`amix normalize=0` still averages its inputs (~-6dB) rather than summing, so a
bus built that way comes out quiet and its level depends on how many cues exist.

Licensed SFX often download at 96kHz. Resampling happens on decode here, so
everything is at timeline rate BEFORE the sum — never after a combine, which is
what drifts audio behind picture (traps.md #10).

    python3 tools/sfx.py
"""
import array, json, math, os, subprocess, wave

cfg = json.load(open("ad.json"))
SR, DUR = 48000, cfg["duration"]
S = cfg["audio"]["sfx"]
OUT = "audio/sfx_bus.wav"


def load(name):
    src = os.path.join("audio/sfx", S["samples"][name])
    alt = os.environ.get("SFX_ALT_" + name.upper())
    if alt:
        src = os.path.join("audio/sfx/alt", alt + ".wav")
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", src, "-ac", "2", "-ar", str(SR),
         "-f", "s16le", "-"], capture_output=True).stdout
    a = array.array("h")
    a.frombytes(raw)
    return a


samples = {n: load(n) for n in {c[0] for c in S["cues"]}}
n_out = int(DUR * SR) * 2
bus = array.array("i", bytes(4 * n_out))       # 32-bit accumulator, no mid-sum clip

for name, t, gdb in S["cues"]:
    src = samples[name]
    g = 10 ** (gdb / 20.0)
    off = int(t * SR) * 2
    for i in range(len(src)):
        j = off + i
        if j >= n_out:
            break
        bus[j] += int(src[i] * g)

peak = max(abs(v) for v in bus) or 1
print("bus peak %.1f dBFS" % (20 * math.log10(peak / 32767.0)))
if peak > 32767:
    sc = 32767.0 / peak
    bus = array.array("i", (int(v * sc) for v in bus))
    print("scaled %.2f dB to avoid clipping" % (20 * math.log10(sc)))

os.makedirs("audio", exist_ok=True)
w = wave.open(OUT, "w")
w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(array.array("h", (max(-32768, min(32767, v)) for v in bus)).tobytes())
w.close()
print("%s — %d cues, %.2fs" % (OUT, len(S["cues"]), DUR))
