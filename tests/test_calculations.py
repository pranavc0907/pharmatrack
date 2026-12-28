"""Tiny formula tests — run: python -m pytest tests/ -q  (or python tests/test_calculations.py)"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analytics.calculations import procurement_recommendations, add_expiry_buckets


def _snap():
    return pd.DataFrame([{
        "sku_wh_key": "WH-MUM-SKU0001", "warehouse_id": "WH-MUM", "warehouse_name": "Mumbai DC",
        "sku_id": "SKU0001", "product_name": "Paracetamol 500mg", "category": "Analgesics",
        "supplier_name": "Zenith", "closing_stock": 100, "on_order_qty": 0,
        "inventory_position": 100, "safety_stock": 200, "reorder_point": 700,
        "forecast_daily_demand_28d": 100, "expected_lead_time_days": 5, "eoq_qty": 500,
        "max_stock_level": 5000, "unit_cost_inr": 10, "days_to_expiry_latest_batch": 10,
    }])


def test_reorder_point_and_suggested_qty():
    rec = procurement_recommendations(_snap())
    assert len(rec) == 1
    # recalculated reorder point: 100*5 + 200 = 700 (matches spec example)
    assert rec.iloc[0]["reorder_point_recalc"] == 700
    # suggested = EOQ + gap = 500 + (700-100) = 1100; cost = 1100*10
    assert rec.iloc[0]["suggested_qty"] == 1100
    assert rec.iloc[0]["estimated_cost_inr"] == 11000


def test_expiry_buckets():
    out = add_expiry_buckets(_snap(), near_days=180, critical_days=30)
    assert out.iloc[0]["expiry_bucket"] == "Critical"


if __name__ == "__main__":
    test_reorder_point_and_suggested_qty(); test_expiry_buckets(); print("PASS")
