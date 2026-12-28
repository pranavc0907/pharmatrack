# PharmaTrack — Premium Enterprise SaaS UI/UX Plan (for approval)

> **Status: PLAN ONLY — no application code changed in this step**, per §15 of the brief.
> Current app inspected: `frontend/app.py` (564 lines, 8 `page_*()` functions), `frontend/ui_helpers.py`,
> `frontend/data_loader.py`, `analytics/calculations.py` (pure maths, unchanged by design work),
> `.streamlit/config.toml` (light teal theme). Server healthy; AppTest passes all 8 pages.

---

## 1. Current-state audit — strengths to keep, inconsistencies to fix

| Area | Keep ✅ | Fix in redesign 🔧 |
|---|---|---|
| Architecture | Data / analytics / UI separation already correct; Streamlit stays (no backend yet — React now would be a baseless rewrite) | — |
| Sidebar | Filters + thresholds + reset callback all work | Emoji nav labels (reads “student project”, brief §13 forbids); no grouping; no user/footer area |
| KPI presentation | Real values, Indian ₹ formatting | 28 near-identical `st.metric` tiles — the brief explicitly bans repetitive KPI grids; hierarchy is flat |
| Charts | Consistent Plotly theme, modebar hidden | No diparser sparklines, no threshold lines, donut overused on Overview |
| Tables | Friendly column names, downloads | No pagination/density control; no row → detail flow; status shown as plain text |
| Page headers | Subtitles exist | Headings inconsistent (`###` markdown vs titles); no breadcrumb/top bar; greeting absent |
| Feedback | Success/warning messages | Zero `st.toast` usage; no skeleton/loading polish beyond cache spinner |
| Theme | Teal accent (#0F766E) already on-brand | Light-only, no design tokens, no dark-mode readiness, no font loading/tabular numerals |

---

## 2. Proposed design system (tokens)

### Colour — warm, restrained, semantic (light theme is the deliverable; dark tokens defined now)
| Token | Light | Dark-ready | Use |
|---|---|---|---|
| `--bg` | `#FAFAF7` warm off-white | `#0E1512` | App background |
| `--surface` | `#FFFFFF` | `#16211C` | Cards, tables, sidebar |
| `--sunken` | `#F3F4F1` | `#1C2A23` | Hover, wells, code/formula panels |
| `--border` | `#E6E5DF` | `#26332D` | 1px borders (preferred over shadows) |
| `--ink` | `#14201C` | `#EAF2ED` | Primary text |
| `--ink-2` / `--ink-3` | `#5B6B64` / `#8A978F` | `#9DB3A8` / `#6E857A` | Secondary / caption text |
| `--accent` | `#0E6B5C` deep pharma emerald | `#3EC9A7` | Primary actions, active nav, focus |
| `--accent-soft` | `#E7F1EC` | `#173329` | Active nav fill, chips |
| Healthy | `#12805C` | — | Stock status *Healthy* |
| Warning | `#B7791F` | — | *Below reorder point*, Near-expiry |
| Critical | `#C2410C` → `#B42318` | — | *Critical*, expired-risk, errors |
| Info | `#2F5AA6` muted blue | — | Overstock, informational |
Semantic colours only — never decorative rainbows, no gradients/glassmorphism/neon.

### Typography
- Stack: `"Inter", -apple-system, "Segoe UI", Roboto, sans-serif` (Inter imported via Google Fonts CSS with system fallback — the app must still look right offline).
- Scale: Display 28/34 · H2 20/28 · H3 15/22 · Body 14/22 · Small 13/20 · Caption 12/18 · Micro-label 11px uppercase, letter-spacing .06em.
- Weights 400/500/600 only (rarely 700). **All metrics use tabular numerals** (`font-variant-numeric: tabular-nums`) so digits align scanning down a column.

### Spacing / shape / elevation (4-pt scale)
- Space: 4 · 8 · 12 · 16 · 24 · 32 · 48. Page max-width 1280px, padding 24–32px.
- Radius: inputs/buttons 8px · cards/tables 12px · badges pill · dialogs 16px. (No giant 24px “AI cards”.)
- Shadow: single whisper `0 1px 2px rgba(20,32,28,.05)`; raised only for dialogs/menus.

### Motion (subtle, reduced-motion safe)
- CSS transitions 120–180ms ease-out on hover/active/focus; `prefers-reduced-motion` disables them.
- Page “transitions” in Streamlit = rerun; mitigate with `st.toast` confirmations and consistent layout (no layout jumps).

---

## 3. Layout blueprint — honest Streamlit mapping

Streamlit has **no true top bar, collapsible styled sidebar, or per-cell table badges**. Every spec item maps to a working equivalent — no fake controls (§8):

```
┌────────────┬─────────────────────────────────────────────────────────────┐
│ SIDEBAR    │ PAGE HEADER BAR (sticky-look, top of content)               │
│ ▣ Pharma-  │ PharmaTrack / Inventory        [🔍 medicine…] [Alerts n] ⚙ │
│   Track    │ ─────────────────────────────────────────────────────────── │
│ OVERVIEW   │ Good morning — here's your inventory overview.   [date chip]│
│  Dashboard │ ┌──────────────────────────────┐ ┌───────────────────────┐  │
│ OPERATIONS │ │  content grid, 12-col feel   │ │  detail / side panel  │  │
│  Inventory │ └──────────────────────────────┘ └───────────────────────┘  │
│  …         │                                                             │
│ INTELLIGENCE│                                                             │
│  Alerts    │                                                             │
│  Reports   │                                                             │
│ SYSTEM     │                                                             │
│  Settings  │                                                             │
│ ────────── │                                                             │
│ 👤 Demo    │                                                             │
│   session  │                                                             │
└────────────┴─────────────────────────────────────────────────────────────┘
```

- **Sidebar:** brand mark (CSS emerald square + “+”, no emoji), grouped text nav (**button-based** for a real active state: soft-emerald fill for current page), compact 13px items, footer = clearly-labelled *“Demo session — no login in prototype”* profile slot.
- **Top bar equivalents:** breadcrumb (static text from current page), **global medicine search** (typing + Enter/click sets the medicine filter in session state and navigates to Inventory — functional), **notification button showing the live count of open Critical+High alerts** → navigates to Alerts, snapshot-date chip (the sidebar date-range remains the real date control; duplicating it in the header would create two sources of truth).
- **Detail panels:** Streamlit `st.dialog` for confirmations/explanations; detail *sections* (container with border) under/beside tables for inventory & supplier detail — chosen over fragile row-click hacks, with dataframe `on_select` used only if AppTest proves it stable.

---

## 4. Reusable components

| Component | Status | Notes |
|---|---|---|
| Grid, `style_fig`/ `render_chart`, `fmt_inr[_short]`, `download_csv`, `table_header`, filter/reset logic | ✅ exists, keep | Extend `ui_helpers.py`; maths stays in `analytics/` |
| `page_header(title, sub, actions)` | 🔨 new | Owns breadcrumb + greeting + heading hierarchy everywhere |
| `kpi_hero` + `kpi_mini` + `sparkline(fig)` | 🔨 new | One hero metric (with **real** prior-period comparison + tiny area sparkline), supporting metrics as quiet rows — breaks the identical-card grid |
| `status_dot(text)` | 🔨 new | Native dataframes can’t colour cells; use `● Healthy` monochrome text in big tables, colour only in lists/HTML attention rows |
| `attention_row` (severity stripe HTML) | 🔨 new | “Needs attention” lists/dialogs — left 3px severity border, title, one metric, action text |
| `pagination(df, key)` + density select | 🔨 new | Page-size select (25/50/100), Prev/Next buttons with `N–M of T` caption; height follows density |
| `detail_panel` pattern | 🔨 new | Inventory & supplier drill-downs, procurement formula explainer |
| `empty_state`, `toast_success(msg)` | 🔨 new | Named next actions (“Reset filters”), toasts on DEMO/acknowledge actions |
| `chart_threshold(fig, x, value)` | 🔨 new | Poor-supplier % line, reorder markers |

---

## 5. Page-by-page wireframes (real fields only)

**1 · Executive Dashboard** — IST-aware greeting (“Good morning…”). Hero: Total Inventory Value + Δ vs the prior equal-length period (computed from `stock_value_inr` daily totals in the same filters) + 90-day sparkline. Supporting row: Active Medicines · Stockout Events (period, Δ vs prior period) · Expiry Risk Value (≤ threshold, labelled associated value) · Turnover. Charts: stock-health **horizontal bar** (severity order, not donut), inventory value by warehouse (h-bar), monthly inventory **area**, monthly stockouts (bars), top medicines by value (h-bar). “Needs Attention” = striped rows (critical stock count · near-expiry count · weakest supplier · excess count), each linking to its module.

**2 · Inventory** — search/status/sort/density/pagination controls; table: Medicine · SKU · Category · Warehouse · Available (`closing_stock`) · Daily demand (forecast 28d) · Days of cover · Value · Status ●. Selecting a line opens detail: product facts from `dim_sku` (dosage form, storage, shelf life, cost/price, ABC) · warehouse distribution of that SKU · demand/stock history chart from the filtered period · recent receipts/issues (`receipts_qty`, `issued_qty`) · related alerts for that `sku_wh_key`. DEMO adjustment form retained, labelled, validated.

**3 · Expiry Intelligence** — ⚠️ audited limitation stays visible: source has only the **latest batch per SKU-warehouse-day**, so columns read *Latest Batch* · *SKU-WH stock* · *Associated stock value* (never fabricated “batch value/qty”). Buckets (Expired/Critical/Warning/Safe) KPI strip; **expiry timeline scatter** (days-to-expiry × associated value, coloured by bucket — genuinely useful); FEFO queue sorted ascending; monthly write-offs. Expired ⇒ quarantine copy, never dispensing advice.

**4 · Demand Intelligence** — preset chips (30D/90D/12M/All → set the same session date range) · daily demand with 7-day rolling average vs issued/unfulfilled · medicine picker → single-product trend · Fast/Slow tables side-by-side (documented percentile rule) · variability scatter (avg demand × CV, coloured by velocity) · warehouse demand comparison bars.

**5 · Supplier Performance** — KPI strip (suppliers · POs · weighted on-time % · weighted avg lead · delayed POs) · reliability h-bar with **poor-threshold line** · lead-time vs on-time bubble (size = ordered value) · scorecard table · supplier picker → detail: recent POs table (`order_date`, medicine, lead, delay, fill, status) from real PO data.

**6 · Procurement Planning** — recommendation table gains **Priority** (P1 below safety stock → *reason strings generated from the row’s own numbers*) · selecting a row opens the **formula panel**: forecast × lead + safety = recalculated ROP → gap vs position → EOQ → cap by max-stock headroom → suggested qty & cost, step-by-step with the actual values · “Mark reviewed (DEMO)” acknowledge + toast. No PO is ever placed. Watchlist retained for healthy snapshots.

**7 · Alerts & Insights** — filter chips by category (existing alert types), severity, status; priority list (striped rows, Critical first) + full table; acknowledge works (session, toast confirms); “Resolved” = Acknowledged filter (honestly labelled session-only until Phase 3 DB).

**8 · Reports & Exports (new)** — export centre: one card per real dataset view with CSV download (snapshot, FEFO, demand, suppliers, procurement, alerts) + a **live-generated executive summary (.md)** built from the current KPI/alert numbers. No fake PDFs, no fabricated report.

**9 · Settings** — thresholds (single source of truth = sidebar sliders; this page explains + mirrors values), appearance note (dark-mode status per your decision), dataset provenance table, guardrails, DEMO reset.

---

## 6. Implementation roadmap (each step: build → AppTest all pages → your review)

0. **Design tokens + shell** — config/theme CSS vars, Inter stack, grouped button-nav sidebar, page-header bar, greeting, `kpi_hero/sparkline/attention_row/pagination/empty_state/toast` helpers. Light theme; dark tokens parked in `ui_helpers` ready to switch.
1. **Executive Dashboard** on the new system (per §15: establish the system here first).
2. Inventory (+detail panel, pagination, density) · 3. Expiry (+timeline) · 4. Demand (+presets, picker, scatter) ·
5. Suppliers (+detail, threshold line) · 6. Procurement (+priority, reason, formula panel) ·
7. Alerts centre + Reports & Exports · 8. Settings, responsive CSS (sidebar collapses natively on mobile), focus states, reduced-motion, final AppTest sweep.

## 7. Known Streamlit limits (stated, not hidden)
No real sticky topbar/transitions; native widgets keep the config theme (a dark *toggle* would leave inputs/sidebar light — hence the decision below); per-cell badge colours unavailable in native grids; row-selection events are version-sensitive (selectors used where safer). Fonts load with system fallback. Mobile = Streamlit’s native collapsible sidebar + fluid columns.

## 8. Decisions I need from you
- **D1 — Framework:** keep Streamlit (recommended; backend doesn’t exist yet, React would freeze features for weeks).
- **D2 — Dark mode:** (a) tokens-ready now, toggle later · (b) experimental toggle in Step 0 (charts/cards dark, native widgets lag) · (c) light-only.
- **D3 — Reports:** build the Export Centre (recommended) vs skip vs fold into Settings.
- **D4 — Expiry honesty:** keep the audited relabelling (“Latest batch / associated value”) vs any other wording.
- **D5 — Profile slot:** “Demo session” label accepted (no auth until a later, approved phase).


## Implementation log
- **Step 0 (tokens + shell) + Step 1 (Executive Dashboard): DONE** — see `premium_step0_dashboard.md`. Decisions applied: D1 Streamlit stays · D2 experimental dark toggle now · D3 Reports & Exports centre scheduled Step 7 · D4 expiry relabelling kept · D5 demo-profile label. Remaining pages migrate in Steps 2–7 after review.
