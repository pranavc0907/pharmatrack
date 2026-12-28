# Phase 10 — Landing redesign (classic, premium, story-led)

**Status: DONE.** Landing rebuilt Aren-style (reference: aren.com) per user
direction: simple yet classic and premium; all “Open console” / “Enter …
console” buttons and every GitHub link removed everywhere; hero redesigned
around PharmaTrack itself; the page builds as you scroll. User choices
(via prompt): entry = story sections link out (no buttons); hero = keep the
photo/video treatment.

## What changed

- **Removed:** landing nav GitHub + “Open console” buttons, both hero CTA
  buttons, “Open in console →” feature-card links, footer “Source on
  GitHub”/“Live API” links, and the console topbar GitHub button (replaced
  by a quiet `← PharmaTrack` text link). Verified by page-text search:
  no “GitHub”, “Open console”, “Enter PharmaTrack console” or
  “Explore live inventory” remains in landing or console.
- **Hero (photo/video kept):** brand + three quiet text anchors only
  (Platform / Evidence / Foundation); eyebrow “Pharmaceutical inventory
  intelligence”; H1 “Clarity for every medicine shelf.”; one sentence on
  what PharmaTrack is; a single scroll cue (“Discover PharmaTrack ↓”);
  live stat strip (₹3.91 Cr · 60 · 5 · 31 Dec 2025) with skeleton bars
  while the API wakes — no dashes.
- **(1) Platform story:** four numbered alternating rows (Aren pattern) —
  01 FEFO made visible, 02 Movement not guesses, 03 Order the right
  amount, 04 Know before it hurts. Each row’s data panel is itself the
  link to its live view (quiet text link on the text side too) and shows
  real API data: expiry bucket bars (₹11.1 L near-expiry, 2 lines ·
  ₹11,05,083.28), demand velocity counts (150/75/75 · 8,11,70,785 units),
  procurement suggestions, worst-five supplier on-time bars.
- **(2) Evidence:** four audited numbers with source line — snapshot
  value, near-expiry value (live line count), turnover 28.96×,
  stockout-flag records 2,998 of 2,19,300.
- **(3) Foundation:** six numbered trust items (audited maths, live data
  layer, rule-based/explained, read-only by design, exportable,
  synthetic data) — no fabricated compliance claims.
- **Closing:** dark section, “Medicines accounted for, from warehouse to
  shelf.” with one quiet underlined text link into the console (the only
  console entry on the page besides the story panels). Minimal footer,
  no external links.

Console pages, API, data and calculations untouched. Build JS 242.6 KB /
75.1 KB gzip. QA (headless Chromium, zero console errors): hero/platform/
evidence/closing screenshots desktop + 390 px mobile (no overflow),
story-panel click routes to /app/demand, closing link routes to /app.
Screenshots: `qa10_*.png` (project root, gitignored).

Publishing still pending the user’s GitHub token → push → Vercel import
(Root Directory `web`).
