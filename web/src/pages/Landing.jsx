import { Link } from 'react-router-dom';
import { Brand } from '../Layout';
import { api, API_BASE, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { fmtINR2, fmtINRShort, fmtNum } from '../utils';
import { Reveal } from '../components';

const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';

const FEATURES = [
  {
    eyebrow: 'Expiry Intelligence',
    title: 'FEFO, made visible',
    text: 'Shelf-life exposure by bucket — expired, critical, near-expiry and safe — with the stock value at risk and the lines to rotate first.',
    to: '/app/expiry',
  },
  {
    eyebrow: 'Demand Analytics',
    title: 'Movement, not guesses',
    text: 'Average daily demand, unfulfilled demand and variability (CV) per SKU-warehouse, classified by velocity and ABC-XYZ — documented rules, no ML black box.',
    to: '/app/demand',
  },
  {
    eyebrow: 'Procurement Planning',
    title: 'Order the right amount',
    text: 'Lines below reorder point with suggested quantities capped by max-stock policy, lead-time aware safety stock, and estimated cost. Planning only — no PO is ever placed.',
    to: '/app/procurement',
  },
  {
    eyebrow: 'Alerts & Suppliers',
    title: 'Know before it hurts',
    text: 'Rule-based operational alerts plus an 8-supplier scorecard: on-time delivery, fill rate and lead-time behaviour across 7,612 purchase orders.',
    to: '/app/alerts',
  },
];

export default function Landing() {
  const { filters, queryKey, meta } = useApp();
  const { data: kpis } = useApiData(() => api.kpis({ ...filterParams(filters), near_expiry_days: 180 }), [queryKey]);

  return (
    <div className="landing">
      <header className="landing-hero">
        <video className="landing-video" autoPlay muted loop playsInline poster="/hero_poster.jpg" aria-hidden="true">
          <source src="/hero_bg.mp4" type="video/mp4" />
        </video>
        <div className="landing-veil" />
        <div className="landing-inner">
          <div className="landing-nav">
            <Brand />
            <div className="landing-nav-links">
              <a className="btn btn-outline-light btn-sm" href="https://github.com/pranavc0907/pharmatrack" target="_blank" rel="noreferrer">
                GitHub
              </a>
              <Link className="btn btn-light btn-sm" to="/app">Open console</Link>
            </div>
          </div>

          <div className="hero">
            <span className="eyebrow">Pharmaceutical supply-chain intelligence</span>
            <h1>Every medicine. Every warehouse. Under control.</h1>
            <p className="lede">
              PharmaTrack tracks {meta ? fmtNum(219300) : '219,300'} inventory records across five
              warehouses — live stock value, expiry exposure, demand behaviour and supplier
              reliability in one console.
            </p>
            <div className="hero-ctas">
              <Link className="btn btn-gold" to="/app">Enter PharmaTrack console →</Link>
              <Link className="btn btn-outline-light" to="/app/inventory">Explore live inventory</Link>
            </div>
          </div>

          <div className="stat-strip">
            <div className="stat">
              <b title={kpis ? fmtINR2(kpis.total_inventory_value) : undefined}>
                {kpis ? fmtINRShort(kpis.total_inventory_value) : '—'}
              </b>
              <span>Snapshot stock value</span>
            </div>
            <div className="stat"><b>{kpis ? fmtNum(kpis.n_medicines) : meta ? fmtNum(meta.sku_count) : '—'}</b><span>Medicines tracked</span></div>
            <div className="stat"><b>{kpis ? fmtNum(kpis.n_warehouses) : '—'}</b><span>Warehouses</span></div>
            <div className="stat"><b>{kpis ? fmtDate(kpis.snapshot_date) : meta ? fmtDate(meta.snapshot_date) : '—'}</b><span>Latest snapshot</span></div>
          </div>
        </div>
      </header>

      <section className="landing-section">
        <span className="eyebrow">What the console does</span>
        <h2>Built for the pharmacy back office — and the warehouse floor.</h2>
        <p className="section-lede">
          The same audited calculations that power the Streamlit edition, rebuilt as a fast
          web console on a live API: FastAPI + Supabase Postgres behind the scenes,
          rule-based analytics up front. Every number below links to its live view.
        </p>
        <div className="feature-grid">
          {FEATURES.map((f, i) => (
            <Reveal key={f.title} delay={i * 70}>
              <Link className="feature-card" to={f.to}>
                <span className="eyebrow">{f.eyebrow}</span>
                <h3>{f.title}</h3>
                <p>{f.text}</p>
                <span className="feature-link">Open in console →</span>
              </Link>
            </Reveal>
          ))}
        </div>
      </section>

      <footer className="landing-footer">
        <span>PharmaTrack · Synthetic demo dataset, 1 Jan 2024 – 31 Dec 2025 · Read-only analytics — no dispensing or ordering actions.</span>
        <span>
          <a href={`${API_BASE}/api/meta`} target="_blank" rel="noreferrer">Live API</a>
          {' · '}
          <a href="https://github.com/pranavc0907/pharmatrack" target="_blank" rel="noreferrer">Source on GitHub</a>
        </span>
      </footer>
    </div>
  );
}
