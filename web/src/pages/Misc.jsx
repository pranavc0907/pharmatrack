import { useState } from 'react';
import { api, API_BASE, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Card, ErrorBox, Field, Loader, SectionTitle } from '../components';
import { downloadCSV, fmt1, fmt2, fmtINR2, fmtNum } from '../utils';

const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';

// ---------------------------------------------------------------- reports --
export function Reports() {
  const { filters, settings, queryKey } = useApp();
  const fp = filterParams(filters);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState(null);

  const kpis = useApiData(() => api.kpis({ ...fp, near_expiry_days: settings.nearDays }), [queryKey]);
  const exp = useApiData(() => api.expiry({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays }), [queryKey]);
  const alerts = useApiData(
    () => api.alerts({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays, poor_on_time_pct: settings.poorOnTime }),
    [queryKey],
  );
  const suppliers = useApiData(() => api.suppliers(), []);

  const datasets = [
    { key: 'snapshot', title: 'Inventory snapshot', desc: 'Latest snapshot lines (global filters apply).', file: 'pharmatrack_inventory_snapshot.csv', fetch: () => api.snapshot({ ...fp, limit: 1000 }).then((d) => d.records) },
    { key: 'demand', title: 'Demand summary', desc: 'SKU-warehouse demand, velocity and ABC-XYZ segments.', file: 'pharmatrack_demand_summary.csv', fetch: () => api.demand(fp).then((d) => d.records) },
    { key: 'procurement', title: 'Procurement recommendations', desc: 'Lines below reorder point with suggested quantities.', file: 'pharmatrack_procurement_recommendations.csv', fetch: () => api.procurement(fp).then((d) => d.records) },
    { key: 'alerts', title: 'Alerts', desc: 'Rule-based alerts under the current thresholds.', file: 'pharmatrack_alerts.csv', fetch: () => api.alerts({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays, poor_on_time_pct: settings.poorOnTime }).then((d) => d.records) },
    { key: 'suppliers', title: 'Supplier scorecard', desc: 'On-time, fill-rate and lead-time performance per supplier.', file: 'pharmatrack_supplier_scorecard.csv', fetch: () => api.suppliers().then((d) => d.records) },
    { key: 'pos', title: 'Purchase orders', desc: 'All 7,612 purchase orders with dimension names (large file).', file: 'pharmatrack_purchase_orders.csv', fetch: () => api.purchaseOrders({ limit: 10000, offset: 0 }).then((d) => d.records) },
    { key: 'policy', title: 'SKU-warehouse policy', desc: 'ABC/XYZ classes, review periods and service-level targets.', file: 'pharmatrack_policy.csv', fetch: () => api.policy().then((d) => d.records) },
  ];

  const download = async (ds) => {
    setBusy(ds.key);
    setError(null);
    try {
      const rows = await ds.fetch();
      downloadCSV(ds.file, rows);
    } catch (e) {
      setError(`${ds.title}: ${e.message}`);
    } finally {
      setBusy('');
    }
  };

  const worst = suppliers.data?.records
    ? [...suppliers.data.records].sort((a, b) => a.on_time_pct - b.on_time_pct)[0]
    : null;
  const priority = (alerts.data?.records || []).filter((a) => ['Critical', 'High'].includes(a.severity)).length;

  return (
    <>
      <SectionTitle
        eyebrow="Intelligence"
        title="Reports"
        desc="Download live datasets as CSV (generated from the API under the current global filters and thresholds), or print the executive summary below."
      >
        <button type="button" className="btn btn-primary no-print" onClick={() => window.print()}>
          Print executive summary
        </button>
      </SectionTitle>

      {error && <ErrorBox message={error} onRetry={() => setError(null)} />}

      <div className="feature-grid" style={{ marginBottom: 18 }}>
        {datasets.map((ds) => (
          <div className="card" key={ds.key} style={{ marginBottom: 0 }}>
            <h3 style={{ marginTop: 0 }}>{ds.title}</h3>
            <p className="muted" style={{ lineHeight: 1.55 }}>{ds.desc}</p>
            <button type="button" className="btn btn-sm" disabled={busy === ds.key} onClick={() => download(ds)}>
              {busy === ds.key ? 'Preparing…' : 'Download CSV'}
            </button>
          </div>
        ))}
      </div>

      <Card title="Executive summary" sub="Snapshot position under the current filters and thresholds — use Print for a clean copy.">
        {!kpis.data ? <Loader label="Loading summary…" /> : (
          <dl className="kv">
            <div><dt>Snapshot date</dt><dd>{fmtDate(kpis.data.snapshot_date)}</dd></div>
            <div><dt>Inventory value</dt><dd>{fmtINR2(kpis.data.total_inventory_value)}</dd></div>
            <div><dt>Near-expiry value (≤{settings.nearDays}d)</dt><dd>{fmtINR2(kpis.data.near_expiry_value)}</dd></div>
            <div><dt>Medicines · Warehouses</dt><dd>{fmtNum(kpis.data.n_medicines)} · {fmtNum(kpis.data.n_warehouses)}</dd></div>
            <div><dt>Inventory turnover</dt><dd>{fmt2(kpis.data.turnover)}×</dd></div>
            <div><dt>Stockout records (period)</dt><dd>{fmtNum(kpis.data.stockout_records_period)}</dd></div>
            <div><dt>Expiry buckets (lines)</dt><dd>{exp.data ? exp.data.buckets.map((b) => `${b.bucket} ${fmtNum(b.lines)}`).join(' · ') : '—'}</dd></div>
            <div><dt>Alerts</dt><dd>{alerts.data ? `${fmtNum(alerts.data.rows)} total · ${fmtNum(priority)} priority` : '—'}</dd></div>
            <div><dt>Weakest supplier on-time</dt><dd>{worst ? `${worst.supplier_name} — ${fmt1(worst.on_time_pct)}%` : '—'}</dd></div>
            <div><dt>Active global filters</dt><dd>
              {[filters.warehouses.length ? `Warehouses: ${filters.warehouses.join(', ')}` : '',
                filters.categories.length ? `Categories: ${filters.categories.join(', ')}` : '',
                filters.suppliers.length ? `Suppliers: ${filters.suppliers.join(', ')}` : '',
                filters.start ? `From ${filters.start}` : '',
                filters.end ? `To ${filters.end}` : '',
              ].filter(Boolean).join(' · ') || 'None (all data)'}
            </dd></div>
          </dl>
        )}
      </Card>
    </>
  );
}

// ---------------------------------------------------------------- settings --
export function Settings() {
  const { filters, clearFilters, activeFilterCount, settings, setSettings, theme, setTheme, meta, metaError } = useApp();
  const [test, setTest] = useState(null);

  const clamp = (v, lo, hi, fallback) => {
    const n = Number(v);
    return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : fallback;
  };
  const setNum = (key, v, lo, hi) => setSettings({ ...settings, [key]: clamp(v, lo, hi, settings[key]) });

  const runTest = async () => {
    setTest({ state: 'testing' });
    try {
      const m = await api.meta();
      setTest({ state: 'ok', text: `Connected — ${fmtNum(m.sku_wh_lines)} SKU-warehouse lines, snapshot ${fmtDate(m.snapshot_date)}.` });
    } catch (e) {
      setTest({ state: 'bad', text: `Could not reach the API: ${e.message}` });
    }
  };

  return (
    <>
      <SectionTitle
        eyebrow="System"
        title="Settings"
        desc="Thresholds feed the live API (expiry buckets, alerts and supplier watch-lists) and persist in this browser. Filters are global — they apply to every console page."
      />

      <div className="grid-2">
        <Card title="Alert & expiry thresholds" sub="Sent to /api/expiry, /api/alerts and /api/kpis on every page">
          <Field label={`Near-expiry window — ${settings.nearDays} days`}>
            <input type="range" min="30" max="730" step="10" value={settings.nearDays}
              onChange={(e) => setNum('nearDays', e.target.value, 30, 730)} />
          </Field>
          <Field label="Near-expiry window (days)">
            <input type="number" min="30" max="730" step="10" value={settings.nearDays}
              onChange={(e) => setNum('nearDays', e.target.value, 30, 730)} />
          </Field>
          <Field label={`Critical-expiry window — ${settings.criticalDays} days`}>
            <input type="range" min="0" max="180" step="5" value={settings.criticalDays}
              onChange={(e) => setNum('criticalDays', e.target.value, 0, 180)} />
          </Field>
          <Field label="Critical-expiry window (days)">
            <input type="number" min="0" max="180" step="5" value={settings.criticalDays}
              onChange={(e) => setNum('criticalDays', e.target.value, 0, 180)} />
          </Field>
          <Field label={`Supplier on-time alert threshold — ${settings.poorOnTime}%`}>
            <input type="range" min="50" max="100" step="1" value={settings.poorOnTime}
              onChange={(e) => setNum('poorOnTime', e.target.value, 50, 100)} />
          </Field>
          <Field label="Supplier on-time threshold (%)">
            <input type="number" min="50" max="100" step="1" value={settings.poorOnTime}
              onChange={(e) => setNum('poorOnTime', e.target.value, 50, 100)} />
          </Field>
          <p className="muted">
            Defaults (180d / 30d / 80%) reproduce the audited dashboard: 2 near-expiry lines
            worth {fmtINR2(1105083.28)}, 118 alerts, all 8 suppliers below threshold.
          </p>
          <button type="button" className="btn btn-ghost btn-sm"
            onClick={() => setSettings({ nearDays: 180, criticalDays: 30, poorOnTime: 80 })}>
            Reset thresholds to defaults
          </button>
        </Card>

        <Card title="Connection" sub="This console is a thin client — all data and maths live server-side">
          <dl className="kv">
            <div><dt>API base URL</dt><dd style={{ wordBreak: 'break-all' }}>{API_BASE}</dd></div>
            <div><dt>Status</dt><dd>{meta ? `Connected (snapshot ${fmtDate(meta.snapshot_date)})` : metaError ? `Unreachable — ${metaError}` : 'Connecting…'}</dd></div>
            <div><dt>Stack</dt><dd>React + Vite → FastAPI (Vercel) → Supabase Postgres</dd></div>
          </dl>
          <div className="toolbar-row" style={{ marginTop: 14 }}>
            <button type="button" className="btn btn-primary btn-sm" onClick={runTest}>
              {test?.state === 'testing' ? 'Testing…' : 'Test connection'}
            </button>
            <a className="btn btn-ghost btn-sm" href={`${API_BASE}/api/meta`} target="_blank" rel="noreferrer">Open /api/meta</a>
          </div>
          {test && test.state !== 'testing' && (
            <p style={{ color: test.state === 'ok' ? 'var(--accent)' : 'var(--red)', fontWeight: 600 }}>{test.text}</p>
          )}
        </Card>
      </div>

      <div className="grid-2">
        <Card title="Global filters" sub="Applied to every console page via API query parameters">
          <dl className="kv">
            <div><dt>Active filters</dt><dd>{activeFilterCount ? `${activeFilterCount} active` : 'None — showing all data'}</dd></div>
            <div><dt>Warehouses</dt><dd>{filters.warehouses.join(', ') || 'All'}</dd></div>
            <div><dt>Categories</dt><dd>{filters.categories.join(', ') || 'All'}</dd></div>
            <div><dt>Suppliers</dt><dd>{filters.suppliers.join(', ') || 'All'}</dd></div>
            <div><dt>Period</dt><dd>{filters.start || '…'} → {filters.end || '…'}</dd></div>
          </dl>
          <button type="button" className="btn btn-ghost btn-sm" style={{ marginTop: 12 }} disabled={!activeFilterCount} onClick={clearFilters}>
            Clear all filters
          </button>
        </Card>

        <Card title="Appearance & about" sub="Theme persists locally; dataset facts come from /api/meta">
          <div className="toolbar-row">
            <button type="button" className={`btn btn-sm ${theme === 'light' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setTheme('light')}>Light</button>
            <button type="button" className={`btn btn-sm ${theme === 'dark' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => setTheme('dark')}>Dark</button>
          </div>
          <dl className="kv">
            <div><dt>Dataset span</dt><dd>{meta ? `${fmtDate(meta.date_min)} → ${fmtDate(meta.date_max)}` : '—'}</dd></div>
            <div><dt>SKU-warehouse lines</dt><dd>{meta ? fmtNum(meta.sku_wh_lines) : '—'}</dd></div>
            <div><dt>Medicines</dt><dd>{meta ? fmtNum(meta.sku_count) : '—'}</dd></div>
          </dl>
          <p className="muted" style={{ lineHeight: 1.6 }}>
            Honesty notes: expiry bucket values are <em>associated</em> SKU-warehouse stock values
            (the source has no per-batch quantity). Inventory demo adjustments (±50 units) are
            session-only what-ifs. Procurement never places a purchase order. The original
            Streamlit edition remains in the repository as <code>frontend/app.py</code>.
          </p>
        </Card>
      </div>
    </>
  );
}
