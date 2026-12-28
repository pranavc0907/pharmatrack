# PharmaTrack — Immersive Theme + Page Transitions

> **Superseded by v4** — see `premium_design_system_v4.md` (restrained sage/forest system replaces the aurora/glass direction).

*Feedback addressed: “dashboard & other pages are simple/boring — change the theme, make it immersive, background changes, transitions/animation when shifting pages, fonts.”*

## What the console looks like now
- **Layered aurora background** on the app canvas: two large radial glows (top-right + bottom-left) over the warm off-white (light) / deep green-black (dark). Static gradients = rich depth with **zero continuous repaint cost** (an animated blur layer behind tables was deliberately avoided — it janks scrolling on low-end machines).
- **Per-module glow colour** (`_PAGE_GLOWS` in `app.py`, injected via `--glow-a/--glow-b` CSS variables): Overview emerald-teal · Inventory teal-blue · Expiry amber · Demand blue-violet · Suppliers blue · Procurement amber-teal · Alerts rose · Settings slate. Switching pages visibly re-tints the ambience.
- **Glassy metric cards:** 88%-opacity surface + `backdrop-filter: blur(10px) saturate()` + a soft ambient shadow tinted by the module glow; lift on hover (existing).
- **Sidebar depth:** vertical gradient (surface → accent tint); brand/active states unchanged.
- **Gradient primary buttons** (emerald 135°) with glow shadow and hover brightness — Enter, Acknowledge, Apply DEMO, etc. Sidebar active-nav keeps its soft-fill style (higher-specificity rule).
- **Header rule** is now an emerald gradient bar fading to transparent.

## Typography
- Display/headings + metric numerals: **Manrope** (750–800, tight tracking). Body/UI: Inter. Serif accent: Fraunces italic (hero wordmark).
- Dashboard hero number is now an **animated emerald gradient** (slow shine sweep, same keyframes as the wordmark accent).

## Page-switch transition
`pt-page-in`: content blocks fade + rise 10px over 450ms with a 40ms stagger across the first 8 blocks, applied to `main .block-container > div`. In Streamlit’s rerun model this plays when a new page’s content mounts (navigation), and generally does **not** replay for in-place widget interactions (React preserves those DOM nodes). All animation is disabled under `prefers-reduced-motion`.

## Performance guardrails
No new dependencies · no animated blurred layers · backdrop-blur limited to metric cards · gradients are static rasters · pagination from the previous step retained.

## Verification
AppTest (separate processes): all 8 pages light ✅, Alerts dark ✅, `pt-page-in` + per-page `--glow-a` present in rendered markdown ✅, formula tests ✅.

## Next
Step 7 — Reports & Exports centre. (Glow intensity is one-line tunable via `_PAGE_GLOWS` alphas if you want it subtler/stronger.)
