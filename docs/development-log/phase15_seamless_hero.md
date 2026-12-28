# Phase 15 — Seamless full-bleed hero

**Request:** "make the hero page seamless full no border just that everything is good and lets move towards the next step"

## Change
EOF cascade layer (CSS-only, appended last in `web/src/index.css`):
- `.landing-hero{margin:0;border:0;border-radius:0;box-shadow:none}` — hero spans the full viewport width edge to edge, no frame card, no border, no radius.
- `.landing-hero::after{display:none}` — the Phase 14 border-beam travelling light is removed from the hero (full-bleed needs no frame to trace); beam/glass elsewhere (featured card, story hover) unchanged.
- `.landing-inner{min-height:100vh/100svh}` (+ smaller screens' adjusted padding) — hero fills exactly one viewport height so the first scroll reveals the story cleanly.

Kept untouched: glass nav pill + gold "Open console →", split-type PharmaTrack wordmark, headline, live stat chips (₹3.91 Cr · 60 medicines · 5 warehouses · 8 suppliers · 2,19,300 daily records), accessibility (skip link, aria-label wordmark), scroll progress, story sections.

## Build
JS 251.67 KB / 77.95 KB gzip · CSS 48.01 KB (CSS-only change vs Phase 14).

## QA (Playwright, live API, fonts blocked for sandbox speed)
1. Hero geometry: `x=0, y=0, margin 0px, borderRadius 0px, width=1440` — truly full-bleed. PASS
2. `::after display:none` — no border beam on hero. PASS
3. Console pill routes to `/app`. PASS
4. Zero page errors. PASS
Screenshot: `qa15_hero_full.png` (1440×950 — edge-to-edge photo, glass nav, wordmark, chips).

Note: earlier QA stalls in this phase were traced to a leftover Streamlit process (pid 23342, ~900 MB) starving the sandbox; killed it — QA then passed in ~20s. Not an app issue.

## Next step
Publish: push to GitHub `pranavc0907/pharmatrack` (needs a fresh fine-grained PAT — the Phase 8 token should already be revoked), then import the repo into Vercel with Root Directory `web` (API `VITE_API_URL` already in `.env.example`; live API `https://pharmatrack-api-pranavc123.vercel.app` deployed/verified).
