# PharmaTrack Premium Redesign — Step 0 + Executive Dashboard (implemented)

Approved scope: design tokens + shell + Executive Dashboard first (light/dark decisions: *experimental dark toggle now*, *Reports & Exports centre approved for Step 7*). Other pages still run the v2 layouts inside the new shell and migrate one-by-one next.

## Step 0 — Design system & shell (done)
- **Tokens** in `frontend/ui_helpers.py`: warm off-white/slate light palette + dark variants (`STATUS_COLORS_DARK` etc.), semantic status colours only.
- **CSS** in `app.py`: `:root` variables, Inter stack with system fallback, tabular numerals on metrics, 8px buttons / 12px cards, whisper shadow, focus-visible outlines, `prefers-reduced-motion` guard. `_DARK_CSS` flips tokens + overrides metric/table/sidebar surfaces.
- **Sidebar:** emerald `+` brand mark, grouped text nav (Overview / Operations / Intelligence / System) built from buttons with a real active state, filters + thresholds unchanged, **Appearance → Dark mode (experimental) toggle**, labelled demo-user profile footer.
- **Header bar:** breadcrumb (`PharmaTrack / Executive Dashboard` + snapshot chip), **global medicine search** (typing jumps to Inventory with the medicine filter set — callback-based, tested), **Alerts button showing the live unacknowledged Critical+High count** (same `build_alerts` rules), context caption retained.
- Modern `width="stretch"` API applied app-wide (legacy `use_container_width` removed).

## Executive Dashboard (done)
- IST-aware greeting (“Good morning/afternoon/evening — here's your inventory overview.”) using `Asia/Kolkata`, not server time.
- **Hero KPI:** Total Inventory Value with a *real* comparison — vs 30 days earlier under the same filters (`▲/▼ %` + the prior ₹ value/date) — plus a daily-value sparkline of the selected period. Comparison honestly degrades to “—” when no 30-days-earlier data exists in-filter.
- **Supporting metrics:** Active Medicines · Stockout Events with Δ vs the prior *equal-length* period (only when that full period exists in the dataset) · Expiry Risk Value (labelled associated value) · Turnover.
- **Charts:** inventory value by warehouse (h-bar) · stock health severity-ordered h-bar (donuts removed) · month-end inventory value (area, month-end = last daily total of month) · monthly stockouts · top-10 medicines by value.
- **Needs Attention:** severity-striped rows (stockouts · critical stock · near-expiry · excess · weakest supplier) each with a working **View** button navigating to the relevant module. Every number is computed from the current snapshot/filters.
- Dark mode: hero, minis, attention rows and all Dashboard charts switch palettes (`render_chart` reads the toggle; `sparkline()` follows).

## Verification (AppTest, separate processes)
| Test | Result |
|---|---|
| Dashboard light | ✅ no exception / no error widgets |
| Dashboard dark | ✅ no exception / no error widgets |
| Inventory (legacy page, new shell) | ✅ |
| Alerts (legacy page, dark) | ✅ |
| Global search “paracetamol” | ✅ nav → Inventory, filter = `Paracetamol 650mg (SKU0007)` |
| Reset filters | ✅ 5 warehouses restored, medicines cleared |
| `tests/test_calculations.py` | ✅ PASS (maths untouched) |

## Known limits (by design, stated in UI/plan)
Dark mode is **experimental**: Streamlit’s config theme stays light, so some native popovers/menus may lag the dark tokens. There is no true sticky topbar or page transition in Streamlit — the header bar is the honest equivalent. Other pages keep v2 chart colours until their migration steps.

## Next (needs your review first)
Step 2 — Inventory migration: pagination + density controls, status dots, row→detail panel (product facts, warehouse distribution, demand/stock history, related alerts), dark-tuned charts.
