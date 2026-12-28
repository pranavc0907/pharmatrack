# PharmaTrack — Technical Architecture (Frontend-First Plan)

## Objective of this stage
Prove the seven-module UX on **real audited data** before building persistence/API layers, exactly as briefed ("we are building the front end 1st"). Every screen is driven by columns verified in `dataset_audit.md` — nothing invented.

## Layered design (what exists now vs later)

```
data/raw/*.csv  (immutable source, synthetic — disclosed in UI)
      │
      ▼
frontend/data_loader.py   ← @st.cache_data; merges dims, builds
      │                      'snapshot' = latest date ≤ selected end date
      ▼
analytics/calculations.py ← pure pandas functions (KPIs, expiry buckets,
      │                      demand CV/velocity classes, supplier KPIs,
      │                      reorder maths, rule-based alerts) — unit-testable,
      │                      no Streamlit imports → reusable by FastAPI later
      ▼
frontend/app.py           ← Streamlit UI only: sidebar filters/settings,
                             8 pages (Overview…Settings), Plotly charts,
                             session-state demo stock adjustments + alert acks
      │
      ▼  LATER (Phase 3–4, after approval)
SQLite schema (database/) → FastAPI (backend/) → same analytics functions via API
```

## Why this order (teaching note)
UI-first lets you *see* data problems early. Keeping calculations in `analytics/` (framework-free) means the backend phase is a thin wrapper, not a rewrite. Demo writes live in `st.session_state` labelled "DEMO — not saved to source data" until the DB phase persists them in separate tables.

## Global filters (apply to every module)
Warehouse · Category · Supplier · Product (search/select) · Date range — plus Settings thresholds: near-expiry days, critical-expiry days, poor-supplier on-time %.

## Database plan (Phase 3, for approval)
SQLite tables: `products`, `warehouses`, `suppliers`, `sku_warehouse_policy`, `inventory_daily`, `purchase_orders`, `events`, `demo_stock_movements`, `alert_acknowledgements` — FKs on the verified keys above. `batches` table is **deferred**: source has no per-batch quantity, so a batch table would require clearly-labelled sample data (decision needed from student).

## Risks & mitigations
1. **Batch limitation** → FEFO shown as expiry-ordered queue at SKU-warehouse level; limitation banner in Expiry page.
2. **219k-row file load time** → cache + only needed columns; snapshot pattern avoids scanning for KPIs.
3. **Scope creep** → v1 = read-only analytics + in-session demo actions. No ML, no real ordering, no auth this stage.
4. **Synthetic data misreading** → persistent footer/banner: "Synthetic demonstration dataset."
