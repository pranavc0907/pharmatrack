# PharmaTrack — Phase 1: Dataset Audit

> **Source disclosure:** All source data below is **synthetic** (generated for analytics practice, INR-denominated, India context). It is *not* real operational data from any pharmaceutical company. Any "business finding" from it is illustrative only and must never be presented as a real-world result.
> Source repository: https://github.com/chandanc5525/pharma-inventory-optimization (verified by clone, Phase 1).

## 1. Verified files (copied unchanged to `data/raw/`)

| File | Rows | Grain | Role |
|---|---:|---|---|
| `fact_inventory_daily.csv` | 219,300 | date × warehouse × SKU | Daily stock, demand, issues, orders, costs, pre-computed policy fields |
| `fact_purchase_orders.csv` | 7,612 | 1 row per PO | Ordered/received qty, lead times, lateness, fill rate |
| `fact_events.csv` | 60 | disruption/demand-shock event | Outbreaks, tender bursts, supplier disruptions (many null dimensions — by design: events apply at different levels) |
| `dim_sku.csv` | 60 | product | Product master (name, category, cost/price, shelf life, supplier, ABC) |
| `dim_sku_warehouse.csv` | 300 | warehouse × SKU (5×60) | Planning attributes (ABC-XYZ, policy, lead time, service level) |
| `dim_warehouse.csv` | 5 | warehouse | Mumbai, Delhi NCR, Bengaluru, Hyderabad, Kolkata |
| `dim_supplier.csv` | 8 | supplier | Planned lead time, reliability, cold-chain flag |
| `dim_calendar.csv` | 731 | day | 2024-01-01 … 2025-12-31 calendar attributes |
| `data_dictionary.csv` | 142 | — | Machine-readable definitions for every column |

## 2. Verified coverage

- Date range: **2024-01-01 → 2025-12-31** (731 days), 5 warehouses, 60 SKUs, 8 suppliers.
- `fact_inventory_daily` has 49 columns including ready-made analytical fields: `stock_status`, `days_of_cover`, `stock_value_inr`, `safety_stock`, `reorder_point`, `eoq_qty`, `max_stock_level`, `forecast_daily_demand_28d`, `stockout_flag`, `fill_rate_daily`, `recommended_action`, `latest_batch_no`, `latest_batch_expiry_date`, `days_to_expiry_latest_batch`.
- Join keys: `sku_wh_key = warehouse_id + '-' + sku_id` (300 combos) links inventory ↔ `dim_sku_warehouse`; `po_number` links receipts to POs (records show `received_po_number`, `';'`-joined on double-arrival days); `supplier_id`, `sku_id`, `warehouse_id` are the dimension FKs.

## 3. Verified value distributions (full 219,300 rows)

`stock_status`: Healthy 135,104 · Below reorder point 61,539 · Critical (below safety stock) 9,874 · Overstock 9,754 · Stockout 3,029.
`recommended_action`: No action 194,561 · Expedite PO / inter-warehouse transfer 12,903 · Pause ordering / transfer out / liquidate 9,754 · Raise replenishment order 2,082.
`days_to_expiry_latest_batch`: min 88, median 663, max 1,049 days (latest batch per SKU-warehouse-day only — see §5).
POs: 7,485 Received, 127 Open-in-transit at period end (null actual lead/delivery fields are exactly those open POs — not corruption).

## 4. Module support matrix (from real columns only)

| Module | Supported? | Basis (real columns) |
|---|---|---|
| 1 Executive Dashboard | ✅ Full | `stock_value_inr`, `stockout_flag`, `days_of_cover`, `stock_status`, `closing_stock` |
| 2 Inventory Management | ✅ Full (read) | closing/on-order/position + status; writes need DB phase + separate demo data |
| 3 Expiry Management | ⚠️ Partial | Only *latest batch per day* (no batch table, no per-batch qty). FEFO demonstrable at SKU-warehouse level only; batch-level value cannot be isolated |
| 4 Demand Analytics | ✅ Full | `demand_qty`, `issued_qty`, `unfulfilled_qty`, forecast/std; ABC-XYZ in dims |
| 5 Supplier Management | ✅ Full | PO lead times, `is_late`, `delay_days`, `fill_rate`, `is_short_shipped` |
| 6 Procurement Intelligence | ✅ Full | `reorder_point`, `safety_stock`, `eoq_qty`, `max_stock_level`, forecast, lead time — all present, recomputable |
| 7 Alerts | ✅ Full | `stock_status`, `stockout_flag`, `days_to_expiry_latest_batch`, `recommended_action` drive rule-based alerts |

## 5. Limitations (must stay visible in the product)

1. **No true batch-level table.** One `latest_batch_*` trio per SKU-warehouse-day; no quantity per batch → expiry-risk *value* per batch cannot be computed; UI labels associated SKU-warehouse stock value instead.
2. `fact_events` 60 rows with many null dimensions (event scope varies: warehouse / category / SKU / supplier).
3. 127 open POs have no actuals (correctly excluded from on-time denominators).
4. Each SKU has a single `supplier_id` in `dim_sku` (no dual-sourcing in source).
5. **Synthetic data** — see disclosure at top. Raw files are never modified; demo records live only in-session/DB demo tables, clearly labelled.

## 6. Recommendation

Frontend-first (per brief): Streamlit v1 reads processed CSVs through a thin data-loader + pure analytics functions, so the later SQLite → FastAPI migration changes only the data-access layer, not screens or calculations. See `technical_architecture.md`.
