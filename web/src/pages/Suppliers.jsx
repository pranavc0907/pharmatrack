import { useMemo } from 'react';
import { api } from '../api';
import { useApp, useApiData } from '../store';
import { Card, DataTable, ErrorBox, HBarList, KpiCard, Loader, SectionTitle } from '../components';
import { fmt1, fmt2, fmtINR, fmtINRShort, fmtNum, groupSum } from '../utils';

function OnTimeBar({ value, threshold }) {
  const pct = Math.max(0, Math.min(100, value || 0));
  const color = pct < threshold ? '#DC6B24' : '#12805C';
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }}>
      <span className="pct-bar" style={{ width: 86 }}>
        <span className="pct-fill" style={{ width: `${pct}%`, background: color }} />
        <span className="pct-marker" style={{ left: `${threshold}%` }} title={`Policy threshold ${threshold}%`} />
      </span>
      <strong>{fmt1(value)}%</strong>
    </span>
  );
}

export default function Suppliers() {
  const { settings } = useApp();
  const score = useApiData(() => api.suppliers(), []);
  const dims = useApiData(() => api.dimSuppliers(), []);
  const pos = useApiData(() => api.purchaseOrders({ limit: 10000, offset: 0 }), []);

  const poRows = pos.data?.records || [];
  const poBySupplier = useMemo(() => {
    const m = new Map();
    for (const p of poRows) {
      const cur = m.get(p.supplier_name) || { name: p.supplier_name, pos: 0, open: 0, late: 0, value: 0 };
      cur.pos += 1;
      if (!p.actual_delivery_date) cur.open += 1;
      if (p.is_late) cur.late += 1;
      cur.value += p.ordered_value_inr || 0;
      m.set(p.supplier_name, cur);
    }
    return [...m.values()].sort((a, b) => b.value - a.value);
  }, [poRows]);

  if (score.error && !score.data) {
    return (
      <>
        <SectionTitle eyebrow="Operations" title="Suppliers" />
        <ErrorBox message={score.error} onRetry={() => { score.refetch(); dims.refetch(); pos.refetch(); }} />
      </>
    );
  }
  if (!score.data) return <Loader label="Loading supplier scorecards…" />;

  const perf = score.data.records || [];
  const below = perf.filter((s) => s.on_time_pct < settings.poorOnTime).length;
  const openPos = poRows.filter((p) => !p.actual_delivery_date).length;

  return (
    <>
      <SectionTitle
        eyebrow="Operations"
        title="Suppliers"
        desc={`Supplier scorecards over all ${fmtNum(poRows.length || 7612)} purchase orders in the dataset. The red marker is the on-time policy threshold (${fmt1(settings.poorOnTime)}% — tunable in Settings); every supplier currently sits below it, which is itself a finding.`}
      />

      <div className="kpi-grid">
        <KpiCard label="Suppliers in view" value={fmtNum(perf.length)} countTo={perf.length} format={fmtNum} sub="All scored suppliers" />
        <KpiCard label="Purchase orders" value={fmtNum(poRows.length || perf.reduce((s, x) => s + x.total_pos, 0))}
          countTo={poRows.length || perf.reduce((s, x) => s + x.total_pos, 0)} format={fmtNum} sub="Across the dataset period" />
        <KpiCard label="Open purchase orders" value={pos.data ? fmtNum(openPos) : '—'}
          countTo={pos.data ? openPos : undefined} format={fmtNum} accent="#B7791F"
          sub="Ordered, not yet delivered (actual date empty)" />
        <KpiCard label={`Below ${fmt1(settings.poorOnTime)}% on-time`} value={fmtNum(below)} countTo={below} format={fmtNum} accent="#DC6B24"
          sub="Suppliers under the policy threshold" />
      </div>

      <Card title="Supplier performance scorecard" sub="Sorted by on-time % ascending (weakest first), as scored by the API.">
        <DataTable
          rows={perf}
          pageSize={8}
          rowKey={(r) => r.supplier_id}
          columns={[
            { key: 'supplier_name', label: 'Supplier', render: (r) => (<><strong>{r.supplier_name}</strong><br /><span className="muted">{r.supplier_id}</span></>) },
            { key: 'total_pos', label: 'Total POs', align: 'right', fmt: fmtNum },
            { key: 'received_pos', label: 'Received', align: 'right', fmt: fmtNum },
            { key: 'open_pos', label: 'Open', align: 'right', fmt: fmtNum },
            { key: 'on_time_pct', label: `On-time % (marker: ${fmt1(settings.poorOnTime)}%)`, render: (r) => <OnTimeBar value={r.on_time_pct} threshold={settings.poorOnTime} /> },
            {
              key: 'avg_actual_lead_days', label: 'Avg lead · delay (days)', align: 'right',
              render: (r) => `${fmt1(r.avg_actual_lead_days)}d · ${fmt1(r.avg_delay_days)}d`,
            },
            { key: 'avg_fill_rate_pct', label: 'Fill rate %', align: 'right', fmt: fmt1 },
            { key: 'total_ordered_value_inr', label: 'Ordered value', align: 'right', fmt: (v) => fmtINRShort(v) },
          ]}
        />
      </Card>

      <div className="grid-2">
        <Card title="Ordered value by supplier" sub="Sum of ordered_value_inr across all purchase orders">
          {pos.data ? (
            <HBarList data={groupSum(poRows, (r) => r.supplier_name, (r) => r.ordered_value_inr)} format={(v) => fmtINRShort(v)} />
          ) : <Loader label="Loading purchase orders…" />}
        </Card>
        <Card title="Purchase-order behaviour by supplier" sub="Open = no actual delivery date yet · Late = delivered after expected date">
          {pos.data ? (
            <DataTable
              rows={poBySupplier}
              pageSize={8}
              rowKey={(r) => r.name}
              columns={[
                { key: 'name', label: 'Supplier' },
                { key: 'pos', label: 'POs', align: 'right', fmt: fmtNum },
                { key: 'open', label: 'Open', align: 'right', fmt: fmtNum },
                { key: 'late', label: 'Late', align: 'right', fmt: fmtNum },
                { key: 'value', label: 'Ordered value', align: 'right', fmt: fmtINR },
              ]}
            />
          ) : <Loader label="Loading purchase orders…" />}
        </Card>
      </div>

      <Card title="Supplier directory (dimension)" sub="Planned lead-time profile, delivery reliability and cold-chain capability from dim_supplier.">
        {dims.data ? (
          <DataTable
            rows={dims.data.records || []}
            pageSize={8}
            rowKey={(r) => r.supplier_id}
            columns={[
              { key: 'supplier_id', label: 'ID' },
              { key: 'supplier_name', label: 'Supplier', render: (r) => <strong>{r.supplier_name}</strong> },
              {
                key: 'planned_lead_time_mean_days', label: 'Planned lead (mean ± SD days)', align: 'right',
                render: (r) => `${fmt1(r.planned_lead_time_mean_days)} ± ${fmt1(r.lead_time_sd_days)}`,
              },
              { key: 'delivery_reliability', label: 'Delivery reliability', align: 'right', fmt: fmt2 },
              {
                key: 'cold_chain_capable', label: 'Cold-chain capable', align: 'right',
                render: (r) => (r.cold_chain_capable ? 'Yes' : 'No'),
              },
            ]}
          />
        ) : dims.error ? (
          <ErrorBox message={dims.error} onRetry={dims.refetch} />
        ) : <Loader label="Loading supplier directory…" />}
      </Card>
    </>
  );
}
