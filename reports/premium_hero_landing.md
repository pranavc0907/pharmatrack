# PharmaTrack — Hero Landing (video background)

*Feedback addressed: “not impressive / static · add live background · hero page with the name · appealing fonts.”*

## Design decision (why a landing hero, not video-behind-everything)
First impressions should be cinematic; data screens should stay calm and readable (trust matters in pharma operations). So the experience is now two acts:
1. **Hero landing** — full-focus video moment with the PharmaTrack wordmark.
2. **Console** — solid warm off-white (or experimental dark), unchanged calculations, now with small “alive” touches (pulsing snapshot dot, metric hover lift).

## The hero
- **Video:** Pexels 8657331 — *“Pharmacists working in a classic apothecary with laptops and shelves”* (cottonbro studio, free Pexels licence, 15s loop). Self-hosted at `frontend/static/hero_bg.mp4` (8.8 MB) served by Streamlit static serving (`enableStaticServing`, URL `app/static/hero_bg.mp4` — verified HTTP 206 `video/mp4`), with the Pexels CDN file as fallback `<source>` and a poster frame (`hero_poster.jpg`) beneath, so the hero never looks broken while loading.
- **Typography:** Manrope 800 wordmark with an italic **Fraunces serif** gradient-shine accent (“Pharma**Track**”), Inter for body — Google Fonts with system fallbacks. Eyebrow in letterspaced mint caps.
- **Real data chips** over the video (snapshot inventory value, medicines, warehouses, suppliers, record count — computed live from `data/raw/`, nothing invented).
- **Motion:** staggered fade-up entrance, slow shine on the serif accent, scrolling warehouse/category ticker, credit line. All disabled under `prefers-reduced-motion`.
- **CTAs (functional):** *Enter PharmaTrack console* → Dashboard · *Explore live inventory* → Inventory. `?enter=1` deep-links past the hero. Sidebar footer (**↺ Welcome screen**) returns to it.

## Gate mechanics (mentor note)
`st.session_state["entered_app"]` starts `False`; the gate sits **before** the sidebar/header are built, renders the hero, then `st.stop()`. Enter buttons use `on_click` callbacks (safe to mutate session state pre-rerun — same pattern as filter reset). Landing CSS forces a dark page canvas and hides the (not-yet-built) sidebar chrome.

## Verification (AppTest)
- Landing: hero markup + both CTA buttons present, `entered_app=False`, no exceptions ✅
- Click *Enter*: `entered_app=True`, nav → overview, dashboard greeting renders, no errors ✅
- Entered Dashboard in dark mode: no exceptions ✅
- Static file: `GET /app/static/hero_bg.mp4` → `206 video/mp4` ✅

## Next
Step 2 — Inventory migration (pagination, density, status dots, detail panel), or hero refinements (different clip, type scale, auto-enter behaviour) — awaiting review.
