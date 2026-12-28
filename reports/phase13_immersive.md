# Phase 13 — Immersive premium polish (glass, scroll motion, toggles)

**Status: DONE.** Addresses the user’s two screenshots: the washed-out
“Open console” pill and the stacked/flat story panels at narrow widths.

## Fixes

- **Console pill proper:** dark text (`#211703`, computed
  `rgb(33,23,3)`) on a gold gradient with inset highlight + soft glow
  shadow, 10×20px padding, arrow spacing — readable at any size,
  verified by element screenshot + computed style.
- **Story layout at tablet widths:** rows now stay side-by-side down to
  760px (stack only ≤760px). A final EOF cascade guard was required —
  the Phase‑10 responsive tail sat after Phase‑13 in file order and
  re-stacked rows at ≤900px; verified computed columns at 850px:
  `324px 389px`. Gaps tightened (`clamp(44px, 6vw, 72px)`).

## Glassmorphism + immersion

- Platform section gets a drifting mint/gold **aura** layer
  (radial gradients, slow 18s `auraDrift` transform animation,
  `prefers-reduced-motion` still suppresses it globally).
- Story panels: translucent gradient surface (`color-mix` 84%→60%),
  `backdrop-filter: blur(14px) saturate(1.25)`, white inset highlight,
  deep soft shadow, green status dot on the panel label, thicker bars
  with inset sheen, and a hover arrow (`→`) that fades/slides in —
  the panel is a link, now visibly so. Dark-theme variants included.

## Scroll animation

- Stronger one-shot reveals: 18px rise + 0.985 scale, 650ms expo-out.
- Section headings (Platform/Evidence/Foundation) now reveal too.
- Hero video: slow 26s cinematic zoom (`scale 1.03→1.09`), transform
  only; still paused under reduced-motion.
- **Scroll progress bar**: fixed 3px mint→gold bar, `scaleX` driven by
  a passive scroll listener writing the DOM directly (no re-renders);
  verified `matrix(0.366, …)` part-way down the page.

## Toggle animation

Console featured-card segmented control now has a **sliding indicator**
(white pill ::before, 260ms expo transform between Warehouse/Category);
verified computed transform `none → matrix(1,0,0,1,95,0)` on toggle.

QA: headless Chromium, zero console errors; screenshots `qa13_*.png`
(hero, pill close-up, platform desktop + 850px, toggle). Build JS
250.6 KB / 77.7 KB gzip. Publishing still pending the user’s token.
