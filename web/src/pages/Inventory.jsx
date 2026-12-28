import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import {
  Card, DataTable, Donut, Empty, ErrorBox, HBarList, Loader, SearchBox, SectionTitle, ServerPager,
} from '../components';
import {
  STATUS_COLORS, countBy, downloadCSV, fmt1, fmtINR, fmtINRShort, fmtNum, groupSum, statusClass,
} from '../utils';

const STATUSES = ['Healthy', 'Below reorder point', 'Critical (below safety stock)', 'Overstock', 'Stockout'];
const PAGE_SIZE = 100;

export default function Inventory() {
  const { filters, queryKey } = useApp();
  const fp = filterParams(filters);
  // Global topbar search lands here as ?q=… (also updates while on this page).
  const [searchParams] = useSearchParams();
  const [search, setSearch] = useState(searchParams.get('q') || '');
  useEffect(() => {
    const q = searchParams.get('q');
    if (q != null) setSearch(q);
  }, [searchParams]);
  const [status, setStatus] = useState('All');
  const [periodPage, setPeriodPage] = useState(0);
  const [demoDelta, setDemoDelta] = useState({}); // sku_wh_key -> units (DEMO, session-only)

  const snap = useApiData(() => api.snapshot({ ...fp, limit: 1000 }), [queryKey]);
  const period = useApiData(
    () => api.inventory({ ...fp, limit: PAGE_SIZE, offset: periodPage * PAGE_SIZE }),
    [queryKey, periodPage],
  );

  const baseRows = useMemo(() => {
    const rows = (snap.data?.records || []).map((r) => {
      const d = demoDelta[r.sku_wh_key] || 0;
      return d
        ? { ...r, closing_stock: (r.closing_stock || 0) + d, inventory_position: (r.inventory_position || 0) + d }
        : r;
    });
    const q = search.trim().toLowerCase();
    return rows.filter((r) => {
      if (status !== 'All' && r.stock_status !== status) return false;
      if (!q) return true;
      return [r.product_name, r.sku_id, r.sku_wh_key, r.latest_batch_no, r.warehouse_name, r.supplier_name]
        .some((v) => String(v || '').toLowerCase().includes(q));
    });
  }, [snap.data, search, status, demoDelta]);

  const adjust = (key, delta) =>
    setDemoDelta((m) => ({ ...m, [key]: (m[key] || 0) + delta }));

  const demoCount = Object.values(demoDelta).filter(Boolean).length;

  return (
    <>
      <SectionTitle
        eyebrow="Operations"
        title="Inventory"
        desc="Monitor medicine availability and warehouse stock levels at the latest snapshot, then browse the full daily period (219,300 records) with server pagination. DEMO adjustments below are session-only and clearly labelled — source data is never modified."
      >
        <button
          type="button" className="btn btn-primary"
          disabled={!baseRows.length}
          onClick={() => downloadCSV('pharmatrack_inventory_snapshot.csv', baseRows)}
        >
          Download snapshot CSV
        </button>
      </SectionTitle>

      {snap.error && !snap.data ? (
        <ErrorBox message={snap.error} onRetry={snap.refetch} />
      ) : !snap.data ? (
        <Loader label="Loading inventory snapshot…" />
      ) : (
        <>
          <div className="toolbar-row">
            <SearchBox value={search} onChange={setSearch} placeholder="Search medicine, SKU, batch, warehouse…" />
            <span className="spacer" />
            <span className="muted">
              {fmtNum(baseRows.length)} lines · {fmtINRShort(baseRows.reduce((s, r) => s + (r.stock_value_inr || 0), 0))} in view
            </span>
          </div>
          <div className="toolbar-row" role="group" aria-label="Filter by stock status">
            {['All', ...STATUSES].map((s) => (
              <button
                key={s} type="button"
                className={`btn btn-sm ${status === s ? 'btn-primary' : 'btn-ghost'}`}
                onClick={() => setStatus(s)}
              >
                {s === 'All' ? 'All statuses' : s}
                {s !== 'All' && (
                  <> · {fmtNum((snap.data.records || []).filter((r) => r.stock_status === s).length)}</>
                )}
              </button>
            ))}
          </div>

          {demoCount > 0 && (
            <div className="demo-banner">
              <strong>DEMO adjustments active on {demoCount} line(s)</strong> — session-only what-if
              tweaks to closing stock / inventory position (±50 units). They are never written back
              to the database.{' '}
              <button type="button" className="mini-btn" onClick={() => setDemoDelta({})}>Reset demo adjustments</button>
            </div>
          )}

          <Card title="Snapshot lines" sub="Click a column heading to sort. Demo ± buttons adjust stock for what-if review only.">
            <DataTable
              rows={baseRows}
              rowClassName={(r) => (demoDelta[r.sku_wh_key] ? 'row-demo' : undefined)}
              pageSize={15}
              rowKey={(r) => r.sku_wh_key}
              emptyText="No snapshot lines match the current filters and search."
              columns={[
                { key: 'product_name', label: 'Medicine', render: (r) => (<><strong>{r.product_name}</strong><br /><span className="muted cell-sub">{r.sku_id} · {r.category}</span></>) },
                { key: 'warehouse_name', label: 'Warehouse' },
                { key: 'supplier_name', label: 'Supplier', className: 'col-optional' },
                {
                  key: 'closing_stock', label: 'Closing stock', align: 'right',
                  render: (r) => (
                    <span style={{ whiteSpace: 'nowrap' }}>
                      {fmtNum(r.closing_stock)} <span className="muted">demo</span>{' '}
                      <button type="button" className="mini-btn" title="Demo −50 units (session-only)" onClick={() => adjust(r.sku_wh_key, -50)}>−50</button>{' '}
                      <button type="button" className="mini-btn" title="Demo +50 units (session-only)" onClick={() => adjust(r.sku_wh_key, 50)}>+50</button>
                      {demoDelta[r.sku_wh_key] ? <span className="muted"> ({demoDelta[r.sku_wh_key] > 0 ? '+' : ''}{demoDelta[r.sku_wh_key]})</span> : null}
                    </span>
                  ),
                },
                { key: 'days_of_cover', label: 'Cover (days)', align: 'right', fmt: fmt1 },
                { key: 'stock_status', label: 'Status', render: (r) => <span className={statusClass(r.stock_status)}>{r.stock_status}</span> },
                { key: 'stock_value_inr', label: 'Stock value', align: 'right', fmt: fmtINR },
                { key: 'recommended_action', label: 'Recommended action', className: 'col-optional', render: (r) => <span className="muted">{r.recommended_action}</span> },
              ]}
            />
          </Card>

          <div className="grid-2">
            <Card title="Stock status mix" sub="Snapshot lines (before demo adjustments / search)">
              <Donut
                data={countBy(snap.data.records, (r) => r.stock_status).map((d) => ({ ...d, color: STATUS_COLORS[d.name] || '#64748B' }))}
                centerTop={fmtNum(snap.data.records?.length || 0)}
                centerBottom="snapshot lines"
              />
            </Card>
            <Card title="Stock value by warehouse" sub="Snapshot stock value (INR)">
              <HBarList
                data={groupSum(snap.data.records, (r) => r.warehouse_name, (r) => r.stock_value_inr)}
                format={(v) => fmtINRShort(v)}
              />
            </Card>
          </div>
        </>
      )}

      <Card
        title="Full inventory period"
        sub={period.data ? `${fmtNum(period.data.total)} daily records under the current global filters — paged on the server.` : 'Daily records, paged on the server.'}
      >
        {period.error && !period.data ? (
          <ErrorBox message={period.error} onRetry={period.refetch} />
        ) : !period.data ? (
          <Loader label="Loading period records…" />
        ) : (
          <>
            <DataTable
              rows={period.data.records}
              pageSize={PAGE_SIZE}
              rowKey={(r, i) => `${r.sku_wh_key}-${r.date}-${i}`}
              emptyText="No period records under the current filters."
              columns={[
                { key: 'date', label: 'Date' },
                { key: 'product_name', label: 'Medicine', render: (r) => (<><strong>{r.product_name}</strong> <span className="muted">{r.sku_id}</span></>) },
                { key: 'warehouse_id', label: 'Warehouse' },
                { key: 'demand_qty', label: 'Demand', align: 'right', fmt: fmtNum },
                { key: 'issued_qty', label: 'Issued', align: 'right', fmt: fmtNum },
                { key: 'closing_stock', label: 'Closing stock', align: 'right', fmt: fmtNum },
                { key: 'stock_status', label: 'Status', render: (r) => <span className={statusClass(r.stock_status)}>{r.stock_status}</span> },
                { key: 'stock_value_inr', label: 'Value', align: 'right', fmt: fmtINR },
              ]}
            />
            <ServerPager page={periodPage} pageSize={PAGE_SIZE} total={period.data.total} onPage={setPeriodPage} />
            {period.loading && <p className="muted" style={{ marginTop: 8 }}>Refreshing page…</p>}
          </>
        )}
      </Card>
    </>
  );
}
