import { Link } from 'react-router-dom';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Card, Donut, ErrorBox, HBarList, KpiCard, Loader, DataTable, SectionTitle } from '../components';
import {
  BUCKET_COLORS, STATUS_COLORS, countBy, fmt1, fmt2, fmtINR, fmtINR2, fmtINRShort,
  fmtNum, severityClass, statusClass,
} from '../utils';

const SEV_RANK = { Critical: 0, High: 1, Medium: 2, Info: 3 };
const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';

export default function Overview() {
  const { filters, settings, queryKey } = useApp();
  const fp = filterParams(filters);
  const kpis = useApiData(() => api.kpis({ ...fp, near_expiry_days: settings.nearDays }), [queryKey]);
  const snap = useApiData(() => api.snapshot({ ...fp, limit: 1000 }), [queryKey]);
  const exp = useApiData(() => api.expiry({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays }), [queryKey]);
  const alerts = useApiData(
    () => api.alerts({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays, poor_on_time_pct: settings.poorOnTime }),
    [queryKey],
  );
  const suppliers = useApiData(() => api.suppliers(), []);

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

  return (
    <>
      <SectionTitle
        eyebrow="Overview"
        title="Executive Dashboard"
        desc={`Live snapshot as of ${fmtDate(k.snapshot_date)} — audited KPIs from the PharmaTrack API. Global filters in the bar above apply here. Thresholds (near-expiry ${settings.nearDays}d, supplier on-time ${settings.poorOnTime}%) are tuned in Settings.`}
      >
        <Link className="btn btn-primary" to="/app/alerts">
          Alerts{priority ? ` · ${priority} priority` : ''}
        </Link>
      </SectionTitle>

      <div className="kpi-grid">
        <KpiCard label="Inventory value" value={fmtINRShort(k.total_inventory_value)}
          countTo={k.total_inventory_value} format={fmtINRShort}
          sub={`${fmtNum(k.n_medicines)} medicines · ${fmtNum(k.n_warehouses)} warehouses`} />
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
    </>
  );
}
