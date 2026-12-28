# Database Design

One table per source CSV (8 tables). The same DDL runs on SQLite
(local) and PostgreSQL (production, Supabase, `ap-south-1`); dates are
stored as ISO `YYYY-MM-DD` text, which sorts correctly on both engines.
Full DDL: [`database/schema.sql`](../database/schema.sql).

## Tables

| Table | Grain | Primary key | Contents |
|---|---|---|---|
| `dim_calendar` | 1 row / date | `date` | Year/quarter/month/week, weekend & month-end flags, Indian season, festive-dip flag |
| `dim_sku` | 1 row / SKU (60) | `sku_id` | Product name, category (10), dosage form, unit cost/price ₹, markup, MOQ/case size, default supplier, ABC class |
| `dim_sku_warehouse` | 1 row / SKU×warehouse (300) | `sku_wh_key` | ABC-XYZ segment, weekly demand CV, inventory policy, review period, service-level target, planned lead time |
| `dim_supplier` | 1 row / supplier (8) | `supplier_id` | Name, planned lead-time mean/SD, delivery reliability, cold-chain capability |
| `dim_warehouse` | 1 row / warehouse (5) | `warehouse_id` | City/state/region, geo coordinates, demand size factor, extra transit days, cold-chain flag |
| `fact_events` | 1 row / disruption event | — (no PK) | Demand/lead-time multipliers for outbreaks, supplier disruptions, tender promos |
| `fact_inventory_daily` | 1 row / SKU-warehouse-day | — (no PK) | The core fact: opening/closing stock, demand, issued, unfulfilled, receipts, PO fields, forecast, safety stock, reorder point, EOQ, days of cover, values (stock/sales/COGS/lost sales/write-off/holding), latest batch + expiry, stock status |
| `fact_purchase_orders` | 1 row / PO (7,612) | — (no PK) | Ordered/received quantities & values, expected vs actual lead time, delay days, late/short-shipped flags, PO status |

Fact tables intentionally carry no primary key: they are faithful copies
of the source CSVs. Ten indexes support the app's common filters/joins
(date, SKU-warehouse key, warehouse, SKU, supplier on inventory; PO
number/supplier on purchase orders; SKU/warehouse on the policy dim).

## Relationships

```mermaid
erDiagram
    dim_supplier ||--o{ dim_sku : "supplies"
    dim_supplier ||--o{ dim_sku_warehouse : "supplies"
    dim_warehouse ||--o{ dim_sku_warehouse : "stocks"
    dim_sku ||--o{ dim_sku_warehouse : "stocked at"
    dim_sku_warehouse ||--o{ fact_inventory_daily : "daily fact"
    dim_sku_warehouse ||--o{ fact_purchase_orders : "ordered via"
    dim_calendar ||--o{ fact_inventory_daily : "date"
```

Join key in practice: `sku_wh_key` (e.g. `SKU-001@WH-MUM`) links the
policy dimension to both fact tables; `warehouse_id`, `sku_id` and
`supplier_id` denormalise the joins so queries stay portable and fast
on both engines.

## Initialisation

```bash
# Local SQLite (requires the CSVs in data/raw/ — see data/README.md)
python database/build_database.py        # safe to re-run; rebuilds from scratch

# Cloud PostgreSQL (Supabase pooler, COPY streaming)
SUPABASE_PROJECT_REF=<ref> SUPABASE_DB_PASS=<password> \
  python database/load_supabase.py
```

Both loaders were verified parity-exact against the source audit
(219,300 inventory rows; snapshot 2025-12-31 = ₹39,082,452.53).

## Known source-data limitation

The dataset contains only the **latest batch per SKU-warehouse-day** —
there are no per-batch quantities. Expiry logic therefore works with an
expiry-ordered queue of *associated SKU-warehouse stock value*, not true
batch-level FEFO quantities. This is labelled in the UI and in
[analytics.md](analytics.md).
