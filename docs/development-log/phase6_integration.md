# Phase 6 — Frontend ↔ API Integration

## Objective

Point the Streamlit frontend at the Phase-4 FastAPI backend instead of the
database directly — so the app now consumes the same HTTP contract any other
client would — **without changing a single UI number**. A direct-SQLite
fallback keeps the app working even if the API process is down.

## Architecture (after this phase)

```
Browser ──► Streamlit (frontend/app.py, unchanged)
                │
                ▼
        frontend/data_loader.py
           DATA_SOURCE=api (default)          DATA_SOURCE=db
                │                                    │
                ▼                                    ▼
        FastAPI :8000 (backend/main.py)      SQLite (read-only)
                │                                    ▲
                └──────────────► SQLite ─────────────┘ (fallback)
```

## What changed

| File | Change |
|---|---|
| `backend/main.py` | +4 loader-feed endpoints: `GET /api/inventory` (paginated period), `GET /api/purchase-orders` (paginated), `GET /api/dim/policy`, `GET /api/dim/suppliers`; JSON NaN→`null` fix in record shaping (see below) |
| `frontend/data_loader.py` | API-first loading via `httpx` (page-by-page streaming into DataFrames), configured by env vars below; Phase-3 SQL kept as fallback; **public signatures and returned DataFrames unchanged — `app.py` untouched** |
| `tests/test_api.py` | +1 test covering the 4 new endpoints (8 tests total, all PASS) |

### Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `PHARMATRACK_DATA_SOURCE` | `api` | `api` = FastAPI first (fallback to SQLite on any error); `db` = SQLite only |
| `PHARMATRACK_API_URL` | `http://127.0.0.1:8000` | API base URL (point at Vercel/Supabase-hosted API later with no code change) |

Fallback behaviour (verified live): if the API is unreachable, each loader
function logs `[data_loader] API unavailable …; falling back to SQLite
database.` to the server console and serves identical data from SQLite.

## Bug found & fixed during integration

First end-to-end pass showed open purchase orders failing through the API:
float columns containing `NaN` (e.g. actual lead time of in-transit POs)
survived record shaping and Starlette correctly refused to emit invalid
JSON (`Out of range float values are not JSON compliant: nan`). The loader
fell back to SQLite (by design), which masked it — the harness caught it.
Fix: `_records()` now converts any remaining NaN float to `None` (JSON
`null`) before serialisation. Re-verified: PO endpoint tail (open PO
`PO-MUM-251231-0048`) serialises with `"actual_delivery_date": null`, and
the loader's PO frame matches the reference **through the API path with no
fallback triggered**.

## Verification (parity, end to end)

Reference = the original CSV-loader outputs captured in Phase 3 Step 2.

- **Inventory (219,300×42), policy (300×14), suppliers (8×6):** API-loader
  frames profile-match the references exactly (shape, column order, per-column
  null counts, numeric sums and string hashes).
- **Purchase orders (7,612×26):** full `assert_frame_equal` match through
  the API path after the NaN fix.
- API path exercised through the *actual loader code* using FastAPI's
  in-process ASGI transport (identical pagination/conversion logic);
  the HTTP/socket layer itself is covered by the Phase-4 TestClient suite
  (now 8 tests, PASS) and live `curl` checks (`/health`, `/api/kpis`,
  `/api/inventory?limit=2` → total 219,300, `/api/purchase-orders` tail).
- Frontend server restarted on the new loader: health 200; API health 200.
- Honest limitation: a full browser-driven AppTest *through the live
  two-server stack* was skipped because this sandbox kills processes when
  Chromium + Streamlit + API all load 219k rows concurrently (seen twice).
  The loader-level parity above plus earlier AppTest runs on identical
  frames cover the behaviour; please confirm in your own browser.

## How to run everything

```bash
cd pharmatrack
python database/build_database.py                                   # if DB missing
uvicorn backend.main:app --host 0.0.0.0 --port 8000                 # terminal 1: API
streamlit run frontend/app.py                                       # terminal 2: app (API mode)
PHARMATRACK_DATA_SOURCE=db streamlit run frontend/app.py            # …or force DB mode
```

## Troubleshooting

- **App loads but console shows fallback messages** — API isn't running or
  `PHARMATRACK_API_URL` is wrong. Start the API, or set `DATA_SOURCE=db`.
- **First load is slower than before** — expected once per session: the
  inventory feed is 219k JSON records (~11 pages). It is cached afterwards
  (`st.cache_data`), exactly like the CSV/DB loads were.
- **422s from the API in loader logs** — check the page size/params in
  `data_loader._api_frame`; endpoints validate `limit` ranges.

## Next steps (Phase 7, when approved)

1. **Deploy the API** (e.g. Vercel serverless) and set `PHARMATRACK_API_URL`
   to it — zero code change.
2. **Migrate SQLite → Supabase PostgreSQL**: swap only
   `backend/data_access.py` connection/queries; endpoints and frontend
   unchanged. Re-run the parity harness against Postgres.
3. Hardening: auth on the API, request logging, containerised run.
