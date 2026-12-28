# PharmaTrack — Frontend Polish (v1 → v2) Changelog

*Objective: make the prototype look and feel like a professional SaaS product
without changing any calculation or touching source data.*

## What changed

### Design system
- `.streamlit/config.toml` — theme: teal primary (`#0F766E`), slate text, light sidebar background.
- Inline CSS in `app.py` — KPI cards (white, rounded, subtle border/shadow), rounded tables/buttons.
- `frontend/ui_helpers.py` (new) — one home for colours, Indian number formatting (`₹3,90,82,453`, `₹3.91 Cr`, `₹11.05 L`),
  Plotly theme (consistent height/margins/legend, modebar hidden) and reusable widgets (CSV download, table headers).

### App structure (beginner-friendly refactor)
- `app.py` split into one `page_*()` function per module + a dispatch dict — find/fix a page in seconds.
- Friendly column names everywhere (e.g. `closing_stock` → **Closing stock**); raw column names stay in `analytics/`.

### Sidebar & filters
- Branded header + "Synthetic demo data" badge; icon navigation.
- Filters now live in `st.session_state` keys → **↺ Reset filters** button (callback pattern) restores defaults safely.
- Context strip under every page title: snapshot date, period records, filter coverage.
- Empty-filter state explains how to recover instead of showing broken charts.

### Per-page polish
- **Overview:** 8 KPI cards in two rows (compact ₹ values, full ₹ in tooltips), stock-health & category donuts,
  filled daily-trend line, and a computed **"Needs attention"** panel (no invented insights — every bullet is a live count).
- **Inventory:** status/sort controls, DEMO form validation (blocks zero and negative-stock movements), downloadable snapshot.
- **Expiry:** bucket KPI cards, bucket filter + queue-length picker, progress-bar days-to-expiry, FEFO CSV download.
- **Demand:** fill-rate KPI, demand-by-category chart, velocity-class filter.
- **Suppliers:** weighted overall on-time %, weakest-supplier card, red/teal conditional bars, progress-bar on-time column.
- **Procurement:** friendly empty state at healthy snapshots + **watchlist** (closest to reorder point) so the page is never blank.
- **Alerts:** severity/status/search filters, acknowledge via callback button (disabled until a selection is made).
- **Settings:** threshold summary, dataset overview table, guardrails.

### Bugs caught by AppTest while polishing (teaching moments)
1. Expiry buckets absent at a snapshot → NaN counts. Fix: `.fillna({"Lines": 0, "Value": 0})` after `reindex`.
2. Plotly `fill="tozeroun"` is invalid. Correct enum: `"tozeroy"` (fill *to zero on the y-axis*).
3. `use_container_width` is deprecated/removed in modern Streamlit → replaced with `width="stretch"` everywhere.

## Verification
- `streamlit.testing` AppTest executed **all 8 pages**: no exceptions, no error widgets.
- Reset-filters callback tested: `['WH-MUM']` → back to all 5 warehouses.
- Existing formula tests still pass: `python tests/test_calculations.py` → `PASS`.

## Next gate (needs your approval)
Phase 3 — SQLite database: schema, import of audited CSVs, persisting DEMO movements
and alert acknowledgements in labelled tables. Frontend screens will then read from
the DB through the same `analytics/` functions.
