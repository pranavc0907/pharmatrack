# Contributing to PharmaTrack

PharmaTrack is a portfolio/open-source prototype. Contributions that keep
it accurate, tested and documented are welcome.

## Ground rules

- **Do not change analytics semantics silently.** `analytics/calculations.py`
  is the single source of every number. Formula changes need tests and a
  note in `docs/analytics.md`.
- **Never commit secrets or data.** No `.env`, database files, raw CSVs,
  tokens or passwords — see `.gitignore` and `.env.example`.
- **Match the existing patterns.** Pure functions in the analytics layer,
  portable SQL in the data-access layer, API params over frontend-only fixes.
- **Two frontends share one API.** Behaviour changes should work in the
  React app; keep the Streamlit edition compiling too.

## Setup

```bash
# Web app (no dataset needed — uses the live API by default)
cd web && npm install && npm run dev

# Backend (needs data/raw/*.csv; see data/README.md)
pip install -r requirements.txt
python database/build_database.py
uvicorn backend.main:app --port 8000
```

## Before opening a PR

```bash
python tests/test_calculations.py
python -m py_compile analytics/calculations.py backend/main.py backend/data_access.py
cd web && npm run build
```

(`tests/test_api.py` additionally requires the built database — see the
Testing section of the root README.)

## Pull requests

- One logical change per PR; describe the *why*, not just the what.
- Update docs when behaviour, endpoints or formulas change
  (`docs/api.md`, `docs/analytics.md`, README screenshots if UI changed).
- Note any change to the duplicated Vercel entrypoints
  (`api/index.py` ≡ `api/[...slug].py`) — they must stay identical.

## Reporting bugs

Use the bug-report issue template: steps to reproduce, expected vs
actual, and the exact filter set/snapshot date. Remember this is
synthetic-data software — reports from the live demo are welcome.
