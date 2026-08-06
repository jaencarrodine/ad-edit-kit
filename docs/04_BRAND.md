# The look

Every value here is a token in `comps/tokens.css`. Read a colour from the token,
never from a hex you typed — that is what keeps twelve comps and ten ads
consistent, and what makes a rebrand a one-file change.

## Palette

| Token | Hex | Role |
|---|---|---|
| `--bg` | `#04050C` | canvas — near-black, very slightly cool |
| `--surface` | `#111113` | raised surface |
| `--surface-2` | `#151619` | **card fill** |
| `--surface-3` | `#1D1E20` | nested / hover fill |
| `--border-dim` | `#1A1B1E` | faintest hairline — the grid field |
| `--border` | `#26282B` | default hairline — the one card border |
| `--border-strong` | `#38393E` | emphasised edge |
| `--text` | `#E7E8E9` | primary text |
| `--text-muted` | `#989AA0` | secondary |
| `--text-dim` | `#696B72` | tertiary / labels |
| `--success` `--warn` `--info` `--danger` | `#38C790` `#FABD2E` `#479EF5` `#E7404C` | semantic |

Section accents — **ration ONE per card or section**, never two in a frame:

| Name | Hex | |
|---|---|---|
| `arctic` | `#468AF6` | blue |
| `lava` | `#F67723` | orange |
| `vaporwave` | `#CF5FF1` | violet |
| `burst` | `#1BDAF3` | cyan |
| `rosegold` | `#EF61A8` | pink |
| `oceanic` | `#34D5C0` | teal |
| `aurora` | `#3BDE77` | green |
| `voltage` | `#22CE92` | emerald |
| `nebula` | `#8069F2` | indigo |

These nine are the whole set. An invented name makes `var(--accent-<name>)`
resolve to nothing and the element silently renders white (trap #39).

Accent goes on: section index numbers, status dots, counts and key data points,
ONE focal headline word, active states. Never flood a surface with it.

**The CTA stays white** — `#FFFFFF` fill, `#04050C` text. The primary CTA is the
neutral contrast anchor and must not pick up the section accent, so it reads
identically in every card.

## Type

Two families, split by role:

- **JetBrains Mono** — labels, eyebrows, headings, all numerals, CTAs, chrome.
- **IBM Plex Sans** — body copy and burned-in captions only.

Weights run **light**. Big numerals are `font-weight: 300` with
`font-variant-numeric: tabular-nums` and tight tracking (−0.02em to −0.03em).
Card titles are mono 500. Uppercase mono labels take `letter-spacing: 0.08em`
(`--track-term`); eyebrows take `0.15em` (`--track-term-wide`).

Scale at 1080×1920 (all tokens):

| Element | Token | Size |
|---|---|---|
| micro label (mono, uppercase) | `--t-micro` | 24px |
| eyebrow | `--t-eyebrow` | 26px |
| body (sans) | `--t-body` | 34px |
| lead (sans) | `--t-lead` | 40px |
| card title (mono 500) | `--t-title` | 58px |
| display (mono 300) | `--t-display` | 96px |
| hero numeral (mono 300) | `--t-numeral` | 250px |
| burned-in caption (sans 600) | — | 62px |

Both families are bundled as woff2 in `comps/fonts/` and linked locally. **Do not
switch them to a Google Fonts `<link>`** — that is a network fetch per frame, and
at 25,000 frames it is both a stall and a source of nondeterminism.

## Motifs

- **Flat cards.** `--surface-2` fill + **one** `--border` hairline + `--radius`.
  **No glow. No corner brackets. No vignette.** If a card needs to separate from
  the canvas, lift the fill — don't add a shadow bloom.
- **Hairline grid field** behind full-frame cards: 1px `--border-dim` lines on a
  ~90px pitch at ~0.55 opacity. Flat — no glow wash, no scanlines.
- **Eyebrow format:** `01 // section name` — index in the accent, `//` and label
  in `--text-dim`, uppercase mono.
- **Glyph vocabulary:** `//` brand separator · `·` inline meta · `»` key-value
  prefix · `[ ]` around nav/tab items · `▲` for deltas.
- **Square status dots**, never round. 12px at 1080 width.
- **Two divider kinds:** solid hairline (`--border`) reads as a section edge;
  1px dashed reads as a list row.
- **Rule-x:** a full-width hairline fading to transparent at both ends — the
  inter-section divider.
- **Thin large tabular numerals** are the stat treatment. The number carries the
  accent; its unit label sits beneath in dim uppercase mono.
- **Dense spacing rhythm.** Tight, not airy. Don't over-pad.

## Animation defaults

- One easing token: `--ease: cubic-bezier(0.16, 1, 0.3, 1)`.
- Stagger 60ms between elements in a sequence.
- Durations: 150ms micro, 200ms base state, 300–420ms card/opacity.
- Count-ups: cubic ease-out, ~1700ms, staggered 120ms per card. Numerals ramp
  value *and* colour (text → accent) as they climb.
- Standard card entrance: card fades up (opacity 0→1, y +16→0) ~400ms → eyebrow,
  numeral, body each +60ms → dashed index rows light on their cue word → exit is
  a straight ~260ms fade for alpha cards; full-frame cards hard-cut out.

## Reference stills

`docs/look/` — four rendered frames showing the stat card, the numbered
curriculum card with its index spine, the end/CTA lockup, and a caption +
lower-third over footage. If something you build doesn't sit next to these, it's
off.
