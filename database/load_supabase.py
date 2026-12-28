"""
Load the PharmaTrack CSVs into Supabase PostgreSQL (Phase 7).

Mirrors database/build_database.py (which builds the local SQLite copy):
reads the read-only CSVs in data/raw/ and bulk-inserts them into the
PostgreSQL tables created by the `create_pharmatrack_tables` migration.
Re-running is safe: each table is truncated first.

Configuration (environment variables — never hard-code secrets):
    SUPABASE_PROJECT_REF   e.g. xefaewgxdyfiuzdkynel   (required)
    SUPABASE_DB_PASS       the project's database password (required)
    SUPABASE_DB_HOST       default: db.<ref>.supabase.co
    SUPABASE_DB_USER       default: postgres
    SUPABASE_DB_NAME       default: postgres

Run:
    SUPABASE_PROJECT_REF=... SUPABASE_DB_PASS=... python database/load_supabase.py
"""
import csv
import io
import os
from datetime import datetime, date as dt_date
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

TABLE_FILES = [
    ("dim_calendar", "dim_calendar.csv", 731),
    ("dim_sku", "dim_sku.csv", 60),
    ("dim_sku_warehouse", "dim_sku_warehouse.csv", 300),
    ("dim_supplier", "dim_supplier.csv", 8),
    ("dim_warehouse", "dim_warehouse.csv", 5),
    ("fact_events", "fact_events.csv", 60),
    ("fact_inventory_daily", "fact_inventory_daily.csv", 219_300),
    ("fact_purchase_orders", "fact_purchase_orders.csv", 7_612),
]

DATE_COLS = {"date", "start_date", "end_date", "latest_batch_expiry_date",
             "order_date", "expected_delivery_date", "actual_delivery_date"}
INT_COLS = {
    "year", "month", "week_of_year", "day_of_month", "day_of_week_num", "is_weekend",
    "is_month_end", "shelf_life_months", "case_size", "moq_cases", "review_period_days",
    "planned_lead_time_days", "extra_transit_days", "duration_days", "record_id",
    "opening_stock", "receipts_qty", "po_qty_ordered_on_receipt", "demand_qty",
    "issued_qty", "unfulfilled_qty", "expired_writeoff_qty",
    "cold_chain_excursion_loss_qty", "closing_stock", "on_order_qty",
    "inventory_position", "inventory_position_at_review", "safety_stock",
    "reorder_point", "eoq_qty", "max_stock_level", "reorder_triggered",
    "stockout_flag", "days_to_expiry_latest_batch", "outbreak_flag",
    "tender_promo_flag", "supplier_disruption_flag", "ordered_qty",
    "received_qty", "short_shipped_qty", "is_late", "is_short_shipped",
    "supplier_disruption_at_order", "cold_chain_capable", "cold_chain_enabled",
}
REAL_COLS = {
    "unit_cost_inr", "unit_price_inr", "markup_pct", "base_daily_demand_per_wh",
    "demand_volatility", "order_cost_inr", "demand_cv_weekly", "service_level_target",
    "base_daily_demand_units", "planned_lead_time_mean_days", "lead_time_sd_days",
    "delivery_reliability", "latitude", "longitude", "demand_size_factor",
    "demand_multiplier", "planning_lead_time_multiplier", "actual_lead_time_multiplier",
    "receipt_lead_time_days", "forecast_daily_demand_28d", "demand_std_28d",
    "expected_lead_time_days", "order_value_inr", "ordering_cost_inr",
    "days_of_cover", "fill_rate_daily", "stock_value_inr", "sales_value_inr",
    "cogs_inr", "lost_sales_value_inr", "writeoff_value_inr", "holding_cost_inr",
    "ordered_value_inr", "actual_lead_time_days", "delay_days",
    "received_value_inr", "fill_rate",
}
TRUE_VALUES = {"True", "TRUE", "true", "Yes", "YES", "yes"}
FALSE_VALUES = {"False", "FALSE", "false", "No", "NO", "no"}


def convert(col: str, value):
    """CSV string -> typed Python value ('' -> None, dates -> date, etc.)."""
    if value is None or value == "":
        return None
    if col in DATE_COLS:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    if col in INT_COLS:
        if value in TRUE_VALUES:
            return 1
        if value in FALSE_VALUES:
            return 0
        try:
            return int(value)
        except ValueError:
            return int(float(value))
    if col in REAL_COLS:
        return float(value)
    return value


def main() -> None:
    ref = os.environ["SUPABASE_PROJECT_REF"]
    host = os.environ.get("SUPABASE_DB_HOST", f"db.{ref}.supabase.co")
    port = int(os.environ.get("SUPABASE_DB_PORT", "5432"))
    user = os.environ.get("SUPABASE_DB_USER", "postgres")
    if "pooler" in host and "." not in user:
        user = f"{user}.{ref}"  # pooler usernames are postgres.<project-ref>
    conn = psycopg2.connect(
        host=host, port=port,
        dbname=os.environ.get("SUPABASE_DB_NAME", "postgres"),
        user=user,
        password=os.environ["SUPABASE_DB_PASS"],
        sslmode="require",
    )
    cur = conn.cursor()
    print(f"Connected to PostgreSQL at {host}", flush=True)

    for table, csv_name, expected in TABLE_FILES:
        cur.execute(f"TRUNCATE {table}")
        buf = io.StringIO()
        writer = csv.writer(buf)
        skipped = 0
        with open(RAW / csv_name, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            cols = reader.fieldnames
            for raw in reader:
                if None in raw or any(raw[c] is None for c in cols):
                    skipped += 1  # malformed source line (same ones pandas skipped)
                    continue
                writer.writerow([
                    "" if (v := convert(c, raw[c])) is None
                    else v.isoformat() if isinstance(v, dt_date) else v
                    for c in cols
                ])
        buf.seek(0)
        # COPY streams the whole table in ONE statement — far faster than
        # row-by-row INSERTs over a high-latency connection.
        cur.copy_expert(f"COPY {table} ({','.join(cols)}) FROM STDIN WITH (FORMAT csv)", buf)
        conn.commit()
        count = cur.execute(f"SELECT COUNT(*) FROM {table}") or cur.fetchone()[0]
        status = "OK" if count == expected else "COUNT MISMATCH"
        print(f"[{status}] {table:<22} {count:>8,} rows (expected {expected:,}, "
              f"skipped malformed: {skipped})", flush=True)

    cur.execute(
        """
        SELECT MAX(date), SUM(stock_value_inr), COUNT(*)
        FROM fact_inventory_daily
        WHERE date = (SELECT MAX(date) FROM fact_inventory_daily)
        """
    )
snap_date, snap_value, snap_lines = cur.fetchone()
    print(f"\nSnapshot check: {snap_lines} lines on {snap_date} worth ₹{snap_value:,.2f}")
    print("Audit figure:   300 lines on 2025-12-31 worth ₹39,082,452.53")
    conn.close()


if __name__ == "__main__":
    main()
