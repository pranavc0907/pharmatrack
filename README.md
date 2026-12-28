<p align="center">
  <img src="docs/screenshots/project-banner.jpg" alt="PharmaTrack" width="100%">
</p>

<h1 align="center">PharmaTrack</h1>
<p align="center"><strong>Smarter Inventory. Safer Supply Chains. Better Decisions.</strong></p>
<p align="center">
  An end-to-end pharmaceutical inventory intelligence platform that monitors medicine stock, expiry exposure,
  supplier performance and procurement needs across warehouses — in one calm, read-only console.
</p>
<p align="center">
  <a href="https://pharmatrack-gamma.vercel.app"><img src="https://img.shields.io/badge/Live%20demo-pharmatrack--gamma.vercel.app-14532D?style=flat-square" alt="Live demo"></a>
  <a href="docs/PharmaTrack_Project_Report.pdf"><img src="https://img.shields.io/badge/Project%20report-PDF-B8860B?style=flat-square" alt="Project report (PDF)"></a>
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React 18">
  <img src="https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-Supabase-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL">
</p>

<p align="center">
  <a href="https://pharmatrack-gamma.vercel.app">Live application</a> ·
  <a href="docs/PharmaTrack_Project_Report.pdf">Project report (PDF)</a> ·
  <a href="docs/architecture/system-architecture.png">Architecture diagram</a> ·
  <a href="docs/api.md">API reference</a>
</p>

> **Prototype notice.** PharmaTrack runs on a **synthetic** 2024–2025 dataset
> (219,300 daily inventory records · 7,612 purchase orders · 60 medicines ·
> 5 warehouses · 8 suppliers). It is read-only analytics: no dispensing,
> ordering, payments, or machine learning. Figures are audit-verified
> against the source data (snapshot 2025-12-31 = ₹3,90,82,453).

| Snapshot KPI (2025-12-31) | Value |
|---|---|
| Total inventory value | ₹3.91 Cr (▲ 5.2% vs 30 days earlier) |
| Near-expiry value (≤ 180 days) | ₹11.1 L · 2 lines |
| Inventory turnover | 28.96× |
| Stockout records (period) | 2,998 · 0 at snapshot |
| Medicines · warehouses · suppliers | 60 · 5 · 8 |

---

## Application preview

Executive Dashboard — inventory health, expiry exposure and the warehouse/category value breakdown at the snapshot date (real 30-day delta, live API data):

<p align="center"><img src="docs/screenshots/dashboard.png" alt="PharmTrack Executive Dashboard" width="100%"></p>

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/inventory.png" alt="Inventory Management"><br><sub><strong>Inventory Management</strong> — snapshot availability per SKU-warehouse plus a server-paginated browser of all 219,300 period records.</sub></td>
    <td width="50%"><img src="docs/screenshots/expiry-management.png" alt="Expiry Management"><br><sub><strong>Expiry Management</strong> — FEFO review queue bucketed Safe / Near expiry / Critical / Expired with tunable day windows.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/demand-analytics.png" alt="Demand Analytics"><br><sub><strong>Demand Analytics</strong> — demand, issued and unfulfilled quantities with transparent velocity classes (no ML).</sub></td>
    <td width="50%"><img src="docs/screenshots/suppliers.png" alt="Supplier Performance"><br><sub><strong>Supplier Performance</strong> — on-time delivery, lead time, fill rate and short-shipment scorecards per supplier.</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/procurement.png" alt="Procurement Planning"><br><sub><strong>Procurement Intelligence</strong> — rule-based reorder recommendations below reorder point, with estimated cost per line.</sub></td>
    <td width="50%"><img src="docs/screenshots/alerts.png" alt="Alerts and Recommendations"><br><sub><strong>Alerts &amp; Recommendations</strong> — stockout, critical-stock, expiry and supplier-delay alerts with a recommended action each.</sub></td>
  </tr>
</table>

### Demonstrations

<table>
  <tr>
    <td width="33%"><img src="docs/demonstrations/dashboard-navigation.gif" alt="Dashboard navigation"><br><sub><strong>Console navigation</strong> — moving between modules from the sidebar.</sub></td>
    <td width="33%"><img src="docs/demonstrations/inventory-management.gif" alt="Inventory search"><br><sub><strong>Inventory search</strong> — searching a medicine and browsing filtered lines.</sub></td>
    <td width="33%"><img src="docs/demonstrations/procurement-workflow.gif" alt="Procurement workflow"><br><sub><strong>Procurement workflow</strong> — reviewing reorder recommendations at the snapshot.</sub></td>
  </tr>
</table>

Full-page captures: [landing](docs/screenshots/landing.jpg) · [reports/CSV exports](docs/screenshots/reports.png). No credentials or personal data appear in any screenshot (prototype session).

---

## Problem statement

Pharmaceutical inventory operations fail quietly and expensively:

- **Stockouts** block treatment and force emergency procurement at premium prices.
- **Overstocking** ties up working capital in slow-moving or over-dated lines.
- **Expiry losses** destroy value when FEFO rotation and near-expiry action come too late.
- **Supplier delays** are discovered at the warehouse door, not in planning.
- **Demand variability** (seasonality, outbreaks, tenders) makes fixed reorder habits unreliable.
- **Low visibility**: the same numbers live in disconnected spreadsheets, with no auditable path from a KPI back to its source rows.

PharmaTrack addresses these as an *information* problem first: one verified
data model, one tested calculations core, and a console that surfaces risk
while there is still time to act.

## Key features

| Module | Purpose | Analytical logic | Benefit |
|---|---|---|---|
| Executive Dashboard | One-glance inventory health | Snapshot value, real 30-day delta, turnover = COGS ÷ average inventory value | Prioritise attention in seconds |
| Inventory Management | Availability per SKU-warehouse | Snapshot lines + paginated period records; global filters | Find any medicine/line in seconds |
| Expiry Intelligence | Shelf-life exposure | Latest-batch buckets (≤0 / ≤30d / ≤180d / Safe) with thresholds in Settings | FEFO action before write-off |
| Demand Analytics | Movement & variability | Mean/std demand, CV, percentile velocity classes, source ABC-XYZ | Separate fast movers from slow stock |
| Supplier Performance | Vendor reliability | On-time % (received POs), lead time, delay, fill rate | Evidence-based supplier reviews |
| Procurement Intelligence | Reorder decisions | `forecast × lead time + safety stock` vs position; EOQ-capped quantities | Transparent, costed recommendations |
| Alerts & Recommendations | Action list | 8 deterministic rules (stockout, critical stock, expiry, overstock, supplier delay…) | Nothing urgent stays buried |
| Reports | Handover & audit | Live CSV downloads under current filters + printable summary | Shareable, reproducible evidence |

(Scope note: Settings also holds thresholds, theme and a clearly-labelled
session-only DEMO ±50% stock adjustment for training — never persisted.)

## System architecture

![System architecture](docs/architecture/system-architecture.png)

```mermaid
flowchart LR
    A[Synthetic CSV dataset] --> B[Ingestion: SQLite / Postgres builders]
    B --> C[(PostgreSQL in prod · SQLite locally)]
    C --> D[Analytics core: analytics/calculations.py]
    D --> E[FastAPI: backend/ + Vercel serverless api/]
    E --> F[React web app: web/]
    E --> G[Streamlit edition: frontend/]
```

Details, deployment topology and design decisions: [docs/architecture.md](docs/architecture.md).

## Technology stack

| Layer | Technology | Why |
|---|---|---|
| Web frontend | React 18, Vite 5, react-router-dom 6 | Fast SPA with typed routing; custom SVG charts keep the bundle dependency-free (~252 KB JS) |
| Legacy frontend | Streamlit, Plotly | Rapid fallback edition over the same API |
| Backend | FastAPI, Uvicorn | Declarative validation, automatic OpenAPI docs, trivial Vercel deployment |
| Analytics | pandas, NumPy | Vectorised, testable DataFrame logic shared by every surface |
| Database | PostgreSQL (Supabase) prod · SQLite local | Portable SQL in `backend/data_access.py`; one `DATABASE_URL` switch |
| Testing | Standalone Python suites (`tests/`) | Zero-framework runners asserting audit-exact values |
| Deployment | Vercel (web + API), Supabase | Free-tier serverless hosting with Git-connected deploys |

## Project structure

| Path | What it is |
|---|---|
| `web/` | Primary React frontend (landing + 9 console pages) — Vercel Root Directory |
| `frontend/` | Legacy Streamlit edition (fallback) |
| `backend/` | FastAPI app (`main.py`) + portable data-access layer |
| `api/` | Vercel serverless entrypoints (identical by routing necessity) |
| `analytics/` | Pure calculations core — the single source of every number |
| `database/` | `schema.sql`, SQLite builder, Supabase loader |
| `data/` | Dataset location (raw CSVs gitignored) — see [data/README.md](data/README.md) |
| `tests/` | Calculations + API test suites |
| `docs/` | Architecture, API, database & analytics references, screenshots, PDF report, development log |

## Installation & setup

**Prerequisites:** Python 3.11+, Node.js 18+, npm. No database setup is
needed for the web app (Option A).

### Option A — Web app against the live API (fastest)

```bash
git clone https://github.com/pranavc0907/pharmatrack.git
cd pharmatrack/web
npm install
npm run dev        # http://localhost:5173
```

The app defaults to the production API
(`https://pharmatrack-api-pranavc123.vercel.app`). Override with
`VITE_API_URL` (copy `web/.env.example` to `web/.env`).

### Option B — Full local stack (API + database)

Requires the source CSVs in `data/raw/` (not distributed — see
[data/README.md](data/README.md)); without them only Option A works.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python database/build_database.py                    # builds data/pharmatrack.db
uvicorn backend.main:app --port 8000                 # http://localhost:8000/docs
```

Then run the web app (Option A) with `VITE_API_URL=http://localhost:8000`,
or the Streamlit edition: `streamlit run frontend/app.py`
(`PHARMATRACK_DATA_SOURCE=db` forces direct SQLite; default is the API).

### Environment variables

| Variable | Used by | Meaning |
|---|---|---|
| `VITE_API_URL` | `web/` | API base URL (production default baked in) |
| `DATABASE_URL` | backend/API | Postgres connection string; unset → local SQLite |
| `PHARMATRACK_API_URL` | Streamlit loader | API base override (default `http://127.0.0.1:8000`) |
| `PHARMATRACK_DATA_SOURCE` | Streamlit loader | `api` (default) or `db` |
| `SUPABASE_PROJECT_REF`, `SUPABASE_DB_PASS`, `SUPABASE_DB_HOST`, `SUPABASE_DB_PORT`, `SUPABASE_DB_USER`, `SUPABASE_DB_NAME` | `database/load_supabase.py` | One-off cloud load credentials — never commit real values |

See [.env.example](.env.example). `.env` is gitignored.

### Troubleshooting

- **`Database not found`** — build it first: `python database/build_database.py` (needs `data/raw/*.csv`).
- **Blank console locally** — the API is unreachable; check `VITE_API_URL` or start `uvicorn`, or use the default production API.
- **SPA 404 on refresh (self-hosted)** — serve the `web/vercel.json` rewrite (`/(.*) → /index.html`) or any static host's SPA fallback.

## Database & analytics (summary)

8 tables (5 dimensions, 3 facts; 10 indexes) — full schema, keys and ER
diagram in [docs/database.md](docs/database.md). All business logic is
six documented functions in `analytics/calculations.py` — formulas,
inputs and limitations in [docs/analytics.md](docs/analytics.md). Key
rules: turnover = COGS ÷ average inventory value; expiry buckets at
0/30/180 days on the latest batch; supplier on-time % over received POs
only; reorder quantity = EOQ + (reorder point − inventory position),
capped by max-stock headroom.

## API (summary)

14 read-only GET endpoints under `/api/*` with shared filter parameters
(`start`, `end`, `warehouses`, `categories`, `suppliers`, `sku_ids`).
Local Swagger UI at `/docs`. Full table with examples:
[docs/api.md](docs/api.md).

## Testing & validation

```bash
python tests/test_calculations.py   # pure maths (reorder point, expiry buckets)
python tests/test_api.py            # API suites — needs the built DB (Option B data)
cd web && npm run build             # frontend production build
```

Both Python suites pass against the audited dataset (snapshot
₹39,082,452.53 exact). Honest caveat: `test_api.py` asserts audit-exact
values, so it requires the full dataset — a fresh clone without
`data/raw/` can run the calculations suite and the web build only. CI
(`.github/workflows/ci.yml`) runs exactly those clone-safe checks.
Every phase was additionally browser-verified against the live API
(2026-12-28: live site, routes and assets re-verified at publish).

## Limitations

- **Synthetic data.** No real medicines, patients or transactions; do
  not use for operational or clinical decisions.
- **No batch quantities.** The source holds only the latest batch per
  SKU-warehouse-day, so expiry exposure is *associated* stock value,
  not batch-level FEFO quantities.
- **No authentication or write-back.** Read-only prototype API (CORS `*`
  by design); real deployment needs auth, authorisation and audit logs.
- **Rule-based only.** Reorder/forecast inputs are dataset-provided
  policy columns; there is no ML forecasting or optimisation.
- **Dataset not redistributed.** Raw CSVs are excluded (size/licence);
  the full local stack requires obtaining them from the project owner.

## Future scope

Real-time inventory integrations (POS/ERP), barcode-assisted cycle
counts, multi-warehouse transfer optimisation, probabilistic demand
forecasting, role-based access with audit logging, guided procurement
workflows (PO creation with approval), and production monitoring/alerting —
each clearly beyond the current prototype scope.

## Project evolution

PharmaTrack evolved from **PharmaTrack Analytics**, an earlier
pharmaceutical supply-chain analytics exercise, into this end-to-end
platform: the audited dataset and calculations became a database, an
API, and two production-shaped frontends. The step-by-step build log is
preserved in [docs/development-log/](docs/development-log/index.md).

## Contributing & security

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
Licensed under the [MIT License](LICENSE).
