import { useMemo, useState } from 'react';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Card, Empty, ErrorBox, Field, HBarList, KpiCard, Loader, SearchBox, SectionTitle } from '../components';
import { CAT_PALETTE, SEVERITY_COLORS, countBy, fmtNum, severityClass } from '../utils';

const SEV_ORDER = ['Critical', 'High', 'Medium', 'Info'];

export default function Alerts() {
  const { filters, settings, queryKey } = useApp();
  const [severity, setSeverity] = useState('All');
  const [type, setType] = useState('All');
  const [search, setSearch] = useState('');

  const alerts = useApiData(
    () => api.alerts({
      ...filterParams(filters),
      near_days: settings.nearDays,
      critical_days: settings.criticalDays,
      poor_on_time_pct: settings.poorOnTime,
    }),
    [queryKey],
  );

  const all = alerts.data?.records || [];
  const types = useMemo(() => [...new Set(all.map((a) => a.alert_type))].sort(), [all]);
  const rows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return all.filter((a) => {
      if (severity !== 'All' && a.severity !== severity) return false;
      if (type !== 'All' && a.alert_type !== type) return false;
      if (!q) return true;
      return [a.entity, a.metric, a.warehouse, a.supplier, a.alert_type]
        .some((v) => String(v || '').toLowerCase().includes(q));
    });
  }, [all, severity, type, search]);

  if (alerts.error && !alerts.data) {
    return (
      <>
        <SectionTitle eyebrow="Intelligence" title="Alerts & Recommendations" />
        <ErrorBox message={alerts.error} onRetry={alerts.refetch} />
      </>
    );
  }
  if (!alerts.data) return <Loader label="Loading alerts…" />;

  const sevCounts = Object.fromEntries(countBy(all, (a) => a.severity).map((d) => [d.name, d.value]));
  const typeData = countBy(all, (a) => a.alert_type).map((d, i) => ({ ...d, color: CAT_PALETTE[i % CAT_PALETTE.length] }));

  return (
    <>
      <SectionTitle
        eyebrow="Intelligence"
        title="Alerts & Recommendations"
        desc={`Important operational issues requiring attention — rule-based, computed from the current snapshot and supplier scorecard. Thresholds: near-expiry ≤ ${settings.nearDays}d, critical ≤ ${settings.criticalDays}d, supplier on-time < ${settings.poorOnTime}% (tune in Settings).`}
      />

      <div className="kpi-grid">
        {SEV_ORDER.map((s) => (
          <KpiCard key={s} label={`${s} alerts`} value={fmtNum(sevCounts[s] || 0)} countTo={sevCounts[s] || 0} format={fmtNum} accent={SEVERITY_COLORS[s]} sub="Under current filters" />
        ))}
        <KpiCard label="Total alerts" value={fmtNum(all.length)} countTo={all.length} format={fmtNum} accent="#14532D" sub="All severities" />
      </div>

      <Card title="Alerts by type" sub="What is driving the queue">
        <HBarList data={typeData} colorFn={(d) => d.color} format={(v) => fmtNum(v)} />
      </Card>

      <div className="toolbar-row">
        <SearchBox value={search} onChange={setSearch} placeholder="Search entity, warehouse, supplier…" />
        <Field label="Severity">
          <select className="input" value={severity} onChange={(e) => setSeverity(e.target.value)} aria-label="Severity">
            <option value="All">All severities</option>
            {SEV_ORDER.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </Field>
        <Field label="Alert type">
          <select className="input" value={type} onChange={(e) => setType(e.target.value)} aria-label="Alert type">
            <option value="All">All types</option>
            {types.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </Field>
        <span className="spacer" />
        <span className="muted">Showing {fmtNum(rows.length)} of {fmtNum(all.length)} alerts</span>
      </div>

      {rows.length ? rows.map((a) => (
        <div className="alert-card" key={a.alert_id} style={{ '--sev': SEVERITY_COLORS[a.severity] || '#64748B' }}>
          <h4>
            <span className={severityClass(a.severity)}>{a.severity}</span>
            <span className="badge" style={{ color: '#64748B' }}>{a.alert_type}</span>
            {a.entity}
          </h4>
          <p><strong>Metric:</strong> {a.metric}</p>
          <p><strong>Recommended action:</strong> {a.recommended_action}</p>
          <p className="muted">{a.warehouse} · {a.supplier} · {a.alert_date}</p>
        </div>
      )) : (
        <Empty text="No alerts match the current filters and thresholds. Try widening the global filters or thresholds in Settings." />
      )}
    </>
  );
}
