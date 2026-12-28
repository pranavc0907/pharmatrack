# PharmaTrack — Animated Designer Backgrounds, Page Transitions & Sora Type

*Ask addressed: “add expensive animation + designer background to all pages, animation when moving page-to-page, slight font changes — attractive & appealing, still smooth.”*

## Animated aurora background (every console page)
- Two giant blurred colour fields (`body::before` / `body::after`, 56vmax circles, `blur(60px)`) drift on slow 26s/34s alternate transform animations — GPU-composited transforms only, no per-frame repaint work beyond compositing.
- They sit **behind** the app (`#root` raised above them; sidebar/cards keep opaque surfaces), so text/data contrast is untouched while page margins and gaps glow.
- **Per-module colours** injected as `--blob-a/--blob-b` (emerald overview · teal-blue inventory · **amber expiry** · blue-violet demand · blue suppliers · amber-teal procurement · rose alerts · sage settings), layered over the existing subtle radial-gradient canvas. Light opacity .38 / dark .55.
- Landing hero unchanged (its own dark canvas + video panel sit above this system).

## Page-to-page transitions
- `pt-page-in` upgraded: fade + 12px rise + settle-scale (`.995 → 1`) over 450ms, staggered 40ms across the first 8 content blocks — plays when a new page mounts in Streamlit’s rerun model.
- Metric cards gained a **shine sweep** on hover (skewed light band, 650ms) plus the existing lift; both are transform/opacity-only.
- Dark-mode flips still ease via colour transitions; everything (including the new pseudo-element blobs) is disabled under `prefers-reduced-motion` (`*, *::before, *::after`).

## Typography refresh
- Display face **Manrope → Sora** (600/700/800) for page titles, headings, KPI values and the hero wordmark; **Inter** remains body/UI; Fraunces italic stays as the wordmark accent. Fallbacks cascade to system sans if the webfonts are unreachable.

## Performance notes
No new dependencies · blob animation is transform-only on two composited layers · backdrop-filter deliberately **not** reintroduced · data/charts unchanged (cached loaders, paginated tables).

## Verification (AppTest, separate processes)
Overview + Expiry (light): Sora, drift keyframes, shine rules present; expiry amber blob (`215,150,60`) injected ✅ · Inventory dark ✅ · Alerts ✅ · formula tests ✅.

## Blank-page fix (2026-12-28, post-delivery)

User reported a blank page after this overhaul. Two defects, both now fixed in `frontend/app.py`:

1. **Root cause — collapsed app height.** The motion CSS added `#root{position:relative; z-index:1}` so the fixed background blobs would sit behind the app. But Streamlit's `.stApp` is `position:absolute; height:100%`, and making `#root` positioned turned it into its containing block — with no height of its own (its only child is absolute), the whole app collapsed to 0px and was clipped by `overflow:hidden`, leaving only the blob background visible. The DOM was intact (which is why AppTest passed), but nothing painted or received clicks.
   **Fix:** give the chain a real height — `html, body {height:100%;}` and `#root{...; height:100%;}` (line 55–56). Verified live in Chromium: app height restores to viewport height, hit-testing and the landing "Enter" click work, console clean.
2. **Hero video inline handler.** `onloadedmetadata="this.playbackRate=0.85"` on the hero `<video>` triggered Streamlit's React error #231 (`onLoadedMetadata`). Removed; the video plays at normal speed (poster still shows first).

Verified after fix: server health 200, hero video 206, landing screenshot shows video + title + CTAs, dashboard screenshot shows full Executive Dashboard, Enter-button click works, zero console errors. No data/calculation/backend code changed.

## Visible-enhancement pass (user feedback: "no change implemented yet")

The first pass was too subtle to perceive: blob opacity ~0.12 effective, mostly off-screen, and the top header row was clipped by Streamlit's fixed bar. Corrected in `frontend/app.py` (CSS/tokens only):

- **Backgrounds now visible on every page:** blob alphas raised (~×1.8, opacity .38→.85 light / .55→.9 dark), blobs enlarged (66vmax) and pulled into the viewport, gradient reach extended to 80%, wider/faster drift (20s/28s). Per-page `_PAGE_BLOBS`/`_PAGE_GLOWS` alphas bumped (glows ×2.2) so each module keeps its own tint (e.g. warmer on Expiry).
- **Designer dot texture:** subtle 28px dot grid (`--dot` token) layered into the app background.
- **Glass surfaces:** sidebar and KPI/metric cards now translucent (`--glass` + backdrop blur/saturate) with deeper soft shadows, so the animated background shows through.
- **Page-to-page motion strengthened:** `pt-page-in` is now 0.6s rise (18px) + de-blur (3px→0) with stagger extended to 10+ blocks; reduced-motion still disables everything.
- **Fixes visible in user's screenshot:** `.block-container` top padding 1.1rem→3.4rem (search box/"Demo user" no longer clipped); KPI labels forced to wrap (`white-space:normal`, no ellipsis) — "Critical / stockout lines" and "Snapshot stock value" now display in full.

Verified in Chromium after restart: Overview, Inventory, Expiry screenshots (`qa_overview2.png`, `qa_inventory.png`, `qa_expiry2.png` in project root) show the texture/tints/unclipped header/full labels; console clean; health 200. No data or logic changed.

## v5 aurora-glass overhaul (user: "not visible at all" — make it bolder, web-like, glassmorphism, new scheme/fonts)

Complete visual re-skin (CSS/tokens/config only; no data/logic changes):

- **New colour scheme:** pale sage replaced by an emerald→cyan→indigo aurora mesh (`linear-gradient(135deg,#E8F1FE,#E1FAEE,#ECE9FF)`) + drifting/‘breathing’ blob pair (70vmax, opacity-animated). Dark mode rethemed to deep navy (`#060B18`) with matching aurora. Streamlit theme config updated (primary `#0891B2`, bg `#EAF0FA`). Per-page tints rewritten (Overview emerald/cyan, Inventory cyan/blue, Expiry amber/orange, Demand indigo/violet, Alerts rose, …).
- **Glassmorphism:** `--glass` alpha lowered (light .62 white / dark .66 navy) with backdrop blur+saturate on sidebar, KPI/metric cards and bordered panels; white inner highlight + deeper soft shadows; gradient scrollbar, cyan selection colour.
- **Fonts:** Space Grotesk added and applied to headings, page titles, KPI/metric numerals, hero value/title, brand and all buttons (Sora/Inter fallbacks retained). Hero inventory value is animated gradient text (emerald→cyan→indigo pan).
- **Transitions that actually replay:** Streamlit reuses DOM nodes on rerun, so plain CSS animations often don't restart on navigation. Added a **light-sweep page transition**: on each page change (or entering the console) a unique-class fixed overlay (`pt-wipe-{n}`, counter in session_state) sweeps a cyan→indigo light band across the screen (0.7s). Content blocks also rise+de-blur (pt-page-in, 0.6s staggered). Hover lifts on cards/panels, sidebar item slide, button press scale + gradient primary buttons with white labels.
- **Texture:** dot grid strengthened (1.4px dots, 24px grid, `--dot` alpha .17 light).

Verified in Chromium (1280×820): Overview/Inventory/Expiry screenshots (`qa3_overview.png`, `qa3_inventory.png`, `qa3_expiry.png`) show aurora bg, glass cards, gradient pill with white label, Space Grotesk numerals, full KPI labels; `qa3_wipe.png` captures the light sweep mid-navigation; console clean, health 200, video 206. Reduced-motion still disables animations.

## v6 premium recolour (user: disliked v5 scheme; wants premium + appealing)

Palette replaced again — bright cyan/indigo aurora → **heritage luxury**: warm ivory (`#F6F1E7`) mesh base, **deep emerald** (`#14532D`) primary, **brass gold** (`#B08D2E`) secondary, warm stone borders/dots, warm-tinted glass (`rgba(255,252,246,.68)`). Buttons/active pill are deep-emerald gradients; hero value animates emerald↔gold; scrollbar emerald→gold; selection warm gold; light-sweep recolored emerald→gold. Per-page tints warmed (emerald/gold, bronze, olive, terracotta). Chart accent → deep emerald (light) / brass gold (dark). Dark scheme → deep green-black (`#07120D`) + gold (toggle remains experimental; a `html,body` dark-background guard was added, but some custom cards still lag in dark — pre-existing limitation, light theme is the reference). Streamlit config theme updated to match. Verified by Chromium screenshots `qa4_overview.png` / `qa4_inventory.png`: ivory+emerald+gold hierarchy, gradient pill, glass cards, full labels, console clean.

Texture softened per user request: dot alpha .14->.05 (light) / .12->.06 (dark), dots 1.4px->1px on a 24px->30px grid. Emerald/gold glows and glass unchanged. Verified qa5_overview.png, console clean.
