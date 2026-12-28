# Phase 4 — FastAPI Backend

## Objective

Expose the existing, proven calculations (`analytics/calculations.py`) as a
HTTP JSON API backed by the Phase-3 SQLite database — the same numbers the
Streamlit app shows, now reusable by any client (future frontend rewrite,
mobile, notebooks, another service). The Streamlit app does **not** call the
API yet; that wiring is Phase 6 integration. This phase proves the API alone.

## Architecture

```
data/pharmatrack.db (SQLite, read-only)
        │
        ▼
backend/data_access.py   cached queries (functools.lru_cache, no Streamlit)
        │  DataFrames
        ▼
analytics/calculations.py   pure pandas maths (unchanged since Phase 2)
        │
        ▼
backend/main.py          FastAPI endpoints, filter parsing, JSON shaping
        │
        ├──► Streamlit today (still direct DB — Phase 6 will switch it)
        ├──► Swagger UI at /docs
        └──► future: Vercel-hosted API + Supabase PostgreSQL (same endpoints)
```

## Files

| File | Purpose |
|---|---|
| `backend/data_access.py` | Read-only SQLite queries + filter/snapshot helpers (mirrors the frontend loader's SQL; no Streamlit dependency) |
| `backend/main.py` | FastAPI app: 9 endpoints (below), query-param filters, JSON-safe record shaping |
| `tests/test_api.py` | 7 tests via FastAPI `TestClient` (in-process, no server needed) |
| `requirements.txt` | now also lists `httpx` (test client dependency) |

## Endpoints

| Endpoint | Returns | Notes |
|---|---|---|
| `GET /` | service info + endpoint list | |
| `GET /health` | status + DB presence | |
| `GET /api/meta` | date coverage, warehouses/categories/suppliers, SKU count | |
| `GET /api/kpis` | dashboard KPIs for filtered period/snapshot | filters: `start,end,warehouses,categories,suppliers,sku_ids` (comma lists), `near_expiry_days=180` |
| `GET /api/inventory/snapshot` | latest-date stock lines, paginated (`limit`, `offset`) | `total` = 300 unfiltered |
| `GET /api/expiry` | Expired/Critical/Near/Safe bucket lines + associated value | `near_days`, `critical_days` |
| `GET /api/demand` | per SKU-warehouse demand summary (300 rows) | filtered period |
| `GET /api/suppliers` | supplier scorecard (8 rows) | all POs (v1: no date filter) |
| `GET /api/procurement` | reorder recommendations (2 rows unfiltered) | filtered snapshot |
| `GET /api/alerts` | prioritised alerts (118 rows unfiltered) | `near_days`, `critical_days`, `poor_on_time_pct` |

Conventions: dates in JSON are `YYYY-MM-DD` strings; missing values are
`null`; list filters are comma-separated (`?warehouses=WH-MUM,WH-BLR`);
invalid ranges return FastAPI's standard 422 validation errors.

## How to run

```bash
cd pharmatrack
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Then open the interactive Swagger docs at `http://localhost:8000/docs`
(try endpoints live), or from the project root:

```bash
curl http://localhost:8000/api/kpis
curl "http://localhost:8000/api/kpis?warehouses=WH-MUM"
python tests/test_api.py     # 7 API tests, no server needed
```

## Verified results

API test suite: **7/7 PASS** (`tests/test_api.py`); original formula tests
still PASS. Live HTTP spot-checks against the running server:

- `/api/kpis` → `total_inventory_value 39082452.53`, `n_medicines 60`,
  `stockouts_snapshot 0`, `stockout_records_period 2998`,
  `near_expiry_value 1105083.28`, `turnover 28.957…` (28.96×), snapshot
  `2025-12-31`, 219,300 period records — all audit-exact.
- `/api/expiry` → Expired 0 · Critical 0 · Near expiry 2 (₹1,105,083.28) ·
  Safe 298 (₹37,977,369.25); buckets sum to the snapshot total.
- `/api/alerts` → 118 rows; first alert `CRIT-WH-BLR-SKU0003`.
- `/api/meta`, `/docs`, `/openapi.json` → 200. Frontend (port 8501) unaffected.

## Troubleshooting

- **`ModuleNotFoundError: fastapi`** — install deps: `pip install -r requirements.txt`
- **`Database not found`** — build it first: `python database/build_database.py`;
  the loader raises this message itself rather than failing obscurely.
- **422 errors** — check formats: dates `YYYY-MM-DD`, lists comma-separated,
  `limit` 1–10000. FastAPI's error body names the offending field.

## Next step (Phase 6 integration, when approved)

Point `frontend/data_loader.py` at this API (`httpx` GETs with the same
filter params, same returned DataFrames), keep a direct-DB fallback switch,
and add an end-to-end parity check (UI numbers before/after). Deploying the
API (e.g. Vercel serverless) and migrating SQLite → Supabase PostgreSQL
(later `data_access.py` swap — endpoints unchanged) come after that.
