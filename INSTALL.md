# Install

macOS or Linux. Nothing is installed into Python — the tools are stdlib only.

```bash
# 1 · ffmpeg (needs prores_ks, afftdn, sidechaincompress — the Homebrew build has them)
brew install ffmpeg

# 2 · the renderer: chrome-headless-shell
npx playwright install chromium-headless-shell

# 3 · whisper, for transcription (uv runs it without installing anything permanently)
brew install uv

# 4 · verify — this renders a real frame and checks it
./check_env.sh
```

On Linux: `apt install ffmpeg`, and `npx playwright install chromium-headless-shell`
works the same. `check_env.sh` finds the binary in `~/.cache/ms-playwright/`.

## Why chrome-headless-shell and not desktop Chrome

Desktop Chrome shares profile state across invocations. Rendering thousands of
frames through it wedged this pipeline system-wide mid-batch — unkillable
processes, 6 minutes per frame. The shell binary with a throwaway profile per
frame renders in ~0.6s and cannot collide with a browser you have open.

If you must use desktop Chrome, `render_comp.py` falls back to it with a warning.
Override the auto-detection with `AGNT_CHROME=/path/to/binary`.

## Fonts

JetBrains Mono and IBM Plex Sans ship as woff2 in `comps/fonts/` and are linked
locally. Don't replace them with a Google Fonts `<link>` — that is one network
fetch per frame, which is both a stall and a source of nondeterminism.

## What you don't need

- No Node project, no build step, no npm dependencies (Playwright is used only to
  fetch the browser binary).
- No Python packages — `python3` from the system is enough.
- No After Effects, Premiere, Resolve, or any NLE. The edit is `ad.json`.
- No GPU.

## Disk and time

A 75-second ad renders ~6,000 PNGs (~4 GB) and produces a ProRes assembly of
~1 GB. Budget 20 GB free per ad while working, and delete `renders/frames/` once
the master is muxed and QA'd. At 10 parallel jobs the graphics pass for one ad is
roughly 15–25 minutes of wall clock.
