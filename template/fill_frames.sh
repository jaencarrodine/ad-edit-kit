#!/usr/bin/env bash
# fill_frames.sh — render every timeline item of ad.json into
# renders/frames/<kind><index>/f%04d.png.
#
# This file is HAND-WRITTEN per ad, one block per timeline index, and it is the
# only place the render arguments for this ad exist. Keep it in sync with
# ad.json by hand: assemble.py derives each frames dir from the timeline INDEX,
# so if you insert an item in the middle you rename the directory every later
# item looks for. APPEND items; never insert. (traps #42)
#
# Idempotent: each block rm -rf's ONLY its own frames dir, so you can re-run
# after changing one card without re-rendering the other twenty minutes.
#
# Two kinds of comp, and mixing them up is silent:
#   * comps/cards.html, comps/article_reveal.html and ../../../comps/*.html are
#     authored RELATIVE to their own start        -> t0 argument 0 (or omitted)
#   * comps/overlays.html and the caption comp are authored against ABSOLUTE
#     output time                                 -> t0 argument = the item's `at`
#
# ALPHA=1 for anything that sits OVER the presenter (overlay kind).
# No ALPHA for full-frame cards, which replace him.
set -euo pipefail
cd "$(dirname "$0")/.."

LIB=../../comps          # shared comp library (kit/comps)

# ── item 0 · card0 — <what this is> (<at>–<until>) ──────────────────────────
# rm -rf renders/frames/card0
# python3 tools/render_comp.py $LIB/task_list.html <dur> renders/frames/card0 30 5 \
#         'cfg=<config-key>&accent=<hue>&step=1.15'

# ── item 1 · card1 — offer card ─────────────────────────────────────────────
# cards.html takes ?c=, not ?cfg=
# rm -rf renders/frames/card1
# python3 tools/render_comp.py comps/cards.html <dur> renders/frames/card1 30 5 'c=offer'

# ── item 2 · overlay2 — curriculum lower-thirds + rail (ABSOLUTE time) ──────
# rm -rf renders/frames/overlay2
# ALPHA=1 python3 tools/render_comp.py comps/overlays.html <dur> renders/frames/overlay2 30 5 '' <at>

# ── item 3 · overlay3 — emphasis chip ───────────────────────────────────────
# rm -rf renders/frames/overlay3
# ALPHA=1 python3 tools/render_comp.py $LIB/chips.html <dur> renders/frames/overlay3 30 5 \
#         'style=stat&text=URL%20ENCODED%20TEXT&accent=<hue>'

# ── item 4 · card4 — your own footage (screen recording, export, anything) ──
# Any PNG sequence works; the frames dir IS the interface. From a video file:
# rm -rf renders/frames/card4 && mkdir -p renders/frames/card4
# ffmpeg -y -v error -ss <in> -i assets/screen.mov -t <dur> -r 30 \
#   -vf "crop=<w>:<h>:<x>:<y>,scale=1080:-2,pad=1080:1920:0:(1920-ih)/2:0x04050C" \
#   -start_number 0 renders/frames/card4/f%04d.png

echo "DONE — remember: item index in the dir name must match ad.json's timeline index"
