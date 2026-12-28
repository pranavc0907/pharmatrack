# PharmaTrack Backend (FastAPI)

`main.py` serves the analytics core over HTTP — 14 read-only GET
endpoints (`/health` + 13 under `/api/*`; see
[docs/api.md](../docs/api.md)). `data_access.py` runs portable SQL
against SQLite locally or PostgreSQL when `DATABASE_URL` is set.

```bash
pip install -r requirements.txt        # from repo root
python database/build_database.py      # needs data/raw/*.csv (see ../data/README.md)
uvicorn backend.main:app --port 8000   # Swagger UI at /docs
python tests/test_api.py               # from repo root; needs the built DB
```

In production the same code runs as Vercel serverless functions
(`api/index.py`, `api/[...slug].py` — identical copies required by
Vercel routing; `DATABASE_URL` is a sensitive env var) against Supabase
Postgres. CORS is `*` for this public read-only prototype — see
[SECURITY.md](../SECURITY.md) before adding any authenticated endpoint.
