# API Reference

FastAPI service defined in `backend/main.py` (local) and mirrored in
`api/index.py` / `api/[...slug].py` (Vercel serverless). All endpoints are
`GET` and read-only.

- **Local:** `uvicorn backend.main:app --port 8000` — interactive docs at
  `http://localhost:8000/docs` (Swagger UI), openapi at `/openapi.json`.
- **Production:** `https://pharmatrack-api-pranavc123.vercel.app` — only
  `/api/*` paths are routed on Vercel; `/`, `/health`, `/docs` exist only
  in the local app.

## Common query parameters

Most endpoints accept the global filter set. List values are comma-joined.

| Parameter | Type | Meaning |
|---|---|---|
| `start`, `end` | date `YYYY-MM-DD` | Reporting period (defaults to the full dataset range) |
| `warehouses` | csv | e.g. `WH-MUM,WH-DEL` |
| `categories` | csv | e.g. `Antibiotics,Cardiovascular` |
| `suppliers` | csv | e.g. `SUP01,SUP05` |
| `sku_ids` | csv | e.g. `SKU-001` (global search) |

`NaN` results (e.g. turnover on an empty period) are serialised as JSON
`null`.

## Endpoints

| Method | Path | Purpose | Extra params |
|---|---|---|---|
| GET | `/` | Service banner (local only) | — |
| GET | `/health` | Status + active database engine (local only) | — |
| GET | `/api/meta` | Dataset bounds: snapshot date, warehouses, suppliers, SKU count | — |
| GET | `/api/kpis` | Headline KPIs for the filtered period/snapshot | `near_expiry_days` (default 180) |
| GET | `/api/inventory/snapshot` | SKU-warehouse lines at the snapshot date, paginated | `limit` (1–10000, default 1000), `offset` |
| GET | `/api/inventory` | Full filtered daily inventory records, paginated | `limit` (1–50000, default 20000), `offset` |
| GET | `/api/purchase-orders` | Purchase orders with dimension names, paginated | `limit` (1–50000, default 10000), `offset` |
| GET | `/api/dim/policy` | SKU-warehouse policy dimension (ABC-XYZ, lead times) | — |
| GET | `/api/dim/suppliers` | Supplier dimension rows (raw; contrast `/api/suppliers`) | — |
| GET | `/api/expiry` | Expiry buckets: line counts + associated stock value | `near_days` (180), `critical_days` (30) |
| GET | `/api/demand` | Per SKU-warehouse demand summary for the period | — |
| GET | `/api/suppliers` | Supplier scorecards over all POs (no date filters in v1) | — |
| GET | `/api/procurement` | Rule-based reorder recommendations below reorder point | — |
| GET | `/api/alerts` | Rule-based alerts (stockout, critical stock, expiry, supplier delay…) | `near_days` (180), `critical_days` (30), `poor_on_time_pct` (80.0) |

Paginated list endpoints return `{total, limit, offset, records}`;
summary endpoints return `{rows, records}`. `/api/kpis` additionally
returns `snapshot_date` and `period_records`.

## Examples

```bash
# Headline KPIs (unfiltered snapshot is audit-verified: ₹39,082,452.53)
curl https://pharmatrack-api-pranavc123.vercel.app/api/kpis

# Filtered KPIs: one warehouse, custom near-expiry window
curl "https://pharmatrack-api-pranavc123.vercel.app/api/kpis?warehouses=WH-MUM&near_expiry_days=90"

# Paginated snapshot page
curl "https://pharmatrack-api-pranavc123.vercel.app/api/inventory/snapshot?limit=50&offset=50"
```

Example `/api/kpis` response (abridged, default filters):

```json
{
  "total_inventory_value": 39082452.53,
  "n_medicines": 60,
  "n_warehouses": 5,
  "stockouts_snapshot": 0,
  "stockout_records_period": 2998,
  "near_expiry_value": 1105083.28,
  "turnover": 28.957,
  "snapshot_date": "2025-12-31",
  "period_records": 219300
}
```

## Errors

- Invalid dates or out-of-range pagination → FastAPI `422` with the
  standard validation payload.
- Missing local database → building the SQLite file is required first
  (`python database/build_database.py`); in production `DATABASE_URL`
  must be set on the API project.
- The API sets `Access-Control-Allow-Origin: *` (deliberate for this
  public, read-only prototype — see [SECURITY.md](../SECURITY.md)).
