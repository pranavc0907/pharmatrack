import { useMemo, useState } from 'react';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Bubble, Card, DataTable, ErrorBox, Field, HBarList, KpiCard, Loader, SearchBox, SectionTitle } from '../components';
import { downloadCSV, fmt1, fmt2, fmtNum, groupSum } from '../utils';

const VELOCITY_COLORS = { 'Fast-moving': '#12805C', Moderate: '#B7791F', 'Slow-moving': '#64748B' };
const fmtBig = (v) => {
  if (v == null) return '—';
  if (Math.abs(v) >= 1e6) return `${(v / 1e6).toFixed(1)}M`;
  if (Math.abs(v) >= 1e3) return `${(v / 1e3).toFixed(1)}k`;
  return fmtNum(v);
};

export default function Demand() {
  const { filters, queryKey } = useApp();
  const [search, setSearch] = useState('');
  const [velocity, setVelocity] = useState('All');
  const demand = useApiData(() => api.demand(filterParams(filters)), [queryKey]);

  const rows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return (demand.data?.records || []).filter((r) => {
      if (velocity !== 'All' && r.velocity_class !== velocity) return false;
      if (!q) return true;
      return [r.product_name, r.sku_id, r.sku_wh_key, r.category, r.warehouse_id]
        .some((v) => String(v || '').toLowerCase().includes(q));
    });
  }, [demand.data, search, velocity]);

  if (demand.error && !demand.data) {
    return (
      <>
        <SectionTitle eyebrow="Operations" title="Demand Analytics" />
        <ErrorBox message={demand.error} onRetry={demand.refetch} />
      </>
    );
  }
  if (!demand.data) return <Loader label="Loading demand analytics…" />;

  const all = demand.data.records || [];
  const totalDemand = all.reduce((s, r) => s + (r.total_demand || 0), 0);
  const totalUnfulfilled = all.reduce((s, r) => s + (r.total_unfulfilled || 0), 0);
  const bubblePoints = [...all]
    .sort((a, b) => b.total_demand - a.total_demand)
    .slice(0, 80)
    .map((r) => ({
      x: r.avg_daily_demand || 0,
      y: r.demand_cv || 0,
      r: r.total_demand || 0,
      color: VELOCITY_COLORS[r.velocity_class] || '#14532D',
      label: `${r.product_name} (${r.sku_id}) · ${r.warehouse_id} — avg ${fmt1(r.avg_daily_demand)}/day, CV ${fmt2(r.demand_cv)}, total demand ${fmtNum(r.total_demand)}`,
    }));

  return (
    <>
      <SectionTitle
        eyebrow="Operations"
        title="Demand Analytics"
        desc="Understand medicine movement and demand patterns over the selected period. No ML — documented rules only: velocity classes are quartile-based on average daily demand, joined with ABC-XYZ policy segments."
      >
        <button type="button" className="btn btn-primary" disabled={!rows.length}
          onClick={() => downloadCSV('pharmatrack_demand_summary.csv', rows)}>
          Download CSV
        </button>
      </SectionTitle>

      <div className="kpi-grid">
        <KpiCard label="SKU-warehouse lines" value={fmtNum(all.length)} countTo={all.length} format={fmtNum} sub="Demand summaries in view" />
        <KpiCard label="Total demand (period)" value={fmtBig(totalDemand)} countTo={totalDemand} format={fmtBig} accent="#0E766E" sub={`${fmtNum(totalDemand)} units requested`} />
        <KpiCard label="Unfulfilled demand" value={fmtBig(totalUnfulfilled)} countTo={totalUnfulfilled} format={fmtBig} accent="#B42318"
          sub={totalDemand ? `${fmt2((totalUnfulfilled / totalDemand) * 100)}% of demand could not be met` : '—'} />
        <KpiCard label="Fast-moving lines" value={fmtNum(all.filter((r) => r.velocity_class === 'Fast-moving').length)}
          countTo={all.filter((r) => r.velocity_class === 'Fast-moving').length} format={fmtNum}
          accent="#12805C" sub="Top-quartile average daily demand" />
      </div>

      <div className="grid-2">
        <Card title="Demand by category (period)" sub="Total requested units per therapeutic category">
          <HBarList data={groupSum(all, (r) => r.category, (r) => r.total_demand)} format={fmtBig} />
        </Card>
        <Card title="Demand variability" sub="Top 80 lines by total demand · bubble = total demand · colour = velocity class">
          <Bubble points={bubblePoints} xLabel="Average daily demand (units)" yLabel="Demand CV (std ÷ mean)" />
        </Card>
      </div>

      <Card title={`Demand by SKU-warehouse — ${fmtNum(rows.length)} lines`} sub="Click a heading to sort. Unfulfilled demand is highlighted where present.">
        <div className="toolbar-row">
          <SearchBox value={search} onChange={setSearch} placeholder="Search medicine, SKU, category…" />
          <Field label="Velocity class">
            <select className="input" value={velocity} onChange={(e) => setVelocity(e.target.value)} aria-label="Velocity class">
              <option value="All">All velocity classes</option>
              <option value="Fast-moving">Fast-moving</option>
              <option value="Moderate">Moderate</option>
              <option value="Slow-moving">Slow-moving</option>
            </select>
          </Field>
        </div>
        <DataTable
          rows={rows}
          pageSize={15}
          rowKey={(r) => r.sku_wh_key}
          emptyText="No demand lines match the current filters and search."
          columns={[
            { key: 'product_name', label: 'Medicine', render: (r) => (<><strong>{r.product_name}</strong><br /><span className="muted cell-sub">{r.sku_id} · {r.warehouse_id}</span></>) },
            { key: 'category', label: 'Category' },
            { key: 'avg_daily_demand', label: 'Avg daily demand', align: 'right', fmt: fmt1 },
            { key: 'total_demand', label: 'Total demand', align: 'right', fmt: fmtNum },
            { key: 'total_issued', label: 'Total issued', align: 'right', fmt: fmtNum },
            {
              key: 'total_unfulfilled', label: 'Unfulfilled', align: 'right',
              render: (r) => (r.total_unfulfilled > 0
                ? <strong style={{ color: '#B42318' }}>{fmtNum(r.total_unfulfilled)}</strong>
                : fmtNum(r.total_unfulfilled)),
            },
            { key: 'demand_cv', label: 'Demand CV', align: 'right', fmt: fmt2 },
            {
              key: 'velocity_class', label: 'Velocity',
              render: (r) => <span className="badge" style={{ color: VELOCITY_COLORS[r.velocity_class] }}>{r.velocity_class}</span>,
            },
            { key: 'abc_xyz_segment', label: 'ABC-XYZ' },
            { key: 'recommended_strategy', label: 'Recommended strategy', className: 'col-optional', render: (r) => <span className="muted">{r.recommended_strategy}</span> },
          ]}
        />
      </Card>
    </>
  );
}
