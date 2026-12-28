# PharmaTrack — Page Makeover (Inventory → Settings) + Motion System

*Decisions applied: hero gate kept for every new visit · hero polished (0.85× cinematic playback, chip hovers) · remaining pages fully remade · animations lightweight (CSS transform/opacity/colour only, no new dependencies).*

## Motion / interaction system (all pages)
- **Transitions:** background/border colour transitions on app surface, sidebar, cards, expanders (dark-toggle flip eases instead of flashing) · metric cards lift on hover · buttons press-scale · tables highlight border on hover · attention rows slide 2px · thin styled scrollbars.
- **Page headers:** Manrope page titles with a gentle fade-up (replays per navigation = perceived page transition in Streamlit’s rerun model; nothing heavy animates per-interaction).
- **Feedback:** `st.toast` confirmations for DEMO stock movements, alert acknowledgement, procurement review, session reset.
- **Accessibility:** `@media (prefers-reduced-motion)` disables animations/transitions globally.
- **Performance:** Inventory table now paginates (default 50 rows/page instead of up to 300 DOM rows), chart heights trimmed to 260–330px, data still served from cached loaders, zero new packages.

## Page-by-page
- **Inventory:** grouped *Find & filter* panel (search/status/sort) + density (Comfortable/Compact) and rows-per-page controls; `●` status dots; Prev/Next pagination with “lines X–Y of Z”; **Line detail panel** — product facts (dosage form, storage, shelf life, cost/price, ABC), warehouse distribution for the medicine, daily-demand history chart, last-10-days movements table, and related rule-based alerts for that exact SKU-warehouse. DEMO form retained with toast.
- **Expiry Intelligence:** bucket KPI captions with associated values; bucket bars + new **expiry timeline scatter** (days remaining × associated value, coloured by risk bucket); FEFO controls grouped in a panel; honest “SKU-WH stock / associated value” labelling kept.
- **Demand Intelligence:** **preset chips** (30D/90D/12M/All) driving the same global date state; fulfilment captions; **single-medicine inspector** (daily demand + 7-day rolling average + issued); top-medicine/category charts; **variability scatter** (avg demand × CV, bubble = total demand, velocity colours).
- **Suppliers:** on-time chart now draws the **poor-threshold dashed line**; **lead-time vs reliability bubble** (size = ordered value); scorecard; **supplier detail** with KPI mini-row and the supplier’s 12 most recent real POs.
- **Procurement Planning:** **Priority** (P1 below safety stock / P2 below reorder point) and a generated **Reason** per row; **formula panel** that walks the selected recommendation step-by-step with its own numbers (ROP recalc → gap → EOQ → max-stock cap → cost); *Mark reviewed (DEMO)* with toast. Still never places an order. Watchlist retained for healthy snapshots.
- **Alerts & Insights:** **Priority inbox** (top-6 open by severity as striped rows); Category filter added (severity/status/search retained); acknowledgement via callback with toast; “Acknowledged = resolved (session)” stated plainly.
- **Settings:** appearance status card, **session activity counters** (DEMO moves / adjusted lines / acknowledged alerts), quick-jump module buttons, provenance table, guardrails, reset with toast.

## Dark mode
Every remade page is dark-aware (palette maps switch by the toggle; tested on Demand dark + Demand & Dashboard light/dark). Native Streamlit menus may still lag — the toggle remains labelled experimental.

## Verification (AppTest, separate processes)
All 7 remade pages: no exceptions, no error widgets (light); Demand also dark ✅.
Interactions: Inventory Next → page 2 ✅ · 30D preset → `f_dates=(2025-12-02, 2025-12-31)` ✅ · Procurement review stamped ✅ · Alert acknowledgement applied ✅ · formula tests ✅.

## Next
Step 7 — Reports & Exports centre (real CSV downloads + live-generated executive summary), then Phase 3 database. Awaiting your review/approval.
