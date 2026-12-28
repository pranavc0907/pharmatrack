# Phase 7 — Supabase + Vercel Deployment (2026-12-28)

## Result

PharmaTrack's API is now deployed end-to-end on cloud infrastructure:

- **Live API:** https://pharmatrack-api-pranavc123.vercel.app
  (Vercel project `pharmatrack-api`, production deployment `dpl_8AEybVbnuU9pZRYrZiDBc6RbEMpt`)
- **Database:** Supabase Postgres — project `pharmatrack`
  (ref `xefaewgxdyfiuzdkynel`, org `gpnusubszhqdrjgvgghz`, region **ap-south-1 Mumbai**, Free plan, `ACTIVE_HEALTHY`)
- **Frontend:** the local Streamlit app now reads from the live API
  (`PHARMATRACK_API_URL` set), with the Phase-6 SQLite fallback unchanged.

```
Streamlit (local) ──HTTPS──▶ Vercel Python function (iad1) ──pooler──▶ Supabase Postgres (Mumbai)
        │                                                                      ▲
        └── fallback: local SQLite (data/pharmatrack.db) ──────────────────────┘ (local dev only)
```

## Supabase (database)

- Schema migrated: 8 tables (`dim_calendar`, `dim_sku`, `dim_sku_warehouse`, `dim_supplier`,
  `dim_warehouse`, `fact_events`, `fact_inventory_daily`, `fact_purchase_orders`) + 10 indexes.
- Data loaded with `database/load_supabase.py` (CSV → `COPY` streaming via the pooler):
  219,300 inventory rows, 7,612 purchase orders, 731 calendar days, 300 SKU-wh lines,
  60 SKUs, 8 suppliers, 5 warehouses, 60 events. Verified audit-exact after load:
  snapshot 2025-12-31 = 300 lines / ₹39,082,452.53; stock-status distribution and
  near-expiry (≤180d: 2 lines / ₹1,105,083.28) identical to SQLite; 0 unmatched joins.
- **RLS enabled on all 8 tables** (defence in depth — the API connects server-side only,
  with the privileged pooler role, and no public/anon access is granted).
- Connection notes (hard-won):
  - Direct `db.<ref>.supabase.co:5432` is unreachable from some networks (observed in the
    sandbox). The pooler `aws-0-ap-south-1.pooler.supabase.com:6543` with user
    `postgres.<ref>` is the reliable path used by both the loader and the API.
  - The psycopg2 `DATABASE_URL` must **not** carry `?pgbouncer=true` (the driver rejects
    that query parameter); plain `postgresql://postgres.<ref>:<pass>@…pooler…:6543/postgres` works.
- `backend/data_access.py` honours `DATABASE_URL` (Postgres) and falls back to the local
  SQLite file when unset — SQL is portable between engines. `tests/test_api.py` passes
  against **both** backends.

## Vercel (API hosting)

Deployed files: `api/[...slug].py` (the full FastAPI app — same code/endpoints/maths as
`backend/main.py` + `analytics/calculations.py`), `api/dim/[...slug].py` and
`api/inventory/[...slug].py` (thin wrappers that import and re-export the root app),
`api/requirements.txt` (fastapi, pandas, numpy, psycopg2-binary).
The Python builder installs `api/requirements.txt` into a venv and bundles one function
per file; `DATABASE_URL` is provided as a **sensitive** env var (production/preview/development).

Why this shape (connector constraints, each verified by probe deployments):

- `api/index.py` alone is only routed at exactly `/api/index` — every other `/api/*` path
  returned an edge 404. The usual fix, `vercel.json` rewrites, **cannot be uploaded through
  the connector**: it JSON-parses file contents that look like JSON and Vercel then rejects
  the entry (`files[x].data should be string`). Prefix tricks fail on Vercel's strict parser
  (`invalid_vercel_json` for both a `//` comment and a BOM prefix — both tested).
- `api/[...slug].py` is routed as a catch-all for `/api/*` and FastAPI receives the full
  original path (proven: `/api/meta` → 200). It covers one path segment, so nested routes
  (`/api/dim/*`, `/api/inventory/*`) get their own thin wrapper functions (proven by probe).
- First-deployment project settings: the connector only forwards `project_settings` when a
  framework is set, so the project carries a placeholder `framework: "vite"` with
  `buildCommand: "true"`, `installCommand: "true"`, `outputDirectory: "."`. The Python
  builder performs the real work regardless. (`installCommand` must stay a no-op: a
  `pip install …` there fails with PEP 668 `externally-managed-environment` in the build
  image — observed and reverted.)
- **Deployment Protection:** the project was created with Vercel Authentication
  (`all_except_custom_domains`), which 302-redirected all anonymous traffic to SSO login.
  This was turned off in the dashboard (Settings → Deployment Protection → Vercel
  Authentication → Off; verified `ssoProtection: null`). The API is read-only over
  synthetic demo data; database credentials remain server-side only.
- **Region:** functions currently run in **iad1** (Vercel default) because the `bom1`
  region in `vercel.json` could not be uploaded via the connector. The repo's `vercel.json`
  (bom1 + rewrites + 60s) is ready for a future Vercel CLI / git-based deploy to Mumbai.
  Observed latency from iad1: cold `/api/meta` ≈ 10–15 s (pandas import + cross-region
  query), warm requests ≈ 0.2 s.
- Routing limits on Vercel (no rewrites): `/`, `/health`, `/docs` return edge 404s.
  **All `/api/*` endpoints work.** Local `uvicorn backend.main:app` continues to serve
  the full route set including `/health` and `/docs`.

## Verification (live production, 2026-12-28)

All 12 endpoint groups PASS with audit-exact values:

| Endpoint | Result |
|---|---|
| `GET /api/meta` | 200 — 2024-01-01…2025-12-31, 300 lines, 60 SKUs, 5 warehouses |
| `GET /api/kpis` | 200 — total ₹39,082,452.53, period 219,300, turnover 28.957×, stockout records 2,998 |
| `GET /api/expiry` | 200 — Expired 0 / Critical 0 / Near 2 (₹1,105,083.28) / Safe 298 |
| `GET /api/alerts` | 200 — 118 rows |
| `GET /api/inventory` | 200 — total 219,300 (42 fields/record) |
| `GET /api/inventory/snapshot` | 200 — total 300 (nested wrapper) |
| `GET /api/purchase-orders` | 200 — total 7,612 (26 fields/record) |
| `GET /api/dim/policy` | 200 — 300 rows (nested wrapper) |
| `GET /api/dim/suppliers` | 200 — 8 rows (nested wrapper) |
| `GET /api/suppliers` | 200 — 8-row scorecard |
| `GET /api/demand` | 200 — 300 rows |
| `GET /api/procurement` | 200 — 2 recommendations |

**Frontend loader end-to-end (the real Phase-6 code path, live URL):** suppliers 8×6,
policy 300×14, purchase orders 7,612×26 (127 open POs with null delivery dates),
inventory 219,300×42 pulled through the paginated API in ~50 s, snapshot
2025-12-31 = ₹39,082,452.53 exact. No SQLite fallback was triggered.
The Streamlit server was restarted with `PHARMATRACK_API_URL` pointing at production
(health 200 on :8501). Probe/failed deployments from the bring-up were deleted;
only the production deployment remains.

## Run instructions

```bash
# Frontend against the live cloud API (current setup)
PHARMATRACK_API_URL=https://pharmatrack-api-pranavc123.vercel.app \
  streamlit run frontend/app.py --server.port 8501

# Frontend against local SQLite only (offline dev)
PHARMATRACK_DATA_SOURCE=db streamlit run frontend/app.py

# Local backend (SQLite file, or Postgres when DATABASE_URL is set)
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

## Redeploy notes

- `api/[...slug].py` and `api/index.py` are identical full-app copies in the repo;
  `api/dim/[...slug].py` / `api/inventory/[...slug].py` are thin import wrappers.
  Keep them in sync with `backend/main.py` + `analytics/calculations.py` when logic changes.
- Connector redeploy: send the same file set inline with the project-settings JSON string
  (`framework:"vite"`, `buildCommand:"true"`, `installCommand:"true"`, `outputDirectory:"."`)
  and target `production`.
- Or deploy with the Vercel CLI from the repo root (`vercel link` once); the repo
  `vercel.json` then applies bom1 region + rewrites.

## Security / follow-ups

- The Supabase DB password exists only as a sensitive Vercel env var (and in the sandbox's
  `/tmp` during setup). Because it transited agent tooling once during bring-up, rotating it
  is recommended: Supabase dashboard → Settings → Database → Reset database password, then
  update the Vercel `DATABASE_URL` env var and redeploy.
- Supabase Free projects pause after inactivity — expect a possible cold wake-up delay.
- Optional improvements: Vercel CLI deploy for bom1 (Mumbai) region + `/health`/`/docs`
  routing via the repo `vercel.json`; a custom domain for a cleaner URL.
