# System Architecture

PharmaTrack is a read-only analytics platform. A single analytics core
(`analytics/calculations.py`) computes every number; two frontends (the
primary React web app and a legacy Streamlit edition) render the results of
the same FastAPI service. There is no write-back: no dispensing, ordering,
or payments are performed.

![System architecture](architecture/system-architecture.png)

## Data flow

```mermaid
flowchart LR
    A[Synthetic CSV dataset<br/>219,300 daily records · 7,612 POs] --> B[Ingestion<br/>build_database.py / load_supabase.py]
    B --> C[(Database<br/>PostgreSQL in prod<br/>SQLite locally)]
    C --> D[Analytics core<br/>analytics/calculations.py]
    D --> E[FastAPI service<br/>backend/main.py · Vercel serverless api/]
    E --> F[React web app<br/>web/ — landing + console]
    E --> G[Streamlit edition<br/>frontend/ — fallback]
    F --> H[User]
    G --> H
```

1. **Sources** — Dimension and fact CSVs describing 60 medicines, 5
   warehouses, 8 suppliers, daily inventory snapshots and purchase orders
   for 2024-01-01 → 2025-12-31. The raw files are not distributed with the
   repository (see [data/README.md](../data/README.md)).
2. **Ingestion** — `database/build_database.py` loads the CSVs into SQLite
   (`database/schema.sql`); `database/load_supabase.py` streams the same
   CSVs into Supabase Postgres with `COPY`. Both were parity-verified
   against the source audit (snapshot value ₹39,082,452.53).
3. **Storage** — PostgreSQL in production (8 tables, 10 indexes, RLS
   enabled), a local SQLite file in development. The SQL in
   `backend/data_access.py` is portable between the two engines; setting
   `DATABASE_URL` switches the backend to Postgres.
4. **Analytics** — Six pure pandas functions in `analytics/calculations.py`
   (no UI or DB dependencies). See [analytics.md](analytics.md).
5. **API** — FastAPI (`backend/main.py` locally; byte-identical serverless
   copies in `api/` on Vercel). 14 GET endpoints, all read-only. See
   [api.md](api.md).
6. **Frontends** — React + Vite app in `web/` (primary; landing page plus
   9 console pages, custom SVG charts) and the Streamlit edition in
   `frontend/` (fallback, Plotly charts).

## Deployment topology

| Tier | Where | Notes |
|---|---|---|
| Web app | Vercel project `pharmatrack` | Root Directory `web`; `web/vercel.json` SPA rewrite |
| API | Vercel project `pharmatrack-api` | Root `vercel.json` rewrites everything to `api/index.py`; `DATABASE_URL` is a sensitive env var |
| Database | Supabase Postgres (`ap-south-1`) | Reached via the pooler; RLS enabled |
| Legacy UI | Streamlit Community Cloud (optional) | `frontend/app.py`; see [DEPLOY.md](../DEPLOY.md) |

## Design decisions worth knowing

- **One maths core.** `analytics/calculations.py` is the single source of
  every KPI, bucket, scorecard and recommendation. Its semantics are
  covered by unit tests and must not change silently.
- **Duplicated serverless entrypoints.** `api/index.py` and
  `api/[...slug].py` are byte-identical by design: Vercel's catch-all
  routing needs both shapes. Edit both together (or regenerate one from
  the other).
- **Two frontends, one API.** The Streamlit edition consumes the same
  API (`PHARMATRACK_DATA_SOURCE=api`) with a direct-SQLite fallback
  (`=db`) for offline development.
- **Read-only everywhere.** SQLite connections open with `mode=ro`;
  the API exposes GET endpoints only.
