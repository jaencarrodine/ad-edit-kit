#!/usr/bin/env python3
"""Build reframe.segments per ad — cut between static sizes, don't drift.

    python3 tools/reframe_plan.py

Previous versions put movement on every segment: a slow push or pull running the whole
time. That is the amateur tell. Continuous motion reads as a filter applied to the
footage rather than an edit, and after 30 seconds the eye stops seeing it as anything
but restlessness — which is exactly the "zoom in zoom out repeatedly" note.

How this is actually cut:

  * SHOTS ARE STATIC. z0 == z1. The frame holds, the way a real camera on sticks holds.
  * The energy is the SIZE CHANGE AT THE CUT. Four discrete sizes, and neighbours must
    differ by at least two steps, so every jump cut lands as a genuine change of shot
    rather than a nudge. That is what makes a jump cut read as a second angle.
  * A LONG SHOT GETS A HARD CUT INSIDE IT. Holding one size for 12s is dead air, and
    there is no second angle to cut to — so change size instantaneously (0.03s) on a
    word. It reads as a cut to another camera, not as a zoom. This is the move that
    replaces drifting.
  * MOVEMENT IS RATIONED. Two slow pushes in the whole ad, both earned: one building
    through the last beat before the offer, one on the close. Nothing else moves.

Sizes are chosen from what is being said, and the ad tightens as it goes — widest
through the curriculum, where the lower-thirds and chapter rail need room.
"""
import json, os, re, sys

#            wide   med    close  tight
SIZES = [1.12, 1.30, 1.48, 1.66]
EYE_FRAC = 0.34
HARD = 0.03          # instantaneous size change — a cut, not a zoom
PUSH = 0.12          # the one earned move


CTA = ("seats available", "link below", "save your", "save my", "click the link",
       "see you on thursday", "grab your", "filling up", "going quick", "registering takes")
OFFER = ("masterclass", "free live", "i'm hosting", "im hosting", "i'm running",
         "on thursday", "90 minutes", "give me 90")
LIST = ("first i'll", "first, i'll", "then i'll", "finally", "and third", "i'll teach you",
        "i'll show you how", "we'll cover", "step by step")

# preferred size index per beat type; the ad tightens toward the close
PREF = {"list": 0, "stakes": 1, "offer": 2, "cta": 3}

# A cut is exposed by DISCONTINUITY — his head or posture landing somewhere else across
# the seam. The bigger that jump, the bigger the change of shot size has to be, because
# a large size change is what lets the brain accept it as a new angle instead of reading
# a glitch. Measured by _plan/seam_jump.py.
JUMPS = json.load(open("tools/seam_jumps.json")) if os.path.exists("tools/seam_jumps.json") else []
BIG_HEAD, BIG_FRAME = 90, 15.0


def big_seams():
    """indices of shots whose INCOMING cut carries a large positional jump"""
    out = set()
    for r in JUMPS:
        if (r["head_px"] is not None and r["head_px"] > BIG_HEAD) or r["frame"] > BIG_FRAME:
            out.add(r["seam"])          # seam n sits between shot n and shot n+1
    return out


def classify(text):
    t = re.sub(r"\s+", " ", text).lower()
    if any(k in t for k in CTA):
        return "cta"
    if any(k in t for k in LIST):
        return "list"
    if any(k in t for k in OFFER):
        return "offer"
    return "stakes"


cfg = json.load(open("ad.json"))
ad = cfg["name"]
keeps = cfg["cut"]["keeps"]
words = json.load(open("tools/words.json"))
if "reframe" not in cfg or "eye_y" not in cfg.get("reframe", {}):
    raise SystemExit("measure the anchors first:  python3 tools/anchor.py")
fx, ey = cfg["reframe"]["face_x"], cfg["reframe"]["eye_y"]

if True:

    spans, t = [], 0.0
    for a, b in keeps:
        spans.append((round(t, 3), round(t + (b - a), 3), a, b))
        t += b - a

    owords = []
    for s0, _, a, b in spans:
        for w in words:
            if a <= w["start"] < b:
                owords.append(round(s0 + (w["start"] - a), 3))

    kinds = [classify(" ".join(w["word"] for w in words if a <= w["start"] < b))
             for _, _, a, b in spans]

    # Assign a size per shot. Simply "jump 2 steps from the last one" ping-pongs between
    # the same pair — a metronome with cuts instead of drifts, which is the same fault in
    # a new costume. Score every size instead: it must differ from the previous shot,
    # should not be one used recently, and should sit near what the beat wants. That
    # spends the whole range and keeps the pattern unpredictable.
    bigs = big_seams()
    idx, recent = [], []
    for i, k in enumerate(kinds):
        want = PREF[k]
        exposed = i in bigs                                # seam i leads INTO shot i+1
        best, best_score = None, -1e9
        for c in range(4):
            if idx and abs(c - idx[-1]) < 2:
                continue                                   # not a real change of shot
            score = -abs(c - want) * 1.0                   # what the beat wants
            score -= sum(3.0 / (n + 1) for n, r in enumerate(reversed(recent)) if r == c)
            if idx:
                # on an exposed cut the size change outranks everything else
                score += (4.0 if exposed else 0.35) * abs(c - idx[-1])
            if score > best_score:
                best, best_score = c, score
        if best is None:
            best = 3 if (idx and idx[-1] <= 1) else 0
        idx.append(best)
        recent = (recent + [best])[-3:]

    # the two earned moves: last beat before the offer, and the close
    push_at = set()
    for i, k in enumerate(kinds):
        if k in ("offer", "cta") and i and kinds[i - 1] == "stakes":
            push_at.add(i - 1)
            break
    for i in range(len(kinds) - 1, -1, -1):
        if kinds[i] == "cta" and spans[i][1] - spans[i][0] > 2.0:
            push_at.add(i)
            break

    segs = []
    for i, ((s0, s1, _, _), k) in enumerate(zip(spans, kinds)):
        z = SIZES[idx[i]]
        span = s1 - s0
        z1 = z
        snaps = []

        if i in push_at and span > 2.0:
            z1 = round(min(1.78, z + PUSH), 3)          # the one slow move
        else:
            # hold — and if the hold is long, cut inside it rather than drift
            cur, nxt = z, None
            for frac in (0.42, 0.72):
                if span < 6.5 or (span < 10.5 and frac > 0.5):
                    continue
                tgt = s0 + span * frac
                w = min((x for x in owords if x > tgt), key=lambda x: abs(x - tgt),
                        default=None)
                if w is None or not (s0 + 1.2 < w < s1 - 1.2):
                    continue
                # pick a size unlike this shot AND unlike its neighbours
                near = {idx[i]}
                if i:
                    near.add(idx[i - 1])
                if i + 1 < len(idx):
                    near.add(idx[i + 1])
                cand = [c for c in range(4) if abs(c - idx[i]) >= 2 and c not in near] \
                    or [c for c in range(4) if abs(c - idx[i]) >= 2]
                nxt = SIZES[cand[(i + len(snaps)) % len(cand)]]
                if abs(nxt - cur) < 0.15:
                    continue
                snaps.append([round(w, 3), round(nxt, 3), HARD])
                cur = nxt
            if snaps:
                z1 = z

        segs.append([s0, s1, round(z, 3), round(z1, 3), snaps])

    segs[-1][1] = round(spans[-1][1], 3)
    cfg["reframe"] = {"eye_y": ey, "face_x": fx, "eye_frac": EYE_FRAC, "segments": segs}
    json.dump(cfg, open("ad.json", "w"), indent=2)
    cuts = sum(len(s[4]) for s in segs)
    marks = "".join(("WMCT"[j] + ("*" if (n and (n - 1) in bigs) else " "))
                    for n, j in enumerate(idx))
    print("%-4s %2d shots + %d cuts-within, %d moves, %d exposed   %s"
          % (ad, len(segs), cuts, len(push_at), len(bigs), marks))
