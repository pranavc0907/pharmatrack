"""
PharmaTrack analytics — pure pandas calculations (no Streamlit, no DB).

Keeping these functions framework-free is deliberate: the same code will be
called by FastAPI endpoints in Phase 4 without rewriting the maths.
Every rule here is documented so a student can trace UI numbers back to source columns.
"""
import numpy as np
import pandas as pd


def dashboard_kpis(snapshot: pd.DataFrame, period: pd.DataFrame, near_expiry_days: int) -> dict:
    """Headline KPIs. 'Snapshot' = latest available date; 'period' = user date range."""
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
        # Associated SKU-warehouse stock value (NOT batch value — source has no batch qty).
        "near_expiry_value": float(near["stock_value_inr"].sum()),
        "turnover": (total_cogs / avg_inventory_value) if avg_inventory_value > 0 else np.nan,
    }


def add_expiry_buckets(snapshot: pd.DataFrame, near_days: int, critical_days: int) -> pd.DataFrame:
    """Bucket the LATEST batch per SKU-warehouse by days to expiry. Expiry-aware only."""
    out = snapshot.copy()
    d = out["days_to_expiry_latest_batch"]
    out["expiry_bucket"] = np.select(
        [d <= 0, d <= critical_days, d <= near_days],
        ["Expired", "Critical", "Near expiry"],
        default="Safe",
    )
    return out


def demand_summary(period: pd.DataFrame, policy: pd.DataFrame) -> pd.DataFrame:
    """Per SKU-warehouse demand over the selected period + transparent velocity classes.

    Velocity rule (documented, percentile-based): avg daily demand >= 75th pct =
    Fast-moving; <= 25th pct = Slow-moving; otherwise Moderate. ABC-XYZ comes from source dims.
    """
    g = period.groupby(["sku_wh_key", "warehouse_id", "sku_id", "product_name", "category"], as_index=False).agg(
        avg_daily_demand=("demand_qty", "mean"),
        total_demand=("demand_qty", "sum"),
        total_issued=("issued_qty", "sum"),
        total_unfulfilled=("unfulfilled_qty", "sum"),
        demand_std=("demand_qty", "std"),
    )
    g["demand_cv"] = g["demand_std"] / g["avg_daily_demand"].replace(0, np.nan)
    q75, q25 = g["avg_daily_demand"].quantile(0.75), g["avg_daily_demand"].quantile(0.25)
    g["velocity_class"] = np.select(
        [g["avg_daily_demand"] >= q75, g["avg_daily_demand"] <= q25],
        ["Fast-moving", "Slow-moving"], default="Moderate")
    g = g.merge(policy[["sku_wh_key", "abc_xyz_segment", "demand_cv_weekly", "recommended_strategy"]],
                on="sku_wh_key", how="left")
    return g.sort_values("total_demand", ascending=False)


def supplier_performance(po: pd.DataFrame, supplier_dim: pd.DataFrame) -> pd.DataFrame:
    """Supplier KPIs from purchase orders. On-time % uses RECEIVED POs only (open POs excluded)."""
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


def procurement_recommendations(snapshot: pd.DataFrame) -> pd.DataFrame:
    """Rule-based reorder suggestions, fully transparent.

    reorder_point_recalc = forecast_daily_demand_28d × expected_lead_time_days + safety_stock
    suggested_qty = eoq_qty + (reorder_point − inventory_position), floored at 0,
                    capped so inventory_position + suggested ≤ max_stock_level (when that headroom > 0).
    Only rows below reorder point (inventory_position basis) are recommended. No real PO is placed.
    """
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


def build_alerts(snapshot: pd.DataFrame, supplier_perf: pd.DataFrame,
                 near_days: int, critical_days: int, poor_on_time_pct: float) -> pd.DataFrame:
    """Rule-based alerts from the snapshot + supplier KPIs. Severity: Critical > High > Medium > Info."""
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
        "Quarantine expired stock — do NOT dispense. Record write-off.")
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
            "warehouse": "All", "supplier": r["supplier_name"], "sku_wh_key": "—",
            "metric": f"On-time {r['on_time_pct']}% over {r['received_pos']:.0f} received POs; avg delay {r['avg_delay_days']} days",
            "recommended_action": "Escalate with supplier; raise safety stock / dual-source review.",
            "alert_date": date,
        })
    return pd.DataFrame(alerts)
