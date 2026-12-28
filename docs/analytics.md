# Analytics Methodology & Business Logic

All calculations live in [`analytics/calculations.py`](../analytics/calculations.py)
— six pure pandas functions shared by the Streamlit edition and the
FastAPI service. No machine learning is used anywhere; every rule below
is deterministic and traceable to source columns. Thresholds
(near-expiry window, critical window, poor on-time %) are user-tunable
in Settings and passed as API parameters.

**Vocabulary.** *Snapshot* = latest available date under the current
filters (2025-12-31 unfiltered). *Period* = the user-selected date
range over `fact_inventory_daily`.

## 1. Executive KPIs — `dashboard_kpis(snapshot, period, near_expiry_days)`

| Metric | Formula | Inputs |
|---|---|---|
| Total inventory value | `Σ stock_value_inr` at snapshot | snapshot |
| Medicines / warehouses | distinct `sku_id` / `warehouse_id` at snapshot | snapshot |
| Stockouts (snapshot) | count of rows with `stock_status = 'Stockout'` | snapshot |
| Stockout records (period) | `Σ stockout_flag` | period |
| Near-expiry value | `Σ stock_value_inr` where `days_to_expiry_latest_batch ≤ near_expiry_days` (default 180) | snapshot |
| Inventory turnover | `Σ cogs_inr (period) ÷ mean daily total stock value (period)` | period |

Unfiltered reference values: ₹3,90,82,453 total · ₹11,05,083 near-expiry
(2 lines) · turnover 28.96× · 2,998 period stockout records, 0 at snapshot.

*Interpretation/limit:* near-expiry "value" is the **associated
SKU-warehouse stock value** — the source has no per-batch quantities, so
this is exposure associated with expiring latest batches, not the value
of the expiring units themselves.

## 2. Expiry buckets — `add_expiry_buckets(snapshot, near_days, critical_days)`

Latest batch per SKU-warehouse, bucketed by `days_to_expiry_latest_batch`:

| Bucket | Rule (defaults) |
|---|---|
| Expired | `days ≤ 0` |
| Critical | `0 < days ≤ critical_days` (30) |
| Near expiry | `critical < days ≤ near_days` (180) |
| Safe | otherwise |

Current snapshot distribution: Safe 298 · Near expiry 2 · Critical 0 ·
Expired 0 (of 300 SKU-warehouse lines). `/api/expiry` returns line
counts and associated values per bucket, in that severity order.

## 3. Demand summary — `demand_summary(period, policy)`

Per SKU-warehouse over the period: average daily demand, total demand,
total issued, total unfulfilled, demand standard deviation, and
`demand_cv = std ÷ mean`. Velocity classes are percentile-based and
computed on the filtered set itself (documented rule, not ML):

- avg daily demand ≥ 75th percentile → **Fast-moving**
- ≤ 25th percentile → **Slow-moving**
- otherwise → **Moderate**

ABC-XYZ segment, weekly CV and recommended strategy are merged from
`dim_sku_warehouse` (source-provided policy, not derived here).
Unfiltered totals: 8,11,70,785 units demanded in the period.

## 4. Supplier performance — `supplier_performance(po, supplier_dim)`

Per supplier over all purchase orders:

| Metric | Formula |
|---|---|
| On-time % | `100 × (1 − mean(is_late))` over **received** POs only (open POs excluded) |
| Avg actual lead time | mean `actual_lead_time_days` (received) |
| Avg delay | mean `delay_days` (received) |
| Fill rate | `100 × mean(fill_rate)` (received) |
| Short-shipped / delayed / open counts | flag counts / missing `actual_delivery_date` |
| Ordered value | `Σ ordered_value_inr` (all POs) |

All 8 suppliers currently score below the 80% on-time threshold
(range 52.5%–69.3%) — the scorecard makes this visible rather than
implying a compliant supplier exists. Results sort worst-first.

## 5. Procurement recommendations — `procurement_recommendations(snapshot)`

Rule-based, fully transparent; **no purchase order is ever placed**:

```
reorder_point_recalc = forecast_daily_demand_28d × expected_lead_time_days + safety_stock
candidates           = inventory_position < reorder_point        (source policy column)
gap                  = reorder_point − inventory_position
suggested_qty        = max(eoq_qty + gap, 0)
                       capped at (max_stock_level − inventory_position) when that headroom > 0
estimated_cost_inr   = suggested_qty × unit_cost_inr
```

Only below-reorder-point lines are recommended, sorted by estimated
cost descending. Default snapshot result: 2 lines, ₹1,13,156.89.

*Limit:* inputs are the dataset's own forecast/policy columns; the
recalc column lets reviewers see where source policy and a recomputed
point disagree.

## 6. Alerts — `build_alerts(snapshot, supplier_perf, near_days, critical_days, poor_on_time_pct)`

Deterministic rules over the snapshot plus supplier scorecards.
Severity order: **Critical > High > Medium** (supplier-delay alerts are
emitted per supplier).

| Alert | Trigger | Severity |
|---|---|---|
| Stockout | `stock_status = 'Stockout'` | Critical |
| Expired inventory | `days_to_expiry_latest_batch ≤ 0` | Critical |
| Critical stock | `stock_status = 'Critical (below safety stock)'` | High |
| Near-expiry (critical) | `0 < days ≤ critical_days` | High |
| Supplier delivery delay | supplier on-time % < threshold (default 80%) | High |
| Potential stockout | `stock_status = 'Below reorder point'` | Medium |
| Near-expiry (watch) | `critical < days ≤ near_days` | Medium |
| Excess inventory | `stock_status = 'Overstock'` | Medium |

Each alert carries the triggering metric and a recommended action
(e.g. "FEFO: prioritise this batch…", "Quarantine expired stock — do
NOT dispense"). Default snapshot: 118 alerts, 26 priority (Critical/High).

## Limitations of the analytics

- No batch-level quantities → expiry exposure is associated-value, not
  batch FEFO quantities (see §1).
- Velocity classes are relative percentiles of the *current filter set*;
  they are not clinical or ABC classifications.
- Forecasts, safety stock, reorder points and EOQ are source columns
  from the synthetic dataset, recomputed only where stated (§5).
- Supplier scorecards use all POs regardless of the period filter
  (documented v1 behaviour in `/api/suppliers`).
