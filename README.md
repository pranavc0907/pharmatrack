# PharmaTrack — Pharmaceutical Inventory Management & Intelligence System

Interactive prototype (frontend-first; premium design system v3 — cinematic video hero landing + all 8 pages on the immersive premium theme (animated per-module aurora backgrounds, page-switch transitions, Sora display type, Reports & Exports)) built on a **synthetic** 2024–2025 Indian pharma warehouse dataset:
219,300 daily inventory records · 7,612 purchase orders · 60 medicines · 5 warehouses · 8 suppliers.

> ⚠️ Educational prototype only. Not for operational/clinical decisions. No real ordering, payments or ML in v1.

## Run (v1 frontend)

```bash
pip install -r requirements.txt
streamlit run frontend/app.py
```

Then open the URL Streamlit prints (default http://localhost:8501 on your own machine).

## What's inside

| Path | Purpose |
|---|---|
| `data/raw/` | Original CSVs (immutable) — never edited by the app |
| `reports/dataset_audit.md` | Phase-1 verified audit: files, joins, module support, limitations |
| `reports/technical_architecture.md` | Layered design + phased roadmap (frontend → DB → FastAPI) |
| `frontend/data_loader.py` | Loads/merges CSVs, builds the latest-date snapshot |
| `frontend/ui_helpers.py` | Design tokens (light + dark), Indian ₹ formatting, Plotly theme, sparklines, CSV-download widget |
| `.streamlit/config.toml` | App theme (teal/slate SaaS palette) |
| `analytics/calculations.py` | Pure, testable maths: KPIs, expiry buckets, demand classes, supplier KPIs, reorder suggestions, alerts |
| `frontend/app.py` | Streamlit UI (8 pages, one function each: Overview, Inventory, Expiry, Demand, Suppliers, Procurement, Alerts, Settings) + CSV downloads, filter reset, DEMO validation |
| `reports/frontend_polish.md` | v1 → v2 polish changelog (what changed, bugs caught, how it was tested) |
| `reports/premium_ui_design_plan.md` | Premium SaaS design system, wireframes + phased rollout (approved) |
| `reports/premium_step0_dashboard.md` | Step 0 shell + Dashboard implementation & test log |
| `reports/premium_hero_landing.md` | Hero landing: Pexels video bg (self-hosted in `frontend/static/`), typography, gate mechanics |
| `reports/premium_pages_makeover.md` | Inventory→Settings makeover: pagination, detail panels, motion system, test log |
| `reports/premium_theme_motion.md` | Immersive theme: aurora backgrounds, per-module glows, Manrope type, page-switch transitions |
| `reports/premium_design_system_v4.md` | v4 redesign: audit findings, sage/forest tokens, new Dashboard, Reports page, test log |
| `reports/premium_motion_backgrounds.md` | Animated aurora blobs, page-transition cascade, card shine, Sora type |
| `frontend/static/` | Hero video (`hero_bg.mp4`, Pexels 8657331) + poster — served via `enableStaticServing` |
| `tests/test_calculations.py` | Formula unit tests |

## Key audited limitation
Source contains only the **latest batch per SKU-warehouse-day** (no per-batch quantities), so Expiry FEFO is an expiry-ordered queue at SKU-warehouse level — the UI banners this explicitly.

## Next phases (awaiting mentor/student approval at each gate)
Phase 3 SQLite schema + import · Phase 4 FastAPI wrapping `analytics/` · Phase 6 integration · Phase 7 tests/deploy · Phase 8 docs.

## Phase 3 — SQLite database (step 1 done)

`database/build_database.py` builds `data/pharmatrack.db` (8 tables, indexed)
from the read-only CSVs in `data/raw/`.

```bash
python database/build_database.py   # safe to re-run; rebuilds from scratch
```

Verified parity vs the Phase-1 audit (219,300 inventory rows, snapshot
₹39,082,452.53, all distributions identical). Step 2 (done): the app's
loader now reads SQLite read-only — parity-verified cell-for-cell against
the old CSV loader. Details: `reports/phase3_database.md`.

## Phase 4 — FastAPI backend

`backend/main.py` serves the calculations over HTTP from the SQLite DB
(9 endpoints: health, meta, kpis, inventory snapshot, expiry, demand,
suppliers, procurement, alerts). Interactive docs at `/docs`.

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000   # API on :8000
python tests/test_api.py                              # 7 API tests (no server needed)
```

Verified live: `/api/kpis` returns the audit-exact snapshot (₹39,082,452.53,
turnover 28.96×); the Streamlit app still reads the DB directly until the
Phase-6 integration. Details: `reports/phase4_backend.md`.

## Phase 6 — integration done

The Streamlit loader now talks to the FastAPI backend first
(`PHARMATRACK_DATA_SOURCE=api`, default) and falls back to direct SQLite
automatically if the API is unreachable (`=db` forces DB-only;
`PHARMATRACK_API_URL` overrides the API address). UI numbers are unchanged —
parity-verified cell-for-cell. Run both:

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000   # terminal 1
streamlit run frontend/app.py                        # terminal 2
```

Details: `reports/phase6_integration.md`.

## Phase 7 — Supabase + Vercel (cloud deployment)

- **Database:** Supabase Postgres (`pharmatrack`, Mumbai `ap-south-1`, Free):
  8 tables + 10 indexes, all data loaded from `data/raw/` via `database/load_supabase.py`
  (pooler `COPY`), RLS enabled, verified audit-exact (snapshot ₹39,082,452.53).
- **API:** deployed on Vercel at **https://pharmatrack-api-pranavc123.vercel.app**
  (Python function, `api/[...slug].py` catch-all + nested wrappers for `/api/dim/*` and
  `/api/inventory/*`; `DATABASE_URL` as a sensitive env var). All 12 endpoint groups
  verified live with exact values; details in `reports/phase7_supabase_vercel.md`.
- **Frontend:** points at the live API with
  `PHARMATRACK_API_URL=https://pharmatrack-api-pranavc123.vercel.app streamlit run frontend/app.py --server.port 8501`
  (loader proven end-to-end: full 219,300-row inventory pulled via the paginated API).
  Local fallback unchanged: `PHARMATRACK_DATA_SOURCE=db` forces SQLite, and
  `uvicorn backend.main:app` serves the API locally (SQLite or `DATABASE_URL` Postgres).
- Known limits: functions run in iad1 (bom1 needs a CLI/git deploy using the repo
  `vercel.json`); `/`, `/health`, `/docs` are not routed on Vercel (all `/api/*` works).

## Phase 8 — Full web app (React + Vite)

- **Frontend rebuilt as a real website** in `web/` (React 18 + Vite 5 +
  react-router): hero landing (self-hosted video, live stat strip) →
  `/app` console with all 9 pages at full parity — Executive Dashboard,
  Inventory (snapshot + server-paginated 219,300-record period browser,
  labelled session-only DEMO ±50 adjustments), Expiry (FEFO queue),
  Demand, Suppliers, Procurement, Alerts, Reports (live CSVs + printable
  summary), Settings. Same v6 heritage design (ivory/emerald/brass),
  custom SVG charts (no chart library; JS bundle 229 KB / 72 KB gzip),
  persisted light/dark theme, global filters (warehouse/category/supplier/
  period) and thresholds (180d/30d/80%) sent as real API params.
- **API:** CORS (`allow_origins=["*"]`) added to `backend/main.py` +
  `api/index.py` + `api/[...slug].py` and redeployed to Vercel production
  (`dpl_2WRPENf5jv4Fm8ScynM7FijBdQpZ`); verified live audit-exact with
  CORS headers. Streamlit edition remains as fallback.
- **Run locally:** `cd web && npm install && npm run dev` (port 5173), or
  `npm run build && npm run preview`. `VITE_API_URL` overrides the API
  base (production API is the default).
- **Deploy:** push to GitHub, then Vercel → Import repo with
  **Root Directory `web`** → `*.vercel.app` URL (`web/vercel.json` carries
  the SPA rewrite). Details: `reports/phase8_web_app.md`.
