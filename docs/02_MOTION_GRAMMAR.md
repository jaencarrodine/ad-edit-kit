# Motion grammar — what "smooth and clean" actually means

This is the constraint set that makes ten ads look like one campaign instead of
ten experiments. It is deliberately small. Every rule here was either designed up
front or forced by a review note.

## Easing and timing

One easing token everywhere: `cubic-bezier(0.16, 1, 0.3, 1)` (`var(--ease)` in
`comps/tokens.css`). 300–600ms entrances, 60ms stagger down a list.

Nothing bounces. Nothing spins. No `back.out`, no glitch flicker, no breathing
pulse — that was the v1 look and it reads as a different brand now.

**Count-ups always resolve before their exit.** Never window a number mid-roll:
if the comp's count settles at t=3.4, the timeline item cannot end at 3.2. Every
comp header lists its settle time for exactly this reason.

## The six moves — nothing else

1. **Hairline sweep** — a 1px accent line wipes the frame on a section change
   (hook→proof, proof→offer). This replaces every hard cut between graphic
   sections.
2. **Rise** — a card or tile slides up 24px and fades in; grids stagger 60ms.
   The exit reverses on the same axis.
3. **Match-on-word** — every graphic lands ON its VO word, taken from the
   whisper timings of the cut (`tools/cut_words.json`). SFX cues come from the
   same source. Nothing in the batch is eyeballed against the video.
4. **Punch-in ↔ card** — full-frame cards enter at a talking-head zoom apex and
   exit on the same zoom axis.
5. **Camera-move continuity** — causally linked graphics (a diagram that becomes
   a list; a result that becomes a notification) connect via one continuous
   move, not a cut.
6. **Snap-zoom** — a ≤6-frame push onto a counter or chip *inside* footage, held
   until the number resolves, exiting on the same axis. Only ever onto UI in the
   footage, never onto an editorial card.

## Placement

Layout budget at 1080×1920:

| Band | Owner |
|---|---|
| 0–8% | top chrome / brandbar |
| 15–50% | face — alpha graphics must not cover it |
| 62–65% | burned-in captions (default row) |
| 70–88% | lower-third cards |
| right rail 34–48% | persistent index |

**Face-clearance rule.** Alpha cards sit top-right or lower-third so the face is
never covered. Full-frame cards cover the face entirely — that is the point, they
hide a cut. Index rails take the side the speaker leans away from.

**Safe area for chips and panels:** x [90, 990], y [280, 1460]. Below 1460 is the
caption row's territory when a card is up (y=1500), and above 280 is the
brandbar.

## Accent discipline

**One accent per section.** The rotation through the nine hues is the signature —
no single hue is. Consecutive cards step to a different accent the way the site
steps through sections.

**The primary CTA stays white.** `#FFFFFF` fill, `#04050C` text, never the
section accent, so it reads identically in every card. This is the single
most-violated rule in the system — check it on every card you build.

**Diegetic vs editorial.** If you composite real product UI (a screen recording,
an app capture), it keeps its own colours exactly as a real screen recording
would. Editorial graphics — comps, chips, cards, captions — carry the ad's one
proof accent. The two are allowed to differ in the same frame; that difference is
part of what makes the captured UI read as real rather than as another graphic.

**Caption accents must switch at card boundaries** so a caption sitting over a
card inherits that card's colour. That is why `accents` in `ad.json` and the card
`at`/`until` times share boundary values.

## Density and copy

- **A graphic every 8–10s of cut runtime.** The spine sections (offer, curriculum
  rail, seat meter, CTA) count toward this — they are shared comps you configure
  once.
- **On-screen copy renders only words the VO backs** — verbatim or a faithful
  compression. First person stays first person.
- **A card starts BEFORE its beat, not on it.** A takeover that begins exactly at
  a jump cut *is* the cut. Start it 2–4 frames early so the card is already on
  screen when the cut lands and the cut hides underneath it (trap #10).

## The determinism rule

Every comp must compute every animated value as a pure function of `?t`.

No CSS animations, no `requestAnimationFrame`, no `Date.now()`, no `Math.random()`.
The renderer screenshots each frame in a **separate browser process**; anything
that depends on wall-clock time or on animation state carried between frames will
render differently every time and you will get a sequence that judders in ways no
easing curve explains.

The upside is worth the constraint: any frame renders in isolation, frames render
in parallel, and a re-render of frame 412 is bit-identical to the first one — so
when you diff two renders, every difference you see is real.
