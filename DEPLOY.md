# Deploying the PharmaTrack frontend publicly (Streamlit Community Cloud)

> **Superseded (Phases 8–16):** the primary public website is live — the
> React + Vite app in `web/` at <https://pharmatrack-gamma.vercel.app>
> (Vercel project `pharmatrack`, Root Directory `web`; see
> `docs/development-log/phase16_publish.md`). This Streamlit Cloud guide
> remains valid only for the fallback Streamlit edition.

The frontend (`frontend/app.py`) talks to the live FastAPI backend on Vercel
(`https://pharmatrack-api-pranavc123.vercel.app`, backed by Supabase Postgres).
`frontend/data_loader.py` reads `PHARMATRACK_API_URL` /
`PHARMATRACK_DATA_SOURCE` from environment variables **or** Streamlit secrets,
so no code change is needed for the cloud deploy — just configuration.

## Steps (~3 minutes)

1. Go to <https://share.streamlit.io> and sign in with GitHub
   (account `pranavc0907`).
2. Click **Create app** (or **New app**).
3. Fill in:
   - **Repository:** `pranavc0907/pharmatrack`
   - **Branch:** `main`
   - **Main file path:** `frontend/app.py`
4. Click **Advanced settings** → **Secrets**, and paste:

   ```toml
   PHARMATRACK_API_URL = "https://pharmatrack-api-pranavc123.vercel.app"
   PHARMATRACK_DATA_SOURCE = "api"
   ```

5. Click **Deploy!** First build installs `requirements.txt` and can take a
   few minutes. Your public URL looks like
   `https://pharmatrack-<hash>.streamlit.app`.

## Notes

- **First load per page:** the Inventory page streams 219,300 rows from the
  API (~1 min on the free tier); other pages are near-instant after the API
  warms up (Vercel cold start ~10–15 s).
- **No database file needed in the repo:** raw CSVs and `data/pharmatrack.db`
  are gitignored. The cloud app is API-only, exactly like the local
  `PHARMATRACK_DATA_SOURCE=api` mode. If the API were unreachable, the
  SQLite fallback would fail on Cloud (no DB file) — the API is the source
  of truth once deployed.
- **Updating:** push to `main` on GitHub; grant the app a reboot from the
  Streamlit Cloud dashboard if it does not auto-refresh.
- **Secrets:** the API URL is not sensitive. Never put the Supabase
  credentials in Streamlit secrets — they belong only in Vercel env vars.
- **Local run against the live API:** copy `.streamlit/secrets.toml.example`
  to `.streamlit/secrets.toml`, then `streamlit run frontend/app.py`.

Background: `docs/development-log/phase7_supabase_vercel.md` (API/database deployment),
`docs/development-log/phase6_integration.md` (frontend↔API integration).
