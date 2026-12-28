"""
PharmaTrack FastAPI backend (Phase 4).

Wraps analytics/calculations.py — the same framework-free maths the
Streamlit app uses — in HTTP JSON endpoints backed by the SQLite database
(data/pharmatrack.db). The Streamlit frontend does NOT use this API yet
(that wiring is Phase 6); this phase proves the API on its own.

Run from the project root:
    uvicorn backend.main:app --host 0.0.0.0 --port 8000
Interactive docs (Swagger UI) then live at http://localhost:8000/docs

Endpoints
---------
GET /health                       service + database status
GET /api/meta                     coverage dates + filter options
GET /api/kpis                     headline dashboard KPIs (filters supported)
GET /api/inventory/snapshot       latest-date stock lines (paginated)
GET /api/expiry                   expiry-bucket summary
GET /api/demand                   per SKU-warehouse demand summary
GET /api/suppliers                supplier scorecard (all purchase orders)
GET /api/procurement              rule-based reorder recommendations
GET /api/alerts                   prioritised alerts
"""
import sys
from datetime import date as dt_date
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analytics.calculations import (  # noqa: E402
    add_expiry_buckets,
    build_alerts,
    dashboard_kpis,
    demand_summary,
    procurement_recommendations,
    supplier_performance,
)
from backend import data_access  # noqa: E402

app = FastAPI(
    title="PharmaTrack API",
    version="0.1.0",
    description="Pharmaceutical inventory intelligence over the Phase-3 SQLite database. "
                "Synthetic demo dataset — read-only analytics calculations.",
)
# Browser web app (web/, Phase 8) calls this API cross-origin from
# *.vercel.app / *.streamlit.app — allow all origins (read-only API, no auth).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def _parse_list(value: str | None) -> list | None:
    """'WH-BLR,WH-DEL' -> ['WH-BLR', 'WH-DEL']; empty/None -> None (no filter)."""
    if not value:
        return None
    items = [v.strip() for v in value.split(",") if v.strip()]
    return items or None


def _records(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> JSON-safe list of records (dates as YYYY-MM-DD, NaN -> None)."""
    if df is None or len(df) == 0:
        return []
    out = df.copy()
    for col in out.select_dtypes(include=["datetime64"]).columns:
        out[col] = out[col].dt.strftime("%Y-%m-%d")
    out = out.where(pd.notnull(out), None)
    records = []
    for row in out.to_dict("records"):
        clean = {}
        for key, val in row.items():
            if val is None or (isinstance(val, float) and pd.isna(val)) \
                    or (isinstance(val, np.floating) and pd.isna(val)):
                val = None  # NaN is not valid JSON — always emit null
            elif isinstance(val, np.integer):
                val = int(val)
            elif isinstance(val, np.floating):
                val = float(val)
            clean[key] = val
        records.append(clean)
    return records


def _clean_kpis(kpis: dict) -> dict:
    """NaN (e.g. turnover on an empty period) becomes JSON null."""
    return {k: (None if isinstance(v, float) and pd.isna(v) else v) for k, v in kpis.items()}


def _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids):
    return data_access.get_period_and_snapshot(
        start=start, end=end,
        warehouses=_parse_list(warehouses), categories=_parse_list(categories),
        suppliers=_parse_list(suppliers), sku_ids=_parse_list(sku_ids),
    )


# --------------------------------------------------------------------------
# endpoints
# --------------------------------------------------------------------------
@app.get("/")
def root():
    return {
        "name": "PharmaTrack API",
        "version": "0.1.0",
        "docs": "/docs",
        "endpoints": ["/health", "/api/meta", "/api/kpis", "/api/inventory/snapshot",
                      "/api/inventory", "/api/expiry", "/api/demand", "/api/suppliers",
                      "/api/procurement", "/api/alerts", "/api/purchase-orders",
                      "/api/dim/policy", "/api/dim/suppliers"],
    }


@app.get("/health")
def health():
    on_pg = bool(data_access.DATABASE_URL)
    return {"status": "ok",
            "database": "postgresql" if on_pg else "sqlite",
            "db_exists": True if on_pg else data_access.DB_PATH.exists()}


@app.get("/api/meta")
def meta():
    return data_access.get_meta()


@app.get("/api/kpis")
def kpis(start: dt_date | None = None, end: dt_date | None = None,
         warehouses: str | None = None, categories: str | None = None,
         suppliers: str | None = None, sku_ids: str | None = None,
         near_expiry_days: int = Query(180, ge=0)):
    period, snapshot = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    result = _clean_kpis(dashboard_kpis(snapshot, period, near_expiry_days))
    result["snapshot_date"] = str(snapshot["date"].max().date()) if len(snapshot) else None
    result["period_records"] = int(len(period))
    return result


@app.get("/api/inventory/snapshot")
def inventory_snapshot(start: dt_date | None = None, end: dt_date | None = None,
                       warehouses: str | None = None, categories: str | None = None,
                       suppliers: str | None = None, sku_ids: str | None = None,
                       limit: int = Query(1000, ge=1, le=10000), offset: int = Query(0, ge=0)):
    _, snapshot = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    total = int(len(snapshot))
    page = snapshot.iloc[offset:offset + limit]
    return {"total": total, "limit": limit, "offset": offset, "records": _records(page)}



@app.get("/api/inventory")
def inventory(start: dt_date | None = None, end: dt_date | None = None,
              warehouses: str | None = None, categories: str | None = None,
              suppliers: str | None = None, sku_ids: str | None = None,
              limit: int = Query(20000, ge=1, le=50000), offset: int = Query(0, ge=0)):
    """Full (filtered) inventory period, paginated — the feed the frontend loader consumes."""
    period, _ = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    page = period.iloc[offset:offset + limit]
    return {"total": int(len(period)), "limit": limit, "offset": offset,
            "records": _records(page)}


@app.get("/api/purchase-orders")
def purchase_orders(limit: int = Query(10000, ge=1, le=50000), offset: int = Query(0, ge=0)):
    """All purchase orders with dimension names, paginated."""
    df = data_access.get_purchase_orders()
    page = df.iloc[offset:offset + limit]
    return {"total": int(len(df)), "limit": limit, "offset": offset,
            "records": _records(page)}


@app.get("/api/dim/policy")
def dim_policy():
    """SKU-warehouse policy dimension (feeds demand/procurement context)."""
    df = data_access.get_policy()
    return {"rows": int(len(df)), "records": _records(df)}


@app.get("/api/dim/suppliers")
def dim_suppliers():
    """Supplier dimension rows (note: /api/suppliers is the computed scorecard)."""
    df = data_access.get_suppliers()
    return {"rows": int(len(df)), "records": _records(df)}


@app.get("/api/expiry")
def expiry(start: dt_date | None = None, end: dt_date | None = None,
           warehouses: str | None = None, categories: str | None = None,
           suppliers: str | None = None, sku_ids: str | None = None,
           near_days: int = Query(180, ge=0), critical_days: int = Query(30, ge=0)):
    _, snapshot = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    bucketed = add_expiry_buckets(snapshot, near_days, critical_days)
    order = ["Expired", "Critical", "Near expiry", "Safe"]
    buckets = []
    for name in order:
        part = bucketed[bucketed["expiry_bucket"] == name]
        buckets.append({
            "bucket": name,
            "lines": int(len(part)),
            # Associated SKU-warehouse stock value (source has no per-batch qty).
            "associated_value_inr": float(part["stock_value_inr"].sum()),
        })
    return {"near_days": near_days, "critical_days": critical_days, "buckets": buckets}


@app.get("/api/demand")
def demand(start: dt_date | None = None, end: dt_date | None = None,
           warehouses: str | None = None, categories: str | None = None,
           suppliers: str | None = None, sku_ids: str | None = None):
    period, _ = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    summary = demand_summary(period, data_access.get_policy())
    return {"rows": int(len(summary)), "records": _records(summary)}


@app.get("/api/suppliers")
def suppliers():
    """Supplier scorecard over all purchase orders (no date filters in v1)."""
    perf = supplier_performance(data_access.get_purchase_orders(), data_access.get_suppliers())
    return {"rows": int(len(perf)), "records": _records(perf)}


@app.get("/api/procurement")
def procurement(start: dt_date | None = None, end: dt_date | None = None,
                warehouses: str | None = None, categories: str | None = None,
                suppliers: str | None = None, sku_ids: str | None = None):
    _, snapshot = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    recs = procurement_recommendations(snapshot)
    return {"rows": int(len(recs)), "records": _records(recs)}


@app.get("/api/alerts")
def alerts(start: dt_date | None = None, end: dt_date | None = None,
           warehouses: str | None = None, categories: str | None = None,
           suppliers: str | None = None, sku_ids: str | None = None,
           near_days: int = Query(180, ge=0), critical_days: int = Query(30, ge=0),
           poor_on_time_pct: float = Query(80.0, ge=0, le=100)):
    _, snapshot = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    perf = supplier_performance(data_access.get_purchase_orders(), data_access.get_suppliers())
    result = build_alerts(snapshot, perf, near_days, critical_days, poor_on_time_pct)
    return {"rows": int(len(result)), "records": _records(result)}
