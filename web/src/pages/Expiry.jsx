import { useMemo, useState } from 'react';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { Card, DataTable, Donut, ErrorBox, Field, HBarList, KpiCard, Loader, SearchBox, SectionTitle } from '../components';
import { BUCKET_COLORS, bucketClass, downloadCSV, expiryBucket, fmtINR, fmtINRShort, fmtNum } from '../utils';

export default function Expiry() {
  const { filters, settings, queryKey } = useApp();
  const fp = filterParams(filters);
  const [bucket, setBucket] = useState('attention');
  const [search, setSearch] = useState('');

  const exp = useApiData(
    () => api.expiry({ ...fp, near_days: settings.nearDays, critical_days: settings.criticalDays }),
    [queryKey],
  );
  const snap = useApiData(() => api.snapshot({ ...fp, limit: 1000 }), [queryKey]);

  const rows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return (snap.data?.records || [])
      .map((r) => ({ ...r, bucket: expiryBucket(r.days_to_expiry_latest_batch, settings.nearDays, settings.criticalDays) }))
      .filter((r) => {
        if (bucket === 'attention' && r.bucket === 'Safe') return false;
        if (!['attention', 'all'].includes(bucket) && r.bucket !== bucket) return false;
        if (!q) return true;
        return [r.product_name, r.sku_id, r.latest_batch_no, r.warehouse_name]
          .some((v) => String(v || '').toLowerCase().includes(q));
      })
      .sort((a, b) => (a.days_to_expiry_latest_batch ?? 1e9) - (b.days_to_expiry_latest_batch ?? 1e9));
  }, [snap.data, bucket, search, settings.nearDays, settings.criticalDays]);

  if (exp.error && !exp.data) {
    return (
      <>
        <SectionTitle eyebrow="Operations" title="Expiry Management" />
        <ErrorBox message={exp.error} onRetry={() => { exp.refetch(); snap.refetch(); }} />
      </>
    );
  }
  if (!exp.data || !snap.data) return <Loader label="Loading expiry intelligence…" />;

  const buckets = exp.data.buckets;
  const totalLines = buckets.reduce((s, b) => s + b.lines, 0);

  return (
    <>
      <SectionTitle
        eyebrow="Operations"
        title="Expiry Management"
        desc={`Monitor shelf-life exposure and prioritise inventory review (FEFO — first-expiry, first-out). Buckets: Expired ≤ 0d · Critical ≤ ${settings.criticalDays}d · Near expiry ≤ ${settings.nearDays}d · Safe beyond. Tune thresholds in Settings.`}
      >
        <button type="button" className="btn btn-primary" disabled={!rows.length}
          onClick={() => downloadCSV('pharmatrack_expiry_lines.csv', rows)}>
          Download lines CSV
        </button>
      </SectionTitle>

      <div className="kpi-grid">
        {buckets.map((b) => (
          <KpiCard
            key={b.bucket}
            label={`${b.bucket} — lines`}
            value={fmtNum(b.lines)}
            countTo={b.lines} format={fmtNum}
            sub={`${fmtINRShort(b.associated_value_inr)} associated stock value`}
            accent={BUCKET_COLORS[b.bucket]}
          />
        ))}
      </div>

      <div className="grid-2">
        <Card title="Lines by expiry bucket" sub="SKU-warehouse lines at the snapshot">
          <Donut
            data={buckets.map((b) => ({ name: b.bucket, value: b.lines, color: BUCKET_COLORS[b.bucket], label: fmtNum(b.lines) }))}
            centerTop={fmtNum(totalLines)}
            centerBottom="snapshot lines"
          />
        </Card>
        <Card title="Associated stock value by bucket" sub="SKU-warehouse stock value of lines in each bucket (the source has no per-batch quantity, so values are associated, not batch-exact)">
          <HBarList
            data={buckets.map((b) => ({ name: b.bucket, value: b.associated_value_inr }))}
            colorFn={(d) => BUCKET_COLORS[d.name]}
            format={(v) => fmtINRShort(v)}
          />
        </Card>
      </div>

      <Card title="Expiry lines — FEFO review queue" sub="Soonest-expiring latest batches first. Change the bucket or search to widen the queue.">
        <div className="toolbar-row">
          <Field label="Expiry bucket">
            <select className="input" value={bucket} onChange={(e) => setBucket(e.target.value)} aria-label="Expiry bucket">
              <option value="attention">Attention needed (non-safe)</option>
              <option value="all">All buckets</option>
              <option value="Expired">Expired</option>
              <option value="Critical">Critical</option>
              <option value="Near expiry">Near expiry</option>
              <option value="Safe">Safe</option>
            </select>
          </Field>
          <SearchBox value={search} onChange={setSearch} placeholder="Search medicine, SKU, batch…" />
          <span className="spacer" />
          <span className="muted">{fmtNum(rows.length)} lines in queue</span>
        </div>
        <DataTable
          rows={rows}
          pageSize={15}
          rowKey={(r) => r.sku_wh_key}
          emptyText="No lines in this bucket under the current filters — good news: nothing is expiring soonest under these thresholds."
          columns={[
            { key: 'product_name', label: 'Medicine', render: (r) => (<><strong>{r.product_name}</strong><br /><span className="muted">{r.sku_id} · {r.category}</span></>) },
            { key: 'warehouse_name', label: 'Warehouse' },
            { key: 'latest_batch_no', label: 'Latest batch' },
            { key: 'latest_batch_expiry_date', label: 'Expiry date' },
            { key: 'days_to_expiry_latest_batch', label: 'Days left', align: 'right', fmt: (v) => fmtNum(v) },
            { key: 'bucket', label: 'Bucket', render: (r) => <span className={bucketClass(r.bucket)}>{r.bucket}</span> },
            { key: 'closing_stock', label: 'Closing stock', align: 'right', fmt: (v) => fmtNum(v) },
            { key: 'stock_value_inr', label: 'Stock value', align: 'right', fmt: fmtINR },
          ]}
        />
      </Card>
    </>
  );
}
