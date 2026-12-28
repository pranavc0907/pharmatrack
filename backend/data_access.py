"""
Backend data-access layer (Phase 4).

Reads the SQLite database built in Phase 3 (data/pharmatrack.db) and hands
plain pandas DataFrames to analytics/calculations.py — the exact same maths
the Streamlit app uses, now served over HTTP. Deliberately free of Streamlit
imports (a backend should not depend on the frontend framework), so results
are cached with functools.lru_cache instead of st.cache_data.

The queries mirror frontend/data_loader.py (proven cell-for-cell identical
to the old CSV loader in Phase 3, Step 2). When the database moves to
PostgreSQL/Supabase later, only this file's connection/queries change.
"""
import os
import sqlite3
from functools import lru_cache
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]          # pharmatrack/
DB_PATH = ROOT / "data" / "pharmatrack.db"
# When DATABASE_URL is set (Supabase pooler in production), queries run
# against PostgreSQL; otherwise the local SQLite file is used. The SQL
# in this module is portable between the two engines.
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()


def _query(sql: str) -> pd.DataFrame:
    """Run one read-only SQL query; return a DataFrame."""
    if DATABASE_URL:
        import psycopg2  # lazy import: SQLite-only runs don't need the driver

        conn = psycopg2.connect(DATABASE_URL)
        try:
            return pd.read_sql_query(sql, conn)
        finally:
            conn.close()
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}\n"
            "Build it first by running:  python database/build_database.py"
        )
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_inventory() -> pd.DataFrame:
    """Daily inventory joined to SKU / warehouse / supplier names."""
    df = _query(
        """
        SELECT
            i.date, i.sku_wh_key, i.warehouse_id, i.sku_id, i.supplier_id,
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
            w.warehouse_name, w.city, w.region,
            u.supplier_name
        FROM fact_inventory_daily AS i
        LEFT JOIN dim_sku AS s       ON s.sku_id = i.sku_id
        LEFT JOIN dim_warehouse AS w ON w.warehouse_id = i.warehouse_id
        LEFT JOIN dim_supplier AS u  ON u.supplier_id = i.supplier_id
        ORDER BY i.date, i.sku_wh_key
        """
    )
    df["date"] = pd.to_datetime(df["date"])
    df["latest_batch_expiry_date"] = pd.to_datetime(df["latest_batch_expiry_date"])
    return df


@lru_cache(maxsize=1)
def get_policy() -> pd.DataFrame:
    return _query("SELECT * FROM dim_sku_warehouse")


@lru_cache(maxsize=1)
def get_suppliers() -> pd.DataFrame:
    return _query("SELECT * FROM dim_supplier")


@lru_cache(maxsize=1)
def get_purchase_orders() -> pd.DataFrame:
    df = _query(
        """
        SELECT p.*, u.supplier_name, s.product_name, s.category, w.warehouse_name
        FROM fact_purchase_orders AS p
        LEFT JOIN dim_supplier AS u   ON u.supplier_id = p.supplier_id
        LEFT JOIN dim_sku AS s        ON s.sku_id = p.sku_id
        LEFT JOIN dim_warehouse AS w  ON w.warehouse_id = p.warehouse_id
        """
    )
    for col in ["order_date", "expected_delivery_date", "actual_delivery_date"]:
        df[col] = pd.to_datetime(df[col])
    return df


def apply_filters(df, warehouses, categories, suppliers, sku_ids, start, end):
    """Same filtering rules as the frontend loader (lists may be None = no filter)."""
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
    """Filtered period frame + its latest-date snapshot (the app's 'current' view)."""
    period = apply_filters(get_inventory(), warehouses, categories, suppliers,
                           sku_ids, start, end)
    if period.empty:
        return period, period
    snapshot = period[period["date"] == period["date"].max()].copy()
    return period, snapshot


def get_meta() -> dict:
    """Dataset coverage + filter option lists for API clients."""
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
