#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# REFERENCE COPY — this is the real, shipped graphics pass for a4, kept as an
# example. Two things differ from this kit's layout, both marked below:
#   * the shared comp library was `../_comps_v2`; here it is `../../comps`
#   * $FOOTAGE was an external pre-composed PNG pool (item 3). Point it at your
#     own frames, or replace that item with a comp.
# To run it, copy into ads/<name>/tools/ and fix those two paths.
# ─────────────────────────────────────────────────────────────────────────────
# fill_frames.sh — a4 graphics pass: renders every comp item and fills every
# footage item of ad.json's timeline into renders/frames/<kind><i>/f%04d.png.
# Idempotent: each block rm -rf's ONLY its own frames dir before filling.
# Comps in _comps_v2 and comps/cards.html are t-RELATIVE (t0=0).
# comps/overlays.html is authored ABSOLUTE -> rendered with t0 = the item's `at`.
set -euo pipefail
cd "$(dirname "$0")/.."

FOOTAGE="${FOOTAGE:-../assets/footage}"   # <- external PNG pool; supply your own

# ── item 0 · card0 — task_list a4_hook (6.24–12.13) ── chips land on the VO
#    list at step=1.15; ×15 tally rolls 10.24–11.44, settled 11.86
rm -rf renders/frames/card0
python3 tools/render_comp.py ../_comps_v2/task_list.html 5.89 renders/frames/card0 30 5 'cfg=a4_hook&accent=lava&step=1.15'

# ── item 1 · card1 — stat_math a4_cost (12.13–25.58) ── m2/m3 re-timed to VO:
#    slam 15.53, fraction label 19.72, THE REAL COST 22.80, white line 23.40
rm -rf renders/frames/card1
python3 tools/render_comp.py ../_comps_v2/stat_math.html 13.45 renders/frames/card1 30 5 'cfg=a4_cost&accent=lava&m2=6.09&m3=10.17'

# ── item 2 · card2 — offer card (32.96–36.55) ── cards.html is ?c= not ?cfg=
rm -rf renders/frames/card2
python3 tools/render_comp.py comps/cards.html 3.59 renders/frames/card2 30 5 'c=offer'

# ── item 3 · card3 — wizard typing micro-clip (58.45–60.30) ── pre-composed
#    1080x1920 pool, direct copy of the LAST 56 frames (95–150: type-out + send)
rm -rf renders/frames/card3
mkdir -p renders/frames/card3
ffmpeg -y -v error -start_number 95 -framerate 30 -i "$FOOTAGE/wizard_typing_%04d.png" \
  -frames:v 56 -start_number 0 renders/frames/card3/f%04d.png

# ── item 4 · card4 — end card (66.16–end) ── seat meter resolves at rel 2.40
rm -rf renders/frames/card4
python3 tools/render_comp.py comps/cards.html 9.21 renders/frames/card4 30 5 'c=end'

# ── item 5 · overlay5 — curriculum lowers + 2-row rail (44.20–65.95) ──
#    overlays.html is authored ABSOLUTE output time -> t0=44.20
rm -rf renders/frames/overlay5
ALPHA=1 python3 tools/render_comp.py comps/overlays.html 21.75 renders/frames/overlay5 30 5 '' 44.20

# ── item 6 · overlay6 — callback chip THAT SAME REPORT ×15 (54.02–55.68)
rm -rf renders/frames/overlay6
ALPHA=1 python3 tools/render_comp.py ../_comps_v2/chips.html 1.66 renders/frames/overlay6 30 5 'style=stat&text=THAT%20SAME%20REPORT%20%C3%9715&accent=lava'

# ── item 7 · overlay7 — chip NO TECHNICAL SKILLS (56.90–58.45)
rm -rf renders/frames/overlay7
ALPHA=1 python3 tools/render_comp.py ../_comps_v2/chips.html 1.55 renders/frames/overlay7 30 5 'cfg=a4_no_skills&accent=lava'

# ── item 8 · overlay8 — chip IF YOU CAN USE A CHATBOT, D8 default (58.50–60.30)
rm -rf renders/frames/overlay8
ALPHA=1 python3 tools/render_comp.py ../_comps_v2/chips.html 1.80 renders/frames/overlay8 30 5 'cfg=a4_chatbot&accent=lava'

echo "DONE — 9 timeline items filled (5 cards, 4 overlays)"
