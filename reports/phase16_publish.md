# Phase 16 — Published live

## What shipped
- **Website (Vercel):** https://pharmatrack-gamma.vercel.app — project `pharmatrack`, Root Directory `web`, framework Vite, linked to GitHub `pranavc0907/pharmatrack` `main`. Production domain assigned by Vercel (`pharmatrack.vercel.app` was unavailable in the namespace); `pharmatrack-pranavc123.vercel.app` redirects to it.
- **API (Vercel):** https://pharmatrack-api-pranavc123.vercel.app (unchanged, deployed earlier).
- `VITE_API_URL` env var set on the web project (production/preview/development) pointing at the live API; the same URL is also the baked-in default in `web/src/api.js`.

## GitHub
Pushed 11 pending commits (`8d61246..04e4e61`, Phases 8–15) to the public repo with a user-supplied fine-grained PAT, used once and not stored (remote verified token-free afterwards). Secret scan clean before push.

## Verification (live, unauthenticated)
- `/` → 200, title "PharmaTrack — Pharmaceutical Inventory Intelligence"
- SPA routes `/app`, `/app/inventory` → 200
- JS/CSS asset hashes identical to local Phase 15 build (`index-BqtMB7Di.js`, `index-CMEjfmiU.css`); API URL present in bundle
- `hero_poster.jpg` 200; `hero_bg.mp4` 200 video/mp4, 9,185,414 bytes
- Browser test: hero chips live (₹3.91 Cr · 60 · 5 · 8 · 2,19,300), hero full-bleed `x=0,y=0,w=1440`, Open console → `/app` with live data, zero page errors. Screenshots `qa16_live_hero.png`, `qa16_live_dashboard.png`.

## Notes
- Future pushes to `main` auto-deploy via the Vercel–GitHub integration (no PAT needed for deployment).
- Custom domain can be attached on the Vercel project anytime with no code change.
- The PAT used for this push was shared in chat — **revoke it now** and generate a fresh one only when needed again.
