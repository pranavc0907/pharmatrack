import { useState } from 'react';
import { Link } from 'react-router-dom';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Card, Donut, ErrorBox, HBarList, KpiCard, Loader, DataTable, Reveal, SectionTitle, useCountUp } from '../components';
import {
  BUCKET_COLORS, STATUS_COLORS, countBy, fmt1, fmt2, fmtINR, fmtINR2, fmtINRShort,
  fmtNum, groupSum, severityClass, statusClass,
} from '../utils';

const SEV_RANK = { Critical: 0, High: 1, Medium: 2, Info: 3 };
const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';
const pad2 = (n) => String(n).padStart(2, '0');
const toISODate = (d) => `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`;

// Greeting line in IST (the operator's timezone), e.g.
// "Good evening · Monday, 28 December 2026 (IST)".
function istGreeting() {
  const now = new Date();
  const hour = parseInt(
    new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', hour: '2-digit', hour12: false }).format(now),
    10,
  ) % 24;
  const word = hour < 12 ? 'Good morning' : hour < 17 ? 'Good afternoon' : 'Good evening';
  const date = new Intl.DateTimeFormat('en-IN', {
    timeZone: 'Asia/Kolkata', weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
  }).format(now);
  return { text: `${word} · ${date} (IST)`, iso: toISODate(now) };
}

export default function Overview() {
  const { filters, settings, queryKey, meta } = useApp();
  const fp = filterParams(filters);
  const kpis = useApiData(() => api.kpis({ ...fp, near_expiry_days: settings.nearDays }), [queryKey]);
  const snap = useApiData(() => api.snapshot({ ...fp, limit: 1000 }), [queryKey]);
  const exp = useApiData(() => api.expiry({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays }), [queryKey]);
  const alerts = useApiData(
    () => api.alerts({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays, poor_on_time_pct: settings.poorOnTime }),
    [queryKey],
  );
  const suppliers = useApiData(() => api.suppliers(), []);

  const [featView, setFeatView] = useState('warehouse');
  const animatedTotal = useCountUp(kpis.data?.total_inventory_value || 0);

  // Previous-period snapshot (30 days before the snapshot date, same
  // warehouse/category/supplier filters) for the featured-card delta.
  const snapDate = kpis.data?.snapshot_date || null;
  const prevDateISO = snapDate
    ? (() => { const d = new Date(`${snapDate}T00:00:00`); d.setDate(d.getDate() - 30); return toISODate(d); })()
    : null;
  const prevSnap = useApiData(
    () => (prevDateISO
      ? api.snapshot({ ...fp, start: prevDateISO, end: prevDateISO, limit: 1000 })
      : Promise.resolve({ records: [] })),
    [queryKey, prevDateISO || ''],
  );

  const firstError = [kpis, snap, exp, alerts, suppliers].find((h) => h.error);
  if (firstError?.error && !kpis.data) {
    return (
      <>
        <SectionTitle eyebrow="Overview" title="Executive Dashboard" />
        <ErrorBox message={firstError.error} onRetry={() => [kpis, snap, exp, alerts, suppliers].forEach((h) => h.refetch())} />
      </>
    );
  }
  if (!kpis.data || !snap.data) return <Loader label="Loading the executive dashboard…" />;

  const k = kpis.data;
  const lines = snap.data.records || [];
  const priority = (alerts.data?.records || []).filter((a) => ['Critical', 'High'].includes(a.severity)).length;
  const statusData = countBy(lines, (r) => r.stock_status).map((d) => ({ ...d, color: STATUS_COLORS[d.name] || '#64748B' }));
  const topValue = [...lines].sort((a, b) => b.stock_value_inr - a.stock_value_inr).slice(0, 8);
  const watchAlerts = [...(alerts.data?.records || [])]
    .sort((a, b) => (SEV_RANK[a.severity] ?? 9) - (SEV_RANK[b.severity] ?? 9))
    .slice(0, 5);
  const worstSuppliers = [...(suppliers.data?.records || [])]
    .sort((a, b) => a.on_time_pct - b.on_time_pct)
    .slice(0, 5)
    .map((s) => ({ name: s.supplier_name, value: s.on_time_pct }));

  const warehouseBars = groupSum(lines, (r) => r.warehouse_name, (r) => r.stock_value_inr);
  const categoryBars = groupSum(lines, (r) => r.category, (r) => r.stock_value_inr);
  const featBars = featView === 'warehouse' ? warehouseBars : categoryBars;
  const prevRecords = prevSnap.data?.records || [];
  const prevTotal = prevRecords.reduce((s, r) => s + (r.stock_value_inr || 0), 0);
  const deltaPct = prevTotal > 0 ? ((k.total_inventory_value - prevTotal) / prevTotal) * 100 : null;
  const greet = istGreeting();

  return (
    <>
      <div className="ov-head">
        <div className="ov-head-main">
          <p className="ov-greet"><time dateTime={greet.iso}>{greet.text}</time></p>
          <h2>Executive Dashboard</h2>
          <p className="ov-desc">
            Monitor inventory health, expiry exposure and supply chain performance across all
            warehouses. Thresholds (near-expiry {settings.nearDays}d, supplier on-time {fmt1(settings.poorOnTime)}%)
            are tuned in Settings.
          </p>
        </div>
        <div className="ov-period" aria-label="Reporting period">
          <span className="ov-period-label">Reporting period</span>
          <strong>{meta ? `${meta.date_min} → ${meta.date_max}` : '—'}</strong>
          <span className="ov-period-sub">Snapshot {fmtDate(k.snapshot_date)} · {fmtNum(k.period_records)} records</span>
        </div>
      </div>

      <Card className="featured-card">
        <div className="featured-grid">
          <div className="featured-main">
            <span className="kpi-label">Total inventory value</span>
            <span className="featured-value">{fmtINRShort(animatedTotal)}</span>
            {deltaPct != null ? (
              <>
                <p className={`featured-delta ${deltaPct >= 0 ? 'up' : 'down'}`}>
                  {deltaPct >= 0 ? '▲' : '▼'} {fmt1(Math.abs(deltaPct))}% vs 30 days earlier
                </p>
                <p className="featured-sub">Previous period ({fmtDate(prevDateISO)}): {fmtINR(prevTotal)}</p>
              </>
            ) : (
              <p className="featured-sub">Comparing with 30 days earlier…</p>
            )}
            <p className="featured-sub">
              Exact snapshot value ({fmtDate(k.snapshot_date)}): <strong>{fmtINR(k.total_inventory_value)}</strong>
            </p>
            {deltaPct != null && (
              <div className="feat-progress-wrap">
                <div
                  className="feat-progress" role="progressbar"
                  aria-label="Previous period value as a share of the snapshot value"
                  aria-valuemin={0} aria-valuemax={100}
                  aria-valuenow={Math.round((prevTotal / k.total_inventory_value) * 100)}
                >
                  <span style={{ width: `${Math.min((prevTotal / k.total_inventory_value) * 100, 100)}%` }} />
                </div>
                <span className="feat-progress-cap">30 days ago → snapshot</span>
              </div>
            )}
            <p className="featured-sub muted">
              {fmtNum(k.n_medicines)} medicines · {fmtNum(k.n_warehouses)} warehouses ·{' '}
              {priority ? `${priority} priority alerts need attention` : 'no priority alerts in view'}
            </p>
          </div>
          <div className="featured-chart">
            <div className="featured-chart-head">
              <span>{featView === 'warehouse' ? 'Stock value by warehouse' : 'Stock value by category'}</span>
              <div className="segmented" role="group" aria-label="Featured chart grouping" data-active={featView}>
                <button
                  type="button" className={featView === 'warehouse' ? 'active' : ''}
                  aria-pressed={featView === 'warehouse'}
                  onClick={() => setFeatView('warehouse')}
                >Warehouse</button>
                <button
                  type="button" className={featView === 'category' ? 'active' : ''}
                  aria-pressed={featView === 'category'}
                  onClick={() => setFeatView('category')}
                >Category</button>
              </div>
            </div>
            <HBarList data={featBars} format={(v) => fmtINRShort(v)} />
            <p className="muted featured-note">At snapshot · {fmtNum(lines.length)} SKU-warehouse lines under current filters</p>
          </div>
        </div>
      </Card>

      <div className="kpi-grid">
        <KpiCard label={`Near-expiry value (≤${settings.nearDays}d)`} value={fmtINRShort(k.near_expiry_value)}
          countTo={k.near_expiry_value} format={fmtINRShort}
          accent="#B7791F" sub="FEFO review queue — see Expiry" />
        <KpiCard label="Inventory turnover" value={`${fmt2(k.turnover)}×`} accent="#0E766E"
          countTo={k.turnover} format={(v) => `${fmt2(v)}×`}
          sub="COGS ÷ average inventory value (period)" />
        <KpiCard label="Stockout days (period)" value={fmtNum(k.stockout_records_period)}
          countTo={k.stockout_records_period} format={fmtNum}
          accent="#B42318" sub="Stockout-flag records across the period" />
        <KpiCard label="Snapshot stockouts" value={fmtNum(k.stockouts_snapshot)}
          countTo={k.stockouts_snapshot} format={fmtNum}
          accent={k.stockouts_snapshot ? '#B42318' : '#12805C'} sub={`${fmtNum(k.period_records)} period records in view`} />
      </div>

      <Reveal>
        <div className="grid-2">
          <Card title="Stock health at snapshot" sub={`${fmtNum(lines.length)} SKU-warehouse lines by stock status`}>
            <Donut data={statusData} centerTop={fmtNum(lines.length)} centerBottom="snapshot lines" />
          </Card>
          <Card title="Expiry exposure" sub={`Buckets: near ≤${settings.nearDays}d · critical ≤${settings.criticalDays}d (associated stock value)`}
            action={<Link className="btn btn-ghost btn-sm" to="/app/expiry">Open Expiry →</Link>}>
            {exp.data ? (
              <>
                <HBarList
                  data={exp.data.buckets.map((b) => ({ name: b.bucket, value: b.associated_value_inr }))}
                  colorFn={(d) => BUCKET_COLORS[d.name]}
                  format={(v) => fmtINRShort(v)}
                />
                <p className="muted" style={{ marginTop: 10 }}>
                  {exp.data.buckets.map((b) => (
                    <span key={b.bucket} style={{ marginRight: 16 }}>
                      <strong style={{ color: BUCKET_COLORS[b.bucket] }}>{b.bucket}</strong> {fmtNum(b.lines)} lines · {fmtINR2(b.associated_value_inr)}
                    </span>
                  ))}
                </p>
              </>
            ) : <Loader compact label="Loading expiry buckets…" />}
          </Card>
        </div>
      </Reveal>

      <Reveal>
        <div className="grid-2">
          <Card title="Top medicines by stock value" sub="Highest-value lines at the current snapshot"
            action={<Link className="btn btn-ghost btn-sm" to="/app/inventory">Full inventory →</Link>}>
            <DataTable
              pageSize={8}
              rows={topValue}
              rowKey={(r) => r.sku_wh_key}
              columns={[
                { key: 'product_name', label: 'Medicine', render: (r) => (<><strong>{r.product_name}</strong> <span className="muted">{r.sku_id} · {r.category}</span></>) },
                { key: 'warehouse_name', label: 'Warehouse' },
                { key: 'stock_status', label: 'Status', render: (r) => <span className={statusClass(r.stock_status)}>{r.stock_status}</span> },
                { key: 'stock_value_inr', label: 'Stock value', align: 'right', fmt: fmtINR },
              ]}
            />
          </Card>
          <Card title="Needs attention" sub="Highest-severity operational alerts at the snapshot"
            action={<Link className="btn btn-ghost btn-sm" to="/app/alerts">All alerts →</Link>}>
            {alerts.data ? (
              watchAlerts.length ? watchAlerts.map((a) => (
                <div className="alert-card" key={a.alert_id} style={{ '--sev': a.severity === 'Critical' ? '#B42318' : a.severity === 'High' ? '#DC6B24' : '#B7791F' }}>
                  <h4><span className={severityClass(a.severity)}>{a.severity}</span> {a.entity}</h4>
                  <p>{a.metric}</p>
                  <p className="muted">{a.warehouse} · {a.supplier}</p>
                </div>
              )) : <p className="muted">No priority alerts under the current filters and thresholds.</p>
            ) : <Loader compact label="Loading alerts…" />}
          </Card>
        </div>
      </Reveal>

      <Reveal>
        <Card title="Supplier reliability — watch list" sub={`Lowest on-time delivery % (policy threshold ${fmt1(settings.poorOnTime)}%). Every supplier is currently below it.`}
          action={<Link className="btn btn-ghost btn-sm" to="/app/suppliers">Supplier scorecard →</Link>}>
          {suppliers.data ? (
            <HBarList
              data={worstSuppliers}
              colorFn={(d) => (d.value < settings.poorOnTime ? '#DC6B24' : '#12805C')}
              format={(v) => `${fmt1(v)}%`}
            />
          ) : <Loader compact label="Loading supplier scorecard…" />}
        </Card>
      </Reveal>
    </>
  );
}
