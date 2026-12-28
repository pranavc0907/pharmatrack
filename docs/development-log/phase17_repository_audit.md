# Phase 17 — Repository Audit

**Scope:** full read-only audit of `pranavc0907/pharmatrack` @ `e88ebc7` before any
restructuring. No files were moved or deleted for this audit.

## 1. What the system actually is

Two frontends over one analytics core, one database, two deployment shapes:

| Layer | Reality |
|---|---|
| Primary frontend | `web/` — React 18 + Vite 5 + react-router-dom 6, 9 routes (landing `/` + console `/app/*`), custom SVG charts (no chart library), deployed on Vercel (Root Directory `web`) |
| Legacy frontend | `frontend/` — Streamlit app (`app.py`, ~1,470 lines; `data_loader.py`, `ui_helpers.py`, Plotly). Fallback edition, kept working against the same API/DB |
| Backend (local) | `backend/main.py` — FastAPI, 14 GET endpoints (`/`, `/health`, 12× `/api/*`); `backend/data_access.py` — portable SQL (SQLite locally, Postgres when `DATABASE_URL` set) |
| Backend (Vercel) | `api/index.py` + `api/[...slug].py` — identical serverless copies (443 lines each; duplication is a Vercel routing requirement, documented in Phase 7 report); root `vercel.json` rewrites all traffic to the function |
| Analytics | `analytics/calculations.py` — 6 pure pandas functions (`dashboard_kpis`, `add_expiry_buckets`, `demand_summary`, `supplier_performance`, `procurement_recommendations`, `build_alerts`); single source of maths for both frontends |
| Database | 8 tables (`dim_calendar`, `dim_sku`, `dim_sku_warehouse`, `dim_supplier`, `dim_warehouse`, `fact_events`, `fact_inventory_daily`, `fact_purchase_orders`) per `database/schema.sql`; SQLite locally (`data/pharmatrack.db`, built by `database/build_database.py` from CSVs), Supabase Postgres in production (loaded by `database/load_supabase.py` via pooler COPY) |
| Data | Synthetic 2024–2025 dataset: 219,300 daily inventory rows, 7,612 POs, 60 SKUs, 5 warehouses, 8 suppliers. Raw CSVs (~125 MB) live in `data/raw/` and are **gitignored — not in the repo** |
| Tests | `tests/test_calculations.py` (pure maths), `tests/test_api.py` (FastAPI TestClient, audit-exact values). Standalone scripts with `__main__` runners (no pytest). **Both executed during this audit: PASS** |
| Live | Web: `pharmatrack-gamma.vercel.app`; API: `pharmatrack-api-pranavc123.vercel.app`; public GitHub repo at `e88ebc7` |

## 2. Strengths to preserve

- **No secrets in tracked files.** Scan for tokens/keys/private keys/passwords: clean. `.env`, `.streamlit/secrets.toml`, `data/raw/`, `data/pharmatrack.db`, `/qa*.png`, `outputs/` all gitignored. DB credentials exist only as Vercel env vars / local env.
- **Tests pass today** (both suites run in this audit) and assert audit-exact figures (snapshot ₹39,082,452.53, turnover 28.96×).
- **Analytics core is pure and UI-free** — the same functions serve Streamlit and FastAPI; maths semantics unchanged across all phases.
- **OIDC/RLS posture:** Supabase RLS enabled; API reads via server-side env only.
- Small, readable codebase (~6,400 LOC tracked Python+JS), zero TODO/FIXME markers.
- Honest prototype labelling already present (synthetic data, FEFO limitation banner in UI).

## 3. Findings (issues, severity-ordered)

### F1 — README is stale and misleads a reviewer (high)
Leads with the Streamlit v1 run command, describes "Phase 3 step 1 done / next phases awaiting approval" (all completed), never links the live website, has no screenshots, no architecture diagram, no endpoint table, no env-var table. A recruiter's first impression is a superseded frontend.

### F2 — A fresh clone cannot run the backend or tests (high)
`data/raw/*.csv` and `data/pharmatrack.db` are gitignored (correct for repo size/licensing), but nothing documents the consequence: `tests/test_api.py` needs the built DB and asserts exact audit values, so it cannot pass on a clean clone without the dataset. The React frontend *does* run from a clone (defaults to the live API). Installation docs must state this split honestly or ship a labelled synthetic sample.

### F3 — Missing professional repo files (medium)
No `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, root `.env.example`, `.github/` (CI, issue templates), `docs/`, per-package READMEs (`web/`, `backend/`), or tracked screenshots. Env config is scattered across three partial examples (`web/.env.example`, `.streamlit/secrets.toml.example`, `load_supabase.py` docstring).

### F4 — Naming confusion (medium)
`web/` is the real frontend; `frontend/` is the legacy Streamlit app. Renaming either would break production config (Vercel Root Directory `web`; Streamlit Cloud main-file path `frontend/app.py`; root `vercel.json` + `api/`). Fix by documentation labelling, not by moving code.

### F5 — Duplication that must be documented, not "fixed" blindly (medium)
- `hero_bg.mp4`/`hero_poster.jpg` tracked twice (byte-identical, ~9.1 MB each) — required by both frontends.
- `api/index.py` ≡ `api/[...slug].py` (byte-identical) — Vercel catch-all routing requirement.
- Query logic exists in `backend/data_access.py`, both `api/` copies, and `frontend/data_loader.py` — known tech debt; refactor is out of scope for a documentation pass.

### F6 — `reports/` is an undocumented internal archive (low-medium)
23 files with mixed naming (`phase*`, `premium_*`, `dataset_audit`, …) referenced by relative links from `README.md`/`DEPLOY.md`. Options: leave and index, or move to `` updating links.

### F7 — Dependency hygiene (low)
Root `requirements.txt` mixes Streamlit-era (streamlit, plotly) with API runtime; `api/requirements.txt` is unpinned duplicates. `httpx` is used by the Streamlit loader and implicitly by Starlette's TestClient (audit run emitted a Starlette deprecation warning suggesting `httpx2`). `uvicorn` is a launcher-only dep (correctly listed, never imported). Web deps are minimal and all used (react, react-dom, react-router-dom; vite + plugin-react dev).

### F8 — Local workspace clutter (low, not in GitHub)
75 ignored files: ~70 `qa*.png` screenshots (~26 MB) at repo root, empty untracked dirs `notebooks/`, `sql/`, `outputs/charts/`. Invisible on GitHub; tidy locally or leave.

### F9 — Security notes (informational)
- CORS `allow_origins=["*"]` on the API — deliberate for a public read-only prototype API; must be documented, tightened before any authenticated use.
- No authentication/authorisation anywhere (by design, prototype).
- The GitHub PAT used for the Phase 16 push was shared in chat; owner advised to revoke (cannot be verified from here; it is not in the repo).
- No `.env` tracked; `.streamlit/secrets.toml.example` contains only the public API URL (documented as non-sensitive).

### F10 — Original project link unknown (info)
Section Q of the brief asks to link the original PharmaTrack Analytics project. No URL exists anywhere in the repo (searched README/DEPLOY/reports). Needs the owner to supply it or omit the section.

## 4. Proposed target structure (adapted, deployment-safe)

Code layout **unchanged** (both Vercel projects and Streamlit Cloud depend on it):

```
pharmatrack/
├── web/                  # PRIMARY frontend — React+Vite (Vercel Root Directory)
│   └── README.md         # new: run/build/env for the web app
├── frontend/             # LEGACY Streamlit fallback (labelled as such)
├── backend/              # FastAPI app (local dev) + data_access.py
│   └── README.md         # new
├── api/                  # Vercel serverless entrypoints (duplication is required)
├── analytics/            # pure calculations core
├── database/             # schema.sql + builders/loaders
├── data/                 # raw/ (gitignored) + README.md explaining the dataset
├── tests/                # standalone test scripts (run instructions fixed in CI)
├── docs/                 # NEW
│   ├── screenshots/      # actual app screenshots (optimised)
│   ├── architecture.md   # Mermaid diagram + data flow
│   ├── api.md            # endpoint reference with examples
│   ├── database.md       # tables, keys, ER diagram
│   ├── analytics.md      # formulas, inputs, interpretations, limitations
│   └── project-overview.md
├── .github/              # NEW: workflows/ci.yml, ISSUE_TEMPLATE/, PR template
├── .env.example          # NEW root: DATABASE_URL, VITE_API_URL, PHARMATRACK_*, SUPABASE_*
├── LICENSE               # NEW — owner choice required
├── CONTRIBUTING.md       # NEW
├── SECURITY.md           # NEW
├── README.md             # REWRITTEN (live demo, screenshots, architecture, setup)
└── DEPLOY.md             # kept, trimmed to deployment runbook
```

`reports/` → either kept as development log (indexed from README) or moved to
`` with link updates — owner choice below.

## 5. Verification already done in this audit

- `python3 tests/test_calculations.py` → PASS
- `python3 tests/test_api.py` → PASS (against local DB; fresh-clone caveat = F2)
- Secret scan over tracked files → clean
- Live site + API re-verified in Phase 16 (200s, SPA routes, assets)

## 6. Decisions needed from owner before Phase 2+

1. **Structure approach** — minimal wrap (recommended) vs keeping `reports/` at root vs full restructure (breaks deploys, not recommended).
2. **License** — MIT / Apache-2.0 / GPL-3.0 / no license (all rights reserved). (Implications explained in chat.)
3. **Fresh-clone data story** — document honestly (web runs vs live API; backend needs own CSVs) vs also generate a tiny labelled synthetic sample under `data/sample/`.
