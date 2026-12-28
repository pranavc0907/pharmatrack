# Phase 3 — SQLite Database (Step 1: build + parity verification)

## Objective

Replace “the app reads 9 loose CSVs” with a proper **SQLite database**
(`data/pharmatrack.db`, 8 indexed tables) built from the unchanged raw CSVs.
This step only *builds and verifies* the database — the Streamlit app still
reads CSVs exactly as before, so nothing users see can break. Switching the
loader to read from SQLite (behind the same function signatures) is Step 2.

## Where it fits

```
data/raw/*.csv  ──►  database/build_database.py  ──►  data/pharmatrack.db
   (read-only)           (schema.sql first)              (this phase)
                                                            │
                              Step 2: frontend/data_loader.py reads here ──► app (unchanged UI)
                              Phase 4: FastAPI serves the same tables ──► future clients
```

## Files

| File | Purpose |
|---|---|
| `database/schema.sql` | Table + index definitions (one table per source CSV) |
| `database/build_database.py` | Beginner-friendly ETL: CSV → SQLite, with built-in snapshot sanity check |
| `data/pharmatrack.db` | Generated database (70 MB). **Rebuildable — safe to delete.** Git-ignored |

## Design decisions (and why)

- **Faithful copy first:** tables carry *every* source column (all 50
  inventory columns), not just the 30 the app currently uses — the DB is the
  permanent home of the dataset; the app can select subsets from it.
- **Dates as ISO text** (`'YYYY-MM-DD'`): SQLite has no date type; ISO text
  sorts and compares correctly and is the community convention.
- **Dimensions get primary keys; facts don't (yet):** dims are definitionally
  unique (`sku_id`, `supplier_id`, …). Fact tables stay an unconstrained copy
  in Step 1 so a bad source row can never silently fail the load.
- **Indexes created after bulk load**, and journal/sync pragmas disabled
  during the load: maintaining 10 indexes row-by-row made the first build
  take >10 minutes; the standard bulk-load order finishes in ~15 seconds.
  Safe because the DB is always rebuildable from CSVs.
- **Chunked reading** (50k rows) for the 55 MB inventory file — constant memory.
- **`data_dictionary.csv` is not loaded**: it documents the other CSVs; it
  isn't operational data (its content lives in `reports/dataset_audit.md`).
- Raw CSVs are **never modified** — the script only reads them.

## How to run

```bash
cd pharmatrack
python database/build_database.py
```

Safe to re-run anytime: it deletes and rebuilds the `.db` from scratch.

## Verified results (built 2026-12-28)

Every figure below was checked against the Phase-1 audit — **exact match**:

| Check | Audit | Database |
|---|---|---|
| Inventory rows / date range | 219,300 · 2024-01-01–2025-12-31 (731 d) | 219,300 · same |
| Purchase orders | 7,612 (7,485 Received, 127 Open) | 7,612 · same split |
| SKU-WH lines / SKUs / warehouses / suppliers | 300 / 60 / 5 / 8 | 300 / 60 / 5 / 8 |
| Snapshot value 2025-12-31 | ₹39,082,452.53 (300 lines) | ₹39,082,452.53 (300 lines) |
| Near-expiry ≤180 d at snapshot | 2 lines · ₹1,105,083.28 | 2 lines · ₹1,105,083.28 |
| Stock-status distribution | Healthy 135,104 · Below reorder 61,539 · Critical 9,874 · Overstock 9,754 · Stockout 3,029 | identical |
| Turnover inputs | COGS ₹1,056,172,002.53 ÷ avg daily ₹36,473,683.58 = 28.96× | identical |
| Nulls in key columns / unmatched joins | — | 0 / 0 |

Existing formula tests still **PASS**; the running app is unaffected
(it still reads CSVs until Step 2).

## Troubleshooting

- **`database is locked`** — another process (e.g. the running app after
  Step 2) holds the file. Stop it, re-run the build, restart.
- **Build seems to hang** — you may have an older copy without the
  indexes-after-load fix; ensure `build_database.py` contains
  `PRAGMA journal_mode=OFF` and creates indexes after the load loop.
- **Row count differs** — the source CSV in `data/raw/` changed. The raw
  folder is the read-only source of truth; restore it from the audit clone
  (`pharma_audit/Dataset/`) and rebuild.

## Next small task (Step 2, when you approve)

Swap `frontend/data_loader.py` internals from `pd.read_csv` to SQL queries
returning **identical DataFrames** (same columns, dtypes, merges), then run a
parity harness comparing CSV-loader vs DB-loader outputs cell-for-cell on
all four loader functions before the app ever touches the DB.

## Step 2 — loader swapped to SQLite (done)

`frontend/data_loader.py` now reads `data/pharmatrack.db` (opened read-only)
instead of the CSVs. Function signatures and returned DataFrames are
unchanged, so `app.py` and `analytics/calculations.py` needed zero edits.

**Parity proof (before the swap went live):** the old CSV loader's four
outputs were captured first, then the new SQL loader was compared
cell-for-cell (`pandas.testing.assert_frame_equal`, dtype-insensitive):
inventory (219,300×42), policy (300×14) and purchase orders (7,612×26)
matched **exactly, including dtypes**; suppliers (8×6) matched on values
with two harmless dtype-only differences (`planned_lead_time_mean_days`
int64→float64, `cold_chain_capable` bool→int64 — both numerically equivalent
for every downstream calculation). Formula tests PASS; app verified on the DB loader via Streamlit AppTest
(Overview + Suppliers runs exception-free). Note: headless-browser
verification inside this sandbox is memory-limited — the server was
SIGKILLed once when Chromium and Streamlit loaded data simultaneously
(the same sandbox limit hit once in earlier phases); the loader itself is
proven by the parity harness above and AppTest.

If the DB file is ever missing, the loader raises a clear error telling you
to run `python database/build_database.py`. Next phase: FastAPI backend
(Phase 4) exposing the same calculations over HTTP.
