import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { api } from './api';

// Global app state: sidebar filters, alert/expiry thresholds (Settings),
// and light/dark theme — persisted to localStorage so choices survive reloads,
// mirroring the Streamlit app's sidebar + Settings behaviour.
const AppCtx = createContext(null);

const DEFAULTS = {
  filters: { warehouses: [], categories: [], suppliers: [], start: '', end: '' },
  settings: { nearDays: 180, criticalDays: 30, poorOnTime: 80 },
  theme: 'light',
};

function loadInitial() {
  try {
    const raw = localStorage.getItem('pharmatrack-web');
    if (!raw) return DEFAULTS;
    const saved = JSON.parse(raw);
    return {
      filters: { ...DEFAULTS.filters, ...(saved.filters || {}) },
      settings: { ...DEFAULTS.settings, ...(saved.settings || {}) },
      theme: saved.theme === 'dark' ? 'dark' : 'light',
    };
  } catch {
    return DEFAULTS;
  }
}

export function AppProvider({ children }) {
  const [initial] = useState(loadInitial);
  const [filters, setFilters] = useState(initial.filters);
  const [settings, setSettings] = useState(initial.settings);
  const [theme, setTheme] = useState(initial.theme);
  const [meta, setMeta] = useState(null);
  const [metaError, setMetaError] = useState(null);
  // True as soon as ANY API call succeeds — /api/meta makes five sequential
  // DB round-trips and can lag behind page data; the status pill should
  // reflect real connectivity, not just that one slow call.
  const [apiAlive, setApiAlive] = useState(false);

  useEffect(() => {
    let alive = true;
    api
      .meta()
      .then((m) => { if (alive) { setMeta(m); setApiAlive(true); } })
      .catch((e) => alive && setMetaError(e.message));
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem('pharmatrack-web', JSON.stringify({ filters, settings, theme }));
    } catch { /* private mode — state just won't persist */ }
  }, [filters, settings, theme]);

  const value = useMemo(
    () => ({
      filters, setFilters,
      settings, setSettings,
      theme, setTheme,
      meta, metaError, apiAlive, setApiAlive,
      queryKey: JSON.stringify({ filters, settings }),
      clearFilters: () => setFilters(DEFAULTS.filters),
      activeFilterCount:
        filters.warehouses.length + filters.categories.length +
        filters.suppliers.length + (filters.start ? 1 : 0) + (filters.end ? 1 : 0),
    }),
    [filters, settings, theme, meta, metaError, apiAlive],
  );
  return <AppCtx.Provider value={value}>{children}</AppCtx.Provider>;
}

export const useApp = () => useContext(AppCtx);

// Generic data-fetching hook for API pages. `deps` should include the app
// queryKey plus any page-local params (page number, search terms handled
// client-side don't belong here).
export function useApiData(fn, deps) {
  const app = useContext(AppCtx);
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    fn()
      .then((data) => {
        if (alive) {
          setState({ data, loading: false, error: null });
          app?.setApiAlive?.(true);
        }
      })
      .catch((e) => alive && setState({ data: null, loading: false, error: e.message }));
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { ...state, refetch: () => setTick((t) => t + 1) };
}
