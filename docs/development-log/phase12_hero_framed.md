# Phase 12 — Framed hero redesign (reference-matched)

**Status: DONE.** Hero redesigned to the user’s reference type: deep-green
page frame with the photo/video hero inset as a rounded card
(`margin: clamp(12–24px)`, radius up to 28px, hairline border, soft
shadow; `display: flow-root` on `.landing` prevents margin-collapse
leaking the body background above the card).

- **Split-type wordmark headline:** “Pharma” in Inter 800 white +
  “Track” in Fraunces italic 600 with mint gradient text
  (`#17B978 → #A9F5DC`), one line, `clamp(3.1rem, 9vw, 6.7rem)`;
  Fraunces italic axis added to the Google Fonts URL. `h1` carries
  `aria-label="PharmaTrack"` (spans aria-hidden) so screen readers get
  one word.
- **Mint eyebrow** (`#8FE3C8`, wide tracking): “Pharmaceutical
  inventory intelligence”.
- **Sentence:** “Every medicine, warehouse and purchase order —
  monitored in one calm, intelligent console. Stockouts, expiry risk
  and supplier delays, surfaced before they cost you.”
- **Stat pills** replace the stat strip: glassy outlined pills along
  the bottom-left, all live — `₹3.91 Cr inventory at snapshot` ·
  `60 medicines` · `5 warehouses` · `8 suppliers` ·
  `2024–2025 · 2,19,300 daily records` (skeleton bars inside pills
  while loading). Scroll cue removed (nav anchors remain).
- Retained from Phase 11: skip link, landmarks, gold focus, reduced-
  motion video pause, brand + anchors + single gold “Open console →”
  pill inside the card top.

QA (headless Chromium, zero errors): desktop + 390 px screenshots
match the reference layout; pills verified live (5 chips, values
present); console pill routes to `/app`; no horizontal overflow.
Build JS 250.1 KB / 77.5 KB gzip. Screenshots `qa12_*.png`.
Publishing still pending the user’s fresh GitHub token.
