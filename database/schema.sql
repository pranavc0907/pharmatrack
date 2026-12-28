-- PharmaTrack SQLite schema (Phase 3)
-- One table per source CSV (data_dictionary.csv is documentation about the
-- CSVs, not data, so it is intentionally not loaded as a table).
-- Date columns are stored as TEXT 'YYYY-MM-DD' (ISO) — sorts correctly and
-- is the SQLite convention. Fact tables carry no PK in this first build:
-- they are a faithful copy of the CSVs; indexes speed up the joins/filters
-- the app performs most often.

CREATE TABLE dim_calendar (
    date TEXT PRIMARY KEY,
    year INTEGER,
    quarter TEXT,
    month INTEGER,
    month_name TEXT,
    week_of_year INTEGER,
    day_of_month INTEGER,
    day_of_week TEXT,
    day_of_week_num INTEGER,
    is_weekend INTEGER,
    is_month_end INTEGER,
    indian_season TEXT,
    festive_dip_flag INTEGER
);

CREATE TABLE dim_sku (
    sku_id TEXT PRIMARY KEY,
    product_name TEXT,
    category TEXT,
    dosage_form TEXT,
    storage_condition TEXT,
    shelf_life_months INTEGER,
    case_size INTEGER,
    moq_cases INTEGER,
    unit_cost_inr REAL,
    unit_price_inr REAL,
    markup_pct REAL,
    base_daily_demand_per_wh REAL,
    demand_volatility REAL,
    order_cost_inr REAL,
    supplier_id TEXT,
    abc_class TEXT
);

CREATE TABLE dim_sku_warehouse (
    sku_wh_key TEXT PRIMARY KEY,
    warehouse_id TEXT,
    sku_id TEXT,
    supplier_id TEXT,
    abc_class TEXT,
    xyz_class TEXT,
    abc_xyz_segment TEXT,
    demand_cv_weekly REAL,
    inventory_policy TEXT,
    review_period_days INTEGER,
    service_level_target REAL,
    recommended_strategy TEXT,
    base_daily_demand_units REAL,
    planned_lead_time_days INTEGER
);

CREATE TABLE dim_supplier (
    supplier_id TEXT PRIMARY KEY,
    supplier_name TEXT,
    planned_lead_time_mean_days REAL,
    lead_time_sd_days REAL,
    delivery_reliability REAL,
    cold_chain_capable INTEGER
);

CREATE TABLE dim_warehouse (
    warehouse_id TEXT PRIMARY KEY,
    warehouse_name TEXT,
    city TEXT,
    state TEXT,
    region TEXT,
    latitude REAL,
    longitude REAL,
    demand_size_factor REAL,
    extra_transit_days INTEGER,
    cold_chain_enabled INTEGER
);

CREATE TABLE fact_events (
    event_id TEXT,
    event_type TEXT,
    start_date TEXT,
    end_date TEXT,
    duration_days INTEGER,
    warehouse_id TEXT,
    category TEXT,
    sku_id TEXT,
    supplier_id TEXT,
    demand_multiplier REAL,
    planning_lead_time_multiplier REAL,
    actual_lead_time_multiplier REAL
);

CREATE TABLE fact_inventory_daily (
    record_id INTEGER,
    date TEXT,
    sku_wh_key TEXT,
    warehouse_id TEXT,
    sku_id TEXT,
    supplier_id TEXT,
    opening_stock INTEGER,
    receipts_qty INTEGER,
    received_po_number TEXT,
    po_qty_ordered_on_receipt INTEGER,
    receipt_lead_time_days REAL,
    demand_qty INTEGER,
    issued_qty INTEGER,
    unfulfilled_qty INTEGER,
    expired_writeoff_qty INTEGER,
    cold_chain_excursion_loss_qty INTEGER,
    closing_stock INTEGER,
    on_order_qty INTEGER,
    inventory_position INTEGER,
    inventory_position_at_review INTEGER,
    forecast_daily_demand_28d REAL,
    demand_std_28d REAL,
    expected_lead_time_days REAL,
    safety_stock INTEGER,
    reorder_point INTEGER,
    eoq_qty INTEGER,
    max_stock_level INTEGER,
    reorder_triggered INTEGER,
    po_number TEXT,
    order_qty INTEGER,
    order_value_inr REAL,
    ordering_cost_inr REAL,
    stockout_flag INTEGER,
    days_of_cover REAL,
    fill_rate_daily REAL,
    stock_status TEXT,
    stock_value_inr REAL,
    sales_value_inr REAL,
    cogs_inr REAL,
    lost_sales_value_inr REAL,
    writeoff_value_inr REAL,
    holding_cost_inr REAL,
    outbreak_flag INTEGER,
    tender_promo_flag INTEGER,
    supplier_disruption_flag INTEGER,
    latest_batch_no TEXT,
    latest_batch_expiry_date TEXT,
    days_to_expiry_latest_batch INTEGER,
    recommended_action TEXT
);

CREATE TABLE fact_purchase_orders (
    po_number TEXT,
    sku_wh_key TEXT,
    warehouse_id TEXT,
    sku_id TEXT,
    supplier_id TEXT,
    order_date TEXT,
    ordered_qty INTEGER,
    unit_cost_inr REAL,
    ordered_value_inr REAL,
    expected_lead_time_days REAL,
    expected_delivery_date TEXT,
    actual_lead_time_days REAL,
    actual_delivery_date TEXT,
    delay_days REAL,
    is_late INTEGER,
    received_qty INTEGER,
    received_value_inr REAL,
    short_shipped_qty INTEGER,
    fill_rate REAL,
    is_short_shipped INTEGER,
    supplier_disruption_at_order INTEGER,
    po_status TEXT
);

-- Indexes for the app's most common filters/joins
CREATE INDEX idx_inv_date        ON fact_inventory_daily (date);
CREATE INDEX idx_inv_sku_wh_key  ON fact_inventory_daily (sku_wh_key);
CREATE INDEX idx_inv_warehouse   ON fact_inventory_daily (warehouse_id);
CREATE INDEX idx_inv_sku         ON fact_inventory_daily (sku_id);
CREATE INDEX idx_inv_supplier    ON fact_inventory_daily (supplier_id);
CREATE INDEX idx_po_number       ON fact_purchase_orders (po_number);
CREATE INDEX idx_po_sku_wh_key   ON fact_purchase_orders (sku_wh_key);
CREATE INDEX idx_po_supplier     ON fact_purchase_orders (supplier_id);
CREATE INDEX idx_policy_sku      ON dim_sku_warehouse (sku_id);
CREATE INDEX idx_policy_wh       ON dim_sku_warehouse (warehouse_id);
