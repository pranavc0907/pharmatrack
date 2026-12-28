# PharmaTrack Web (primary frontend)

React 18 + Vite 5 + react-router-dom. Landing page at `/` (live stat
chips from the API) and the console under `/app/*`:
Executive Dashboard, Inventory, Expiry Management, Demand Analytics,
Suppliers, Procurement, Alerts & Recommendations, Reports, Settings.
Charts are hand-built SVG components (`src/components.jsx`) — no chart
library. All data comes from the FastAPI service.

```bash
npm install
npm run dev       # http://localhost:5173
npm run build     # production build to dist/
npm run preview   # serve the build on :4173
```

Configuration: `VITE_API_URL` (see `.env.example`). Defaults to the
production API when unset. Deployed on Vercel with Root Directory `web`
(`vercel.json` carries the SPA rewrite); live at
https://pharmatrack-gamma.vercel.app.

Global filters (warehouse/category/supplier/period) and thresholds are
held in `src/store.jsx` and sent as real API parameters. The Settings
page includes a clearly-labelled session-only DEMO ±50% stock
adjustment for training; it is never persisted.
