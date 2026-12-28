// PharmaTrack web — formatting + design tokens (ported from the Streamlit
// v6 system in frontend/ui_helpers.py; same colours, same meanings).

export const STATUS_COLORS = {
  Healthy: '#12805C',
  'Below reorder point': '#B7791F',
  'Critical (below safety stock)': '#DC6B24',
  Overstock: '#5B6ABF',
  Stockout: '#B42318',
};

export const BUCKET_COLORS = {
  Expired: '#B42318',
  Critical: '#DC6B24',
  'Near expiry': '#B7791F',
  Safe: '#12805C',
};

export const SEVERITY_COLORS = {
  Critical: '#B42318',
  High: '#DC6B24',
  Medium: '#B7791F',
  Info: '#64748B',
};

export const CAT_PALETTE = [
  '#0E6B5C', '#2F5AA6', '#6D5BB5', '#B7791F', '#12805C',
  '#B42318', '#2C7A8C', '#6B8E3D', '#8A5BA6', '#9A6B2F',
];

const inr0 = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 });
const inr2 = new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const num0 = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 });

export const fmtINR = (v) => (v == null || Number.isNaN(v) ? '—' : `₹${inr0.format(v)}`);
export const fmtINR2 = (v) => (v == null || Number.isNaN(v) ? '—' : `₹${inr2.format(v)}`);

export function fmtINRShort(v) {
  if (v == null || Number.isNaN(v)) return '—';
  const a = Math.abs(v);
  if (a >= 1e7) return `₹${(v / 1e7).toFixed(2)} Cr`;
  if (a >= 1e5) return `₹${(v / 1e5).toFixed(1)} L`;
  if (a >= 1e3) return `₹${(v / 1e3).toFixed(1)}k`;
  return fmtINR(v);
}

export const fmtNum = (v) => (v == null || Number.isNaN(v) ? '—' : num0.format(v));
export const fmt1 = (v) => (v == null || Number.isNaN(v) ? '—' : Number(v).toFixed(1));
export const fmt2 = (v) => (v == null || Number.isNaN(v) ? '—' : Number(v).toFixed(2));
export const fmtPct = (v, d = 1) => (v == null || Number.isNaN(v) ? '—' : `${Number(v).toFixed(d)}%`);

export const slug = (s) =>
  String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export const statusClass = (s) => `badge badge-status-${slug(s)}`;
export const bucketClass = (b) => `badge badge-bucket-${slug(b)}`;
export const severityClass = (s) => `badge badge-sev-${slug(s)}`;

export function expiryBucket(daysToExpiry, nearDays, criticalDays) {
  if (daysToExpiry == null) return 'Safe';
  if (daysToExpiry <= 0) return 'Expired';
  if (daysToExpiry <= criticalDays) return 'Critical';
  if (daysToExpiry <= nearDays) return 'Near expiry';
  return 'Safe';
}

export function groupSum(rows, keyFn, valFn) {
  const m = new Map();
  for (const r of rows || []) {
    const k = keyFn(r);
    m.set(k, (m.get(k) || 0) + (valFn(r) || 0));
  }
  return [...m.entries()]
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value);
}

export function countBy(rows, keyFn) {
  const m = new Map();
  for (const r of rows || []) {
    const k = keyFn(r);
    m.set(k, (m.get(k) || 0) + 1);
  }
  return [...m.entries()]
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value);
}

export function downloadCSV(filename, rows) {
  if (!rows || !rows.length) return;
  const keys = [];
  for (const r of rows) for (const k of Object.keys(r)) if (!keys.includes(k)) keys.push(k);
  const esc = (v) => {
    if (v == null) return '';
    const s = String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csv = [keys.join(','), ...rows.map((r) => keys.map((k) => esc(r[k])).join(','))].join('\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
