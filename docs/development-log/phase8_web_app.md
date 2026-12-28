# Phase 8 — Full web app (React + Vite on Vercel)

**Status: DONE locally + API redeployed; frontend production deploy pending GitHub push + Vercel import (see below).**

## Why

The Streamlit frontend (Phases 1–6) always looks like a Streamlit app:
`.streamlit.app` URL, "Made with Streamlit" chrome, widget UI, full-page
reruns. The user asked for a full-fledged website instead. Decision
(ask_user, 2026-12-28): **React + Vite SPA on Vercel, all pages at full
parity, hero landing → console, free `*.vercel.app` subdomain.**

Backend unchanged in maths/endpoints: FastAPI (`backend/main.py`, deployed
copy `api/[...slug].py`) + Supabase Postgres. Only two backend changes:
CORS (below) — the browser is cross-origin now, unlike Streamlit's
server-side httpx calls.

## What was built (`web/`)

- **Stack:** React 18 + Vite 5 + react-router-dom 6. No chart library —
  custom SVG components (`Donut`, `HBarList`, `VBar`, `Sparkline`,
  `Bubble`) keep the bundle at **229 KB JS / 72 KB gzip**, CSS 17.7 KB.
- **Design:** faithful port of accepted Streamlit v6 tokens
  (`frontend/ui_helpers.py`): ivory `#F6F1E7`, ink `#16221C`, emerald
  `#14532D`, status/bucket/severity colours identical; Fraunces + Inter;
  dot texture; light theme default, persisted dark theme (`#07120D` /
  `#D9B36A`) toggled in sidebar/Settings.
- **Routes:** `/` hero landing (self-hosted video `public/hero_bg.mp4`,
  poster, live stat strip) → `/app` console (Layout: grouped sidebar like
  Streamlit, topbar API-status pill, **global filter bar** — warehouses /
  categories / suppliers multi-checks + period dates, applied to every
  page via API query params, persisted in localStorage):
  Executive Dashboard, Inventory, Expiry Management, Demand Analytics,
  Suppliers, Procurement, Alerts & Recommendations, Reports, Settings.
- **API client** (`src/api.js`): base URL `VITE_API_URL` env or the
  production API default; one helper per endpoint. Settings thresholds
  (near-expiry 180d / critical 30d / poor on-time 80%) are sent as real
  API params (`near_expiry_days`, `near_days`, `critical_days`,
  `poor_on_time_pct`) — changing them changes buckets/alerts/KPIs live.
- **Page highlights:** Overview KPIs + status donut + expiry bars +
  priority alerts; Inventory snapshot (search, status chips, sortable
  paginated table, labelled session-only DEMO ±50 adjustments like
  Streamlit) + full-period server-paginated browser (219,300 records,
  100/page) + CSV download; Expiry FEFO queue with honest
  "associated value" labelling; Demand category bars + variability bubble;
  Suppliers scorecard with on-time bars and 80% policy marker + PO
  aggregates from all 7,612 orders; Procurement suggested-qty/cost with
  "planning only — no PO placed" honesty; Alerts severity/type filters;
  Reports = 7 live CSV download cards + printable executive summary;
  Settings = threshold sliders, connection test, filters summary, theme.
- **Routing on Vercel:** `web/vercel.json` SPA rewrite to `/index.html`
  (works because the web project root directory is `web/`).

## CORS fix + API redeploy (done, verified live)

Added `CORSMiddleware(allow_origins=["*"], …)` to `backend/main.py`,
`api/index.py`, `api/[...slug].py` (kept byte-identical; read-only API,
no auth). Local TestClient: GET + preflight both
`access-control-allow-origin: *`.

Redeployed `pharmatrack-api` via connector (same 4 files/settings as
Phase 7 final): production **`dpl_2WRPENf5jv4Fm8ScynM7FijBdQpZ`**
(alias `pharmatrack-api-pranavc123.vercel.app` unchanged). Verified live:
CORS header present, KPIs ₹39,082,452.53 / turnover 28.957 / period
219,300, snapshot 300 with correct warehouse names, alerts 118,
`dim/policy` 300. (One mis-transcribed attempt `dpl_BDGvsKr9nWkqJPMZxUYwcBDgowWv`
was cancelled before promotion and corrected — two payload typos caught
by re-reading: a JOIN clause and a `Query(ge=…)` kwarg.)

## Verification

- `npm install` + `npm run build` ✅ (Vite 5.4.21; dist = index + 225 KB JS
  + 17.7 KB CSS + 8.8 MB hero video).
- `vite preview` on :4173 ✅ — `/`, `/app`, `/app/inventory` SPA fallbacks
  200; video range-request 206.
- Headless Chromium screenshots, zero console/page errors, live data on
  every page: `qa8_landing.png` (₹3.91 Cr / 60 / 5 / 31 Dec 2025),
  `qa8_dashboard.png` (donut 192/78/18/12/0), `qa8_inventory.png` +
  `qa8_inventory2.png` (demo ±50 in Closing stock cell), `qa8_expiry.png`
  (0/0/2/298, queue of 2), `qa8_demand.png` (81.2M demand, 1.71%
  unfulfilled), `qa8_suppliers.png` (SUP05 52.5% … all < 80%, marker),
  `qa8_procurement.png` (2 lines, ₹1,13,157), `qa8_alerts.png`
  (118 = 0 Critical/26 High/92 Medium), `qa8_reports.png`
  (₹3,90,82,452.53), `qa8_settings.png`.

## Remaining: publish the website (user clicks, ~2 min)

1. Agent pushes `web/` + CORS commits to GitHub `pranavc0907/pharmatrack`
   (needs a fresh fine-grained token — do not reuse earlier ones).
2. Vercel → **Add New Project → Import `pharmatrack`** → set
   **Root Directory = `web`** → Framework: Vite (auto) → Deploy.
   `VITE_API_URL` env optional (production API is the baked-in default).
3. Result: `https://pharmatrack.vercel.app` (or the chosen project name)
   with `/app`, `/app/inventory`, … routes. Future `git push` auto-deploys.

Streamlit edition remains untouched as fallback (`frontend/app.py` +
Phase 8-prep secrets-aware loader); Streamlit Cloud deploy guide in
`DEPLOY.md` is superseded by this file but still valid if wanted.

## Known limits

- First API call after idle: Vercel cold start ~10–15 s (loaders say so).
- Suppliers page fetches all 7,612 POs once (~seconds) for aggregates.
- Tables scroll horizontally on narrow screens by design.
- Hero video is the original 8.8 MB asset (no ffmpeg in sandbox to
  compress); fine for Vercel/GitHub, could be optimised later.
