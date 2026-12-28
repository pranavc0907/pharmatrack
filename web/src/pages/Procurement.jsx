import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Card, DataTable, Empty, ErrorBox, HBarList, KpiCard, Loader, SectionTitle } from '../components';
import { downloadCSV, fmt1, fmtINR, fmtINRShort, fmtNum } from '../utils';

export default function Procurement() {
  const { filters, queryKey } = useApp();
  const proc = useApiData(() => api.procurement(filterParams(filters)), [queryKey]);

  if (proc.error && !proc.data) {
    return (
      <>
        <SectionTitle eyebrow="Operations" title="Procurement Planning" />
        <ErrorBox message={proc.error} onRetry={proc.refetch} />
      </>
    );
  }
  if (!proc.data) return <Loader label="Loading procurement recommendations…" />;

  const recs = proc.data.records || [];
  const totalQty = recs.reduce((s, r) => s + (r.suggested_qty || 0), 0);
  const totalCost = recs.reduce((s, r) => s + (r.estimated_cost_inr || 0), 0);
  const warehousesHit = new Set(recs.map((r) => r.warehouse_name)).size;

  return (
    <>
      <SectionTitle
        eyebrow="Operations"
        title="Procurement Planning"
        desc="Identify replenishment requirements at the current snapshot: lines whose inventory position fell below their reorder point, with suggested quantities (EOQ + gap, capped at max-stock headroom) and estimated cost. No purchase order is ever placed — planning only."
      >
        <button type="button" className="btn btn-primary" disabled={!recs.length}
          onClick={() => downloadCSV('pharmatrack_procurement_recommendations.csv', recs)}>
          Download CSV
        </button>
      </SectionTitle>

      <div className="kpi-grid">
        <KpiCard label="Recommendation lines" value={fmtNum(recs.length)} countTo={recs.length} format={fmtNum} sub="Snapshot lines below reorder point" />
        <KpiCard label="Suggested quantity" value={fmtNum(totalQty)} countTo={totalQty} format={fmtNum} accent="#0E766E" sub="Total units across recommendations" />
        <KpiCard label="Estimated cost" value={fmtINRShort(totalCost)} countTo={totalCost} format={fmtINRShort} accent="#14532D"
          sub={totalCost ? `${fmtINR(totalCost)} at current unit costs` : '—'} />
        <KpiCard label="Warehouses affected" value={fmtNum(warehousesHit)} countTo={warehousesHit} format={fmtNum} accent="#B7791F" sub="Distinct warehouses with a recommendation" />
      </div>

      <div className="grid-2">
        <Card title="Estimated cost by line" sub="Largest recommendations first">
          {recs.length ? (
            <HBarList
              data={[...recs].sort((a, b) => b.estimated_cost_inr - a.estimated_cost_inr).slice(0, 10)
                .map((r) => ({ name: `${r.product_name} · ${r.warehouse_id}`, value: r.estimated_cost_inr }))}
              format={(v) => fmtINRShort(v)}
            />
          ) : <Empty text="No recommendation lines under the current filters." />}
        </Card>
        <Card title="How a recommendation is built" sub="Same rules as analytics/calculations.py">
          <p style={{ lineHeight: 1.65, color: 'var(--ink-2)', marginTop: 0 }}>
            A line qualifies when its <strong>inventory position</strong> (closing stock + on-order)
            is below its <strong>reorder point</strong>. The suggested quantity is the order-up-to gap
            (reorder point − position, plus one EOQ), capped so the position does not exceed the
            <strong> max stock level</strong>. Reorder points are recalculated as
            forecast daily demand × expected lead time + safety stock, so lead-time and
            demand changes flow straight into the plan.
          </p>
          <p className="muted" style={{ marginBottom: 0 }}>
            At the default snapshot only a couple of lines are below reorder point — most of the
            estate is covered. Widen the global filters (e.g. a single warehouse, or an earlier
            period end) to explore more.
          </p>
        </Card>
      </div>

      <Card title="Recommendations" sub="Suggested quantities and estimated costs at current unit costs — review before any real ordering.">
        <DataTable
          rows={recs}
          pageSize={15}
          rowKey={(r) => r.sku_wh_key}
          emptyText="No lines are below their reorder point at this snapshot under the current filters."
          columns={[
            { key: 'product_name', label: 'Medicine', render: (r) => (<><strong>{r.product_name}</strong><br /><span className="muted">{r.sku_id} · {r.category}</span></>) },
            { key: 'warehouse_name', label: 'Warehouse' },
            { key: 'supplier_name', label: 'Supplier', render: (r) => <span className="muted">{r.supplier_name}</span> },
            { key: 'closing_stock', label: 'Closing', align: 'right', fmt: fmtNum },
            { key: 'on_order_qty', label: 'On order', align: 'right', fmt: fmtNum },
            { key: 'inventory_position', label: 'Position', align: 'right', fmt: fmtNum },
            { key: 'reorder_point', label: 'Reorder point', align: 'right', fmt: fmtNum },
            { key: 'suggested_qty', label: 'Suggested qty', align: 'right', render: (r) => <strong>{fmtNum(r.suggested_qty)}</strong> },
            { key: 'estimated_cost_inr', label: 'Est. cost', align: 'right', fmt: fmtINR },
            { key: 'forecast_daily_demand_28d', label: 'Forecast/day', align: 'right', fmt: fmt1 },
            { key: 'expected_lead_time_days', label: 'Lead (days)', align: 'right', fmt: fmtNum },
          ]}
        />
      </Card>
    </>
  );
}
