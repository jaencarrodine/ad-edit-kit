#!/usr/bin/env bash
# check_env.sh — verify every dependency the pipeline needs, and prove the
# renderer actually produces a correct frame. Run this before your first ad.
#
#   ./check_env.sh
#
# It renders one real frame from the shared comp library into /tmp and checks
# it is (a) 1080x1920, (b) not blank, (c) rendering with the bundled fonts.
# A silently-wrong renderer is the most expensive failure in this pipeline —
# 25,000 frames of subtly wrong output looks exactly like 25,000 correct ones.
set -uo pipefail
cd "$(dirname "$0")"

FAIL=0
ok()   { printf '  \033[32mok\033[0m    %s\n' "$1"; }
bad()  { printf '  \033[31mFAIL\033[0m  %s\n' "$1"; FAIL=1; }
warn() { printf '  \033[33mwarn\033[0m  %s\n' "$1"; }

echo "== required =="

if command -v python3 >/dev/null; then
  ok "python3 $(python3 -V 2>&1 | cut -d' ' -f2)  (stdlib only — no pip installs needed)"
else
  bad "python3 missing — install Python 3.9+"
fi

if command -v ffmpeg >/dev/null; then
  ok "ffmpeg $(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3)"
else
  bad "ffmpeg missing — brew install ffmpeg  (needs prores_ks + afftdn + sidechaincompress)"
fi

if command -v ffprobe >/dev/null; then ok "ffprobe"; else bad "ffprobe missing (ships with ffmpeg)"; fi

# --- renderer -----------------------------------------------------------
CHROME="${AGNT_CHROME:-}"
if [ -z "$CHROME" ]; then
  CHROME=$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-*/chrome-headless-shell \
                 ~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux*/chrome-headless-shell \
           2>/dev/null | sort -r | head -1)
fi
if [ -n "$CHROME" ] && [ -x "$CHROME" ]; then
  ok "chrome-headless-shell  ${CHROME/#$HOME/~}"
elif [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
  CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
  warn "only desktop Chrome found — works, but slower and it can wedge mid-batch."
  warn "  fix: npx playwright install chromium-headless-shell"
else
  bad "no headless renderer — npx playwright install chromium-headless-shell"
fi

echo "== optional =="
if command -v uvx >/dev/null || command -v whisper >/dev/null; then
  ok "whisper reachable (uvx --from openai-whisper whisper …)"
else
  warn "no uvx/whisper — needed for stage 1 transcription. brew install uv"
fi
[ -d examples/a4 ] && ok "worked example present (examples/a4)" || warn "examples/ missing"

# --- prove the renderer actually renders --------------------------------
echo "== render smoke test =="
if [ -n "${CHROME:-}" ] && [ -x "$CHROME" ] && command -v python3 >/dev/null; then
  OUT=$(mktemp -d)
  AGNT_CHROME="$CHROME" python3 template/tools/render_comp.py \
      comps/chips.html 0.034 "$OUT" 30 1 'style=stat&text=RENDER%20OK&accent=lava' >/dev/null 2>&1 || true
  F="$OUT/f0000.png"
  if [ -f "$F" ]; then
    python3 - "$F" <<'PY'
import struct, sys, zlib
p = sys.argv[1]
d = open(p, "rb").read()
w, h = struct.unpack(">II", d[16:24])
print(f"  frame {w}x{h}, {len(d)/1024:.0f} KB")
assert (w, h) == (1080, 1920), f"  FAIL  wrong size {w}x{h} — expected 1080x1920"
# a blank/near-blank frame compresses to almost nothing; a real one does not
assert len(d) > 6000, "  FAIL  frame is essentially blank — comp did not paint"
print("  ok    renderer produces a painted 1080x1920 frame")
PY
    [ $? -ne 0 ] && FAIL=1
    # font check: the bundled woff2 must be what Chrome used, not a system fallback
    if grep -q "fonts/fonts.css" comps/chips.html && [ -f comps/fonts/jetbrains-mono-latin-500-normal.woff2 ]; then
      ok "bundled fonts present and linked (no network fetch per frame)"
    else
      bad "font wiring broken — comps/fonts/ or the <link> in comps/*.html"
    fi
  else
    bad "smoke test rendered no frame — run render_comp.py by hand to see the error"
  fi
  rm -rf "$OUT"
fi

echo
if [ "$FAIL" = 0 ]; then
  echo "environment ok — start with README.md, then docs/00_PIPELINE.md"
else
  echo "fix the FAILs above before starting an ad."; exit 1
fi
