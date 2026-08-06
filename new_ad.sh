#!/usr/bin/env bash
# new_ad.sh — scaffold an ad working directory.
#
#   ./new_ad.sh <name> [/path/to/raw.mov]
#
# Creates ads/<name>/ with its own copy of the tools and the per-ad comps, an
# ad.json stamped with the name, and the directory layout every tool assumes.
# The raw file, if given, is copied in as <name>_source.mov (the name the tools
# look for). Nothing is shared between ads except the comp library in comps/ —
# per-ad copies are deliberate, so editing a comp for one ad can never silently
# change an ad you already shipped.
set -euo pipefail
cd "$(dirname "$0")"

NAME="${1:?usage: ./new_ad.sh <name> [raw.mov]}"
SRC="${2:-}"
DIR="ads/$NAME"

[ -e "$DIR" ] && { echo "ads/$NAME already exists — pick another name."; exit 1; }

mkdir -p "$DIR"/{tools,comps,assets,audio/sfx,renders/frames}
cp template/tools/* "$DIR"/tools/
cp template/comps/*.html "$DIR"/comps/
cp template/fill_frames.sh "$DIR"/tools/fill_frames.sh
chmod +x "$DIR"/tools/fill_frames.sh

python3 - "$NAME" "$DIR" <<'PY'
import json, sys
name, d = sys.argv[1], sys.argv[2]
cfg = json.load(open("template/ad.json"))
cfg["name"] = name
cfg["source"] = f"{name}_source.mov"
# The template ships an EMPTY timeline on purpose. It used to carry a1's card
# timings, and every ad scaffolded from it inherited authoritative-looking
# numbers that belonged to a different video (traps #41).
assert cfg["timeline"] == [] and cfg["reframe"]["segments"] == []
json.dump(cfg, open(f"{d}/ad.json", "w"), indent=1)
PY

if [ -n "$SRC" ]; then
  echo "copying source…"
  cp "$SRC" "$DIR/${NAME}_source.mov"
  ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate,duration \
          -of default=noprint_wrappers=1 "$DIR/${NAME}_source.mov"
fi

cat <<EOF

created ads/$NAME

next:
  cd ads/$NAME
  ffmpeg -i ${NAME}_source.mov -vn -ac 1 -ar 16000 audio/src.wav
  uvx --from openai-whisper whisper audio/src.wav --model small --language en \\
      --word_timestamps True --output_format json --output_dir tools/

then follow docs/00_PIPELINE.md from stage 1. Read docs/01_TRAPS.md first.
EOF
