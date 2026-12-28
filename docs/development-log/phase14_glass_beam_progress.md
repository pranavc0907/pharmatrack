# Phase 14 — Glassmorphism, border beam, animated progress bars

**Status: DONE.** Final premium layer, applied only where it carries
meaning (“where required or must be there”):

## Glassmorphism

- Console: sticky **topbar** (blur 16 + saturate 1.4 over 78% surface),
  **filterbar** and all **cards/KPI cards** (translucent gradient +
  blur 10–16), **dropdown panels** (blur 14). Featured card gets the
  strongest glass.
- Landing: hero **nav pill container** (dark glass capsule holding
  Platform/Evidence/Foundation + gold console pill), hero **stat chips**
  (gradient glass + inset highlight), closing section aura. Story
  panels already glass (Phase 13).

## Border beam

Travelling conic-gradient light (`@property --beam-angle` spin,
masked to a 1.5px ring) on: the **hero frame** (5.5s loop), the
**dashboard featured card** (6s loop), and **story panels on hover**
(4s, fades in). Verified: pseudo-element angle animates
(279°→138° between samples); featured `::before` animation = beamSpin.
Static hairline borders remain as the no-`@property` fallback;
reduced-motion suppresses the spin globally.

## Animated progress bars (real data only)

- **Featured card:** previous-vs-current bar — previous period fills
  95.08% of the snapshot track (`role=progressbar`, live ₹ values,
  width transitions on filter change).
- **Landing evidence:** share bars where a true denominator exists —
  near-expiry = 2.8% of snapshot value; stockout records = 1.4% of
  period records (animated widths, labelled).
- **Suppliers on-time bars:** moving diagonal stripes over the
  green gradient (`pctStripes` 1.1s). Bug found + fixed in QA: fills
  were inline spans rendering 0×0 — now `display:block`, measured
  63–68×14px (52–57% of track) matching the on-time values.
- **Featured warehouse/category bars:** staggered sheen sweep.
- **Scroll progress:** animated gradient + glow (Phase 13 bar upgraded).

QA: headless Chromium — beam angle animates, backdrop-filter blur
computed on chips/nav/topbar/cards, evidence bars = 2, featured bar
width 95.08%, pct animation = pctStripes with non-zero boxes; zero
page errors (later screenshot attempts timed out on sandbox Google
Fonts loading, not app errors). Screenshots `qa14_*.png`.
Build JS 251.7 KB / 78.0 KB gzip.

Publishing still pending the user’s fresh GitHub token → push →
Vercel import (Root Directory `web`).
