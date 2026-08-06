#!/usr/bin/env bash
# build_ad.sh — one command for stages 5–8 once the cut, the reframe and the
# timeline are done. Stops on the first failure; every stage is re-runnable.
#
#   ./build_ad.sh <name>
#
#   1. tools/fill_frames.sh        comps + any footage -> renders/frames/*
#   2. tools/captions.py           on the CUT's own word timings
#   3. append caption timeline items at card boundaries
#   4. render the caption items    (ALPHA, t0 = each item's `at`)
#   5. tools/assemble.py           -> <name>_assembly.mov
#   6. tools/sfx.py + tools/mix.sh -> audio/<name>_master.wav
#   7. mux + verify durations and loudness -> <name>_master.mov
set -euo pipefail
AD="${1:?usage: ./build_ad.sh <name>}"
cd "$(dirname "$0")/ads/$AD"

cp ad.json .ad.json.bak       # every stage below can be re-run from this
python3 - <<'PY'
import json
tl = json.load(open("ad.json"))["timeline"]
assert len(tl) >= 3, f"ad.json timeline has {len(tl)} items — wire the timeline first (docs/03_ASSEMBLY_RECIPE.md)"
PY
NAME=$(python3 -c "import json;print(json.load(open('ad.json'))['name'])")

echo "== [$NAME] 1/7 fill frames =="
bash tools/fill_frames.sh

echo "== [$NAME] 2/7 captions build =="
python3 tools/captions.py tools/cut_words.json

echo "== [$NAME] 3/7 caption timeline items =="
python3 - <<'PY'
import json
cfg = json.load(open("ad.json"))
tl = cfg["timeline"]
if not any(t["kind"] == "caption" for t in tl):
    dur = cfg["duration"]
    # Segment at card boundaries so caption renders parallelise, and so a
    # caption item never straddles a card (its y-row changes at that line).
    bounds = sorted({0.0} | {t["at"] for t in tl if t["kind"] == "card"}
                    | {t["until"] for t in tl if t["kind"] == "card" and t.get("until")})
    bounds = [b for b in bounds if b < dur - 0.5]
    segs = list(zip(bounds, bounds[1:] + [None]))
    for a, b in segs:
        tl.append({"kind": "caption", "comp": "captions", "at": round(a, 3),
                   "until": (round(b, 3) if b is not None else None),
                   "dur": round((b if b is not None else dur) - a, 3)})
    json.dump(cfg, open("ad.json", "w"), indent=1)
    print(f"appended {len(segs)} caption items")
else:
    print("caption items already present")
PY

cp ad.json .ad.json.build     # post-caption authoritative state for this build

echo "== [$NAME] 4/7 render captions =="
python3 - <<'PY'
import json, os, subprocess
cfg = json.load(open("ad.json"))
for i, t in enumerate(cfg["timeline"]):
    if t["kind"] != "caption":
        continue
    d = f"renders/frames/caption{i}"
    n_expect = int(round(t["dur"] * cfg["fps"]))
    # cached only if the dir is full AND no render is in flight — never trust
    # the frame count alone (traps #12)
    if (os.path.isdir(d) and not os.path.exists(f"{d}/.rendering")
            and len([f for f in os.listdir(d) if f.endswith(".png")]) >= n_expect):
        print(f"caption{i}: cached"); continue
    env = dict(os.environ, ALPHA="1")
    subprocess.run(["python3", "tools/render_comp.py", "comps/_captions_built.html",
                    str(t["dur"]), d, str(cfg["fps"]), "10", "style=accent", str(t["at"])],
                   check=True, env=env)
PY

cp .ad.json.build ad.json

echo "== [$NAME] 5/7 composite =="
python3 tools/assemble.py

echo "== [$NAME] 6/7 audio =="
python3 tools/sfx.py
bash tools/mix.sh

echo "== [$NAME] 7/7 mux + verify =="
ffmpeg -y -v error -i "${NAME}_assembly.mov" -i "audio/${NAME}_master.wav" \
  -map 0:v -map 1:a -c:v copy -c:a pcm_s24le -ar 48000 "${NAME}_master.mov"
python3 - <<'PY'
import json, subprocess
cfg = json.load(open("ad.json"))
name, dur = cfg["name"], cfg["duration"]
def probe(f, s):
    return float(subprocess.run(["ffprobe","-v","error","-select_streams",s,
        "-show_entries","stream=duration","-of","csv=p=0",f],
        capture_output=True,text=True).stdout.strip().split("\n")[0])
v, a = probe(f"{name}_master.mov","v"), probe(f"{name}_master.mov","a")
print(f"master: video {v:.3f}s audio {a:.3f}s (ad.json {dur:.3f}s)")
assert abs(v - dur) < 0.2 and abs(a - dur) < 0.2, "DURATION MISMATCH"
lufs = subprocess.run(["ffmpeg","-i",f"audio/{name}_master.wav","-af",
    "loudnorm=print_format=summary","-f","null","-"],capture_output=True,text=True).stderr
il = [l for l in lufs.split("\n") if "Input Integrated" in l]
print(il[0].strip() if il else "loudness: n/a")
PY
echo "== [$NAME] DONE -> ads/$AD/${NAME}_master.mov =="
echo "   now run stage 9 QA (docs/00_PIPELINE.md) — the build passing is not the same as the ad being right."
