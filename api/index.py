"""PharmaTrack FastAPI app - Vercel entrypoint (api/index.py).

Single-file deploy copy of backend/main.py + backend/data_access.py +
analytics/calculations.py (identical endpoints and maths; keep in sync).
Data source: DATABASE_URL (Supabase Postgres) when set, else local SQLite.
"""
import os
import sqlite3
from datetime import date as dt_date
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "pharmatrack.db"
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()


def _query(sql):
    if DATABASE_URL:
        import psycopg2
        conn = psycopg2.connect(DATABASE_URL)
        try:
            return pd.read_sql_query(sql, conn)
        finally:
            conn.close()
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_inventory():
    df = _query("""
        SELECT i.date, i.sku_wh_key, i.warehouse_id, i.sku_id, i.supplier_id,
            i.opening_stock, i.receipts_qty, i.demand_qty, i.issued_qty,
            i.unfulfilled_qty, i.expired_writeoff_qty, i.closing_stock,
            i.on_order_qty, i.inventory_position, i.forecast_daily_demand_28d,
            i.expected_lead_time_days, i.safety_stock, i.reorder_point,
            i.eoq_qty, i.max_stock_level, i.stockout_flag, i.days_of_cover,
            i.stock_status, i.stock_value_inr, i.sales_value_inr, i.cogs_inr,
            i.latest_batch_no, i.latest_batch_expiry_date,
            i.days_to_expiry_latest_batch, i.recommended_action,
            s.product_name, s.category, s.dosage_form, s.storage_condition,
            s.shelf_life_months, s.unit_cost_inr, s.unit_price_inr, s.abc_class,
            w.warehouse_name, w.city, w.region, u.supplier_name
        FROM fact_inventory_daily AS i
        LEFT JOIN dim_sku AS s ON s.sku_id = i.sku_id
        LEFT JOIN dim_warehouse AS w ON w.warehouse_id = i.warehouse_id
        LEFT JOIN dim_supplier AS u ON u.supplier_id = i.supplier_id
        ORDER BY i.date, i.sku_wh_key
    """)
    df["date"] = pd.to_datetime(df["date"])
    df["latest_batch_expiry_date"] = pd.to_datetime(df["latest_batch_expiry_date"])
    return df


@lru_cache(maxsize=1)
def get_policy():
    return _query("SELECT * FROM dim_sku_warehouse")


@lru_cache(maxsize=1)
def get_suppliers():
    return _query("SELECT * FROM dim_supplier")


@lru_cache(maxsize=1)
def get_purchase_orders():
    df = _query("""
        SELECT p.*, u.supplier_name, s.product_name, s.category, w.warehouse_name
        FROM fact_purchase_orders AS p
        LEFT JOIN dim_supplier AS u ON u.supplier_id = p.supplier_id
        LEFT JOIN dim_sku AS s ON s.sku_id = p.sku_id
        LEFT JOIN dim_warehouse AS w ON w.warehouse_id = p.warehouse_id
    """)
    for col in ["order_date", "expected_delivery_date", "actual_delivery_date"]:
        df[col] = pd.to_datetime(df[col])
    return df


def apply_filters(df, warehouses, categories, suppliers, sku_ids, start, end):
    out = df
    if start is not None:
        out = out[out["date"] >= pd.Timestamp(start)]
    if end is not None:
        out = out[out["date"] <= pd.Timestamp(end)]
    if warehouses:
        out = out[out["warehouse_id"].isin(warehouses)]
    if categories:
        out = out[out["category"].isin(categories)]
    if suppliers:
        out = out[out["supplier_id"].isin(suppliers)]
    if sku_ids:
        out = out[out["sku_id"].isin(sku_ids)]
    return out


def get_period_and_snapshot(start=None, end=None, warehouses=None, categories=None,
                            suppliers=None, sku_ids=None):
    period = apply_filters(get_inventory(), warehouses, categories, suppliers, sku_ids, start, end)
    if period.empty:
        return period, period
    snapshot = period[period["date"] == period["date"].max()].copy()
    return period, snapshot


def get_meta():
    span = _query("SELECT MIN(date) AS date_min, MAX(date) AS date_max, "
                  "COUNT(DISTINCT sku_wh_key) AS sku_wh_lines FROM fact_inventory_daily").iloc[0]
    return {
        "date_min": span["date_min"],
        "date_max": span["date_max"],
        "snapshot_date": span["date_max"],
        "sku_wh_lines": int(span["sku_wh_lines"]),
        "warehouses": _query("SELECT warehouse_id FROM dim_warehouse ORDER BY 1")["warehouse_id"].tolist(),
        "categories": _query("SELECT DISTINCT category FROM dim_sku ORDER BY 1")["category"].tolist(),
        "suppliers": _query("SELECT supplier_id FROM dim_supplier ORDER BY 1")["supplier_id"].tolist(),
        "sku_count": int(_query("SELECT COUNT(*) AS n FROM dim_sku").iloc[0]["n"]),
    }


# --- calculations (same rules as analytics/calculations.py) ---

def dashboard_kpis(snapshot, period, near_expiry_days):
    daily_value = period.groupby("date")["stock_value_inr"].sum()
    avg_inventory_value = float(daily_value.mean()) if len(daily_value) else 0.0
    total_cogs = float(period["cogs_inr"].sum()) if "cogs_inr" in period else 0.0
    near = snapshot[snapshot["days_to_expiry_latest_batch"] <= near_expiry_days]
    return {
        "total_inventory_value": float(snapshot["stock_value_inr"].sum()),
        "n_medicines": int(snapshot["sku_id"].nunique()),
        "n_warehouses": int(snapshot["warehouse_id"].nunique()),
        "stockouts_snapshot": int((snapshot["stock_status"] == "Stockout").sum()),
        "stockout_records_period": int(period["stockout_flag"].sum()) if "stockout_flag" in period else 0,
        "near_expiry_value": float(near["stock_value_inr"].sum()),
        "turnover": (total_cogs / avg_inventory_value) if avg_inventory_value > 0 else np.nan,
    }


def add_expiry_buckets(snapshot, near_days, critical_days):
    out = snapshot.copy()
    d = out["days_to_expiry_latest_batch"]
    out["expiry_bucket"] = np.select([d <= 0, d <= critical_days, d <= near_days],
                                     ["Expired", "Critical", "Near expiry"], default="Safe")
    return out


def demand_summary(period, policy):
    g = period.groupby(["sku_wh_key", "warehouse_id", "sku_id", "product_name", "category"],
                       as_index=False).agg(
        avg_daily_demand=("demand_qty", "mean"),
        total_demand=("demand_qty", "sum"),
        total_issued=("issued_qty", "sum"),
        total_unfulfilled=("unfulfilled_qty", "sum"),
        demand_std=("demand_qty", "std"),
    )
    g["demand_cv"] = g["demand_std"] / g["avg_daily_demand"].replace(0, np.nan)
    q75, q25 = g["avg_daily_demand"].quantile(0.75), g["avg_daily_demand"].quantile(0.25)
    g["velocity_class"] = np.select([g["avg_daily_demand"] >= q75, g["avg_daily_demand"] <= q25],
                                    ["Fast-moving", "Slow-moving"], default="Moderate")
    g = g.merge(policy[["sku_wh_key", "abc_xyz_segment", "demand_cv_weekly", "recommended_strategy"]],
                on="sku_wh_key", how="left")
    return g.sort_values("total_demand", ascending=False)


def supplier_performance(po, supplier_dim):
    received = po[po["actual_delivery_date"].notna()].copy()
    rows = []
    for sid, grp in po.groupby("supplier_id"):
        rec = received[received["supplier_id"] == sid]
        rows.append({
            "supplier_id": sid,
            "total_pos": len(grp),
            "open_pos": int(grp["actual_delivery_date"].isna().sum()),
            "received_pos": len(rec),
            "on_time_pct": round(100 * (1 - rec["is_late"].mean()), 1) if len(rec) else np.nan,
            "delayed_pos": int(rec["is_late"].sum()) if len(rec) else 0,
            "avg_actual_lead_days": round(rec["actual_lead_time_days"].mean(), 1) if len(rec) else np.nan,
            "avg_delay_days": round(rec["delay_days"].mean(), 1) if len(rec) else np.nan,
            "avg_fill_rate_pct": round(100 * rec["fill_rate"].mean(), 1) if len(rec) else np.nan,
            "short_shipped_pos": int(rec["is_short_shipped"].sum()) if len(rec) else 0,
            "total_ordered_value_inr": float(grp["ordered_value_inr"].sum()),
        })
    perf = pd.DataFrame(rows).merge(supplier_dim, on="supplier_id", how="left")
    return perf.sort_values("on_time_pct")


def procurement_recommendations(snapshot):
    out = snapshot.copy()
    out["reorder_point_recalc"] = (out["forecast_daily_demand_28d"] * out["expected_lead_time_days"]
                                   + out["safety_stock"])
    below = out[out["inventory_position"] < out["reorder_point"]].copy()
    gap = below["reorder_point"] - below["inventory_position"]
    suggested = (below["eoq_qty"] + gap).clip(lower=0)
    headroom = (below["max_stock_level"] - below["inventory_position"]).clip(lower=0)
    below["suggested_qty"] = np.where(headroom > 0, np.minimum(suggested, headroom), suggested)
    below["estimated_cost_inr"] = below["suggested_qty"] * below["unit_cost_inr"]
    cols = ["sku_wh_key", "warehouse_id", "warehouse_name", "sku_id", "product_name", "category",
            "supplier_name", "closing_stock", "on_order_qty", "inventory_position", "safety_stock",
            "reorder_point", "reorder_point_recalc", "eoq_qty", "max_stock_level", "suggested_qty",
            "estimated_cost_inr", "forecast_daily_demand_28d", "expected_lead_time_days"]
    return below[cols].sort_values("estimated_cost_inr", ascending=False)


def build_alerts(snapshot, supplier_perf, near_days, critical_days, poor_on_time_pct):
    alerts = []
    date = snapshot["date"].max()

    def add(mask, atype, severity, metric_fn, action):
        for _, r in snapshot[mask].iterrows():
            alerts.append({
                "alert_id": f"{atype[:4].upper()}-{r['sku_wh_key']}",
                "alert_type": atype, "severity": severity,
                "entity": f"{r['product_name']} ({r['sku_id']})",
                "warehouse": r["warehouse_name"], "supplier": r["supplier_name"],
                "sku_wh_key": r["sku_wh_key"], "metric": metric_fn(r),
                "recommended_action": action, "alert_date": date,
            })

    add(snapshot["stock_status"] == "Stockout", "Stockout", "Critical",
        lambda r: f"Closing stock = {r['closing_stock']:,.0f} units",
        "Expedite PO / inter-warehouse transfer (never replenish from expired stock).")
    add(snapshot["stock_status"] == "Critical (below safety stock)", "Critical stock", "High",
        lambda r: f"Position {r['inventory_position']:,.0f} < safety stock {r['safety_stock']:,.0f}",
        "Raise replenishment order / expedite in-transit PO.")
    add(snapshot["stock_status"] == "Below reorder point", "Potential stockout", "Medium",
        lambda r: f"Position {r['inventory_position']:,.0f} < reorder point {r['reorder_point']:,.0f}; cover {r['days_of_cover']:.1f} days",
        "Review forecast & lead time; raise order before cover runs out.")
    add(snapshot["days_to_expiry_latest_batch"] <= 0, "Expired inventory", "Critical",
        lambda r: f"Latest batch {r['latest_batch_no']} expired {r['latest_batch_expiry_date'].date()}",
        "Quarantine expired stock - do NOT dispense. Record write-off.")
    add((snapshot["days_to_expiry_latest_batch"] > 0) & (snapshot["days_to_expiry_latest_batch"] <= critical_days),
        "Near-expiry (critical)", "High",
        lambda r: f"{r['days_to_expiry_latest_batch']:.0f} days to expiry (batch {r['latest_batch_no']})",
        "FEFO: prioritise this batch for use/redistribution before later-expiry stock.")
    add((snapshot["days_to_expiry_latest_batch"] > critical_days) & (snapshot["days_to_expiry_latest_batch"] <= near_days),
        "Near-expiry (watch)", "Medium",
        lambda r: f"{r['days_to_expiry_latest_batch']:.0f} days to expiry (batch {r['latest_batch_no']})",
        "Monitor; plan FEFO picking and possible transfer to higher-demand warehouse.")
    add(snapshot["stock_status"] == "Overstock", "Excess inventory", "Medium",
        lambda r: f"Cover {r['days_of_cover']:.1f} days > max-stock policy",
        "Pause ordering; consider transfer out / liquidation per source guidance.")
    for _, r in supplier_perf[supplier_perf["on_time_pct"] < poor_on_time_pct].iterrows():
        alerts.append({
            "alert_id": f"DELY-{r['supplier_id']}", "alert_type": "Supplier delivery delay",
            "severity": "High", "entity": f"{r['supplier_name']} ({r['supplier_id']})",
            "warehouse": "All", "supplier": r["supplier_name"], "sku_wh_key": "-",
            "metric": f"On-time {r['on_time_pct']}% over {r['received_pos']:.0f} received POs; avg delay {r['avg_delay_days']} days",
            "recommended_action": "Escalate with supplier; raise safety stock / dual-source review.",
            "alert_date": date,
        })
    return pd.DataFrame(alerts)


# --- http helpers + endpoints ---

def _parse_list(value):
    if not value:
        return None
    items = [v.strip() for v in value.split(",") if v.strip()]
    return items or None


def _records(df):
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
                val = None
            elif isinstance(val, np.integer):
                val = int(val)
            elif isinstance(val, np.floating):
                val = float(val)
            clean[key] = val
        records.append(clean)
    return records


def _clean_kpis(kpis):
    return {k: (None if isinstance(v, float) and pd.isna(v) else v) for k, v in kpis.items()}


def _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids):
    return get_period_and_snapshot(start=start, end=end, warehouses=_parse_list(warehouses),
                                   categories=_parse_list(categories), suppliers=_parse_list(suppliers),
                                   sku_ids=_parse_list(sku_ids))


app = FastAPI(
    title="PharmaTrack API", version="0.1.0",
    description="Pharmaceutical inventory intelligence (Phase 7: Supabase Postgres on Vercel). "
                "Synthetic demo dataset - read-only analytics calculations.",
)
# Browser web app (web/, Phase 8) calls this API cross-origin from
# *.vercel.app / *.streamlit.app - allow all origins (read-only API, no auth).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "name": "PharmaTrack API", "version": "0.1.0", "docs": "/docs",
        "endpoints": ["/health", "/api/meta", "/api/kpis", "/api/inventory/snapshot",
                      "/api/inventory", "/api/expiry", "/api/demand", "/api/suppliers",
                      "/api/procurement", "/api/alerts", "/api/purchase-orders",
                      "/api/dim/policy", "/api/dim/suppliers"],
    }


@app.get("/health")
def health():
    on_pg = bool(DATABASE_URL)
    return {"status": "ok", "database": "postgresql" if on_pg else "sqlite",
            "db_exists": True if on_pg else DB_PATH.exists()}


@app.get("/api/meta")
def meta():
    return get_meta()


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
    period, _ = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    page = period.iloc[offset:offset + limit]
    return {"total": int(len(period)), "limit": limit, "offset": offset, "records": _records(page)}


@app.get("/api/purchase-orders")
def purchase_orders(limit: int = Query(10000, ge=1, le=50000), offset: int = Query(0, ge=0)):
    df = get_purchase_orders()
    page = df.iloc[offset:offset + limit]
    return {"total": int(len(df)), "limit": limit, "offset": offset, "records": _records(page)}


@app.get("/api/dim/policy")
def dim_policy():
    df = get_policy()
    return {"rows": int(len(df)), "records": _records(df)}


@app.get("/api/dim/suppliers")
def dim_suppliers():
    df = get_suppliers()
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
        buckets.append({"bucket": name, "lines": int(len(part)),
                        "associated_value_inr": float(part["stock_value_inr"].sum())})
    return {"near_days": near_days, "critical_days": critical_days, "buckets": buckets}


@app.get("/api/demand")
def demand(start: dt_date | None = None, end: dt_date | None = None,
           warehouses: str | None = None, categories: str | None = None,
           suppliers: str | None = None, sku_ids: str | None = None):
    period, _ = _period_snapshot(start, end, warehouses, categories, suppliers, sku_ids)
    summary = demand_summary(period, get_policy())
    return {"rows": int(len(summary)), "records": _records(summary)}


@app.get("/api/suppliers")
def suppliers():
    perf = supplier_performance(get_purchase_orders(), get_suppliers())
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
    perf = supplier_performance(get_purchase_orders(), get_suppliers())
    result = build_alerts(snapshot, perf, near_days, critical_days, poor_on_time_pct)
    return {"rows": int(len(result)), "records": _records(result)}
