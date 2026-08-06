#!/usr/bin/env python3
"""Render a deterministic ?t= comp to a PNG sequence.

    python3 tools/render_comp.py <comp.html> <duration_s> <outdir> [fps] [jobs] [extra_query] [t0]

`extra_query` is appended to the URL, e.g. "cfg=a4_hook&accent=lava".
`t0`         shifts the first frame's t — comps authored against ABSOLUTE output
             time (overlays.html, captions) need it; comps authored relative to
             their own start (cards, the shared library) take 0.

ALPHA=1 in the environment renders transparent PNGs, for anything composited
OVER the footage. Omit it for full-frame cards, which replace the footage.

Each frame is an isolated headless screenshot, so frames render in parallel.
The comp MUST compute every animated value as a pure function of `t` — no CSS
animations, no requestAnimationFrame — or frames will not be reproducible.

Renderer: chrome-headless-shell, not desktop Chrome. Desktop Chrome shares
profile state across invocations, which wedged system-wide mid-batch on this
pipeline (unkillable processes, 6 min/frame). The shell binary with a throwaway
profile per frame renders in ~0.6s. Set AGNT_CHROME to override the auto-detect.
"""
import glob, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor


def find_chrome():
    if os.environ.get("AGNT_CHROME"):
        return os.environ["AGNT_CHROME"]
    # Playwright's chrome-headless-shell — the preferred renderer. Newest first.
    pats = [
        os.path.expanduser("~/Library/Caches/ms-playwright/chromium_headless_shell-*/"
                           "chrome-headless-shell-mac-*/chrome-headless-shell"),
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/"
                           "chrome-headless-shell-linux*/chrome-headless-shell"),
    ]
    hits = sorted((h for p in pats for h in glob.glob(p)), reverse=True)
    if hits:
        return hits[0]
    # Fall back to a full browser. Works, but see the docstring — it is slower
    # and it can collide with a desktop Chrome you have open.
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              shutil.which("google-chrome"), shutil.which("chromium")):
        if c and os.path.exists(c):
            sys.stderr.write("render_comp: falling back to %s — install "
                             "chrome-headless-shell (see INSTALL.md)\n" % c)
            return c
    sys.exit("render_comp: no Chrome found. Run ./check_env.sh, or set AGNT_CHROME.")


CHROME = find_chrome()

comp = os.path.abspath(sys.argv[1])
dur = float(sys.argv[2])
out = sys.argv[3]
fps = int(sys.argv[4]) if len(sys.argv) > 4 else 30
jobs = int(sys.argv[5]) if len(sys.argv) > 5 else 5
extra = ("&" + sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] else ""
# t0 offset — overlays.html is authored against ABSOLUTE output time, so a
# segment starting at 42.1s must render t=42.1.. not t=0..
t0 = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0

os.makedirs(out, exist_ok=True)
n = int(round(dur * fps))

# Stamp the run so a caller can tell a finished re-render from a half-finished
# one. Waiting on frame COUNT is unsafe when re-rendering into a populated
# directory — the count is already satisfied by the previous run's frames, so
# the wait returns immediately and you assemble a mix of old and new frames.
open(os.path.join(out, ".rendering"), "w").write("%d\n" % n)


def frame(i):
    t = t0 + i / fps
    dst = os.path.join(out, "f%04d.png" % i)
    # unique throwaway profile per frame: prevents "existing browser session"
    # no-ops when a desktop Chrome is running, and SingletonLock races between jobs
    prof = tempfile.mkdtemp(prefix="adkitchr")
    cmd = [
        CHROME, "--headless", "--disable-gpu", "--user-data-dir=" + prof,
        "--hide-scrollbars", "--force-device-scale-factor=1",
        "--window-size=1080,1920", "--virtual-time-budget=3000",
    ]
    # ALPHA=1 -> transparent PNGs, for overlay tracks composited over footage
    if os.environ.get("ALPHA") == "1":
        cmd.append("--default-background-color=00000000")
    cmd += ["--screenshot=" + dst, "file://%s?t=%.4f%s" % (comp, t, extra)]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    shutil.rmtree(prof, ignore_errors=True)
    return os.path.exists(dst)


with ThreadPoolExecutor(max_workers=jobs) as ex:
    ok = list(ex.map(frame, range(n)))

os.remove(os.path.join(out, ".rendering"))   # absence == this run finished
print("rendered %d/%d frames -> %s" % (sum(ok), n, out))
if not all(ok):
    missing = [i for i, v in enumerate(ok) if not v]
    print("MISSING:", missing[:20])
    sys.exit(1)
