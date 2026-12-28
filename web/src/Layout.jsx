import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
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

// Small inline stroke icons (24px grid) so the sidebar reads like a product
// nav instead of a plain text list.
const ic = (children) => (
  <svg className="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {children}
  </svg>
);
const ICONS = {
  dashboard: ic(<><rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" /><rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" /></>),
  inventory: ic(<><path d="M21 8l-9-5-9 5v8l9 5 9-5V8z" /><path d="M3 8l9 5 9-5" /><path d="M12 13v8" /></>),
  expiry: ic(<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>),
  demand: ic(<><path d="M4 20h16" /><path d="M7 20v-6" /><path d="M12 20V6" /><path d="M17 20v-9" /></>),
  suppliers: ic(<><path d="M3 7h11v9H3z" /><path d="M14 10h4l3 3v3h-7" /><circle cx="7" cy="18" r="1.8" /><circle cx="17" cy="18" r="1.8" /></>),
  procurement: ic(<><circle cx="9" cy="20" r="1.6" /><circle cx="17" cy="20" r="1.6" /><path d="M3 4h2l2.4 12h10.2L20 8H6" /></>),
  alerts: ic(<><path d="M18 8a6 6 0 10-12 0c0 7-3 8-3 8h18s-3-1-3-8" /><path d="M10.3 21a2 2 0 003.4 0" /></>),
  reports: ic(<><path d="M7 3h7l4 4v14H7z" /><path d="M14 3v4h4" /><path d="M9.5 12h5" /><path d="M9.5 16h5" /></>),
  settings: ic(<><path d="M4 7h9" /><circle cx="17" cy="7" r="2" /><path d="M20 7h-1" /><path d="M4 12h3" /><circle cx="11" cy="12" r="2" /><path d="M13 12h7" /><path d="M4 17h11" /><circle cx="19" cy="17" r="2" /></>),
};

const NAV = [
  { group: 'Overview', links: [['Executive Dashboard', '/app', 'dashboard']] },
  {
    group: 'Operations',
    links: [
      ['Inventory', '/app/inventory', 'inventory'],
      ['Expiry Management', '/app/expiry', 'expiry'],
      ['Demand Analytics', '/app/demand', 'demand'],
      ['Suppliers', '/app/suppliers', 'suppliers'],
      ['Procurement', '/app/procurement', 'procurement'],
    ],
  },
  {
    group: 'Intelligence',
    links: [
      ['Alerts & Recommendations', '/app/alerts', 'alerts'],
      ['Reports', '/app/reports', 'reports'],
    ],
  },
  { group: 'System', links: [['Settings', '/app/settings', 'settings']] },
];

const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';

export default function Layout() {
  const { filters, setFilters, meta, metaError, apiAlive, theme, setTheme, activeFilterCount, clearFilters } = useApp();
  const { pathname } = useLocation();
  const [collapsed, setCollapsed] = useState(false);

  // Per-page tab titles + scroll to top on navigation (the page-enter
  // transition is keyed by pathname on <main>, so it replays per route
  // without exit delays or blank flashes).
  useEffect(() => {
    const all = NAV.flatMap((g) => g.links);
    const hit = all.find(([, to]) => to === pathname);
    document.title = hit ? `${hit[0]} · PharmaTrack` : 'PharmaTrack — Pharmaceutical Inventory Intelligence';
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    return () => { document.title = 'PharmaTrack — Pharmaceutical Inventory Intelligence'; };
  }, [pathname]);

  return (
    <div className={`app-shell${collapsed ? ' collapsed' : ''}`}>
      <aside className="sidebar">
        <Brand />
        <nav className="side-nav" aria-label="Console">
          {NAV.map(({ group, links }) => (
            <div className="nav-group" key={group}>
              <p className="nav-group-title">{group}</p>
              {links.map(([label, to, icon]) => (
                <NavLink
                  key={to}
                  to={to}
                  end={to === '/app'}
                  title={label}
                  className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                >
                  {ICONS[icon]}<span className="nav-label">{label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="side-foot">
          <button
            type="button" className="btn btn-ghost btn-sm"
            onClick={() => setCollapsed((c) => !c)}
            aria-expanded={!collapsed}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            <span aria-hidden="true">{collapsed ? '»' : '«'}</span>
            <span className="nav-label">{collapsed ? 'Expand' : 'Collapse'}</span>
          </button>
          <div className="side-version">
            <strong>PharmaTrack Web</strong>
            <span>Phase 8 · React console · live API</span>
          </div>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            <span aria-hidden="true">{theme === 'dark' ? '☀' : '☾'}</span>
            <span className="nav-label">{theme === 'dark' ? 'Light theme' : 'Dark theme'}</span>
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

        <main className="page" key={pathname}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
