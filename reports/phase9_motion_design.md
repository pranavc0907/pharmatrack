# Phase 9 — Visual refinement & motion design upgrade

**Status: DONE.** Existing React app polished in place — no routes, data,
calculations, API calls or interactions changed (only additive props:
`countTo`/`format` on `KpiCard`, `compact` on `Loader`, `rowClassName` on
`DataTable`). Streamlit edition untouched.

## Phase 1 — Audit (before)

React 18.3 + Vite 5 + react-router-dom 6 · single CSS design system
(420 lines, Phase-8 tokens) · custom SVG charts · **no animation library**
(bundle 72 KB gzip). Existing motion was ad-hoc: `.page > *` fade-up
450 ms replayed per child, a few 150 ms `ease` transitions, bar-width
transitions, spinner-only loading. Gaps: no skeleton, no count-ups, no
scroll reveals, no route transition/scroll-reset, no reduced-motion
support, no <640 px rules, in-card loaders reused the full-page skeleton.

**Framer Motion decision: not adopted.** The brief allows it "if
appropriate"; here it isn't — pages are async-data-driven (exit animations
would flash loaders/skeletons), transitions needed are enter-only, charts
are custom SVG (no layout animations to buy). CSS tokens + two tiny hooks
deliver the same feel at zero bundle cost and strictly transform/opacity.

## Phase 2 — Design consistency

One appended token layer in `src/index.css` (later rules win, brand hues
unchanged — ivory ground, white surfaces, forest accent, charcoal ink):

- Typography: body 15 px; section titles 1.85 rem/1.15; card titles 1.08 rem.
- Radii/shadows/rhythm: cards 14 px radius, 20×22 px padding, softer
  shadow (`0 4px 14px`), hover shadow token; KPI values fluid
  `clamp(1.35rem, 2.2vw, 1.62rem)`. Badges deepened
  (16% tint bg / 45% border) for legibility.

## Phase 3 — Motion system (`src/components.jsx` hooks + CSS tokens)

Tokens: `--dur-button 150ms · --dur-icon/dropdown 180ms · --dur-card 200ms ·
--dur-sidebar 250ms · --dur-page 300ms`, one easing
`cubic-bezier(0.22, 1, 0.36, 1)`.

- **Page transitions:** `<main key={pathname}>` replays a single
  300 ms enter (opacity 0→1, translateY 8px→0) per route; scroll resets
  to top instantly; **no exit animation** (no blank/flash delay, loaders
  unaffected). Removed the old per-child 450 ms replay.
- **`useCountUp`:** rAF count-up (700 ms ease-out cubic) from currently
  displayed value → new value, on mount/genuine change only; caller keeps
  formatting (₹ Cr/L, ×, %). `prefers-reduced-motion` → instant.
- **`Reveal`:** IntersectionObserver one-shot fade+rise (500 ms) for
  below-fold content (Landing feature cards).
- **Skeleton `Loader`:** shimmer KPI-grid + card placeholders mirroring
  layout (no layout jump when data lands); `compact` variant for in-card
  spots. Spinner retired.
- **Charts:** bar/pct fills ease over 650 ms on data change only; donut
  and bubble get a gentle opacity/scale settle; tooltips remain native
  `<title>` (no fake data anywhere — all values live API).

## Phase 4 — Page-by-page polish

Count-ups on every KPI row: Overview (inventory value, near-expiry,
turnover, stockout days, snapshot stockouts), Expiry bucket lines, Demand
(lines, total/unfulfilled, fast-moving), Suppliers (incl. open POs when
loaded), Procurement (lines/qty/cost/warehouses), Alerts (severity +
total). Demo-adjusted Inventory rows highlight via `row-demo`.
Landing feature cards reveal on scroll with 70 ms stagger.

## Phase 5 — Interaction polish

- **Sidebar:** active/hover colour transitions (180 ms), icon
  micro-shift on hover, logo lift, **collapsible to icons-only**
  (78 px, 250 ms grid transition, native tooltips, »/« toggle);
  per-route `document.title` retained.
- **Buttons:** tokenised transitions, `:active` scale(0.985) press,
  accent focus ring. **Inputs/search:** accent border + 3 px soft ring
  on focus-within; placeholder colour tokenised. **Dropdowns**
  (`<details>`): 180 ms fade/slide-in on open, hover states.
  **Tables:** row transition, sort-header hover accent, demo-row state.
- **Cards:** hover −2 px lift + shadow/border settle (200 ms), no glow.

## Phase 6 — Performance & responsive testing

Build: JS 235.6 KB / **73.3 KB gzip** (+0.9 KB vs Phase 8), CSS 24.1 KB.
All animations transform/opacity (bar width/height are the documented
exception, existing behaviour). Headless-Chromium QA, **zero console/page
errors on every route**:

| Viewport | Check | Result |
|---|---|---|
| 1920×1080 (Suppliers) | overflow | scrollWidth = innerWidth ✅ |
| 1440×950 (Dashboard, Inventory) | layout, collapse, count-up settle | ✅ `qa9_dashboard.png`, `qa9_collapsed.png` |
| 768×1024 (Inventory) | overflow | 768 = 768 ✅ `qa9_tablet_inv.png` |
| 390×844 (Dashboard, Landing) | overflow, stacking | 390 = 390 ✅ `qa9_mobile_dash.png`, `qa9_mobile_landing.png` |
| reduced-motion emulated | `.page` animation-duration | `1e-05s` (instant) ✅ |

## Phase 7 — Final QA

Every route re-rendered live (API values unchanged: ₹3.91 Cr, turnover
28.96×, alerts 118, expiry 2 lines…), sidebar collapse/expand exercised,
keyboard Tab exercised, mobile hero CTAs full-width stacked, KPI grid
2-column at 390 px. Screenshots: `qa9_*.png` (project root, gitignored).

## Known notes / limits

- Enter-only page transitions by design (exit delays deliberately avoided
  per brief §3). Modals: the app has none — dropdowns/popovers covered.
- Sidebar collapse is desktop-only (≤900 px the sidebar is already the
  top horizontal nav). Chart draw-on animations are width-based (custom
  SVG), not path-draw — deliberate for data-change-only semantics.
- Publishing still pending the user's GitHub token → push → Vercel import
  with Root Directory `web` (Phase 8 steps unchanged).
