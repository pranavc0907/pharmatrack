// PharmaTrack web — API client for the FastAPI backend (Phase 8).
// Backend: backend/main.py deployed on Vercel + Supabase Postgres.
// Override the base URL with VITE_API_URL (see .env.example); the production
// API is the default so the deployed website works with zero config.

export const API_BASE = (
  import.meta.env.VITE_API_URL || 'https://pharmatrack-api-pranavc123.vercel.app'
).replace(/\/+$/, '');

async function fetchJSON(path, params) {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) {
    if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
  }
  const url = `${API_BASE}${path}${qs.toString() ? `?${qs}` : ''}`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API request failed (${res.status}) — ${path}`);
  return res.json();
}

// Global sidebar filters (AppContext) -> API query params.
export function filterParams(f) {
  if (!f) return {};
  return {
    warehouses: f.warehouses?.length ? f.warehouses.join(',') : undefined,
    categories: f.categories?.length ? f.categories.join(',') : undefined,
    suppliers: f.suppliers?.length ? f.suppliers.join(',') : undefined,
    start: f.start || undefined,
    end: f.end || undefined,
  };
}

export const api = {
  meta: () => fetchJSON('/api/meta'),
  kpis: (p) => fetchJSON('/api/kpis', p),
  snapshot: (p) => fetchJSON('/api/inventory/snapshot', p),
  inventory: (p) => fetchJSON('/api/inventory', p),
  purchaseOrders: (p) => fetchJSON('/api/purchase-orders', p),
  policy: () => fetchJSON('/api/dim/policy'),
  dimSuppliers: () => fetchJSON('/api/dim/suppliers'),
  expiry: (p) => fetchJSON('/api/expiry', p),
  demand: (p) => fetchJSON('/api/demand', p),
  suppliers: () => fetchJSON('/api/suppliers'),
  procurement: (p) => fetchJSON('/api/procurement', p),
  alerts: (p) => fetchJSON('/api/alerts', p),
};
