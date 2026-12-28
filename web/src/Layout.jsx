import { Link, NavLink, Outlet } from 'react-router-dom';
import { useApp } from './store';
import { Field, MultiCheck } from './components';

export function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round">
        <path d="M12 4v16M4 12h16" />
      </svg>
    </span>
  );
}

export function Brand() {
  return (
    <Link to="/" className="brand" aria-label="PharmaTrack home">
      <BrandMark />
      <span>
        <span className="brand-name">PharmaTrack</span>
        <br />
        <span className="brand-sub">Inventory Intelligence</span>
      </span>
    </Link>
  );
}

const NAV = [
  { group: 'Overview', links: [['Executive Dashboard', '/app']] },
  {
    group: 'Operations',
    links: [
      ['Inventory', '/app/inventory'],
      ['Expiry Management', '/app/expiry'],
      ['Demand Analytics', '/app/demand'],
      ['Suppliers', '/app/suppliers'],
      ['Procurement', '/app/procurement'],
    ],
  },
  {
    group: 'Intelligence',
    links: [
      ['Alerts & Recommendations', '/app/alerts'],
      ['Reports', '/app/reports'],
    ],
  },
  { group: 'System', links: [['Settings', '/app/settings']] },
];

const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';

export default function Layout() {
  const { filters, setFilters, meta, metaError, apiAlive, theme, setTheme, activeFilterCount, clearFilters } = useApp();
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Brand />
        <nav className="side-nav" aria-label="Console">
          {NAV.map(({ group, links }) => (
            <div className="nav-group" key={group}>
              <p className="nav-group-title">{group}</p>
              {links.map(([label, to]) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/app'}
                  className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                >
                  {label}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="side-foot">
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            {theme === 'dark' ? '☀ Light theme' : '☾ Dark theme'}
          </button>
          <p className="muted">
            Synthetic demo dataset (2024–2025). Read-only analytics — no
            dispensing or ordering actions are performed.
          </p>
        </div>
      </aside>

      <div className="main-col">
        <header className="topbar">
          <div className="topbar-left">
            <span className="api-pill">
              <span className={`api-dot${meta || apiAlive ? ' ok' : metaError ? ' bad' : ''}`} />
              {meta || apiAlive ? 'Live API connected' : metaError ? 'API unreachable' : 'Connecting to API…'}
            </span>
            {meta && <span className="muted">Snapshot {fmtDate(meta.snapshot_date)}</span>}
          </div>
          <div className="topbar-actions">
            <a className="btn btn-ghost btn-sm" href="https://github.com/pranavc0907/pharmatrack" target="_blank" rel="noreferrer">
              GitHub
            </a>
            <Link className="btn btn-ghost btn-sm" to="/">Landing page</Link>
          </div>
        </header>

        <div className="filterbar" aria-label="Global filters">
          <span className="filterbar-title">
            Global filters{activeFilterCount > 0 ? ` — ${activeFilterCount} active, applying to every page` : ' — apply to every page'}
          </span>
          <MultiCheck label="Warehouses" options={meta?.warehouses || []} selected={filters.warehouses}
            onChange={(v) => setFilters({ ...filters, warehouses: v })} />
          <MultiCheck label="Categories" options={meta?.categories || []} selected={filters.categories}
            onChange={(v) => setFilters({ ...filters, categories: v })} />
          <MultiCheck label="Suppliers" options={meta?.suppliers || []} selected={filters.suppliers}
            onChange={(v) => setFilters({ ...filters, suppliers: v })} />
          <Field label="Period from">
            <input type="date" value={filters.start} onChange={(e) => setFilters({ ...filters, start: e.target.value })} />
          </Field>
          <Field label="Period to">
            <input type="date" value={filters.end} onChange={(e) => setFilters({ ...filters, end: e.target.value })} />
          </Field>
          <button type="button" className="btn btn-ghost btn-sm" disabled={activeFilterCount === 0} onClick={clearFilters}>
            Clear all filters
          </button>
        </div>

        <main className="page">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
