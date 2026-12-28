import { useEffect, useMemo, useRef, useState } from 'react';

// ------------------------------------------------------------ motion hooks --

// Subtle count-up for KPI numbers: animates on mount and whenever the real
// value changes (from the currently displayed value), 700ms ease-out cubic.
// Respects prefers-reduced-motion (instant). Formatting stays with the caller.
export function useCountUp(target, duration = 700) {
  const [val, setVal] = useState(0);
  const prevRef = useRef(0);
  useEffect(() => {
    const from = prevRef.current;
    const to = Number(target) || 0;
    if (from === to) { setVal(to); return; }
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      prevRef.current = to; setVal(to); return;
    }
    let raf;
    const start = performance.now();
    const step = (now) => {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      setVal(from + (to - from) * eased);
      if (t < 1) raf = requestAnimationFrame(step);
      else prevRef.current = to;
    };
    raf = requestAnimationFrame(step);
    return () => { cancelAnimationFrame(raf); prevRef.current = to; };
  }, [target, duration]);
  return val;
}

// One-shot scroll reveal: fades/slides content in the first time it enters
// the viewport. Transform/opacity only; disabled under reduced-motion (CSS).
export function Reveal({ children, delay = 0 }) {
  const ref = useRef(null);
  const [visible, setVisible] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) { setVisible(true); return; }
    const ob = new IntersectionObserver(
      ([entry]) => { if (entry.isIntersecting) { setVisible(true); ob.disconnect(); } },
      { threshold: 0.1 },
    );
    ob.observe(el);
    return () => ob.disconnect();
  }, []);
  return (
    <div ref={ref} className={`reveal${visible ? ' reveal-visible' : ''}`} style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  );
}

// ---------------------------------------------------------------- charts --

export function Donut({ data, size = 190, centerTop, centerBottom, thickness = 26 }) {
  const total = data.reduce((s, d) => s + (d.value || 0), 0);
  const r = (size - thickness) / 2;
  const C = 2 * Math.PI * r;
  let offset = 0;
  return (
    <div className="donut-wrap">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="donut-svg">
        <circle cx={size / 2} cy={size / 2} r={r} className="donut-track" />
        {total > 0 &&
          data.map((d) => {
            const len = (d.value / total) * C;
            const seg = (
              <circle
                key={d.name}
                cx={size / 2}
                cy={size / 2}
                r={r}
                fill="none"
                stroke={d.color}
                strokeWidth={thickness}
                strokeDasharray={`${Math.max(len - 1.5, 0)} ${C - len + 1.5}`}
                strokeDashoffset={-offset}
                transform={`rotate(-90 ${size / 2} ${size / 2})`}
              >
                <title>{`${d.name}: ${d.value}`}</title>
              </circle>
            );
            offset += len;
            return seg;
          })}
        {centerTop !== undefined && (
          <>
            <text x="50%" y="47%" textAnchor="middle" className="donut-center-top">{centerTop}</text>
            <text x="50%" y="59%" textAnchor="middle" className="donut-center-bottom">{centerBottom || ''}</text>
          </>
        )}
      </svg>
      <ul className="chart-legend">
        {data.map((d) => (
          <li key={d.name}>
            <span className="legend-dot" style={{ background: d.color }} />
            <span className="legend-name">{d.name}</span>
            <span className="legend-value">{d.label ?? d.value}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function HBarList({ data, colorFn, format, max }) {
  const top = max || Math.max(...data.map((d) => d.value || 0), 1);
  return (
    <div className="hbar-list">
      {data.map((d) => (
        <div className="hbar-row" key={d.name}>
          <span className="hbar-name" title={d.name}>{d.name}</span>
          <span className="hbar-track">
            <span
              className="hbar-fill"
              style={{ width: `${Math.min(((d.value || 0) / top) * 100, 100)}%`, background: colorFn ? colorFn(d) : 'var(--accent)' }}
            />
          </span>
          <span className="hbar-value">{format ? format(d.value) : d.value}</span>
        </div>
      ))}
      {!data.length && <p className="muted">No data for the current filters.</p>}
    </div>
  );
}

export function VBar({ data, colorFn, format }) {
  const top = Math.max(...data.map((d) => d.value || 0), 1);
  return (
    <div className="vbar-chart">
      {data.map((d) => (
        <div className="vbar-col" key={d.name} title={`${d.name}: ${format ? format(d.value) : d.value}`}>
          <span className="vbar-value">{format ? format(d.value) : d.value}</span>
          <span
            className="vbar-bar"
            style={{ height: `${Math.max((d.value / top) * 100, 2)}%`, background: colorFn ? colorFn(d) : 'var(--accent)' }}
          />
          <span className="vbar-name">{d.name}</span>
        </div>
      ))}
    </div>
  );
}

export function Sparkline({ values, color = 'var(--accent)' }) {
  if (!values?.length) return null;
  const w = 120, h = 36, pad = 2;
  const max = Math.max(...values), min = Math.min(...values);
  const span = max - min || 1;
  const pts = values
    .map((v, i) => `${pad + (i * (w - pad * 2)) / Math.max(values.length - 1, 1)},${h - pad - ((v - min) / span) * (h - pad * 2)}`)
    .join(' ');
  return (
    <svg className="sparkline" viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" aria-hidden="true">
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2" />
    </svg>
  );
}

export function Bubble({ points, xLabel, yLabel }) {
  const W = 560, H = 300, L = 52, B = 44, T = 14, R = 14;
  const xs = points.map((p) => p.x), ys = points.map((p) => p.y);
  const xMax = Math.max(...xs, 1) * 1.05, yMax = Math.max(...ys, 0.01) * 1.08;
  const sx = (x) => L + (x / xMax) * (W - L - R);
  const sy = (y) => H - B - (y / yMax) * (H - T - B);
  const rMax = Math.max(...points.map((p) => p.r || 0), 1);
  return (
    <svg className="bubble-chart" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${yLabel} vs ${xLabel}`}>
      {[0.25, 0.5, 0.75, 1].map((f) => (
        <g key={f}>
          <line x1={L} x2={W - R} y1={sy(yMax * f)} y2={sy(yMax * f)} className="grid-line" />
          <text x={L - 8} y={sy(yMax * f) + 4} textAnchor="end" className="axis-text">{(yMax * f).toFixed(1)}</text>
        </g>
      ))}
      {[0, 0.25, 0.5, 0.75, 1].map((f) => (
        <text key={f} x={sx(xMax * f)} y={H - B + 17} textAnchor="middle" className="axis-text">
          {xMax > 20 ? Math.round(xMax * f) : (xMax * f).toFixed(1)}
        </text>
      ))}
      <line x1={L} x2={W - R} y1={H - B} y2={H - B} className="axis-line" />
      <text x={L + (W - L - R) / 2} y={H - 8} textAnchor="middle" className="axis-text">{xLabel}</text>
      <text x={14} y={H / 2} textAnchor="middle" className="axis-text" transform={`rotate(-90 14 ${H / 2})`}>{yLabel}</text>
      {points.map((p, i) => (
        <circle key={i} cx={sx(p.x)} cy={sy(p.y)} r={4 + (p.r / rMax) * 16}
          fill={p.color || 'var(--accent)'} opacity="0.55" stroke={p.color || 'var(--accent)'}>
          <title>{p.label}</title>
        </circle>
      ))}
    </svg>
  );
}

// -------------------------------------------------------------------- ui --

export function Card({ title, sub, action, children, className = '' }) {
  return (
    <section className={`card ${className}`}>
      {(title || action) && (
        <header className="card-head">
          <div>
            {title && <h3>{title}</h3>}
            {sub && <p>{sub}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function KpiCard({ label, value, sub, accent, countTo, format }) {
  const animated = useCountUp(countTo ?? 0);
  const display = countTo != null ? (format ? format(animated) : animated) : value;
  return (
    <div className="kpi-card" style={accent ? { '--kpi-accent': accent } : undefined}>
      <span className="kpi-label">{label}</span>
      <span className="kpi-value">{display}</span>
      {sub && <span className="kpi-sub">{sub}</span>}
    </div>
  );
}

export function SectionTitle({ eyebrow, title, desc, children }) {
  return (
    <div className="section-title">
      <div>
        {eyebrow && <span className="eyebrow">{eyebrow}</span>}
        <h2>{title}</h2>
        {desc && <p>{desc}</p>}
      </div>
      {children && <div className="section-title-actions">{children}</div>}
    </div>
  );
}

// Skeleton loading (Phase 9): shimmering placeholder blocks that mirror the
// KPI-grid + card layout, so the page doesn't jump when data lands.
export function Loader({ label = 'Loading from the PharmaTrack API…', compact = false }) {
  if (compact) {
    return (
      <div className="loader-pro" role="status" aria-live="polite">
        <div className="sk" aria-hidden="true" style={{ marginBottom: 0 }}>
          <span className="sk-line sk-w60" />
          <span className="sk-line sk-w100" />
          <span className="sk-line sk-w85" />
        </div>
        <p>{label}</p>
      </div>
    );
  }
  return (
    <div className="loader-pro" role="status" aria-live="polite">
      <div className="kpi-grid" aria-hidden="true">
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="sk">
            <span className="sk-line sk-w40" />
            <span className="sk-line sk-w70 sk-lg" />
            <span className="sk-line sk-w55" />
          </div>
        ))}
      </div>
      <div className="sk sk-card" aria-hidden="true">
        <span className="sk-line sk-w30" />
        <span className="sk-line sk-w100" />
        <span className="sk-line sk-w85" />
        <span className="sk-line sk-w60" />
      </div>
      <p>{label}</p>
      <small>First call may take ~15 seconds while the API wakes up.</small>
    </div>
  );
}

export function ErrorBox({ message, onRetry }) {
  return (
    <div className="error-box" role="alert">
      <strong>Couldn’t load this view.</strong>
      <p>{message}</p>
      <p className="muted">
        Check your connection, then retry. The console reads live from the
        PharmaTrack API (Supabase Postgres) — the Streamlit app remains
        available as a fallback.
      </p>
      {onRetry && (
        <button type="button" className="btn btn-primary" onClick={onRetry}>Retry</button>
      )}
    </div>
  );
}

export function Empty({ text }) {
  return <div className="empty">{text}</div>;
}

export function DataTable({ columns, rows, emptyText = 'No rows match the current filters.', rowKey, rowClassName, pageSize = 15 }) {
  const [sort, setSort] = useState(null);
  const [page, setPage] = useState(0);
  useEffect(() => { setPage(0); }, [rows]);

  const sorted = useMemo(() => {
    if (!sort) return rows || [];
    const col = columns.find((c) => c.key === sort.key);
    const mul = sort.dir === 'asc' ? 1 : -1;
    return [...(rows || [])].sort((a, b) => {
      const va = col?.get ? col.get(a) : a[sort.key];
      const vb = col?.get ? col.get(b) : b[sort.key];
      if (va == null) return 1;
      if (vb == null) return -1;
      if (typeof va === 'number' && typeof vb === 'number') return (va - vb) * mul;
      return String(va).localeCompare(String(vb)) * mul;
    });
  }, [rows, sort, columns]);

  const pages = Math.max(1, Math.ceil(sorted.length / pageSize));
  const safePage = Math.min(page, pages - 1);
  const view = sorted.slice(safePage * pageSize, safePage * pageSize + pageSize);

  const toggleSort = (key) =>
    setSort((s) => (s?.key === key ? { key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key, dir: 'desc' }));

  if (!rows?.length) return <Empty text={emptyText} />;
  return (
    <div>
      <div className="data-table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              {columns.map((c) => (
                <th key={c.key} className={`${c.align === 'right' ? 'num ' : ''}${c.className || ''}`}>
                  <button type="button" className="th-sort" onClick={() => toggleSort(c.key)} title="Sort">
                    {c.label}
                    {sort?.key === c.key ? (sort.dir === 'asc' ? ' ▲' : ' ▼') : ''}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {view.map((r, i) => (
              <tr key={rowKey ? rowKey(r, i) : i} className={rowClassName ? rowClassName(r, i) : undefined}>
                {columns.map((c) => (
                  <td key={c.key} className={`${c.align === 'right' ? 'num' : ''} ${c.className || ''}`}>
                    {c.render ? c.render(r) : c.fmt ? c.fmt(r[c.key], r) : r[c.key] ?? '—'}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {sorted.length > pageSize && (
        <div className="pager">
          <button type="button" className="btn btn-ghost" disabled={safePage === 0} onClick={() => setPage(safePage - 1)}>← Prev</button>
          <span>Page {safePage + 1} of {pages} · {sorted.length.toLocaleString('en-IN')} rows</span>
          <button type="button" className="btn btn-ghost" disabled={safePage >= pages - 1} onClick={() => setPage(safePage + 1)}>Next →</button>
        </div>
      )}
    </div>
  );
}

export function ServerPager({ page, pageSize, total, onPage }) {
  const pages = Math.max(1, Math.ceil((total || 0) / pageSize));
  return (
    <div className="pager">
      <button type="button" className="btn btn-ghost" disabled={page === 0} onClick={() => onPage(page - 1)}>← Prev</button>
      <span>Page {page + 1} of {pages.toLocaleString('en-IN')} · {(total || 0).toLocaleString('en-IN')} records</span>
      <button type="button" className="btn btn-ghost" disabled={page >= pages - 1} onClick={() => onPage(page + 1)}>Next →</button>
    </div>
  );
}

export function SearchBox({ value, onChange, placeholder = 'Search…' }) {
  return (
    <label className="search-box">
      <span aria-hidden="true">⌕</span>
      <input type="search" value={value} placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)} aria-label={placeholder} />
    </label>
  );
}

export function Field({ label, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

export function MultiCheck({ label, options, selected, onChange }) {
  const toggle = (opt) =>
    onChange(selected.includes(opt) ? selected.filter((s) => s !== opt) : [...selected, opt]);
  return (
    <details className="multi-check">
      <summary>
        {label}
        {selected.length > 0 && <span className="chip-count">{selected.length}</span>}
      </summary>
      <div className="multi-check-list">
        {options.map((o) => (
          <label key={o} className="check-row">
            <input type="checkbox" checked={selected.includes(o)} onChange={() => toggle(o)} />
            {o}
          </label>
        ))}
        {!options.length && <span className="muted">Loading options…</span>}
      </div>
    </details>
  );
}
