"""
Data-loading layer for the Streamlit frontend (Phase 6: API-integrated).

Primary source: the FastAPI backend (backend/main.py) over HTTP.
Fallback: direct read-only SQLite queries against data/pharmatrack.db
(Phase 3) — used automatically if the API is unreachable, or forced by
setting the environment variable PHARMATRACK_DATA_SOURCE=db.

    PHARMATRACK_DATA_SOURCE=api   (default)  frontend -> FastAPI -> SQLite
    PHARMATRACK_DATA_SOURCE=db               frontend -> SQLite directly
    PHARMATRACK_API_URL=http://127.0.0.1:8000  (override API base URL)

Whichever path serves the data, the returned DataFrames are identical
(verified cell-for-cell in Phase 3 Step 2 and Phase 6), so the app and
analytics/calculations.py never need to know which source answered.
"""
import os
import sqlite3
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]          # pharmatrack/
DB_PATH = ROOT / "data" / "pharmatrack.db"

def _config(name, default):
    """Config lookup: environment variable first, then Streamlit secrets.

    Streamlit Community Cloud injects config via st.secrets (Advanced
    settings -> Secrets), not environment variables, so the secrets
    fallback is what makes the deployed app work. Locally, plain env
    vars (or the defaults) behave exactly as before.
    """
    value = os.environ.get(name)
    if not value:
        try:
            value = st.secrets.get(name)  # type: ignore[attr-defined]
        except Exception:
            value = None
        if not value:
            try:
                value = st.secrets[name]
            except Exception:
                value = None
    return str(value) if value else default


DATA_SOURCE = _config("PHARMATRACK_DATA_SOURCE", "api").strip().lower()
API_BASE = _config("PHARMATRACK_API_URL", "http://127.0.0.1:8000").rstrip("/")

INV_COLS = [
    "date", "sku_wh_key", "warehouse_id", "sku_id", "supplier_id",
    "opening_stock", "receipts_qty", "demand_qty", "issued_qty", "unfulfilled_qty",
    "expired_writeoff_qty", "closing_stock", "on_order_qty", "inventory_position",
    "forecast_daily_demand_28d", "expected_lead_time_days", "safety_stock",
    "reorder_point", "eoq_qty", "max_stock_level", "stockout_flag", "days_of_cover",
    "stock_status", "stock_value_inr", "sales_value_inr", "cogs_inr",
    "latest_batch_no", "latest_batch_expiry_date", "days_to_expiry_latest_batch",
    "recommended_action",
]


# ---------------------------------------------------------------------------
# API access (httpx)
# ---------------------------------------------------------------------------
def _api_get(path: str, params: dict | None = None) -> dict:
    resp = httpx.get(f"{API_BASE}{path}", params=params, timeout=180)
    resp.raise_for_status()
    return resp.json()


def _api_frame(path: str, page_size: int = 20000) -> pd.DataFrame:
    """Fetch every page of a {total, records} envelope endpoint, page by page.

    Converting each page to a DataFrame immediately (instead of collecting
    all 219k record dicts first) keeps peak memory close to the final frame.
    """
    frames, offset = [], 0
    while True:
        payload = _api_get(path, {"limit": page_size, "offset": offset})
        batch = payload.get("records", [])
        if not batch:
            break
        frames.append(pd.DataFrame.from_records(batch))
        offset += len(batch)
        if offset >= payload.get("total", 0):
            break
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def _via_api(fetch) -> pd.DataFrame | None:
    """Run an API fetch; on any failure, log and return None (-> DB fallback)."""
    try:
        return fetch()
    except Exception as exc:  # API down, timeout, bad payload...
        print(f"[data_loader] API unavailable ({exc}); falling back to SQLite database.")
        return None


# ---------------------------------------------------------------------------
# Direct SQLite access (fallback; Phase-3 queries, opened read-only)
# ---------------------------------------------------------------------------
def _query(sql: str) -> pd.DataFrame:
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


def _load_inventory_db() -> pd.DataFrame:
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


def _load_purchase_orders_db() -> pd.DataFrame:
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


# ---------------------------------------------------------------------------
# Public loader functions (signatures unchanged since v1 — app.py untouched)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading PharmaTrack data…")
def load_inventory() -> pd.DataFrame:
    if DATA_SOURCE == "api":
        def fetch():
            df = _api_frame("/api/inventory")
            if df.empty or "date" not in df.columns:
                raise ValueError("empty inventory payload from API")
            df["date"] = pd.to_datetime(df["date"])
            df["latest_batch_expiry_date"] = pd.to_datetime(df["latest_batch_expiry_date"])
            return df
        df = _via_api(fetch)
        if df is not None:
            return df
    return _load_inventory_db()


@st.cache_data(show_spinner=False)
def load_policy() -> pd.DataFrame:
    if DATA_SOURCE == "api":
        df = _via_api(lambda: pd.DataFrame.from_records(_api_get("/api/dim/policy")["records"]))
        if df is not None and not df.empty:
            return df
    return _query("SELECT * FROM dim_sku_warehouse")


@st.cache_data(show_spinner=False)
def load_suppliers() -> pd.DataFrame:
    if DATA_SOURCE == "api":
        df = _via_api(lambda: pd.DataFrame.from_records(_api_get("/api/dim/suppliers")["records"]))
        if df is not None and not df.empty:
            return df
    return _query("SELECT * FROM dim_supplier")


@st.cache_data(show_spinner=False)
def load_purchase_orders() -> pd.DataFrame:
    if DATA_SOURCE == "api":
        def fetch():
            df = _api_frame("/api/purchase-orders", page_size=10000)
            if df.empty or "po_number" not in df.columns:
                raise ValueError("empty purchase-order payload from API")
            for col in ["order_date", "expected_delivery_date", "actual_delivery_date"]:
                df[col] = pd.to_datetime(df[col])
            return df
        df = _via_api(fetch)
        if df is not None:
            return df
    return _load_purchase_orders_db()


def apply_filters(df: pd.DataFrame, warehouses, categories, suppliers, sku_ids, start, end) -> pd.DataFrame:
    out = df[(df["date"] >= start) & (df["date"] <= end)]
    if warehouses: out = out[out["warehouse_id"].isin(warehouses)]
    if categories: out = out[out["category"].isin(categories)]
    if suppliers:  out = out[out["supplier_id"].isin(suppliers)]
    if sku_ids:    out = out[out["sku_id"].isin(sku_ids)]
    return out


def snapshot_as_of(period_df: pd.DataFrame) -> pd.DataFrame:
    """Latest available date inside the filtered period — the 'current' view for KPIs/tables."""
    if period_df.empty:
        return period_df
    return period_df[period_df["date"] == period_df["date"].max()].copy()
