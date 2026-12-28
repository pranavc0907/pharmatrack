# PharmaTrack — Premium Redesign v4 (Audit → Design System → Dashboard → All Pages)

*Supersedes the aurora/glass direction in `premium_theme_motion.md` where they conflict. No calculations, data paths or business logic were changed.*

## Phase 1 — Audit: why the old interface looked unfinished
1. **Config/theme mismatch:** `.streamlit/config.toml` still pure-white/teal while CSS invented a second palette — native widgets and custom CSS disagreed.
2. **Washed-out, flat background** with strong per-module colour washes + glassy metric cards (`backdrop-filter`) — decorative, not trustworthy; blurs also cost scroll performance.
3. **Greeting dominated the page** (`## Good morning…` large heading + caption), wasting vertical space.
4. **Featured metric chart was cramped:** a 112px axis-less sparkline squeezed into half a card with no dates/values readable.
5. **KPI labels truncated/wrapped unevenly** (uppercase micro-labels in `st.metric`), cards identical despite different information needs.
6. **Animated gradient hero numeral** (`pt-shine`) read as decoration, not data.
7. **Topbar incomplete:** no profile slot. **No Reports page** despite being in the navigation spec. Emoji-free nav was right, but icons (Lucide) aren’t natively available in Streamlit — text nav retained deliberately (see Limits).

## Phase 2 — Design system (tokens)
- **Colour:** base `#F5F8F6` sage off-white · surfaces `#FFFFFF` · sunken `#EDF2EE` · border `#E5EBE7` · ink `#17251F` / `#68766F` / `#89958E` · primary deep forest `#145C49` (config + CSS aligned) · muted teal `#3D8B78` family in chart accents · semantic status colours unchanged. Dark tokens deepened to match (`#0C1411/#121E19/#21302A`, mint accent).
- **Background:** layered but *very* subtle radial lighting only — per-module glows kept at ~6–8% alpha (was 13–17%), no large colour washes, no glassmorphism (metric cards back to clean white, 10px radius, 1px border, whisper shadow).
- **Type:** Manrope for headings/metric numerals, Inter body, Fraunces italic reserved for the hero wordmark accent. Sentence-case KPI labels (no uppercase truncation), tabular numerals.
- **Components standardised:** 10px card/table/expander radius, 8px controls, solid (not gradient) primary buttons with restrained shadow, soft-fill active nav with the existing system, gradient hairline under the topbar.

## Phase 3 — Executive Dashboard
- **Compact heading:** small IST greeting eyebrow → *Inventory Overview* (Manrope) → one-line description; right-aligned meta block shows reporting period + snapshot + record count.
- **Featured section:** value + Δ vs 30-days-earlier + previous-period value + exact snapshot figure on the left (solid ink numeral — shine removed); **trend chart now ~60% width, 190px**, date axis (`%b %Y`, 6 ticks), ₹-prefixed compact Y ticks, subtle area fill, exact-value hover tooltips.
- **KPI cards rebuilt as custom components:** Active Medicines · Stockout Events (semantic Δ vs prior period when it fully exists) · Expiry Risk Value · Inventory Turnover — equal-height (104px min), one-line labels, contextual second line, native `title` tooltips.
- Remaining sections (warehouse bars, severity-ordered health, month-end area, monthly stockouts, top medicines, Needs Attention) keep their data logic; colours now flow from the restrained palette in both themes.

## Phase 4 — All pages + Reports
Tokens/component CSS apply app-wide (sidebar flat white/green-tinted separation, topbar now includes a **profile slot** beside Alerts). **Reports & Exports implemented**: live executive-summary preview + `.md` download generated from current KPIs/alerts, and six dataset export cards (snapshot, FEFO, demand, suppliers, procurement, alerts) — each mirroring its module under the same filters. Nothing fabricated; no PDFs.

## Phase 5 — Testing (AppTest, separate processes)
Overview light+dark ✅ (custom KPI cards + compact heading present) · Reports ✅ with **7 download buttons** ✅ · Inventory/Alerts/Settings ✅ · formula tests ✅. Existing interactions (search, presets, pagination, acknowledge, review) untouched.

## Phase 6 — Polish & honest limits
- **Lucide icons:** not available in native Streamlit widgets without custom-component hacks (brief §12 says retain Streamlit, avoid excessive HTML hacks) — grouped text navigation + brand mark is the deliberate equivalent; no emoji anywhere.
- **Page transitions** remain the CSS mount-animation from the previous step (Streamlit rerun model; no SPA router).
- Dark mode still labelled experimental (native menus may lag tokens).
- Glow intensity is one-line tunable (`_PAGE_GLOWS` alphas) if you want it stronger/subtler.
