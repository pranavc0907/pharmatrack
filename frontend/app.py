"""
PharmaTrack — Pharmaceutical Inventory Management & Intelligence System
Frontend v3 (premium design system, Step 0 + Executive Dashboard).
Streamlit UI only — all maths lives in analytics/calculations.py, all data
loading in data_loader.py, and all reusable visual helpers/tokens in
ui_helpers.py. Run:
    streamlit run frontend/app.py
DEMO stock adjustments are session-only and clearly labelled;
source data in data/raw/ is never modified.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from data_loader import load_inventory, load_policy, load_suppliers, load_purchase_orders, apply_filters, snapshot_as_of
from analytics.calculations import (dashboard_kpis, add_expiry_buckets, demand_summary,
                                    supplier_performance, procurement_recommendations, build_alerts)
from ui_helpers import (TEAL, BLUE, RED, SLATE, ACCENT, STATUS_COLORS, BUCKET_COLORS, SEVERITY_COLORS,
                        CAT_PALETTE, TEAL_DARK, BLUE_DARK, RED_DARK, ACCENT_DARK, STATUS_COLORS_DARK,
                        BUCKET_COLORS_DARK, CAT_PALETTE_DARK, VELOCITY_COLORS, VELOCITY_COLORS_DARK,
                        fmt_inr, fmt_inr_short, fmt_num, fmt_delta, status_dot_text,
                        render_chart, sparkline, section_header, download_csv, table_header,
                        toast_success, empty_state, attention_row_html)

st.set_page_config(page_title="PharmaTrack", page_icon="💊", layout="wide")

# ---------------- design tokens + app-wide CSS ----------------
# Read the experimental dark toggle BEFORE injecting CSS (session_state is
# populated from the previous run; on the first run it defaults to False).
st.session_state.setdefault("dark_mode", False)
DARK = bool(st.session_state["dark_mode"])

_BASE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@1,9..144,500;1,9..144,600&family=Inter:wght@400;500;600;700&family=Manrope:wght@600;700;800&family=Sora:wght@600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{
  --bg:#F6F1E7; --surface:#FFFFFF; --sunken:#EFE7D8; --border:#E3D9C6;
  --ink:#16221C; --ink-2:#5A665E; --ink-3:#8A938A;
  --accent:#14532D; --accent-soft:#E9EFE3;
  --green:#1E7A4C; --amber:#B07D2B; --orange:#C65D21; --red:#B3261E;
  --glow-a:rgba(20,83,45,.16); --glow-b:rgba(176,141,46,.15);
  --blob-a:rgba(27,95,63,.50); --blob-b:rgba(176,141,46,.42); --bgfx-opacity:.9; --shine:rgba(255,255,255,.65);
  --glass:rgba(255,252,246,.68); --dot:rgba(90,70,30,.05);
}
html, body, [class*="css"] {font-family:"Inter",-apple-system,"Segoe UI",Roboto,sans-serif;}
body {background:var(--bg);}
html, body {height:100%;}
#root {position:relative; z-index:1; height:100%;}
body::before, body::after {content:""; position:fixed; width:70vmax; height:70vmax; border-radius:50%;
  pointer-events:none; z-index:0; filter:blur(50px); opacity:var(--bgfx-opacity,.4); will-change:transform;}
body::before {top:-14vmax; right:-9vmax; background:radial-gradient(circle at 35% 35%, var(--blob-a), transparent 80%);
  animation:pt-drift-a 20s ease-in-out infinite alternate;}
body::after {bottom:-16vmax; left:-9vmax; background:radial-gradient(circle at 62% 62%, var(--blob-b), transparent 80%);
  animation:pt-drift-b 28s ease-in-out infinite alternate;}
@keyframes pt-drift-a {from{transform:translate3d(0,0,0) scale(1); opacity:1;} to{transform:translate3d(-9vmax,6vmax,0) scale(1.18); opacity:.7;}}
@keyframes pt-drift-b {from{transform:translate3d(0,0,0) scale(1.08);} to{transform:translate3d(8vmax,-6vmax,0) scale(.9); opacity:.75;}}
[data-testid="stAppViewContainer"] {background:
  radial-gradient(var(--dot) 1px, transparent 1.2px),
  radial-gradient(900px 520px at 85% -10%, var(--glow-a), transparent 60%),
  radial-gradient(820px 500px at -12% 112%, var(--glow-b), transparent 55%),
  linear-gradient(135deg,#F8F2E6 0%,#F3EDDC 48%,#EDE4CE 100%);
  background-size:30px 30px, auto, auto, auto;}
.block-container {padding-top:3.4rem; padding-bottom:2rem; max-width:1280px;}
h1,h2,h3 {font-family:"Space Grotesk","Sora","Inter",sans-serif; color:var(--ink); letter-spacing:-.015em;}
p, span, label, li {color:var(--ink);}
div[data-testid="stCaptionContainer"] p {color:var(--ink-2); font-size:.83rem;}
/* KPI metric cards: quiet surface, tabular numerals */
div[data-testid="stMetric"] {background:var(--glass); backdrop-filter:blur(14px) saturate(1.3); -webkit-backdrop-filter:blur(14px) saturate(1.3); border:1px solid rgba(255,255,255,.65); position:relative; overflow:hidden;
  border-radius:14px; padding:14px 16px; box-shadow:0 14px 34px rgba(74,58,28,.14), inset 0 1px 0 rgba(255,255,255,.6);}
div[data-testid="stMetric"]::after {content:""; position:absolute; top:0; bottom:0; left:-65%; width:45%;
  background:linear-gradient(100deg, transparent, var(--shine), transparent); transform:skewX(-18deg);
  transition:left .65s ease; pointer-events:none;}
div[data-testid="stMetric"]:hover::after {left:125%;}
div[data-testid="stMetricLabel"] p {font-size:.75rem; color:var(--ink-2); font-weight:600;
  text-transform:uppercase; letter-spacing:.03em; line-height:1.3;
  white-space:normal !important; overflow:visible !important; text-overflow:clip !important;}
div[data-testid="stMetricValue"] {font-family:"Space Grotesk","Sora","Inter",sans-serif; font-size:1.5rem; font-weight:750; color:var(--ink);
  font-variant-numeric:tabular-nums lining-nums;}
div[data-testid="stMetricDelta"] {font-variant-numeric:tabular-nums;}
/* sidebar */
section[data-testid="stSidebar"] {background:var(--glass); backdrop-filter:blur(16px) saturate(1.3); -webkit-backdrop-filter:blur(16px) saturate(1.3); border-right:1px solid var(--border);}
section[data-testid="stSidebar"] .stButton > button {background:transparent; border-color:transparent;
  color:var(--ink-2); justify-content:flex-start; font-size:13.5px; font-weight:500;
  padding:6px 10px; box-shadow:none;}
section[data-testid="stSidebar"] .stButton > button:hover {background:var(--sunken); color:var(--ink);}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {background:var(--accent-soft);
  color:var(--accent); border-color:transparent; font-weight:600;}
/* generic buttons/inputs */
.stButton > button {border-radius:8px; transition:background-color .15s ease,color .15s ease,border-color .15s ease;}
button:focus-visible, a:focus-visible, input:focus-visible {outline:2px solid var(--accent); outline-offset:2px;}
div[data-testid="stDataFrame"] {border:1px solid var(--border); border-radius:10px; background:var(--surface);}
div[data-testid="stVerticalBlockBorderWrapper"] {border-color:rgba(255,255,255,.55); border-radius:14px; background:var(--glass); backdrop-filter:blur(12px) saturate(1.35); -webkit-backdrop-filter:blur(12px) saturate(1.35); box-shadow:0 10px 28px rgba(74,58,28,.10);}
hr {border-color:var(--border);}
/* brand + nav groups */
.pt-brand-name {font-size:1.18rem; font-weight:700; color:var(--ink); letter-spacing:-.01em; line-height:1.15;}
.pt-brand-sub {font-size:.78rem; color:var(--ink-2);}
.pt-badge {margin-top:8px; display:inline-block; background:#FBF3DE; color:#8A6D1F; font-size:.64rem;
  font-weight:700; letter-spacing:.05em; padding:3px 8px; border-radius:999px; border:1px solid #EFE3BE;}
.pt-nav-group {font-size:.68rem; font-weight:700; letter-spacing:.09em; color:var(--ink-3);
  margin:16px 4px 6px 4px; text-transform:uppercase;}
.pt-profile-name {font-size:.86rem; font-weight:600; color:var(--ink);}
.pt-profile-role {font-size:.74rem; color:var(--ink-2);}
/* page header bar */
.pt-crumb {font-size:.82rem; color:var(--ink-3); padding-top:6px;}
.pt-crumb b {color:var(--ink); font-weight:600;}
.pt-chip {display:inline-block; margin-top:4px; background:var(--sunken); color:var(--ink-2);
  border:1px solid var(--border); font-size:.72rem; font-weight:600; padding:3px 9px; border-radius:999px;
  font-variant-numeric:tabular-nums;}
.pt-header-rule {height:2px; border-radius:2px; margin:6px 0 14px 0;
  background:linear-gradient(90deg, var(--accent), var(--glow-b), transparent 82%);}
/* hero KPI */
.pt-hero-label {font-size:.72rem; font-weight:700; letter-spacing:.09em; text-transform:uppercase; color:var(--accent);}
.pt-hero-value {font-size:2.15rem; font-weight:800; font-family:"Space Grotesk","Sora","Inter",sans-serif; line-height:1.1;
  letter-spacing:-.02em; color:var(--ink); font-variant-numeric:tabular-nums lining-nums; margin:4px 0 2px 0;}
.pt-hero-note {font-size:.8rem; color:var(--ink-2);}
.pt-delta-up {color:var(--green); font-weight:600; font-variant-numeric:tabular-nums;}
.pt-delta-down {color:var(--red); font-weight:600; font-variant-numeric:tabular-nums;}
.pt-delta-flat {color:var(--ink-2); font-weight:600; font-variant-numeric:tabular-nums;}
/* needs attention rows */
.pt-attn {border:1px solid var(--border); border-left:3px solid var(--ink-3); background:var(--surface);
  border-radius:8px; padding:10px 12px; margin-bottom:8px;}
.pt-attn-critical {border-left-color:var(--red);} .pt-attn-high {border-left-color:var(--orange);}
.pt-attn-medium {border-left-color:var(--amber);} .pt-attn-info {border-left-color:var(--ink-3);}
.pt-attn-title {font-size:.9rem; font-weight:600; color:var(--ink);}
.pt-attn-metric {font-size:.8rem; color:var(--ink-2); margin-top:1px;}
/* metric hover lift (micro-interaction) */
div[data-testid="stMetric"] {transition:transform .16s ease, border-color .16s ease;}
div[data-testid="stMetric"]:hover {transform:translateY(-2px); border-color:var(--accent);}
/* live snapshot pulse dot */
.pt-live-dot {display:inline-block; width:8px; height:8px; border-radius:50%; background:#12B76A;
  margin-right:7px; vertical-align:1px; animation:pt-pulse 1.8s ease-out infinite;}
@keyframes pt-pulse {0%{box-shadow:0 0 0 0 rgba(18,183,106,.45);}70%{box-shadow:0 0 0 7px rgba(18,183,106,0);}100%{box-shadow:0 0 0 0 rgba(18,183,106,0);}}
/* ---- hero landing (video background, self-hosted in frontend/static) ---- */
.pt-hero {position:relative; height:min(68vh,560px); min-height:400px; border-radius:20px; overflow:hidden;
  border:1px solid rgba(255,255,255,.14); background:linear-gradient(135deg,#07231D,#0E3B31 55%,#0B5C4B);
  box-shadow:0 24px 60px rgba(6,24,20,.28);}
.pt-hero-poster, .pt-hero-video {position:absolute; inset:0; width:100%; height:100%; object-fit:cover;}
.pt-hero-shade {position:absolute; inset:0; background:linear-gradient(180deg, rgba(5,22,18,.32) 0%, rgba(5,22,18,.10) 42%, rgba(5,22,18,.84) 100%);}
.pt-hero-content {position:absolute; left:0; right:0; bottom:0; padding:34px 38px 30px; color:#fff;}
.pt-eyebrow {font-size:.72rem; font-weight:700; letter-spacing:.34em; color:#8FE8C8; text-transform:uppercase;}
.pt-hero-title {font-family:"Space Grotesk","Sora","Inter",sans-serif; font-size:clamp(3rem,7.5vw,5.2rem); font-weight:800;
  letter-spacing:-.03em; line-height:.98; color:#fff; margin-top:10px;}
.pt-hero-title .pt-serif {font-family:"Fraunces",Georgia,serif; font-style:italic; font-weight:600; letter-spacing:-.01em;
  background:linear-gradient(90deg,#7BE3C3,#C9F5E4,#2FBF8F); background-size:200% auto;
  -webkit-background-clip:text; background-clip:text; color:transparent; animation:pt-shine 7s linear infinite;}
@keyframes pt-shine {to{background-position:200% center;}}
.pt-hero-sub {margin-top:14px; font-size:clamp(1rem,1.6vw,1.2rem); color:rgba(255,255,255,.9); max-width:640px; line-height:1.5;}
.pt-hero-chips {display:flex; flex-wrap:wrap; gap:8px; margin-top:20px;}
.pt-hero-chip {background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.28); backdrop-filter:blur(6px);
  color:#fff; font-size:.8rem; font-weight:600; padding:6px 12px; border-radius:999px; font-variant-numeric:tabular-nums;}
.pt-hero-credit {position:absolute; right:14px; bottom:10px; font-size:.66rem; color:rgba(255,255,255,.65);}
.pt-fade-up {animation:pt-fade-up .8s cubic-bezier(.22,1,.36,1) both;}
.pt-fade-up-1 {animation-delay:.08s;} .pt-fade-up-2 {animation-delay:.18s;} .pt-fade-up-3 {animation-delay:.3s;}
@keyframes pt-fade-up {from{opacity:0; transform:translateY(16px);} to{opacity:1; transform:none;}}
/* warehouse/category ticker */
.pt-marquee {overflow:hidden; border-top:1px solid var(--border); border-bottom:1px solid var(--border);
  padding:10px 0; margin-top:26px; -webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);
  mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);}
.pt-marquee-track {display:flex; width:max-content; white-space:nowrap; color:var(--ink-2);
  font-size:.8rem; font-weight:600; letter-spacing:.04em; animation:pt-marquee 32s linear infinite;}
@keyframes pt-marquee {to{transform:translateX(-50%);}}
/* ---- premium page chrome + motion (lightweight CSS transitions only) ---- */
.pt-page-title {font-family:"Space Grotesk","Sora","Inter",sans-serif; font-size:1.7rem; font-weight:750;
  letter-spacing:-.02em; color:var(--ink); line-height:1.15; margin:2px 0 4px 0;}
.pt-page-sub {color:var(--ink-2); font-size:.93rem; margin-bottom:14px;}
.pt-section-label {font-size:.7rem; font-weight:700; letter-spacing:.09em; text-transform:uppercase;
  color:var(--ink-3); margin:2px 0 10px 0;}
[data-testid="stAppViewContainer"], section[data-testid="stSidebar"], div[data-testid="stMetric"],
div[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stExpander"] {
  transition:background-color .3s ease, border-color .3s ease;}
.stButton > button:active {transform:scale(.98);}
div[data-testid="stDataFrame"] {transition:border-color .2s ease, box-shadow .2s ease;}
div[data-testid="stDataFrame"]:hover {border-color:var(--accent); box-shadow:0 4px 16px rgba(6,24,20,.08);}
[data-testid="stToggle"] div {transition:background-color .25s ease, transform .25s ease;}
.pt-attn {transition:transform .15s ease, border-color .15s ease;}
.pt-attn:hover {transform:translateX(2px);}
.pt-hero-chip {transition:transform .18s ease, background-color .18s ease;}
.pt-hero-chip:hover {transform:translateY(-2px); background:rgba(255,255,255,.22);}
::-webkit-scrollbar {width:10px; height:10px;}
::-webkit-scrollbar-thumb {background:var(--border); border-radius:8px;}
::-webkit-scrollbar-thumb:hover {background:var(--ink-3);}
::-webkit-scrollbar-track {background:transparent;}

.pt-greeting {font-size:.82rem; font-weight:600; color:var(--ink-2); margin-bottom:2px;}
.pt-meta-box {text-align:right; font-size:.84rem; color:var(--ink-2); line-height:1.55; padding-top:8px;}
.pt-meta-label {font-size:.68rem; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:var(--ink-3);}
.pt-kpi {min-height:104px;}
.pt-kpi-label {font-size:.88rem; font-weight:600; color:var(--ink-2);}
.pt-kpi-value {font-family:"Space Grotesk","Sora","Inter",sans-serif; font-size:1.65rem; font-weight:750; letter-spacing:-.02em;
  color:var(--ink); line-height:1.15; margin:4px 0 2px; font-variant-numeric:tabular-nums lining-nums;}
.pt-kpi-context {font-size:.8rem; color:var(--ink-3); line-height:1.45;}
.pt-kpi-delta {font-size:.8rem; font-weight:650; margin:2px 0 3px; font-variant-numeric:tabular-nums;}
.pt-delta-good {color:var(--green);} .pt-delta-bad {color:var(--red);}
[data-testid="stExpander"] {border-radius:10px;}
input, [data-baseweb="select"] > div {border-radius:8px !important;}
/* page-switch transition: staggered fade-rise as new page content mounts */

/* ---- aurora glass / web transitions (v5) ---- */
::selection {background:rgba(20,83,45,.35);}
::-webkit-scrollbar {width:10px; height:10px;}
::-webkit-scrollbar-thumb {background:linear-gradient(180deg,#1E6B4F,#B08D2E,#14532D); border-radius:99px;}
::-webkit-scrollbar-track {background:transparent;}
.pt-brand-name {font-family:"Space Grotesk","Sora","Inter",sans-serif;}
.stButton > button {font-family:"Space Grotesk","Sora","Inter",sans-serif; font-weight:600; transition:transform .15s ease, box-shadow .15s ease, filter .15s ease, background-color .15s ease;}
.stButton > button:active {transform:scale(.97);}
.stButton > button[kind="primary"] {background:linear-gradient(120deg,#0B3D2E,#14532D 55%,#1E6B4F); color:#fff; border:none; box-shadow:0 10px 22px rgba(20,83,45,.35);}
.stButton > button[kind="primary"] p, .stButton > button[kind="primary"] span {color:#fff !important;}
.stButton > button[kind="primary"]:hover {filter:brightness(1.08); transform:translateY(-1px); box-shadow:0 14px 26px rgba(20,83,45,.4);}
section[data-testid="stSidebar"] .stButton > button[kind="primary"] {background:linear-gradient(120deg,#0B3D2E,#14532D 60%,#1E6B4F); color:#fff; border:none; box-shadow:0 8px 18px rgba(20,83,45,.32); font-weight:700;}
section[data-testid="stSidebar"] .stButton > button:hover {transform:translateX(3px);}
div[data-testid="stMetric"] {transition:transform .18s ease, box-shadow .18s ease;}
div[data-testid="stMetric"]:hover {transform:translateY(-3px); box-shadow:0 20px 40px rgba(74,58,28,.18), inset 0 1px 0 rgba(255,255,255,.65);}
div[data-testid="stVerticalBlockBorderWrapper"] {transition:transform .18s ease, box-shadow .18s ease;}
div[data-testid="stVerticalBlockBorderWrapper"]:hover {transform:translateY(-2px); box-shadow:0 16px 34px rgba(74,58,28,.15);}
.pt-hero-value {background:linear-gradient(90deg,#2F7D4F,#C9A24B,#2F7D4F,#C9A24B); background-size:220% auto; -webkit-background-clip:text; background-clip:text; color:transparent; animation:pt-grad-pan 7s linear infinite;}
@keyframes pt-grad-pan {to {background-position:220% center;}}
@keyframes pt-page-in {from{opacity:0; transform:translateY(18px) scale(.99); filter:blur(3px);} to{opacity:1; transform:none; filter:blur(0);}}
main .block-container > div {animation:pt-page-in .6s cubic-bezier(.22,1,.36,1) both;}
main .block-container > div:nth-child(2) {animation-delay:.06s;}
main .block-container > div:nth-child(3) {animation-delay:.12s;}
main .block-container > div:nth-child(4) {animation-delay:.18s;}
main .block-container > div:nth-child(5) {animation-delay:.24s;}
main .block-container > div:nth-child(6) {animation-delay:.30s;}
main .block-container > div:nth-child(7) {animation-delay:.36s;}
main .block-container > div:nth-child(8) {animation-delay:.42s;}
main .block-container > div:nth-child(9) {animation-delay:.48s;}
main .block-container > div:nth-child(10) {animation-delay:.54s;}
main .block-container > div:nth-child(n+11) {animation-delay:.60s;}
main .block-container > div:nth-child(8) {animation-delay:.28s;}
/* primary actions: emerald gradient + soft glow (sidebar active nav overrides this) */
.stButton > button[kind="primary"] {background:var(--accent); border:none; color:#fff;
  box-shadow:0 4px 12px rgba(20,92,73,.20);}
.stButton > button[kind="primary"]:hover {filter:brightness(1.08);}
@media (prefers-reduced-motion: reduce) { *, *::before, *::after {transition:none !important; animation:none !important;} }
</style>
"""

_DARK_CSS = """
<style>
/* Experimental dark mode: tokens flip; native Streamlit widgets follow as far
   as CSS allows (some popovers/menus may stay light — labelled experimental). */
:root{
  --bg:#07120D; --surface:#0D1B13; --sunken:#122419; --border:#213527;
  --ink:#F0EDE4; --ink-2:#A8B5A4; --ink-3:#72806F;
  --accent:#D9B36A; --accent-soft:#1C2B1E;
  --green:#6FCF97; --amber:#E3B341; --orange:#FB923C; --red:#F0877A;
  --glow-a:rgba(46,125,79,.26); --glow-b:rgba(201,162,75,.18);
  --blob-a:rgba(27,95,63,.55); --blob-b:rgba(176,141,46,.40); --bgfx-opacity:.95; --shine:rgba(255,255,255,.14);
  --glass:rgba(13,27,19,.68); --dot:rgba(230,205,150,.06);
}
html, body {background:var(--bg) !important;}
[data-testid="stAppViewContainer"], .main {background:transparent;}
section[data-testid="stSidebar"] {background:var(--glass); backdrop-filter:blur(16px) saturate(1.3); -webkit-backdrop-filter:blur(16px) saturate(1.3);}
div[data-testid="stMetric"], div[data-testid="stDataFrame"],
div[data-testid="stVerticalBlockBorderWrapper"] {background:var(--surface); border-color:var(--border);}
.pt-badge {background:#2A2412; color:#E3B341; border-color:#4A3E1C;}
input, textarea, [data-baseweb="select"] > div {background-color:var(--sunken) !important; color:var(--ink) !important;
  border-color:var(--border) !important;}
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] p {color:var(--ink-2);}
.stButton > button:not([kind="primary"]) {background:var(--sunken); color:var(--ink); border-color:var(--border);}
[data-testid="stExpander"] summary {color:var(--ink);}
</style>
"""

st.markdown(_BASE_CSS + (_DARK_CSS if DARK else ""), unsafe_allow_html=True)

# Per-module ambient glow: each section tints the aurora (emerald → amber → rose…)
# via the --glow-a/--glow-b variables used by the app-background gradients above.
_PAGE_GLOWS = {
    "overview": ("rgba(20,83,45,.18)", "rgba(176,141,46,.16)"),
    "inventory": ("rgba(27,95,63,.18)", "rgba(176,141,46,.14)"),
    "expiry": ("rgba(217,119,6,.20)", "rgba(180,83,9,.16)"),
    "demand": ("rgba(101,116,48,.17)", "rgba(176,141,46,.14)"),
    "suppliers": ("rgba(71,85,61,.17)", "rgba(20,83,45,.15)"),
    "procurement": ("rgba(180,83,9,.17)", "rgba(176,141,46,.15)"),
    "alerts": ("rgba(179,38,30,.15)", "rgba(217,119,6,.15)"),
    "reports": ("rgba(120,100,40,.16)", "rgba(20,83,45,.15)"),
    "settings": ("rgba(110,105,90,.16)", "rgba(176,141,46,.12)"),
}


_glow = _PAGE_GLOWS.get(st.session_state.get("nav_page_key", "overview"), _PAGE_GLOWS["overview"])
_PAGE_BLOBS = {
    "overview": ("rgba(27,95,63,.50)", "rgba(176,141,46,.40)"),
    "inventory": ("rgba(22,101,74,.48)", "rgba(185,145,63,.38)"),
    "expiry": ("rgba(217,119,6,.48)", "rgba(180,83,9,.40)"),
    "demand": ("rgba(101,116,48,.44)", "rgba(176,141,46,.36)"),
    "suppliers": ("rgba(71,85,61,.44)", "rgba(27,95,63,.38)"),
    "procurement": ("rgba(180,83,9,.44)", "rgba(176,141,46,.40)"),
    "alerts": ("rgba(185,65,50,.40)", "rgba(217,119,6,.38)"),
    "reports": ("rgba(140,115,50,.42)", "rgba(27,95,63,.36)"),
    "settings": ("rgba(120,115,95,.40)", "rgba(176,141,46,.32)"),
}


_blob = _PAGE_BLOBS.get(st.session_state.get("nav_page_key", "overview"), _PAGE_BLOBS["overview"])
st.markdown(f"<style>:root{{--glow-a:{_glow[0]};--glow-b:{_glow[1]};--blob-a:{_blob[0]};--blob-b:{_blob[1]};}}</style>", unsafe_allow_html=True)

# page-transition light sweep: a unique class per navigation so the animation always replays
_cur_page = st.session_state.get("nav_page_key", "overview")
_entered = bool(st.session_state.get("entered_app", False))
if st.session_state.get("_prev_nav_page") != _cur_page or st.session_state.get("_prev_entered") != _entered:
    st.session_state["_prev_nav_page"] = _cur_page
    st.session_state["_prev_entered"] = _entered
    st.session_state["_wipe_id"] = st.session_state.get("_wipe_id", 0) + 1
    _wid = st.session_state["_wipe_id"]
    st.markdown(
        f"<style>.pt-wipe-{_wid}{{position:fixed;inset:0;z-index:2147483000;pointer-events:none;"
        f"background:linear-gradient(115deg,transparent 0%,rgba(20,83,45,.22) 38%,rgba(176,141,46,.22) 55%,transparent 78%);"
        f"background-size:250% 100%;animation:pt-wipe-{_wid} .7s cubic-bezier(.22,1,.36,1) both;}}"
        f"@keyframes pt-wipe-{_wid}{{from{{background-position:130% 0;opacity:1;}}to{{background-position:-130% 0;opacity:0;}}}}"
        f"</style><div class=\"pt-wipe-{_wid}\"></div>", unsafe_allow_html=True)


# ---------------- load data (cached in data_loader) ----------------
inv_all = load_inventory()
policy = load_policy()
supplier_dim = load_suppliers()
po_all = load_purchase_orders()

# ---------------- session state: filters + DEMO data ----------------
WH_OPTS = sorted(inv_all["warehouse_id"].unique())
CAT_OPTS = sorted(inv_all["category"].dropna().unique())
SUP_OPTS = sorted(inv_all["supplier_id"].unique())
SKU_LABELS = {f"{r.product_name} ({r.sku_id})": r.sku_id
              for r in inv_all[["product_name", "sku_id"]].drop_duplicates().itertuples()}
DMIN, DMAX = inv_all["date"].min().date(), inv_all["date"].max().date()

st.session_state.setdefault("f_warehouses", WH_OPTS)
st.session_state.setdefault("f_categories", CAT_OPTS)
st.session_state.setdefault("f_suppliers", SUP_OPTS)
st.session_state.setdefault("f_medicines", [])
st.session_state.setdefault("f_dates", (DMIN, DMAX))
st.session_state.setdefault("thr_near", 180)
st.session_state.setdefault("thr_critical", 30)
st.session_state.setdefault("thr_poor", 80)
st.session_state.setdefault("demo_delta", {})     # sku_wh_key -> DEMO qty adjustment
st.session_state.setdefault("demo_moves", [])     # DEMO movement log (session only)
st.session_state.setdefault("acked_alerts", set())
st.session_state.setdefault("nav_page_key", "overview")  # grouped button-nav (Step 0 shell)
st.session_state.setdefault("entered_app", False)  # False -> cinematic hero landing first
st.session_state.setdefault("inv_page", 0)  # inventory pagination index (0-based)
st.session_state.setdefault("reviewed_recs", set())  # procurement reviews (DEMO, session-only)


def _reset_filters():
    """on_click callbacks run BEFORE widgets are created on the rerun,
    so it is safe to assign widget session-state keys here."""
    st.session_state["f_warehouses"] = WH_OPTS
    st.session_state["f_categories"] = CAT_OPTS
    st.session_state["f_suppliers"] = SUP_OPTS
    st.session_state["f_medicines"] = []
    st.session_state["f_dates"] = (DMIN, DMAX)


def _go(page_key: str):
    """Sidebar/header navigation helper (button on_click callback)."""
    st.session_state["nav_page_key"] = page_key


def _enter_app(page_key: str = "overview"):
    """Hero CTA: enter the console at the requested module."""
    st.session_state["entered_app"] = True
    st.session_state["nav_page_key"] = page_key


def _show_welcome():
    """Sidebar footer: return to the hero landing screen."""
    st.session_state["entered_app"] = False


def _set_date_preset(days):
    """Demand-page presets: set the global date-range widget state (callback = pre-rerun)."""
    st.session_state["f_dates"] = (DMIN, DMAX) if days is None else (DMAX - timedelta(days=days - 1), DMAX)


def _inv_page(delta: int):
    """Inventory pagination (Prev/Next). Upper bound is clamped when the page renders."""
    st.session_state["inv_page"] = max(0, int(st.session_state.get("inv_page", 0)) + delta)


def _ack_alerts(ids):
    """Acknowledge alerts (DEMO session state) + flag a one-time toast for the next run."""
    real = list(ids)
    st.session_state["acked_alerts"].update(real)
    st.session_state["just_acked"] = len(real)


def _mark_reviewed(key: str):
    """Procurement: mark a recommendation reviewed (DEMO only — never places a PO)."""
    st.session_state["reviewed_recs"].add(key)
    st.session_state["just_reviewed"] = True


def _global_search_changed():
    """Header medicine search: jump to Inventory with matching medicines filtered.
    Runs as the text_input's on_change — before widgets are recreated — so it may
    safely set the medicine-filter and nav keys."""
    q = (st.session_state.get("global_search") or "").strip().lower()
    if not q:
        return
    matches = [label for label in SKU_LABELS if q in label.lower()]
    if matches:
        st.session_state["f_medicines"] = matches
        st.session_state["nav_page_key"] = "inventory"
        st.session_state.pop("global_search_miss", None)
    else:
        st.session_state["global_search_miss"] = q


# Grouped sidebar navigation (Linear-style sections).
NAV_GROUPS = [
    ("Overview", [("Executive Dashboard", "overview")]),
    ("Operations", [("Inventory", "inventory"), ("Expiry Management", "expiry"),
                    ("Demand Analytics", "demand"), ("Suppliers", "suppliers"),
                    ("Procurement", "procurement")]),
    ("Intelligence", [("Alerts & Recommendations", "alerts"), ("Reports", "reports")]),
    ("System", [("Settings", "settings")]),
]
PAGE_TITLES = {key: label for _, items in NAV_GROUPS for label, key in items}

# ---------------- hero landing (first screen; entered_app gate) ----------------
# Video: Pexels 8657331 "Pharmacists working in a classic apothecary" (cottonbro studio),
# self-hosted in frontend/static/ (served at app/static/... via enableStaticServing),
# with the Pexels CDN file as an automatic fallback source + poster underneath.
HERO_VIDEO_LOCAL = "app/static/hero_bg.mp4"
HERO_VIDEO_FALLBACK = "https://videos.pexels.com/video-files/8657331/8657331-uhd_2732_1440_25fps.mp4"
HERO_POSTER = "app/static/hero_poster.jpg"


def render_hero():
    """Cinematic landing: live video background + PharmaTrack wordmark + real snapshot stats.
    The operational console keeps a calm solid background — video lives here, where
    first impressions matter and no data needs reading."""
    st.markdown("""
    <style>
    [data-testid="stAppViewContainer"] {background:#061410;}
    .block-container {max-width:1400px; padding-top:1.4rem;}
    section[data-testid="stSidebar"], [data-testid="collapsedControl"] {display:none;}
    </style>
    """, unsafe_allow_html=True)

    snap_all = snapshot_as_of(inv_all)
    total_val = float(snap_all["stock_value_inr"].sum()) if len(snap_all) else 0.0
    ticker = (" · ".join(sorted(inv_all["warehouse_name"].dropna().unique()))
              + f" · {inv_all['sku_id'].nunique()} medicines · {inv_all['supplier_id'].nunique()} suppliers · "
              + " · ".join(sorted(inv_all["category"].dropna().unique())))

    st.markdown(f"""
    <div class="pt-hero">
      <img class="pt-hero-poster" src="{HERO_POSTER}" alt="">
      <video class="pt-hero-video" autoplay muted loop playsinline preload="auto" poster="{HERO_POSTER}">
        <source src="{HERO_VIDEO_LOCAL}" type="video/mp4">
        <source src="{HERO_VIDEO_FALLBACK}" type="video/mp4">
      </video>
      <div class="pt-hero-shade"></div>
      <div class="pt-hero-content">
        <div class="pt-eyebrow pt-fade-up">Pharmaceutical Inventory Intelligence</div>
        <div class="pt-hero-title pt-fade-up pt-fade-up-1">Pharma<span class="pt-serif">Track</span></div>
        <div class="pt-hero-sub pt-fade-up pt-fade-up-2">Every medicine, warehouse and purchase order — monitored in one calm, intelligent console. Stockouts, expiry risk and supplier delays, surfaced before they cost you.</div>
        <div class="pt-hero-chips pt-fade-up pt-fade-up-3">
          <span class="pt-hero-chip">{fmt_inr_short(total_val)} inventory at snapshot</span>
          <span class="pt-hero-chip">{fmt_num(inv_all["sku_id"].nunique())} medicines</span>
          <span class="pt-hero-chip">{fmt_num(inv_all["warehouse_id"].nunique())} warehouses</span>
          <span class="pt-hero-chip">{fmt_num(inv_all["supplier_id"].nunique())} suppliers</span>
          <span class="pt-hero-chip">2024–2025 · {fmt_num(len(inv_all))} daily records</span>
        </div>
      </div>
      <div class="pt-hero-credit">Video: pharmacists in an apothecary · cottonbro studio via Pexels</div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1.1, 1.1, 2.2], gap="medium")
    with c1:
        st.button("Enter PharmaTrack console →", key="hero_enter", type="primary",
                  on_click=_enter_app, args=("overview",), width="stretch")
    with c2:
        st.button("Explore live inventory", key="hero_explore",
                  on_click=_enter_app, args=("inventory",), width="stretch")
    with c3:
        st.caption("Synthetic demonstration dataset for education — no real ordering, payments or dispensing decisions.")

    st.markdown(f'<div class="pt-marquee"><div class="pt-marquee-track">'
                f'<span style="padding-right:2.5rem">{ticker}</span>'
                f'<span style="padding-right:2.5rem">{ticker}</span></div></div>', unsafe_allow_html=True)


# Landing gate: show the hero until the user enters (or arrives via ?enter=1).
try:
    if st.query_params.get("enter") in ("1", "true"):
        st.session_state["entered_app"] = True
except Exception:
    pass
if not st.session_state.get("entered_app", False):
    render_hero()
    st.stop()


# ---------------- sidebar: brand, navigation, filters, thresholds ----------------
with st.sidebar:
    st.markdown("""
    <div style="display:flex;gap:10px;align-items:center;padding:2px 2px 4px 2px">
      <div style="width:34px;height:34px;border-radius:9px;background:var(--accent);color:#fff;
                  display:flex;align-items:center;justify-content:center;font-weight:700;font-size:19px;flex:0 0 auto">+</div>
      <div><div class="pt-brand-name">PharmaTrack</div>
      <div class="pt-brand-sub">Pharmaceutical Inventory Intelligence</div></div>
    </div>
    <span class="pt-badge">SYNTHETIC DEMO DATA · READ-ONLY SOURCE</span>
    """, unsafe_allow_html=True)
    page = st.session_state["nav_page_key"]
    for group, items in NAV_GROUPS:
        st.markdown(f'<div class="pt-nav-group">{group}</div>', unsafe_allow_html=True)
        for label, key in items:
            st.button(label, key=f"nav_{key}", type="primary" if key == page else "secondary",
                      on_click=_go, args=(key,), width="stretch")
    st.divider()
    st.markdown("**Filters** — apply to all modules")
    warehouses = st.multiselect("Warehouse", WH_OPTS, key="f_warehouses")
    categories = st.multiselect("Category", CAT_OPTS, key="f_categories")
    suppliers = st.multiselect("Supplier", SUP_OPTS, key="f_suppliers")
    picked = st.multiselect("Medicine (search / select)", list(SKU_LABELS.keys()), key="f_medicines")
    sku_ids = [SKU_LABELS[l] for l in picked]
    start_d, end_d = st.date_input("Date range", key="f_dates", min_value=DMIN, max_value=DMAX)
    st.button("↺ Reset filters", on_click=_reset_filters, width="stretch")
    st.divider()
    st.markdown("**Alert thresholds**")
    near_days = st.slider("Near-expiry warning (days)", 30, 730, key="thr_near", step=10)
    critical_days = st.slider("Critical-expiry window (days)", 0, 180, key="thr_critical", step=5)
    poor_on_time = st.slider("Poor supplier: on-time below (%)", 50, 98, key="thr_poor")
    st.divider()
    st.markdown("**Appearance**")
    st.toggle("Dark mode (experimental)", key="dark_mode",
              help="Charts and cards switch to dark tokens; some native controls may stay light.")
    st.caption("Experimental toggle: charts/cards adapt fully; native widgets follow via CSS.")
    st.markdown("""
    <div style="display:flex;gap:10px;align-items:center;padding:10px 2px 2px 2px;border-top:1px solid var(--border)">
      <div style="width:34px;height:34px;border-radius:999px;background:var(--accent-soft);color:var(--accent);
                  display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.8rem;flex:0 0 auto">DM</div>
      <div><div class="pt-profile-name">Demo user</div>
      <div class="pt-profile-role">Inventory Manager · Prototype session — no login yet</div></div>
    </div>
    """, unsafe_allow_html=True)
    st.button("↺ Welcome screen", on_click=_show_welcome, width="stretch",
              help="Return to the PharmaTrack hero landing")

period = apply_filters(inv_all, warehouses, categories, suppliers, sku_ids,
                       pd.Timestamp(start_d), pd.Timestamp(end_d))
snap = snapshot_as_of(period)
po_filt = po_all.copy()
if warehouses: po_filt = po_filt[po_filt["warehouse_id"].isin(warehouses)]
if suppliers:  po_filt = po_filt[po_filt["supplier_id"].isin(suppliers)]
if sku_ids:    po_filt = po_filt[po_filt["sku_id"].isin(sku_ids)]
if categories: po_filt = po_filt[po_filt["category"].isin(categories)]

with st.sidebar:
    st.caption("DEMO movements & alert acknowledgements are session-only "
               "(persisted later, Phase 3).")

if snap.empty:
    st.title("💊 PharmaTrack")
    st.info("**No data matches the current filters.** Try widening the date range, "
            "or use **↺ Reset filters** in the sidebar.")
    st.stop()

# ---- header bar (Step 0 shell): breadcrumb · global search · priority alerts ----
# Priority count is REAL: same rule builder as the Alerts page, Critical+High, unacknowledged.
_perf_h = supplier_performance(po_filt, supplier_dim) if len(po_filt) else pd.DataFrame()
_alerts_h = build_alerts(snap, _perf_h, near_days, critical_days, poor_on_time) if len(_perf_h) else pd.DataFrame()
priority_open = 0
if not _alerts_h.empty:
    priority_open = int(((~_alerts_h["alert_id"].isin(st.session_state["acked_alerts"]))
                         & (_alerts_h["severity"].isin(["Critical", "High"]))).sum())

hc1, hc2, hc3, hc4 = st.columns([2.2, 3, 1.2, 1.15], gap="medium")
with hc1:
    st.markdown(f'<div class="pt-crumb">PharmaTrack / <b>{PAGE_TITLES.get(page, page)}</b></div>'
                f'<span class="pt-chip"><span class="pt-live-dot"></span>Snapshot {snap["date"].max().date()}</span>', unsafe_allow_html=True)
with hc2:
    st.text_input("Search medicine", key="global_search", on_change=_global_search_changed,
                  placeholder="Search medicine or SKU — jumps to Inventory", label_visibility="collapsed")
with hc3:
    st.button(f"Alerts · {priority_open} priority" if priority_open else "Alerts",
              key="hdr_alerts", on_click=_go, args=("alerts",), width="stretch",
              help="Open Critical/High alerts from the current snapshot and filters")
with hc4:
    st.markdown("""
    <div style="display:flex;gap:8px;align-items:center;justify-content:flex-end;padding-top:3px">
      <div style="width:32px;height:32px;border-radius:999px;background:var(--accent-soft);color:var(--accent);
                  display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.75rem;flex:0 0 auto">DM</div>
      <div><div class="pt-profile-name" style="font-size:.8rem;line-height:1.1">Demo user</div>
      <div class="pt-profile-role">Prototype session</div></div>
    </div>
    """, unsafe_allow_html=True)
st.markdown('<div class="pt-header-rule"></div>', unsafe_allow_html=True)
_miss = st.session_state.pop("global_search_miss", None)
if _miss:
    st.warning(f"No medicine matches “{_miss}”. Try a product name fragment or an SKU ID such as SKU0001.")

# context strip shown on every page
active = sum([len(warehouses) < len(WH_OPTS), len(categories) < len(CAT_OPTS),
              len(suppliers) < len(SUP_OPTS), bool(sku_ids)])
st.caption(f"Period records: {fmt_num(len(period))}  ·  "
           f"Warehouses {len(warehouses)}/{len(WH_OPTS)} · Categories {len(categories)}/{len(CAT_OPTS)} · "
           f"Suppliers {len(suppliers)}/{len(SUP_OPTS)}  ·  Active filter groups: {active}")

PMC = st.column_config.NumberColumn(format="₹#,##0")
QTY = st.column_config.NumberColumn(format="#,##0")


# ================= PAGE FUNCTIONS =================
def page_overview():
    # --- greeting in the user's timezone (IST), not the server's ---
    now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
    part = "morning" if now_ist.hour < 12 else ("afternoon" if now_ist.hour < 17 else "evening")
    _hc1, _hc2 = st.columns([3, 1], gap="medium")
    with _hc1:
        st.markdown(f'<div class="pt-greeting">Good {part} · {now_ist.strftime("%A, %d %B %Y")} (IST)</div>', unsafe_allow_html=True)
        st.markdown('<div class="pt-page-title">Inventory Overview</div>'
                    '<div class="pt-page-sub">Monitor inventory health, expiry exposure and supply chain performance across all warehouses.</div>',
                    unsafe_allow_html=True)
    with _hc2:
        st.markdown(f'<div class="pt-meta-box"><span class="pt-meta-label">Reporting period</span><br>'
                    f'<b>{pd.Timestamp(start_d).date()} → {pd.Timestamp(end_d).date()}</b><br>'
                    f'<span class="pt-meta-label">Snapshot</span> <b>{snap["date"].max().date()}</b> · {fmt_num(len(period))} records</div>',
                    unsafe_allow_html=True)

    k = dashboard_kpis(snap, period, near_days)
    c_accent = ACCENT_DARK if DARK else ACCENT
    c_blue = BLUE_DARK if DARK else BLUE
    c_red = RED_DARK if DARK else RED
    status_map = STATUS_COLORS_DARK if DARK else STATUS_COLORS
    cat_pal = CAT_PALETTE_DARK if DARK else CAT_PALETTE

    snap_dt = snap["date"].max()
    daily_tot = period.groupby("date")["stock_value_inr"].sum()
    critical_lines = int((snap["stock_status"] == "Critical (below safety stock)").sum())
    stockout_lines = int((snap["stock_status"] == "Stockout").sum())
    overstock_lines = int((snap["stock_status"] == "Overstock").sum())
    near_lines = int((snap["days_to_expiry_latest_batch"] <= near_days).sum())
    near_crit_lines = int((snap["days_to_expiry_latest_batch"] <= critical_days).sum())

    # --- valid comparisons only: inventory value vs 30 days earlier (same filters) ---
    prev_dt = snap_dt - pd.Timedelta(days=30)
    prev_total = float(daily_tot.loc[prev_dt]) if prev_dt in daily_tot.index else float("nan")
    inv_delta_pct = (100 * (k["total_inventory_value"] / prev_total - 1)
                     if pd.notna(prev_total) and prev_total > 0 else float("nan"))

    # --- stockout records vs the prior equal-length period (only if fully in dataset) ---
    n_days = (pd.Timestamp(end_d) - pd.Timestamp(start_d)).days + 1
    prior_start = pd.Timestamp(start_d) - pd.Timedelta(days=n_days)
    stock_delta_pct = float("nan")
    if prior_start >= inv_all["date"].min():
        prior_period = apply_filters(inv_all, warehouses, categories, suppliers, sku_ids,
                                     prior_start, pd.Timestamp(start_d) - pd.Timedelta(days=1))
        prior_stockouts = float(prior_period["stockout_flag"].sum()) if len(prior_period) else float("nan")
        if pd.notna(prior_stockouts) and prior_stockouts > 0:
            stock_delta_pct = 100 * (k["stockout_records_period"] / prior_stockouts - 1)

    # --- featured inventory value: metric left, properly-proportioned trend chart right ---
    with st.container(border=True):
        fh1, fh2 = st.columns([1, 1.55], gap="large")
        with fh1:
            if pd.notna(inv_delta_pct):
                delta_line = f'<span class="pt-delta-flat">{fmt_delta(inv_delta_pct)}</span> vs 30 days earlier'
                prev_line = f'<div class="pt-hero-note">Previous period ({prev_dt.date()}): {fmt_inr(prev_total)}</div>'
            else:
                delta_line = '<span class="pt-delta-flat">— no 30-days-earlier comparison</span>'
                prev_line = '<div class="pt-hero-note">Comparison needs 30 earlier in-filter days.</div>'
            st.markdown(
                f'<div class="pt-hero-label">Total inventory value</div>'
                f'<div class="pt-hero-value">{fmt_inr_short(k["total_inventory_value"])}</div>'
                f'<div class="pt-hero-note">{delta_line}</div>{prev_line}'
                f'<div class="pt-hero-note">Exact snapshot value ({snap_dt.date()}): <b>{fmt_inr(k["total_inventory_value"])}</b></div>',
                unsafe_allow_html=True)
        with fh2:
            _fig = px.area(x=daily_tot.index, y=daily_tot.values)
            _fig.update_traces(line=dict(color=c_accent, width=2.2), fill="tozeroy",
                               fillcolor="rgba(62,201,167,0.15)" if DARK else "rgba(20,92,73,0.10)",
                               hovertemplate="<b>%{x:%d %b %Y}</b><br>Inventory value: ₹%{y:,.0f}<extra></extra>")
            _fig.update_xaxes(tickformat="%b %Y", nticks=6)
            _fig.update_yaxes(tickprefix="₹", tickformat=".2s")
            render_chart(_fig, height=190)
        st.caption("Daily inventory value across the selected period and filters — hover for exact values.")

    # --- supporting KPIs: custom cards — clear labels, prominent values, contextual line, delta where valid ---
    if pd.notna(stock_delta_pct):
        _so_cls = "pt-delta-good" if stock_delta_pct < 0 else ("pt-delta-bad" if stock_delta_pct > 0 else "pt-delta-flat")
        _so_delta = f'<div class="pt-kpi-delta {_so_cls}">{fmt_delta(stock_delta_pct)} vs prior period</div>'
    else:
        _so_delta = '<div class="pt-kpi-delta pt-delta-flat">— no full prior period in dataset</div>'
    _cards = [
        ("Active Medicines", fmt_num(k["n_medicines"]), "",
         "Distinct SKUs at snapshot under current filters", "Distinct SKUs in the snapshot under current filters"),
        ("Stockout Events", fmt_num(k["stockout_records_period"]), _so_delta,
         f"{fmt_num(stockout_lines)} lines stocked out at snapshot", "Daily SKU-warehouse records flagged stockout_flag in the selected period"),
        ("Expiry Risk Value", fmt_inr_short(k["near_expiry_value"]), "",
         f"Within {near_days} days · {fmt_num(near_lines)} lines · associated value",
         "Associated SKU-warehouse stock value within the near-expiry threshold (source has no per-batch quantity)"),
        ("Inventory Turnover", "—" if pd.isna(k["turnover"]) else f"{k['turnover']:.2f}×", "",
         "Period COGS ÷ average daily inventory value · synthetic data", "Period COGS ÷ average daily inventory value — illustrative only (synthetic data)"),
    ]
    for _col, (_label, _val, _delta, _ctx, _help) in zip(st.columns(4, gap="medium"), _cards):
        with _col:
            with st.container(border=True):
                st.markdown(f'<div class="pt-kpi" title="{_help}"><div class="pt-kpi-label">{_label}</div>'
                            f'<div class="pt-kpi-value">{_val}</div>{_delta}'
                            f'<div class="pt-kpi-context">{_ctx}</div></div>', unsafe_allow_html=True)

    # --- row 1: value by warehouse | stock health (severity-ordered bars, no donut) ---
    a, b = st.columns([1.35, 1], gap="medium")
    with a:
        wh_df = snap.groupby("warehouse_name", as_index=False)["stock_value_inr"].sum().sort_values("stock_value_inr")
        render_chart(px.bar(wh_df, x="stock_value_inr", y="warehouse_name", orientation="h",
                            title="Inventory value by warehouse (₹)", labels={"stock_value_inr": "₹", "warehouse_name": ""},
                            color_discrete_sequence=[c_accent], text_auto=".2s"))
    with b:
        health_order = ["Healthy", "Below reorder point", "Overstock", "Critical (below safety stock)", "Stockout"]
        health = (snap["stock_status"].value_counts().rename_axis("stock_status").reset_index(name="count")
                  .assign(stock_status=lambda d: pd.Categorical(d["stock_status"], categories=health_order, ordered=True))
                  .sort_values("stock_status"))
        render_chart(px.bar(health, x="count", y="stock_status", orientation="h", title="Stock health — snapshot lines",
                            labels={"count": "SKU-warehouse lines", "stock_status": ""},
                            color="stock_status", color_discrete_map=status_map,
                            category_orders={"stock_status": health_order}))

    # --- row 2: month-end inventory value (area) | monthly stockouts ---
    c, d = st.columns([1.6, 1], gap="medium")
    with c:
        monthly_end = daily_tot.resample("ME").last().dropna()
        fig = px.area(x=monthly_end.index, y=monthly_end.values, title="Month-end inventory value (₹)",
                      labels={"x": "", "y": "₹"})
        fig.update_traces(line=dict(color=c_accent, width=2), fill="tozeroy",
                          fillcolor="rgba(62,201,167,0.16)" if DARK else "rgba(14,107,92,0.12)")
        render_chart(fig)
    with d:
        monthly_so = (period.assign(month=period["date"].dt.to_period("M").dt.to_timestamp())
                      .groupby("month", as_index=False)["stockout_flag"].sum())
        render_chart(px.bar(monthly_so, x="month", y="stockout_flag", title="Stockout records per month",
                            labels={"month": "", "stockout_flag": "Records"}, color_discrete_sequence=[c_red]))

    # --- row 3: top medicines | needs attention (working navigation buttons) ---
    e, f = st.columns([1.35, 1], gap="medium")
    with e:
        top_df = (snap.groupby("product_name", as_index=False)["stock_value_inr"].sum()
                  .nlargest(10, "stock_value_inr").sort_values("stock_value_inr"))
        render_chart(px.bar(top_df, x="stock_value_inr", y="product_name", orientation="h",
                            title="Top 10 medicines by inventory value (₹)",
                            labels={"stock_value_inr": "₹", "product_name": ""},
                            color_discrete_sequence=[c_blue], text_auto=".2s"))
    with f:
        perf = supplier_performance(po_filt, supplier_dim) if len(po_filt) else pd.DataFrame()
        worst = perf.iloc[0] if len(perf) and pd.notna(perf.iloc[0]["on_time_pct"]) else None
        rows = [
            ("Critical" if stockout_lines else "Info", "Stockout lines at snapshot",
             f"{fmt_num(stockout_lines)} SKU-warehouse lines · snapshot {snap_dt.date()}", "alerts"),
            ("High", "Critical stock — below safety stock",
             f"{fmt_num(critical_lines)} lines need expedited replenishment review", "alerts"),
            ("High" if near_crit_lines else "Medium", "Near-expiry exposure",
             f"{fmt_num(near_lines)} lines within {near_days} days · {fmt_num(near_crit_lines)} within {critical_days} days", "expiry"),
            ("Medium" if overstock_lines else "Info", "Excess inventory",
             f"{fmt_num(overstock_lines)} overstock lines · pause ordering / transfer out", "inventory"),
        ]
        if worst is not None:
            rows.append(("High" if worst["on_time_pct"] < poor_on_time else "Info",
                         f"Weakest supplier: {worst['supplier_name']}",
                         f"{worst['on_time_pct']}% on-time · {fmt_num(worst['received_pos'])} received POs", "suppliers"))
        with st.container(border=True):
            st.markdown("**Needs attention**")
            st.caption("Computed live from this snapshot and the current filters.")
            for i, (sev, title, metric, target) in enumerate(rows):
                rc1, rc2 = st.columns([4, 1], gap="small")
                with rc1:
                    st.markdown(attention_row_html(sev, title, metric), unsafe_allow_html=True)
                with rc2:
                    st.button("View", key=f"attn_{i}_{target}", on_click=_go, args=(target,), width="stretch")

def page_inventory():
    section_header("Inventory", "Monitor medicine availability and warehouse stock levels. DEMO adjustments are session-only.")
    c_accent = ACCENT_DARK if DARK else ACCENT
    view = snap.copy()
    view["demo_adjustment"] = view["sku_wh_key"].map(st.session_state["demo_delta"]).fillna(0)
    view["adjusted_closing_stock"] = view["closing_stock"] + view["demo_adjustment"]

    m = st.columns(4, gap="medium")
    m[0].metric("Lines in snapshot", fmt_num(len(view)))
    m[0].caption("SKU-warehouse lines at snapshot")
    m[1].metric("Critical / stockout lines", fmt_num(view["stock_status"].isin(
        ["Critical (below safety stock)", "Stockout"]).sum()))
    m[1].caption("Below safety stock or stocked out")
    m[2].metric("Overstock lines", fmt_num((view["stock_status"] == "Overstock").sum()))
    m[2].caption("Above max-stock policy")
    m[3].metric("Snapshot stock value", fmt_inr_short(view["stock_value_inr"].sum()))
    m[3].caption(f"Snapshot {snap['date'].max().date()}")

    with st.container(border=True):
        st.markdown('<div class="pt-section-label">Find &amp; filter</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns([2, 1, 1], gap="medium")
        search = c1.text_input("Search medicine / SKU ID", "", placeholder="e.g. Paracetamol or SKU0001")
        status_opts = ["All statuses"] + sorted(view["stock_status"].dropna().unique())
        status_sel = c2.selectbox("Stock status", status_opts)
        sort_sel = c3.selectbox("Sort by", ["Medicine A–Z", "Highest stock value", "Lowest days of cover", "Highest closing stock"])
        c4, c5, c6 = st.columns([1, 1, 2], gap="medium")
        density = c4.selectbox("Table density", ["Comfortable", "Compact"])
        page_size = c5.selectbox("Rows per page", [25, 50, 100], index=1)
        if search:
            view = view[view["product_name"].str.contains(search, case=False, na=False)
                        | view["sku_id"].str.contains(search, case=False, na=False)]
        if status_sel != "All statuses":
            view = view[view["stock_status"] == status_sel]
        sort_map = {"Medicine A–Z": ("product_name", True), "Highest stock value": ("stock_value_inr", False),
                    "Lowest days of cover": ("days_of_cover", True), "Highest closing stock": ("closing_stock", False)}
        col0, asc = sort_map[sort_sel]
        view = view.sort_values(col0, ascending=asc)
        c6.caption(f"{fmt_num(len(view))} matching lines · CSV download exports all matching lines, not just this page.")

    total = len(view)
    pages = max(1, -(-total // page_size))  # ceil without importing math
    idx = min(int(st.session_state.get("inv_page", 0)), pages - 1)
    st.session_state["inv_page"] = idx
    start_i = idx * page_size
    slice_df = view.iloc[start_i:start_i + page_size]

    def _renamed(df):
        out = df[["warehouse_name", "sku_id", "product_name", "category", "supplier_name", "closing_stock",
                  "demo_adjustment", "adjusted_closing_stock", "on_order_qty", "inventory_position",
                  "days_of_cover", "stock_status", "stock_value_inr", "recommended_action"]].rename(columns={
            "warehouse_name": "Warehouse", "sku_id": "SKU", "product_name": "Medicine", "category": "Category",
            "supplier_name": "Supplier", "closing_stock": "Closing stock", "demo_adjustment": "DEMO adj.",
            "adjusted_closing_stock": "Adjusted stock", "on_order_qty": "On order",
            "inventory_position": "Inventory position", "days_of_cover": "Days of cover",
            "stock_status": "Status", "stock_value_inr": "Stock value (₹)", "recommended_action": "Recommended action"})
        out["Status"] = out["Status"].map(status_dot_text)
        return out

    table_header(f"Inventory snapshot — lines {fmt_num(start_i + 1) if total else 0}–{fmt_num(start_i + len(slice_df))} of {fmt_num(total)}",
                 _renamed(view), "pharmatrack_inventory_snapshot.csv")
    st.dataframe(_renamed(slice_df), width="stretch", hide_index=True, height=460 if density == "Comfortable" else 320,
                 column_config={"Stock value (₹)": PMC, "Closing stock": QTY, "Adjusted stock": QTY,
                                "On order": QTY, "Inventory position": QTY, "Days of cover": st.column_config.NumberColumn(format="0.0")})

    p1, p2, p3 = st.columns([1, 2, 1], gap="medium")
    with p1:
        st.button("← Previous", key="inv_prev", on_click=_inv_page, args=(-1,), disabled=idx == 0, width="stretch")
    with p2:
        st.caption(f"Page {idx + 1} of {pages}")
    with p3:
        st.button("Next →", key="inv_next", on_click=_inv_page, args=(1,), disabled=idx >= pages - 1, width="stretch")

    # ---- line detail panel (inspect any line on the current page) ----
    st.markdown('<div class="pt-section-label" style="margin-top:18px">Line detail</div>', unsafe_allow_html=True)
    if slice_df.empty:
        empty_state("No lines on this page", "Widen the search or filters above — the detail panel follows the current page.")
    else:
        labels = {f"{r.product_name} · {r.warehouse_name} ({r.sku_wh_key})": r.sku_wh_key for r in slice_df.itertuples()}
        if st.session_state.get("inv_detail_sel") not in labels:
            st.session_state["inv_detail_sel"] = next(iter(labels))
        choice = st.selectbox("Inspect a SKU-warehouse line", list(labels.keys()), key="inv_detail_sel")
        sel_key = labels[choice]
        row = snap.loc[snap["sku_wh_key"] == sel_key].iloc[0]
        adj = float(row["closing_stock"]) + float(st.session_state["demo_delta"].get(sel_key, 0))
        hist = period[period["sku_wh_key"] == sel_key].sort_values("date")
        with st.container(border=True):
            st.markdown(f"**{row['product_name']}** · {row['sku_id']} · {row['warehouse_name']} · {status_dot_text(row['stock_status'])}")
            dm = st.columns(4, gap="medium")
            dm[0].metric("Closing stock", fmt_num(adj), help="Includes session DEMO adjustment if any")
            dm[1].metric("On order", fmt_num(row["on_order_qty"]))
            dm[2].metric("Days of cover", f"{row['days_of_cover']:.1f}")
            dm[3].metric("Stock value", fmt_inr_short(row["stock_value_inr"]), help=fmt_inr(row["stock_value_inr"]))
            f1, f2 = st.columns(2, gap="medium")
            with f1:
                st.markdown(f"- **Category:** {row['category']} · **Dosage form:** {row['dosage_form']}\n"
                            f"- **Storage:** {row['storage_condition']} · **Shelf life:** {row['shelf_life_months']} months\n"
                            f"- **ABC class:** {row['abc_class']} · **Supplier:** {row['supplier_name']}")
            with f2:
                st.markdown(f"- **Unit cost:** {fmt_inr(row['unit_cost_inr'])} · **Unit price:** {fmt_inr(row['unit_price_inr'])}\n"
                            f"- **Safety stock:** {fmt_num(row['safety_stock'])} · **Reorder point:** {fmt_num(row['reorder_point'])}\n"
                            f"- **Latest batch:** {row['latest_batch_no']} · **Expires:** {pd.Timestamp(row['latest_batch_expiry_date']).date()} ({fmt_num(row['days_to_expiry_latest_batch'])} days)")
            dist = (snap[snap["sku_id"] == row["sku_id"]]
                    [["warehouse_name", "closing_stock", "days_of_cover", "stock_status", "stock_value_inr"]]
                    .rename(columns={"warehouse_name": "Warehouse", "closing_stock": "Closing stock",
                                     "days_of_cover": "Days of cover", "stock_status": "Status",
                                     "stock_value_inr": "Stock value (₹)"}))
            dist["Status"] = dist["Status"].map(status_dot_text)
            st.markdown("**Warehouse distribution for this medicine (snapshot)**")
            st.dataframe(dist, width="stretch", hide_index=True, height=180,
                         column_config={"Stock value (₹)": PMC, "Closing stock": QTY})
            if len(hist):
                render_chart(px.line(hist, x="date", y="demand_qty", title=f"Daily demand — {sel_key} (selected period)",
                                     labels={"date": "", "demand_qty": "Units"}, color_discrete_sequence=[c_accent]), height=260)
                recent = (hist.tail(10).iloc[::-1][["date", "receipts_qty", "issued_qty", "demand_qty",
                                                    "closing_stock", "expired_writeoff_qty"]]
                          .rename(columns={"date": "Date", "receipts_qty": "Receipts", "issued_qty": "Issued",
                                           "demand_qty": "Demand", "closing_stock": "Closing stock",
                                           "expired_writeoff_qty": "Expired write-off"}))
                st.dataframe(recent, width="stretch", hide_index=True, height=240,
                             column_config={"Receipts": QTY, "Issued": QTY, "Demand": QTY,
                                            "Closing stock": QTY, "Expired write-off": QTY})
            _perf = supplier_performance(po_filt, supplier_dim) if len(po_filt) else pd.DataFrame(columns=["on_time_pct"])
            _al = build_alerts(snap, _perf, near_days, critical_days, poor_on_time)
            rel = _al[_al["sku_wh_key"] == sel_key] if not _al.empty else _al
            st.markdown("**Related alerts for this line**")
            if len(rel):
                for _, a in rel.head(4).iterrows():
                    st.markdown(attention_row_html(a["severity"], f"{a['alert_type']} — {a['entity']}",
                                                   f"{a['metric']} · Action: {a['recommended_action']}"), unsafe_allow_html=True)
            else:
                st.caption("No rule-based alerts for this line at the current snapshot.")

    with st.container(border=True):
        st.markdown("**DEMO — record a stock movement (session only)**")
        st.caption("Original source records are never overwritten. Phase 3 persists these in separate DEMO tables.")
        with st.form("demo_move"):
            labels_all = {f"{r.sku_wh_key} · {r.product_name} @ {r.warehouse_name}": r.sku_wh_key for r in snap.itertuples()}
            choice_m = st.selectbox("SKU-warehouse", list(labels_all.keys()))
            cc1, cc2 = st.columns(2)
            delta = cc1.number_input("Quantity change (+ receipt / − issue)", value=0, step=1)
            reason = cc2.text_input("Reason", "Demo receipt")
            if st.form_submit_button("Apply DEMO adjustment", type="primary"):
                key = labels_all[choice_m]
                current = float(snap.loc[snap["sku_wh_key"] == key, "closing_stock"].iloc[0]) \
                    + st.session_state["demo_delta"].get(key, 0)
                if int(delta) == 0:
                    st.warning("Enter a non-zero quantity.")
                elif current + int(delta) < 0:
                    st.warning(f"Blocked: adjusted stock would become negative ({current + int(delta):,.0f}).")
                else:
                    st.session_state["demo_delta"][key] = st.session_state["demo_delta"].get(key, 0) + int(delta)
                    st.session_state["demo_moves"].append(
                        {"SKU-warehouse": key, "Change (units)": int(delta), "Reason": reason, "Type": "DEMO movement"})
                    toast_success(f"DEMO adjustment applied ({int(delta):+d} units) — source data unchanged.")
    if st.session_state["demo_moves"]:
        moves = pd.DataFrame(st.session_state["demo_moves"])
        table_header("DEMO movements this session", moves, "pharmatrack_demo_movements.csv")
        st.dataframe(moves, width="stretch", hide_index=True)

def page_expiry():
    section_header("Expiry Intelligence", "Monitor shelf-life exposure and prioritise inventory review (FEFO).")
    st.warning("**Source limitation (audited):** only the *latest batch per SKU-warehouse-day* is available — "
               "no per-batch quantities. FEFO below is therefore an expiry-ordered queue at SKU-warehouse level, "
               "and values are associated SKU-warehouse stock values. Expired stock must be quarantined — **never dispensed**.")
    c_red = RED_DARK if DARK else RED
    bucket_map = BUCKET_COLORS_DARK if DARK else BUCKET_COLORS
    eb = add_expiry_buckets(snap, near_days, critical_days)
    agg = (eb.groupby("expiry_bucket").agg(Lines=("sku_id", "size"), Value=("stock_value_inr", "sum"))
           .reindex(["Expired", "Critical", "Near expiry", "Safe"]).reset_index()
           .fillna({"Lines": 0, "Value": 0}))  # buckets absent at this snapshot -> 0, not NaN

    m = st.columns(4, gap="medium")
    for col, bucket in zip(m, ["Expired", "Critical", "Near expiry", "Safe"]):
        row = agg[agg["expiry_bucket"] == bucket]
        n = int(row["Lines"].iloc[0]) if len(row) else 0
        v = float(row["Value"].iloc[0]) if len(row) else 0.0
        col.metric(f"{bucket} lines", fmt_num(n), help=f"Associated stock value: {fmt_inr(v)}")
        col.caption(f"{fmt_inr_short(v)} associated value")

    a, b = st.columns([1, 1.35], gap="medium")
    with a:
        render_chart(px.bar(agg, x="expiry_bucket", y="Lines", title="SKU-warehouse lines by expiry bucket",
                            labels={"expiry_bucket": "", "Lines": "Lines"},
                            color="expiry_bucket", color_discrete_map=bucket_map), height=300)
    with b:
        render_chart(px.scatter(eb, x="days_to_expiry_latest_batch", y="stock_value_inr",
                                color="expiry_bucket", color_discrete_map=bucket_map,
                                hover_data={"product_name": True, "warehouse_name": True, "latest_batch_no": True,
                                            "days_to_expiry_latest_batch": True, "stock_value_inr": True,
                                            "expiry_bucket": False},
                                title="Expiry timeline — days remaining vs associated stock value",
                                labels={"days_to_expiry_latest_batch": "Days to expiry (latest batch)",
                                        "stock_value_inr": "Stock value (₹)", "expiry_bucket": ""}), height=300)

    with st.container(border=True):
        st.markdown('<div class="pt-section-label">FEFO queue controls</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1, 1], gap="medium")
        bucket_sel = c1.selectbox("Expiry bucket", ["All buckets", "Expired", "Critical", "Near expiry", "Safe"])
        limit_sel = c2.selectbox("Queue length (earliest expiry first)", [50, 100, 200, "All"])
    fefo = eb.sort_values("days_to_expiry_latest_batch")
    if bucket_sel != "All buckets":
        fefo = fefo[fefo["expiry_bucket"] == bucket_sel]
    if limit_sel != "All":
        fefo = fefo.head(int(limit_sel))
    show = fefo[["warehouse_name", "product_name", "sku_id", "latest_batch_no", "latest_batch_expiry_date",
                 "days_to_expiry_latest_batch", "expiry_bucket", "closing_stock", "stock_value_inr"]].rename(columns={
        "warehouse_name": "Warehouse", "product_name": "Medicine", "sku_id": "SKU", "latest_batch_no": "Latest batch",
        "latest_batch_expiry_date": "Batch expiry", "days_to_expiry_latest_batch": "Days to expiry",
        "expiry_bucket": "Bucket", "closing_stock": "SKU-WH stock (units)", "stock_value_inr": "Associated value (₹)"})
    table_header("FEFO priority queue — earliest expiry first", show, "pharmatrack_fefo_queue.csv")
    st.dataframe(show, width="stretch", hide_index=True, height=420,
                 column_config={"Associated value (₹)": PMC, "SKU-WH stock (units)": QTY,
                                "Days to expiry": st.column_config.ProgressColumn(format="%d", min_value=0, max_value=730, help="Progress bar scaled 0–730 days")})

    wo = (period.assign(month=period["date"].dt.to_period("M").dt.to_timestamp())
          .groupby("month", as_index=False)["expired_writeoff_qty"].sum())
    render_chart(px.bar(wo, x="month", y="expired_writeoff_qty", title="Monthly expired write-off quantity (units, selected period)",
                        labels={"month": "", "expired_writeoff_qty": "Units"}, color_discrete_sequence=[c_red]), height=300)

def page_demand():
    section_header("Demand Intelligence", "Understand medicine movement and demand patterns. No ML — documented rules only.")
    c_accent = ACCENT_DARK if DARK else ACCENT
    c_blue = BLUE_DARK if DARK else BLUE
    c_red = RED_DARK if DARK else RED
    cat_pal = CAT_PALETTE_DARK if DARK else CAT_PALETTE
    vel_map = VELOCITY_COLORS_DARK if DARK else VELOCITY_COLORS

    # date presets drive the SAME global date-range state as the sidebar (single source of truth)
    pc = st.columns([1, 1, 1, 1, 3], gap="medium")
    pc[0].button("Last 30D", key="preset_30", on_click=_set_date_preset, args=(30,), width="stretch")
    pc[1].button("Last 90D", key="preset_90", on_click=_set_date_preset, args=(90,), width="stretch")
    pc[2].button("Last 12M", key="preset_365", on_click=_set_date_preset, args=(365,), width="stretch")
    pc[3].button("All data", key="preset_all", on_click=_set_date_preset, args=(None,), width="stretch")
    pc[4].caption("Presets set the global date range — the snapshot becomes the period end.")

    tot_d = float(period["demand_qty"].sum()); tot_i = float(period["issued_qty"].sum()); tot_u = float(period["unfulfilled_qty"].sum())
    fill = (100 * tot_i / tot_d) if tot_d > 0 else float("nan")
    m = st.columns(4, gap="medium")
    m[0].metric("Total demand (period)", fmt_num(tot_d))
    m[0].caption("Requested units, all filters")
    m[1].metric("Total issued", fmt_num(tot_i))
    m[1].caption("Fulfilled from stock")
    m[2].metric("Unfulfilled demand", fmt_num(tot_u))
    m[2].caption("Demand stock could not meet")
    m[3].metric("Fill rate (issued ÷ demand)", "—" if pd.isna(fill) else f"{fill:.1f}%")
    m[3].caption("Period fulfilment ratio")

    daily = (period.groupby("date", as_index=False)[["demand_qty", "issued_qty", "unfulfilled_qty"]].sum()
             .melt(id_vars="date", var_name="Metric", value_name="Units"))
    labels = {"demand_qty": "Demand", "issued_qty": "Issued", "unfulfilled_qty": "Unfulfilled"}
    daily["Metric"] = daily["Metric"].map(labels)
    render_chart(px.line(daily, x="date", y="Units", color="Metric", title="Daily demand vs issued vs unfulfilled (units)",
                         color_discrete_map={"Demand": c_accent, "Issued": c_blue, "Unfulfilled": c_red}), height=330)

    a, b = st.columns(2, gap="medium")
    top_prod = (period.groupby("product_name", as_index=False)["demand_qty"].sum()
                .nlargest(15, "demand_qty").sort_values("demand_qty"))
    with a:
        render_chart(px.bar(top_prod, x="demand_qty", y="product_name", orientation="h",
                            title="Top 15 medicines by demand (period)", labels={"demand_qty": "Units", "product_name": ""},
                            color_discrete_sequence=[c_accent]), height=300)
    with b:
        cat_d = period.groupby("category", as_index=False)["demand_qty"].sum().sort_values("demand_qty")
        render_chart(px.bar(cat_d, x="demand_qty", y="category", orientation="h", title="Demand by category (period)",
                            labels={"demand_qty": "Units", "category": ""},
                            color="category", color_discrete_sequence=cat_pal), height=300)

    # single-medicine inspector: daily demand + 7-day rolling average + issued
    top20 = (period.groupby("product_name", as_index=False)["demand_qty"].sum()
             .nlargest(20, "demand_qty").sort_values("demand_qty", ascending=False)["product_name"].tolist())
    if top20:
        med = st.selectbox("Inspect a medicine (top 20 by period demand)", top20)
        sub = (period[period["product_name"] == med].groupby("date", as_index=False)
               [["demand_qty", "issued_qty"]].sum().sort_values("date"))
        sub["demand_7d_avg"] = sub["demand_qty"].rolling(7, min_periods=1).mean()
        melted = sub.melt(id_vars="date", value_vars=["demand_qty", "demand_7d_avg", "issued_qty"],
                          var_name="Metric", value_name="Units")
        melted["Metric"] = melted["Metric"].map({"demand_qty": "Daily demand", "demand_7d_avg": "7-day avg demand",
                                                 "issued_qty": "Issued"})
        render_chart(px.line(melted, x="date", y="Units", color="Metric",
                             title=f"{med} — daily demand, 7-day average and issued (all warehouses)",
                             color_discrete_map={"Daily demand": c_accent, "7-day avg demand": c_red,
                                                 "Issued": c_blue}), height=300)
    else:
        empty_state("No demand in this period", "Widen the date range or clear the medicine filter.")

    ds = demand_summary(period, policy)
    vel_sel = st.selectbox("Velocity class filter", ["All classes", "Fast-moving", "Moderate", "Slow-moving"])
    if vel_sel != "All classes":
        ds = ds[ds["velocity_class"] == vel_sel]
    scat_df = ds.dropna(subset=["demand_cv"])
    if len(scat_df):
        render_chart(px.scatter(scat_df, x="avg_daily_demand", y="demand_cv", color="velocity_class",
                                color_discrete_map=vel_map, size="total_demand", size_max=16,
                                hover_data={"product_name": True, "warehouse_id": True, "avg_daily_demand": True,
                                            "demand_cv": True, "total_demand": True, "velocity_class": False},
                                title="Demand variability — avg daily demand vs coefficient of variation (bubble = total demand)",
                                labels={"avg_daily_demand": "Avg daily demand", "demand_cv": "CV (std ÷ mean)",
                                        "velocity_class": ""}), height=320)
    st.caption("Velocity rule (documented): Fast = avg daily demand ≥ 75th percentile · Slow ≤ 25th percentile · otherwise Moderate. "
               "ABC-XYZ segment is from source planning dimensions. High CV = demand is hard to forecast.")
    show = ds.head(200).rename(columns={
        "sku_wh_key": "SKU-warehouse", "warehouse_id": "Warehouse ID", "sku_id": "SKU", "product_name": "Medicine",
        "category": "Category", "avg_daily_demand": "Avg daily demand", "total_demand": "Total demand",
        "total_issued": "Total issued", "total_unfulfilled": "Unfulfilled", "demand_cv": "Demand CV",
        "velocity_class": "Velocity", "abc_xyz_segment": "ABC-XYZ"})
    table_header(f"Demand by SKU-warehouse — {fmt_num(len(show))} lines", show, "pharmatrack_demand_summary.csv")
    st.dataframe(show, width="stretch", hide_index=True, height=420,
                 column_config={"Avg daily demand": st.column_config.NumberColumn(format="#,##0.0"),
                                "Demand CV": st.column_config.NumberColumn(format="0.00"),
                                "Total demand": QTY, "Total issued": QTY, "Unfulfilled": QTY})

def page_suppliers():
    section_header("Supplier Performance", "Monitor delivery reliability and procurement performance.")
    c_accent = ACCENT_DARK if DARK else ACCENT
    c_blue = BLUE_DARK if DARK else BLUE
    c_red = RED_DARK if DARK else RED
    perf = supplier_performance(po_filt, supplier_dim)
    perf["performance_flag"] = ["Poor — review" if v < poor_on_time else "OK" for v in perf["on_time_pct"]]
    received = po_filt[po_filt["actual_delivery_date"].notna()] if len(po_filt) else po_filt
    overall = round(100 * (1 - received["is_late"].mean()), 1) if len(received) else float("nan")
    worst = perf.iloc[0] if len(perf) else None

    m = st.columns(4, gap="medium")
    m[0].metric("Suppliers in view", fmt_num(len(perf)))
    m[0].caption("In current filters")
    m[1].metric("Purchase orders (filtered)", fmt_num(len(po_filt)))
    m[1].caption("All statuses incl. open")
    m[2].metric("Overall on-time %", "—" if pd.isna(overall) else f"{overall}%",
                help="Weighted across received POs in current filters")
    m[2].caption("Received POs only")
    m[3].metric("Weakest supplier", "—" if worst is None else f"{worst['on_time_pct']}%",
                help="—" if worst is None else f"{worst['supplier_name']} ({worst['supplier_id']})")
    m[3].caption("—" if worst is None else f"{worst['supplier_name']}")

    a, b = st.columns(2, gap="medium")
    with a:
        fig = px.bar(perf.sort_values("on_time_pct"), x="on_time_pct", y="supplier_name", orientation="h",
                     title="On-time delivery % (received POs only)", labels={"on_time_pct": "%", "supplier_name": ""},
                     color="performance_flag", color_discrete_map={"Poor — review": c_red, "OK": c_accent})
        # threshold line = the sidebar "poor supplier" rule, drawn on the chart (not just in a caption)
        fig.add_vline(x=poor_on_time, line_width=2, line_dash="dash", line_color=c_red,
                      annotation_text=f"Poor if < {poor_on_time}%", annotation_position="top right")
        render_chart(fig, height=300)
    with b:
        render_chart(px.bar(perf.sort_values("avg_actual_lead_days"), x="avg_actual_lead_days", y="supplier_name", orientation="h",
                            title="Average actual lead time (days)", labels={"avg_actual_lead_days": "Days", "supplier_name": ""},
                            color_discrete_sequence=[c_blue]), height=300)

    render_chart(px.scatter(perf.dropna(subset=["on_time_pct"]), x="avg_actual_lead_days", y="on_time_pct",
                            color="performance_flag", color_discrete_map={"Poor — review": c_red, "OK": c_accent},
                            size="total_ordered_value_inr", size_max=22,
                            hover_data={"supplier_name": True, "avg_actual_lead_days": True, "on_time_pct": True,
                                        "total_pos": True, "performance_flag": False},
                            title="Lead time vs reliability — bubble size = ordered value (₹)",
                            labels={"avg_actual_lead_days": "Avg actual lead time (days)", "on_time_pct": "On-time %",
                                    "performance_flag": ""}), height=320)

    show = perf[["supplier_id", "supplier_name", "total_pos", "received_pos", "open_pos", "on_time_pct", "delayed_pos",
                 "avg_actual_lead_days", "avg_delay_days", "avg_fill_rate_pct", "short_shipped_pos",
                 "total_ordered_value_inr", "planned_lead_time_mean_days", "delivery_reliability", "performance_flag"]].rename(columns={
        "supplier_id": "Supplier ID", "supplier_name": "Supplier", "total_pos": "Total POs", "received_pos": "Received",
        "open_pos": "Open", "on_time_pct": "On-time %", "delayed_pos": "Delayed POs", "avg_actual_lead_days": "Avg lead (days)",
        "avg_delay_days": "Avg delay (days)", "avg_fill_rate_pct": "Fill rate %", "short_shipped_pos": "Short-shipped",
        "total_ordered_value_inr": "Ordered value (₹)", "planned_lead_time_mean_days": "Planned lead (days)",
        "delivery_reliability": "Reliability", "performance_flag": "Flag"})
    table_header("Supplier scorecard", show, "pharmatrack_supplier_scorecard.csv")
    st.dataframe(show, width="stretch", hide_index=True, height=340,
                 column_config={"Ordered value (₹)": PMC,
                                "On-time %": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
                                "Fill rate %": st.column_config.NumberColumn(format="0.0'%'"),
                                "Reliability": st.column_config.NumberColumn(format="0.00")})
    st.caption(f"Poor-performance rule (sidebar threshold): on-time < {poor_on_time}% on received POs — also drawn as the dashed line above. "
               "Open POs (127 at source period end, no actuals yet) are excluded from on-time maths.")

    # supplier detail: recent real POs for the selected supplier
    if len(perf):
        st.markdown('<div class="pt-section-label" style="margin-top:16px">Supplier detail</div>', unsafe_allow_html=True)
        sup_sel = st.selectbox("Inspect a supplier", perf["supplier_name"].tolist())
        sid = perf.loc[perf["supplier_name"] == sup_sel, "supplier_id"].iloc[0]
        srow = perf.loc[perf["supplier_id"] == sid].iloc[0]
        with st.container(border=True):
            st.markdown(f"**{srow['supplier_name']}** ({sid}) · Planned lead {fmt_num(srow['planned_lead_time_mean_days'])}d · "
                        f"Reliability {srow['delivery_reliability']:.2f} · Flag: **{srow['performance_flag']}**")
            dm = st.columns(4, gap="medium")
            dm[0].metric("Received POs", fmt_num(srow["received_pos"]))
            dm[1].metric("On-time %", f"{srow['on_time_pct']}%")
            dm[2].metric("Avg lead (days)", fmt_num(srow["avg_actual_lead_days"], 1))
            dm[3].metric("Ordered value", fmt_inr_short(srow["total_ordered_value_inr"]), help=fmt_inr(srow["total_ordered_value_inr"]))
            recent = (po_filt[po_filt["supplier_id"] == sid].sort_values("order_date", ascending=False).head(12)
                      [["order_date", "product_name", "warehouse_name", "ordered_qty", "received_qty",
                        "actual_lead_time_days", "delay_days", "fill_rate", "po_status"]]
                      .rename(columns={"order_date": "Order date", "product_name": "Medicine", "warehouse_name": "Warehouse",
                                       "ordered_qty": "Ordered", "received_qty": "Received",
                                       "actual_lead_time_days": "Actual lead (d)", "delay_days": "Delay (d)",
                                       "fill_rate": "Fill rate", "po_status": "Status"}))
            st.dataframe(recent, width="stretch", hide_index=True, height=300,
                         column_config={"Ordered": QTY, "Received": QTY,
                                        "Fill rate": st.column_config.NumberColumn(format="0.0%")})

def page_procurement():
    section_header("Procurement Planning", "Identify replenishment requirements and inventory risks. No purchase order is ever placed.")
    c_accent = ACCENT_DARK if DARK else ACCENT
    with st.expander("How suggested quantities are calculated"):
        st.markdown("""
        - **Reorder point (recalculated)** = `forecast_daily_demand_28d × expected_lead_time_days + safety_stock` — shown beside the source value for audit.
        - Trigger: `inventory_position < reorder_point` (inventory position already includes on-order quantity).
        - **Suggested qty** = `eoq_qty + (reorder_point − inventory_position)`, capped so position + suggested ≤ `max_stock_level`.
        - Estimated cost = suggested qty × `unit_cost_inr`.
        - **Priority rule:** P1 = inventory position below safety stock · P2 = below reorder point (but at/above safety stock).
        """)
    rec = procurement_recommendations(snap)
    m = st.columns(3, gap="medium")
    m[0].metric("Lines needing reorder", fmt_num(len(rec)))
    m[0].caption("Below reorder point at snapshot")
    m[1].metric("Suggested units", fmt_num(rec["suggested_qty"].sum() if len(rec) else 0))
    m[1].caption("Across all recommendations")
    m[2].metric("Estimated procurement cost", fmt_inr_short(rec["estimated_cost_inr"].sum() if len(rec) else 0),
                help=fmt_inr(rec["estimated_cost_inr"].sum()) if len(rec) else "₹0")
    m[2].caption("Estimate only — nothing is ordered")

    if len(rec):
        rec = rec.copy()
        rec["Priority"] = ["P1 — below safety stock" if ip < ss else "P2 — below reorder point"
                           for ip, ss in zip(rec["inventory_position"], rec["safety_stock"])]
        rec["Reason"] = [f"Position {ip:,.0f} < reorder point {rp:,.0f} · {oo:,.0f} already on order · cover via forecast {fc:,.0f}/day"
                         for ip, rp, oo, fc in zip(rec["inventory_position"], rec["reorder_point"],
                                                   rec["on_order_qty"], rec["forecast_daily_demand_28d"])]
        rec["Reviewed (DEMO)"] = ["✓ reviewed" if k in st.session_state["reviewed_recs"] else "—" for k in rec["sku_wh_key"]]
        render_chart(px.bar(rec.head(15).sort_values("estimated_cost_inr"), x="estimated_cost_inr", y="product_name",
                            orientation="h", title="Top 15 recommendations by estimated cost (₹)",
                            labels={"estimated_cost_inr": "₹", "product_name": ""},
                            color_discrete_sequence=[c_accent], text_auto=".2s"), height=300)
        show = rec.head(300).rename(columns={
            "sku_wh_key": "SKU-warehouse", "warehouse_name": "Warehouse", "sku_id": "SKU", "product_name": "Medicine",
            "category": "Category", "supplier_name": "Supplier", "closing_stock": "Closing stock", "on_order_qty": "On order",
            "inventory_position": "Inventory position", "safety_stock": "Safety stock", "reorder_point": "Reorder point (source)",
            "reorder_point_recalc": "Reorder point (recalc)", "eoq_qty": "EOQ", "max_stock_level": "Max stock",
            "suggested_qty": "Suggested qty", "estimated_cost_inr": "Est. cost (₹)",
            "forecast_daily_demand_28d": "Forecast/day", "expected_lead_time_days": "Lead time (days)"})
        table_header("Reorder recommendations — select one below for the full calculation", show, "pharmatrack_procurement_recommendations.csv")
        st.dataframe(show, width="stretch", hide_index=True, height=420,
                     column_config={"Est. cost (₹)": PMC, "Suggested qty": QTY, "Inventory position": QTY,
                                    "Reorder point (source)": QTY, "Reorder point (recalc)": st.column_config.NumberColumn(format="#,##0.0")})

        # ---- formula explainer for one recommendation (all numbers from its own row) ----
        st.markdown('<div class="pt-section-label" style="margin-top:16px">Recommendation detail</div>', unsafe_allow_html=True)
        labels = {f"{r.product_name} · {r.warehouse_name} ({r.sku_wh_key})": r.sku_wh_key for r in rec.head(300).itertuples()}
        if st.session_state.get("proc_detail_sel") not in labels:
            st.session_state["proc_detail_sel"] = next(iter(labels))
        choice = st.selectbox("Inspect a recommendation", list(labels.keys()), key="proc_detail_sel")
        sel_key = labels[choice]
        r = rec.loc[rec["sku_wh_key"] == sel_key].iloc[0]
        if st.session_state.pop("just_reviewed", False):
            toast_success("Recommendation marked reviewed (DEMO) — no purchase order placed.")
        gap = float(r["reorder_point"] - r["inventory_position"])
        headroom = float(r["max_stock_level"] - r["inventory_position"])
        implied_unit = (float(r["estimated_cost_inr"]) / float(r["suggested_qty"])) if r["suggested_qty"] else 0.0
        with st.container(border=True):
            st.markdown(f"**{r['product_name']}** · {r['warehouse_name']} · Supplier: {r['supplier_name']} · "
                        f"Priority: **{r['Priority']}** · Reviewed (DEMO): **{r['Reviewed (DEMO)']}**")
            st.markdown(
                f"1. **Reorder point (recalculated):** forecast {fmt_num(r['forecast_daily_demand_28d'])} units/day × lead time "
                f"{fmt_num(r['expected_lead_time_days'])} days + safety stock {fmt_num(r['safety_stock'])} = **{fmt_num(r['reorder_point_recalc'])}** "
                f"(source value {fmt_num(r['reorder_point'])} — trigger uses the source value).\n"
                f"2. **Gap to cover:** reorder point {fmt_num(r['reorder_point'])} − inventory position {fmt_num(r['inventory_position'])} "
                f"(closing {fmt_num(r['closing_stock'])} + on order {fmt_num(r['on_order_qty'])}) = **{fmt_num(gap)} units**.\n"
                f"3. **Before cap:** EOQ {fmt_num(r['eoq_qty'])} + gap {fmt_num(gap)} = **{fmt_num(r['eoq_qty'] + gap)} units**.\n"
                f"4. **Max-stock cap:** max stock {fmt_num(r['max_stock_level'])} − position {fmt_num(r['inventory_position'])} = "
                f"{fmt_num(max(headroom, 0))} units of headroom → **suggested {fmt_num(r['suggested_qty'])} units**.\n"
                f"5. **Estimated cost:** {fmt_num(r['suggested_qty'])} units × implied unit cost {fmt_inr(implied_unit)} ≈ **{fmt_inr(r['estimated_cost_inr'])}**.")
            if sel_key in st.session_state["reviewed_recs"]:
                st.success("✓ Marked reviewed (DEMO, this session). No purchase order has been placed.")
            else:
                st.button("Mark reviewed (DEMO)", key="proc_review", on_click=_mark_reviewed, args=(sel_key,), width="stretch")
    else:
        st.success(f"**No lines are below their reorder point at the {snap['date'].max().date()} snapshot** "
                   "for the current filters. Try an earlier snapshot date, or review the watchlist below.")
        watch = (snap.assign(ratio=snap["inventory_position"] / snap["reorder_point"].replace(0, pd.NA))
                 .sort_values("ratio").head(10))
        show = watch[["warehouse_name", "product_name", "sku_id", "inventory_position", "reorder_point", "ratio", "days_of_cover"]].rename(columns={
            "warehouse_name": "Warehouse", "product_name": "Medicine", "sku_id": "SKU",
            "inventory_position": "Inventory position", "reorder_point": "Reorder point",
            "ratio": "Position ÷ reorder point", "days_of_cover": "Days of cover"})
        table_header("Watchlist — closest to reorder point (ratio → 1.0 means reorder soon)", show, "pharmatrack_procurement_watchlist.csv")
        st.dataframe(show, width="stretch", hide_index=True,
                     column_config={"Inventory position": QTY, "Reorder point": QTY,
                                    "Position ÷ reorder point": st.column_config.NumberColumn(format="0.00")})

def page_alerts():
    section_header("Alerts & Insights", "Important operational issues requiring attention — rule-based, from the current snapshot.")
    c_accent = ACCENT_DARK if DARK else ACCENT
    if st.session_state.pop("just_acked", 0):
        toast_success("Alert(s) acknowledged for this session.")
    perf = supplier_performance(po_filt, supplier_dim) if len(po_filt) else pd.DataFrame(columns=["on_time_pct"])
    alerts = build_alerts(snap, perf, near_days, critical_days, poor_on_time)
    if alerts.empty:
        empty_state("No alerts right now", "No rules fired for the current filters and thresholds. Try widening the date range or raising the near-expiry window in the sidebar.")
        return
    alerts["status"] = ["Acknowledged" if i in st.session_state["acked_alerts"] else "Open" for i in alerts["alert_id"]]
    sev_counts = alerts["severity"].value_counts()

    m = st.columns(4, gap="medium")
    for col, sev in zip(m, ["Critical", "High", "Medium", "Info"]):
        col.metric(f"{sev} alerts", fmt_num(int(sev_counts.get(sev, 0))))

    # priority inbox: most severe open alerts first, as scannable rows
    sev_rank = {"Critical": 0, "High": 1, "Medium": 2, "Info": 3}
    inbox = alerts[alerts["status"] == "Open"].assign(_r=lambda d: d["severity"].map(sev_rank)).sort_values("_r").head(6)
    if len(inbox):
        st.markdown('<div class="pt-section-label" style="margin-top:14px">Priority inbox — most severe open alerts</div>', unsafe_allow_html=True)
        for _, a in inbox.iterrows():
            st.markdown(attention_row_html(a["severity"], f"{a['alert_type']} — {a['entity']}",
                                           f"{a['metric']} · {a['warehouse']} · Action: {a['recommended_action']}"),
                        unsafe_allow_html=True)

    with st.container(border=True):
        st.markdown('<div class="pt-section-label">Filter alerts</div>', unsafe_allow_html=True)
        sev_order = [s for s in ["Critical", "High", "Medium", "Info"] if s in set(alerts["severity"])]
        type_order = sorted(alerts["alert_type"].unique())
        c1, c2, c3, c4 = st.columns([1, 1, 1.4, 1.6], gap="medium")
        sev_sel = c1.multiselect("Severity", sev_order, default=sev_order)
        status_sel = c2.multiselect("Status", ["Open", "Acknowledged"], default=["Open", "Acknowledged"])
        type_sel = c3.multiselect("Category", type_order, default=type_order)
        search = c4.text_input("Search alerts", "", placeholder="Medicine, warehouse or supplier…")
    filt = alerts[alerts["severity"].isin(sev_sel) & alerts["status"].isin(status_sel) & alerts["alert_type"].isin(type_sel)]
    if search:
        filt = filt[filt["entity"].str.contains(search, case=False, na=False)
                    | filt["warehouse"].str.contains(search, case=False, na=False)
                    | filt["supplier"].str.contains(search, case=False, na=False)]

    render_chart(px.bar(alerts["alert_type"].value_counts().rename_axis("alert_type").reset_index(name="count"),
                        x="count", y="alert_type", orientation="h", title="Alerts by type (all snapshot-generated)",
                        labels={"count": "Alerts", "alert_type": ""}, color_discrete_sequence=[c_accent]), height=300)

    open_ids = [i for i in filt.loc[filt["status"] == "Open", "alert_id"]]
    c1, c2 = st.columns([3, 1], gap="medium")
    to_ack = c1.multiselect("Select open alert IDs to acknowledge", open_ids)
    c2.button("✓ Acknowledge selected", type="primary", disabled=not to_ack, width="stretch",
              on_click=_ack_alerts, args=(to_ack,))
    if to_ack:
        st.caption(f"{len(to_ack)} alert(s) selected — acknowledgement is session-only in this prototype (persisted in the Phase 3 database).")

    show = filt.rename(columns={"alert_id": "Alert ID", "alert_type": "Type", "severity": "Severity", "entity": "Medicine / Supplier",
                                "warehouse": "Warehouse", "supplier": "Supplier", "sku_wh_key": "SKU-warehouse",
                                "metric": "Metric", "recommended_action": "Recommended action",
                                "alert_date": "Alert date", "status": "Status"})
    table_header(f"Alerts — {fmt_num(len(show))} shown", show, "pharmatrack_alerts.csv")
    st.dataframe(show, width="stretch", hide_index=True, height=460)
    st.caption("“Acknowledged” is the resolved state in this prototype — session-only until Phase 3 persists it with timestamp and user.")

def page_reports():
    section_header("Reports & Exports", "Download the current filtered views plus a live executive summary — generated from the same audited data, nothing fabricated.")
    k = dashboard_kpis(snap, period, near_days)
    snap_dt = snap["date"].max()
    perf_r = supplier_performance(po_filt, supplier_dim) if len(po_filt) else pd.DataFrame(columns=["on_time_pct", "supplier_name"])
    alerts_r = build_alerts(snap, perf_r, near_days, critical_days, poor_on_time) if len(perf_r) or "on_time_pct" in perf_r else pd.DataFrame()
    worst_r = perf_r.iloc[0] if len(perf_r) and pd.notna(perf_r.iloc[0]["on_time_pct"]) else None
    crit_lines = int((snap["stock_status"] == "Critical (below safety stock)").sum())
    near_lines_r = int((snap["days_to_expiry_latest_batch"] <= near_days).sum())

    _turn_txt = "—" if pd.isna(k["turnover"]) else f"{k['turnover']:.2f}x"
    summary_md = (
        f"# PharmaTrack Executive Summary\n\n"
        f"- **Snapshot:** {snap_dt.date()} · **Period:** {pd.Timestamp(start_d).date()} → {pd.Timestamp(end_d).date()}\n"
        f"- **Total inventory value:** {fmt_inr(k['total_inventory_value'])} ({fmt_inr_short(k['total_inventory_value'])})\n"
        f"- **Active medicines:** {k['n_medicines']} · **Warehouses in view:** {k['n_warehouses']}\n"
        f"- **Stockout records (period):** {fmt_num(k['stockout_records_period'])} · **Stockout lines at snapshot:** {k['stockouts_snapshot']}\n"
        f"- **Expiry risk value (≤ {near_days} days, associated):** {fmt_inr(k['near_expiry_value'])} across {fmt_num(near_lines_r)} lines\n"
        f"- **Inventory turnover (period):** {_turn_txt}\n"
        f"- **Critical lines (below safety stock):** {fmt_num(crit_lines)}\n"
        + (f"- **Weakest supplier:** {worst_r['supplier_name']} at {worst_r['on_time_pct']}% on-time ({fmt_num(worst_r['received_pos'])} received POs)\n" if worst_r is not None else "")
        + f"- **Open priority alerts (Critical+High):** {int(((~alerts_r['alert_id'].isin(st.session_state['acked_alerts'])) & (alerts_r['severity'].isin(['Critical', 'High']))).sum()) if not alerts_r.empty else 0}\n\n"
        f"_Synthetic demonstration dataset for education — not for operational or clinical decisions._\n"
    )

    with st.container(border=True):
        sc1, sc2 = st.columns([3, 1], gap="large")
        with sc1:
            st.markdown("**Executive summary (live preview)**")
            st.markdown(summary_md)
        with sc2:
            st.markdown("**Download**")
            st.download_button("⬇ Executive summary (.md)", data=summary_md.encode("utf-8"),
                               file_name="pharmatrack_executive_summary.md", mime="text/markdown",
                               key="dl_report_md", width="stretch")
            st.caption("Regenerates on every run from the current filters, snapshot and thresholds — identical numbers to the Dashboard.")

    st.markdown('<div class="pt-section-label" style="margin-top:18px">Dataset exports — current filters</div>', unsafe_allow_html=True)
    eb_r = add_expiry_buckets(snap, near_days, critical_days).sort_values("days_to_expiry_latest_batch")
    exports = [
        ("Inventory snapshot", "Latest-date stock position for every SKU-warehouse in view.",
         snap[["date", "warehouse_name", "sku_id", "product_name", "category", "supplier_name", "closing_stock",
               "on_order_qty", "inventory_position", "days_of_cover", "stock_status", "stock_value_inr"]],
         "pharmatrack_inventory_snapshot.csv"),
        ("FEFO expiry queue", "Earliest-expiring latest batches first (SKU-warehouse level — see Expiry page).",
         eb_r[["warehouse_name", "product_name", "sku_id", "latest_batch_no", "latest_batch_expiry_date",
               "days_to_expiry_latest_batch", "expiry_bucket", "closing_stock", "stock_value_inr"]],
         "pharmatrack_fefo_queue.csv"),
        ("Demand summary", "Per SKU-warehouse demand, fulfilment and velocity class for the selected period.",
         demand_summary(period, policy), "pharmatrack_demand_summary.csv"),
        ("Supplier scorecard", "PO counts, on-time %, lead times and ordered value by supplier.",
         perf_r, "pharmatrack_supplier_scorecard.csv"),
        ("Procurement recommendations", "Rule-based reorder suggestions at the current snapshot (estimates only).",
         procurement_recommendations(snap), "pharmatrack_procurement_recommendations.csv"),
        ("Alerts", "Rule-based alerts generated from the current snapshot and thresholds.",
         alerts_r, "pharmatrack_alerts.csv"),
    ]
    for i in range(0, len(exports), 2):
        cols = st.columns(2, gap="medium")
        for col, (title, desc, df, fname) in zip(cols, exports[i:i + 2]):
            with col:
                with st.container(border=True):
                    st.markdown(f"**{title}**")
                    st.caption(desc)
                    st.caption(f"{fmt_num(len(df))} rows · current filters")
                    download_csv(df, fname, label=f"⬇ {title} (CSV)")
    st.caption("Exports mirror exactly what each module shows under the same filters — open a module to inspect before downloading.")

def page_settings():
    section_header("Settings & Data Governance", "Thresholds, appearance, dataset provenance and prototype boundaries.")
    m = st.columns(3, gap="medium")
    m[0].metric("Near-expiry warning", f"{near_days} days")
    m[0].caption("Sidebar slider · single source of truth")
    m[1].metric("Critical-expiry window", f"{critical_days} days")
    m[1].caption("Sidebar slider · single source of truth")
    m[2].metric("Poor supplier below", f"{poor_on_time}% on-time")
    m[2].caption("Sidebar slider · single source of truth")

    with st.container(border=True):
        st.markdown("**Appearance**")
        st.markdown(f"Dark mode (experimental): **{'On' if DARK else 'Off'}** — toggle it in the sidebar under *Appearance*. "
                    "Charts, cards and tables switch tokens smoothly; a few native Streamlit menus may stay light.")
        st.markdown("**Session activity (DEMO, this browser session only)**")
        s = st.columns(3, gap="medium")
        s[0].metric("DEMO stock movements", fmt_num(len(st.session_state["demo_moves"])))
        s[1].metric("Lines with DEMO adjustment", fmt_num(len(st.session_state["demo_delta"])))
        s[2].metric("Alerts acknowledged", fmt_num(len(st.session_state["acked_alerts"])))

    with st.container(border=True):
        st.markdown('<div class="pt-section-label">Jump to module</div>', unsafe_allow_html=True)
        g = st.columns(4, gap="medium")
        for col, (label, key) in zip(g, [("Executive Dashboard", "overview"), ("Inventory", "inventory"),
                                         ("Procurement", "procurement"), ("Alerts & Insights", "alerts")]):
            col.button(label, key=f"set_go_{key}", on_click=_go, args=(key,), width="stretch")

    with st.container(border=True):
        st.markdown("**Dataset overview (audited source — synthetic)**")
        info = pd.DataFrame([
            ("Daily inventory", len(inv_all), "2024-01-01 → 2025-12-31 · date × warehouse × SKU"),
            ("Purchase orders", len(po_all), "One row per PO · 127 open at period end"),
            ("SKU-warehouse policy", len(policy), "5 warehouses × 60 SKUs · ABC-XYZ planning attributes"),
            ("Suppliers / Warehouses / Medicines", f"{len(supplier_dim)} / 5 / 60", "Dimension tables (dim_*.csv)")],
            columns=["Dataset", "Rows", "Notes"])
        st.dataframe(info, width="stretch", hide_index=True, column_config={"Rows": QTY})

    with st.container(border=True):
        st.markdown("**Guardrails**")
        st.markdown("""
        - Source files in `data/raw/` are **never modified**; DEMO data is labelled and session-only.
        - Expiry uses only the latest batch per SKU-warehouse-day — no fabricated batch quantities.
        - No machine learning, real ordering, payments, or connection to real pharma systems.
        - Expired medicines are **never** recommended for dispensing — quarantine and write off.
        - This is an educational prototype on synthetic data — not for operational or clinical decisions.
        """)

    if st.button("Reset session DEMO data & acknowledgements"):
        st.session_state["demo_delta"] = {}
        st.session_state["demo_moves"] = []
        st.session_state["acked_alerts"] = set()
        st.session_state["reviewed_recs"] = set()
        st.session_state["inv_page"] = 0
        toast_success("Session DEMO data cleared.")


# ================= dispatch =================
dispatch = {"overview": page_overview, "inventory": page_inventory, "expiry": page_expiry,
            "demand": page_demand, "suppliers": page_suppliers, "procurement": page_procurement,
            "alerts": page_alerts, "reports": page_reports, "settings": page_settings}
dispatch[page]()

st.divider()
st.caption("PharmaTrack v3 (premium design system) · Synthetic data for education/prototype only — "
           "not for operational or clinical decisions.")
