# Data

PharmaTrack runs on a **synthetic** pharmaceutical supply-chain dataset
(2024-01-01 → 2025-12-31): 219,300 daily inventory records, 7,612 purchase
orders, 60 medicines, 5 warehouses, 8 suppliers, plus dimension tables
(calendar, SKU, SKU-warehouse policy, supplier, warehouse) and a data
dictionary.

## Why the raw CSVs are not in this repository

- Size: the raw extracts are ~125 MB — inappropriate for git history.
- Provenance: they are the project's source extracts, redistributed only
  by the owner.

`data/raw/` and the built `data/pharmatrack.db` are therefore gitignored.
Nothing in the deployed application needs them: production reads
PostgreSQL on Supabase, and the web app defaults to the live API.

## Running locally with data (Option B in the root README)

1. Place the CSVs in `data/raw/` (same filenames: `dim_calendar.csv`,
   `dim_sku.csv`, `dim_sku_warehouse.csv`, `dim_supplier.csv`,
   `dim_warehouse.csv`, `fact_events.csv`, `fact_inventory_daily.csv`,
   `fact_purchase_orders.csv`, `data_dictionary.csv`).
2. Build the local database: `python database/build_database.py`
3. Or load Postgres: `SUPABASE_PROJECT_REF=… SUPABASE_DB_PASS=… python database/load_supabase.py`

Audit reference values to check after loading: snapshot 2025-12-31 =
₹39,082,452.53 · 2,998 period stockout records · turnover 28.96× ·
near-expiry (≤180d) ₹1,105,083.28 over 2 lines.

## Known limitation

Only the latest batch per SKU-warehouse-day is present (no per-batch
quantities), so expiry analytics use associated SKU-warehouse stock
value. See [docs/analytics.md](../docs/analytics.md).
