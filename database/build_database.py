"""
Build the PharmaTrack SQLite database from the raw CSVs (Phase 3, step 1).

Objective: create data/pharmatrack.db with one table per source CSV so later
phases (loader switch, then FastAPI) can query indexed tables instead of
scanning CSV files. The raw CSVs are READ-ONLY input — this script never
modifies them, and the .db file can be rebuilt anytime by re-running it.

Run from the project root:
    python database/build_database.py

Expected output: one [OK] line per table with row counts
(inventory 219,300; purchase orders 7,612; skus 60; suppliers 8;
warehouses 5; sku-warehouse policies 300; calendar 731; events 60),
then a snapshot-value sanity check vs the known audit figure.
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]                 # pharmatrack/
RAW = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "pharmatrack.db"
SCHEMA_PATH = ROOT / "database" / "schema.sql"

# table name -> source CSV, dimensions first (so foreign keys always exist
# before the fact tables that reference them)
TABLE_FILES = [
    ("dim_calendar", "dim_calendar.csv"),
    ("dim_sku", "dim_sku.csv"),
    ("dim_sku_warehouse", "dim_sku_warehouse.csv"),
    ("dim_supplier", "dim_supplier.csv"),
    ("dim_warehouse", "dim_warehouse.csv"),
    ("fact_events", "fact_events.csv"),
    ("fact_inventory_daily", "fact_inventory_daily.csv"),
    ("fact_purchase_orders", "fact_purchase_orders.csv"),
]

# columns to normalise to ISO 'YYYY-MM-DD' text (SQLite has no date type)
DATE_COLS = {
    "dim_calendar": ["date"],
    "fact_events": ["start_date", "end_date"],
    "fact_inventory_daily": ["date", "latest_batch_expiry_date"],
    "fact_purchase_orders": ["order_date", "expected_delivery_date", "actual_delivery_date"],
}

CHUNK_SIZE = 50_000  # inventory file is 55 MB — load it in pieces, not all at once


def normalise_dates(df: pd.DataFrame, table: str) -> pd.DataFrame:
    """Parse date columns and write them back as 'YYYY-MM-DD' text (None if empty)."""
    for col in DATE_COLS.get(table, []):
        parsed = pd.to_datetime(df[col], errors="coerce")
        df[col] = parsed.dt.strftime("%Y-%m-%d").where(parsed.notna(), None)
    return df


def load_table(conn: sqlite3.Connection, table: str, csv_name: str) -> int:
    """Copy one CSV into its table; returns the number of rows loaded."""
    path = RAW / csv_name
    total = 0
    # on_bad_lines='skip': the audit found a few malformed lines in the source;
    # skipping them still yields the verified 219,300 clean inventory rows.
    reader = pd.read_csv(
        path,
        chunksize=CHUNK_SIZE,
        parse_dates=DATE_COLS.get(table, []),
        on_bad_lines="skip",
    )
    for chunk in reader:
        chunk = normalise_dates(chunk, table)
        chunk.to_sql(table, conn, if_exists="append", index=False)
        total += len(chunk)
    return total


def main() -> None:
    # Rebuild from scratch every run: delete any previous database file.
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    # Bulk-load speed settings: this database is rebuilt from CSVs anytime,
    # so crash-safety journaling during the load is unnecessary overhead.
    conn.execute("PRAGMA journal_mode=OFF")
    conn.execute("PRAGMA synchronous=OFF")

    # Create tables first, indexes AFTER loading (maintaining indexes on
    # every inserted row is far slower — a standard bulk-load trick).
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    tables_sql, _, indexes_sql = schema_sql.partition(
        "-- Indexes for the app's most common filters/joins")
    conn.executescript(tables_sql)

    for table, csv_name in TABLE_FILES:
        rows = load_table(conn, table, csv_name)
        print(f"[OK] {table:<22} {rows:>8,} rows from {csv_name}", flush=True)

    conn.executescript(indexes_sql)
    print("[OK] indexes created")

    # Sanity check against the Phase-1 audit: inventory value on snapshot day.
    value, snap_date, n = conn.execute(
        """
        SELECT SUM(stock_value_inr), MAX(date), COUNT(*)
        FROM fact_inventory_daily
        WHERE date = (SELECT MAX(date) FROM fact_inventory_daily)
        """
    ).fetchone()
    print(f"\nSnapshot check: {n} lines on {snap_date} worth ₹{value:,.2f}")
    print("Audit figure:   300 lines on 2025-12-31 worth ₹39,082,452.53")

    conn.close()
    print(f"\nDatabase written to {DB_PATH} ({DB_PATH.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
