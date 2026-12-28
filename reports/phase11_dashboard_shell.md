# Phase 11 — Dashboard shell upgrade (Streamlit patterns, properly built)

**Status: DONE.** Inside pages brought to the level of the user’s
Streamlit screenshot (breadcrumb · snapshot chip · global search ·
priority alerts · context strip · greeting + reporting period · featured
KPI), keeping Phase 9 motion (page transitions, count-ups, skeletons,
card hovers) and Phase 10 landing. Junk from the screenshot deliberately
not copied: no fake Share/star/pencil/GitHub icons, no “X/Y” chart axes.

## Console shell (Layout, every page)

- **Top bar:** breadcrumb `PharmaTrack / <page>` (aria-current) + snapshot
  chip with API-status dot (`Snapshot 2025-12-31`, or Connecting/…);
  centre **global search** (“Search medicine or SKU — jumps to
  Inventory”, sr-only label, `/` keyboard shortcut focuses it) that
  navigates to `/app/inventory?q=…` (Inventory initialises + syncs its
  search from the param); **Alerts pill** with live Critical+High count
  (`Alerts · 26 priority`, red dot when >0); animated theme icon toggle
  (moved from sidebar foot, hover-rotate, aria-labels); honest
  `DM Demo user · Prototype session` chip linking to Settings.
- **Context strip** under the top bar: `Period records: 2,19,300 ·
  Warehouses 5/5 · Categories 10/10 · Suppliers 8/8 · Active filter
  groups: 0 · Reporting period 2024-01-01 → 2025-12-31` — live from
  `/api/kpis` + meta + filter state; `—` (never `0/0`) while meta loads.

## Executive Dashboard

- Header: IST greeting with `<time>` (“Good evening · Monday, 28 December
  2026 (IST)”, computed in Asia/Kolkata), title, right-aligned
  REPORTING PERIOD block (`2024-01-01 → 2025-12-31`, `SNAPSHOT 31 DEC
  2025 · 2,19,300 RECORDS`).
- **Featured card:** TOTAL INVENTORY VALUE ₹3.91 Cr (count-up, amber,
  tabular) with **real 30-day delta** — previous snapshot fetched via
  `/api/inventory/snapshot?start=end=2025-12-01` under the same filters:
  `▲ 5.2% vs 30 days earlier`, `Previous period: ₹3,71,59,314`, exact
  snapshot `₹3,90,82,453`. Right side: **Warehouse/Category segmented
  toggle** swapping real snapshot stock-value bars (animated widths).
  (The screenshot’s daily line chart is replaced by these honest bars —
  the API has no daily-total endpoint and no values are fabricated.)
- KPI row rebalanced to the four remaining metrics; lower card rows now
  scroll-reveal once (Reveal, 500 ms).

## Typography (proper + stylish)

Console goes product-sans: Inter 700/800, −0.02em tracking for page
titles, KPI/feature values and card heads; tabular numerals in tables
and KPIs. Landing keeps Fraunces display serif (classic premium) —
identity split: marketing serif, product sans.

## Landing accessibility + easy console entry

Skip link to `<main id="main">`; landmarks + `aria-labelledby` sections;
gold `:focus-visible` on the photo hero; hero video **pauses under
`prefers-reduced-motion`** (verified in QA); one clear gold
“Open console →” pill in the hero nav (plus the closing text link) —
console reachable in one click/keyboard stop, no other buttons.

## Verification (headless Chromium, zero console errors)

Checks PASS: breadcrumb/chip/context strip (after meta), greeting,
reporting block, delta text + exact ₹3,71,59,314, alerts pill
“26 priority”, demo chip, `/` shortcut focuses search, search →
`/app/inventory?q=Trastuzumab` with Inventory pre-filtered (5 lines),
theme dark→light round-trip, Category toggle renders category bars,
landing skip link present, video paused under reduced-motion, console
pill routes to `/app`, mobile 390 px no overflow. Screenshots
`qa11_*.png`.

Build: JS 249.9 KB / 77.4 KB gzip, CSS 36.9 KB. Publishing still pending
the user’s fresh GitHub token → push → Vercel (Root Directory `web`).
