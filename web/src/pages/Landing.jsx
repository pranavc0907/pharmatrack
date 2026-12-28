import { useEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Brand } from '../Layout';
import { api, filterParams } from '../api';
import { useApp, useApiData } from '../store';
import { BUCKET_COLORS, countBy, fmt1, fmt2, fmtINR, fmtINR2, fmtINRShort, fmtNum } from '../utils';
import { HBarList, Reveal } from '../components';

const VELOCITY_COLORS = { 'Fast-moving': '#12805C', Moderate: '#B7791F', 'Slow-moving': '#64748B' };

const fmtDate = (iso) =>
  iso ? new Date(`${iso}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '—';

// Quiet loading shape inside story panels while the live API responds.
function PanelLoading() {
  return (
    <div aria-hidden="true">
      <span className="sk-line sk-w70" />
      <span className="sk-line sk-w100" />
      <span className="sk-line sk-w55" />
    </div>
  );
}

// One numbered story row (Aren-style): text on one side, a live-data panel —
// itself the link to that view — on the other. Alternates on desktop.
function StoryRow({ index, eyebrow, title, text, linkTo, linkText, flip, panelLabel, children }) {
  return (
    <Reveal>
      <div className={`story-row${flip ? ' flip' : ''}`}>
        <div className="story-text">
          <span className="eyebrow">{index} — {eyebrow}</span>
          <h3>{title}</h3>
          <p>{text}</p>
          <Link className="story-link" to={linkTo}>{linkText}<span className="story-arrow" aria-hidden="true">→</span></Link>
        </div>
        <Link className="story-panel" to={linkTo} aria-label={`${eyebrow}: ${title} — view in PharmaTrack`}>
          <span className="story-panel-label">{panelLabel}</span>
          {children}
        </Link>
      </div>
    </Reveal>
  );
}

const FOUNDATION = [
  {
    title: 'Audited maths',
    text: 'One calculation library feeds the website, the API and the Streamlit edition — the snapshot reconciles to the rupee against the source files.',
  },
  {
    title: 'A live data layer',
    text: 'A FastAPI service over Supabase Postgres serves every view. Global filters — warehouse, category, supplier, period — apply everywhere at once.',
  },
  {
    title: 'Rule-based, explained',
    text: 'Expiry buckets, ABC-XYZ segments, reorder policy and alert thresholds are documented rules you can tune in Settings. No ML black box.',
  },
  {
    title: 'Read-only by design',
    text: 'PharmaTrack analyses and plans — it never dispenses, orders or places a purchase order. The shelf stays in human hands.',
  },
  {
    title: 'Exportable',
    text: 'Every table downloads as CSV, and the Reports view prints cleanly for the file. Numbers that travel, with their workings attached.',
  },
  {
    title: 'Carefully fictional',
    text: 'The dataset is synthetic (2024–2025) and the console handles no patient information — safe to explore, demo and audit end to end.',
  },
];

export default function Landing() {
  const { filters, queryKey, meta } = useApp();
  const fp = filterParams(filters);
  const kpis = useApiData(() => api.kpis({ ...fp, near_expiry_days: 180 }), [queryKey]);
  const exp = useApiData(() => api.expiry({ ...fp, near_days: 180, critical_days: 30 }), [queryKey]);
  const demand = useApiData(() => api.demand(fp), [queryKey]);
  const proc = useApiData(() => api.procurement(fp), [queryKey]);
  const suppliers = useApiData(() => api.suppliers(), []);

  // Accessibility: honour reduced-motion by holding the hero video on its poster.
  const videoRef = useRef(null);
  useEffect(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      videoRef.current?.pause();
    }
  }, []);

  // Scroll progress bar (direct DOM transform — no re-renders on scroll).
  const progressRef = useRef(null);
  useEffect(() => {
    const onScroll = () => {
      const el = progressRef.current;
      if (!el) return;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const p = max > 0 ? Math.min(window.scrollY / max, 1) : 0;
      el.style.transform = `scaleX(${p})`;
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const k = kpis.data;
  const snapshotDate = k ? fmtDate(k.snapshot_date) : meta ? fmtDate(meta.snapshot_date) : '—';
  const nearBucket = exp.data?.buckets?.find((b) => b.bucket === 'Near expiry');
  const demandRows = demand.data?.records || [];
  const velocityData = countBy(demandRows, (r) => r.velocity_class)
    .map((d) => ({ ...d, color: VELOCITY_COLORS[d.name] || '#14532D' }));
  const totalDemand = demandRows.reduce((s, r) => s + (r.total_demand || 0), 0);
  const recs = proc.data?.records || [];
  const worstSuppliers = [...(suppliers.data?.records || [])]
    .sort((a, b) => a.on_time_pct - b.on_time_pct)
    .slice(0, 5)
    .map((s) => ({ name: s.supplier_name, value: s.on_time_pct }));

  const evidence = [
    {
      value: k ? fmtINRShort(k.total_inventory_value) : '—',
      title: k ? fmtINR2(k.total_inventory_value) : undefined,
      label: 'Snapshot stock value',
      text: 'Every SKU-warehouse line summed at its unit cost, as of the latest snapshot.',
      color: '#14532D',
    },
    {
      value: k ? fmtINRShort(k.near_expiry_value) : '—',
      title: k ? fmtINR2(k.near_expiry_value) : undefined,
      label: 'Near-expiry stock (≤180 days)',
      text: nearBucket
        ? `${fmtNum(nearBucket.lines)} lines need a first-expired, first-out review before they become write-offs.`
        : 'Shelf-life exposure within six months of expiry.',
      color: '#B07D2B',
      progress: k ? (k.near_expiry_value / k.total_inventory_value) * 100 : null,
      progressLabel: 'of snapshot stock value',
    },
    {
      value: k ? `${fmt2(k.turnover)}×` : '—',
      label: 'Inventory turnover',
      text: 'Cost of goods sold divided by average inventory value across the period.',
      color: '#0E766E',
    },
    {
      value: k ? fmtNum(k.stockout_records_period) : '—',
      label: 'Stockout-flag records',
      text: k
        ? `Period records flagged stockout, out of ${fmtNum(k.period_records)} in view.`
        : 'Period records flagged stockout.',
      color: '#B3261E',
      progress: k ? (k.stockout_records_period / k.period_records) * 100 : null,
      progressLabel: 'of period records',
    },
  ];

  return (
    <div className="landing">
      <a className="skip-link" href="#main">Skip to content</a>
      <div className="scroll-progress" ref={progressRef} aria-hidden="true" />

      {/* ---------------------------------------------------------- hero -- */}
      <header className="landing-hero">
        <video ref={videoRef} className="landing-video" autoPlay muted loop playsInline poster="/hero_poster.jpg" aria-hidden="true">
          <source src="/hero_bg.mp4" type="video/mp4" />
        </video>
        <div className="landing-veil" aria-hidden="true" />
        <div className="landing-inner">
          <div className="landing-nav">
            <Brand />
            <nav className="landing-anchors" aria-label="PharmaTrack story">
              <a href="#platform">Platform</a>
              <a href="#evidence">Evidence</a>
              <a href="#foundation">Foundation</a>
              <Link className="landing-console-link" to="/app" aria-label="Open the PharmaTrack console">
                Open console <span aria-hidden="true">→</span>
              </Link>
            </nav>
          </div>

          <div className="hero">
            <span className="eyebrow">Pharmaceutical inventory intelligence</span>
            <h1 aria-label="PharmaTrack">
              <span className="hero-brand-sans" aria-hidden="true">Pharma</span><span className="hero-brand-serif" aria-hidden="true">Track</span>
            </h1>
            <p className="lede">
              Every medicine, warehouse and purchase order — monitored in one calm,
              intelligent console. Stockouts, expiry risk and supplier delays,
              surfaced before they cost you.
            </p>
            <ul className="hero-chips" aria-label="PharmaTrack at a glance">
              <li className="hero-chip">
                <b title={k ? fmtINR2(k.total_inventory_value) : undefined}>
                  {k ? fmtINRShort(k.total_inventory_value) : <span className="sk-line hero-chip-sk" aria-hidden="true" />}
                </b>
                inventory at snapshot
              </li>
              <li className="hero-chip">
                <b>{k ? fmtNum(k.n_medicines) : meta ? fmtNum(meta.sku_count) : <span className="sk-line hero-chip-sk" aria-hidden="true" />}</b>
                medicines
              </li>
              <li className="hero-chip">
                <b>{k ? fmtNum(k.n_warehouses) : <span className="sk-line hero-chip-sk" aria-hidden="true" />}</b>
                warehouses
              </li>
              <li className="hero-chip">
                <b>{meta?.suppliers?.length ? fmtNum(meta.suppliers.length) : <span className="sk-line hero-chip-sk" aria-hidden="true" />}</b>
                suppliers
              </li>
              <li className="hero-chip">
                {meta && k ? (
                  <><b>{meta.date_min.slice(0, 4)}–{meta.date_max.slice(0, 4)}</b> · {fmtNum(k.period_records)} daily records</>
                ) : <span className="sk-line hero-chip-sk hero-chip-sk-lg" aria-hidden="true" />}
              </li>
            </ul>
          </div>
        </div>
      </header>

      <main id="main">
      {/* ------------------------------------------------------ platform -- */}
      <section className="landing-section landing-platform" id="platform" aria-labelledby="platform-heading">
        <Reveal>
          <span className="eyebrow">(1) Platform</span>
          <h2 id="platform-heading">One clear view of the flow of medicines.</h2>
          <p className="section-lede">
            PharmaTrack builds on the numbers your team already trusts — the same audited
            calculations behind the Streamlit edition, now served live. Stock, expiry,
            demand and suppliers follow documented rules, so every figure can be
            explained, checked and acted on. As you scroll, each part of the platform
            below opens into its live view.
          </p>
        </Reveal>

        <div className="story-stack">
          <StoryRow
            index="01" eyebrow="Expiry Intelligence" title="FEFO, made visible."
            text="Shelf-life exposure by bucket — expired, critical, near-expiry and safe — with the stock value at risk on each line and the medicines to rotate first."
            linkTo="/app/expiry" linkText="See the expiry queue" panelLabel="Expiry exposure at snapshot"
          >
            {exp.data ? (
              <>
                <HBarList
                  data={exp.data.buckets.map((b) => ({ name: b.bucket, value: b.associated_value_inr }))}
                  colorFn={(d) => BUCKET_COLORS[d.name]}
                  format={(v) => fmtINRShort(v)}
                />
                <p className="story-panel-note">
                  {nearBucket
                    ? `${fmtNum(nearBucket.lines)} near-expiry lines · ${fmtINR2(nearBucket.associated_value_inr)} to rotate first`
                    : 'No near-expiry lines in view.'}
                </p>
              </>
            ) : <PanelLoading />}
          </StoryRow>

          <StoryRow
            index="02" eyebrow="Demand Analytics" title="Movement, not guesses." flip
            text="Average daily demand, unfulfilled demand and variability per SKU-warehouse, classified by velocity and ABC-XYZ — documented rules joined to policy, never a black box."
            linkTo="/app/demand" linkText="See demand patterns" panelLabel="SKU-warehouse lines by velocity"
          >
            {demand.data ? (
              <>
                <HBarList data={velocityData} colorFn={(d) => d.color} format={(v) => fmtNum(v)} />
                <p className="story-panel-note">{fmtNum(totalDemand)} units of demand across the period</p>
              </>
            ) : <PanelLoading />}
          </StoryRow>

          <StoryRow
            index="03" eyebrow="Procurement Planning" title="Order the right amount."
            text="Lines below their reorder point, with suggested quantities from the order-up-to gap plus one EOQ, capped by max-stock headroom and priced at current unit costs. Planning only — no purchase order is ever placed."
            linkTo="/app/procurement" linkText="See the replenishment plan" panelLabel="Suggested at snapshot"
          >
            {proc.data ? (
              recs.length ? (
                <>
                  {recs.slice(0, 3).map((r) => (
                    <div className="story-rec" key={r.sku_wh_key}>
                      <div>
                        <strong>{r.product_name}</strong>
                        <span>{r.warehouse_name}</span>
                      </div>
                      <div className="story-rec-fig">
                        <strong>{fmtNum(r.suggested_qty)}</strong><span>units</span>
                      </div>
                    </div>
                  ))}
                  <p className="story-panel-note">
                    {fmtNum(recs.length)} lines · {fmtINR(recs.reduce((s, r) => s + (r.estimated_cost_inr || 0), 0))} estimated
                  </p>
                </>
              ) : <p className="muted">No lines below their reorder point at this snapshot.</p>
            ) : <PanelLoading />}
          </StoryRow>

          <StoryRow
            index="04" eyebrow="Suppliers & Alerts" title="Know before it hurts." flip
            text="Rule-based operational alerts when stock, expiry or supply slips — alongside an eight-supplier scorecard of on-time delivery, fill rate and lead-time behaviour across thousands of purchase orders."
            linkTo="/app/suppliers" linkText="See the supplier scorecard" panelLabel="Lowest on-time delivery"
          >
            {suppliers.data ? (
              <>
                <HBarList
                  data={worstSuppliers}
                  colorFn={(d) => (d.value < 80 ? '#DC6B24' : '#12805C')}
                  format={(v) => `${fmt1(v)}%`}
                />
                <p className="story-panel-note">Five lowest of eight suppliers, against an 80% policy threshold</p>
              </>
            ) : <PanelLoading />}
          </StoryRow>
        </div>
      </section>

      {/* ------------------------------------------------------ evidence -- */}
      <section className="landing-section landing-section--evidence" id="evidence" aria-labelledby="evidence-heading">
        <Reveal>
          <span className="eyebrow">(2) Evidence</span>
          <h2 id="evidence-heading">The numbers behind the shelf.</h2>
          <p className="section-lede">
            Nothing here is illustrative. Every figure is calculated from the source
            records by the same audited library that powers the console, the API and
            the Streamlit edition — then read live from the database behind this page.
          </p>
        </Reveal>
        <div className="evidence-grid">
          {evidence.map((e, i) => (
            <Reveal key={e.label} delay={i * 70}>
              <div className="evidence-card" style={{ '--ev': e.color }}>
                <b title={e.title}>{e.value}</b>
                <h3>{e.label}</h3>
                <p>{e.text}</p>
                {e.progress != null && (
                  <>
                    <div
                      className="evidence-progress" role="progressbar"
                      aria-label={`${e.label} as a share ${e.progressLabel}`}
                      aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(e.progress)}
                    >
                      <span style={{ width: `${Math.min(e.progress, 100)}%` }} />
                    </div>
                    <small>{fmt1(e.progress)}% {e.progressLabel}</small>
                  </>
                )}
              </div>
            </Reveal>
          ))}
        </div>
        <p className="evidence-source">
          Source: PharmaTrack API (FastAPI + Supabase Postgres) · Snapshot {snapshotDate} ·
          Synthetic demo dataset, 1 Jan 2024 – 31 Dec 2025.
        </p>
      </section>

      {/* ---------------------------------------------------- foundation -- */}
      <section className="landing-section landing-section--foundation" id="foundation" aria-labelledby="foundation-heading">
        <Reveal>
          <span className="eyebrow">(3) Foundation</span>
          <h2 id="foundation-heading">Built to be trusted on the shelf.</h2>
        </Reveal>
        <p className="section-lede">
          Everything a pharmacy back office needs from an inventory console —
          and nothing it doesn’t.
        </p>
        <div className="foundation-grid">
          {FOUNDATION.map((f, i) => (
            <Reveal key={f.title} delay={(i % 3) * 70}>
              <div className="foundation-item">
                <span className="foundation-index">{i + 1}</span>
                <h3>{f.title}</h3>
                <p>{f.text}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ------------------------------------------------------- closing -- */}
      <section className="landing-closing" aria-label="Step into the console">
        <span className="eyebrow">PharmaTrack</span>
        <h2>Medicines accounted for,<br />from warehouse to shelf.</h2>
        <p>
          Begin at the dashboard, or go straight to the shelf that needs attention —
          expiry first, always.
        </p>
        <Link className="closing-link" to="/app" aria-label="Step into the live PharmaTrack console">
          Step into the live console <span aria-hidden="true">→</span>
        </Link>
      </section>
      </main>

      <footer className="landing-footer">
        <span>PharmaTrack · Inventory Intelligence</span>
        <span>Synthetic demo dataset · 1 Jan 2024 – 31 Dec 2025 · Snapshot {snapshotDate} · Read-only analytics</span>
      </footer>
    </div>
  );
}
