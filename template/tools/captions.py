#!/usr/bin/env python3
"""Chunk word-level timings into caption cards, then inline them into the comp.

    python3 tools/captions.py <words.json>

Two rules that are not obvious:

1. Compound-word fixes must run BEFORE chunking. Whisper splits hyphenated and
   punctuated compounds into separate tokens ("day"/"-to"/"-day", "4"/",000").
   Correcting the joined chunk text misses any pair a chunk boundary happens to
   split — that is exactly how "day -to" survived a1's first pass (traps.md #12).

2. Every caption holds until the next begins, so there is no flicker in the gaps.
"""
import json, re, sys

cfg = json.load(open("ad.json"))
C = cfg["captions"]
raw = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "tools/words.json"))

# merge punctuation-leading tokens into the preceding word — BEFORE chunking
words = []
for w in raw:
    t = w["word"].strip()
    if words and t and t[0] in "-,.%'" and t not in {"-", ","}:
        words[-1]["word"] = words[-1]["word"].rstrip() + t
        words[-1]["end"] = w["end"]
    else:
        words.append(dict(w))

chunks, cur = [], []
for i, w in enumerate(words):
    cur.append(w)
    txt = " ".join(x["word"].strip() for x in cur)
    nxt = words[i + 1] if i + 1 < len(words) else None
    gap = (nxt["start"] - w["end"]) if nxt else 99
    nxt_txt = (txt + " " + nxt["word"].strip()) if nxt else txt
    if (len(cur) >= C["chunk_max_words"] or gap > C["pause_break"] or nxt is None
            or len(nxt_txt) > C["chunk_max_chars"]):
        chunks.append({"a": round(cur[0]["start"], 3),
                       "b": round(cur[-1]["end"], 3), "t": txt})
        cur = []

for c in chunks:
    for pat, rep in C.get("fixes", []):
        c["t"] = c["t"].replace(pat, rep)
    c["t"] = re.sub(r"\s+([,.!?])", r"\1", c["t"]).strip()

for i, c in enumerate(chunks[:-1]):
    c["b"] = max(c["b"], min(chunks[i + 1]["a"], c["b"] + 0.30))

json.dump(chunks, open("tools/captions.json", "w"), indent=1)

# inline into the comp so each frame render is self-contained
cards = [[t["at"], t["until"] if t.get("until") is not None else 1e9]
         for t in cfg["timeline"] if t["kind"] == "card"]
src = open("comps/captions.html").read()
src = (src.replace("__CAPS__", json.dumps(chunks, separators=(",", ":")))
          .replace("__CARDS__", json.dumps(cards))
          .replace("__ACCENTS__", json.dumps(cfg["accents"]))
          .replace("__KEYWORDS__", json.dumps(C["keywords"]))
          .replace("__Y_HIGH__", str(C["y_high"]))
          .replace("__Y_LOW__", str(C["y_low"])))
open("comps/_captions_built.html", "w").write(src)

longest = max(chunks, key=lambda c: len(c["t"]))
print("%d chunks, longest %d chars: %r" % (len(chunks), len(longest["t"]), longest["t"]))
print("mean %.2fs on screen" % (sum(c["b"] - c["a"] for c in chunks) / len(chunks)))
leftover = [c["t"] for c in chunks if re.search(r"\s[-,.%]|\d\s+,", c["t"])]
print("residual whisper artifacts:", leftover if leftover else "none")
