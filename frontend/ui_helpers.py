"""
UI helper functions for PharmaTrack (design tokens, formatting, chart styling).

Why a separate file? app.py stays focused on *pages and flow*; everything
visual-and-reusable lives here, so the FastAPI phase can ignore it entirely
and a student can tweak colours/formats in exactly one place.

Design tokens (premium system — see reports/premium_ui_design_plan.md):
light values are the default; *_DARK variants power the experimental
dark-mode toggle. Semantic colours communicate status, never decoration.
"""
import pandas as pd
import plotly.express as px
import streamlit as st

# ---------- colour tokens: light ----------
TEAL = "#0E766E"
BLUE = "#2F5AA6"
RED = "#B42318"
SLATE = "#64748B"
ACCENT = "#14532D"

STATUS_COLORS = {
    "Healthy": "#12805C",
    "Below reorder point": "#B7791F",
    "Critical (below safety stock)": "#DC6B24",
    "Overstock": "#5B6ABF",
    "Stockout": "#B42318",
}
BUCKET_COLORS = {
    "Expired": "#B42318",
    "Critical": "#DC6B24",
    "Near expiry": "#B7791F",
    "Safe": "#12805C",
}
SEVERITY_COLORS = {
    "Critical": "#B42318",
    "High": "#DC6B24",
    "Medium": "#B7791F",
    "Info": "#64748B",
}
CAT_PALETTE = ["#0E6B5C", "#2F5AA6", "#6D5BB5", "#B7791F", "#12805C",
               "#B42318", "#2C7A8C", "#6B8E3D", "#8A5BA6", "#9A6B2F"]

# ---------- colour tokens: dark (brighter for contrast on dark surfaces) ----------
TEAL_DARK, BLUE_DARK, RED_DARK = "#2FBF8F", "#6EA8FE", "#F06868"
ACCENT_DARK = "#D9B36A"

STATUS_COLORS_DARK = {
    "Healthy": "#2FBF8F",
    "Below reorder point": "#E3B341",
    "Critical (below safety stock)": "#F08A4B",
    "Overstock": "#8EA2E8",
    "Stockout": "#F06868",
}
BUCKET_COLORS_DARK = {
    "Expired": "#F06868",
    "Critical": "#F08A4B",
    "Near expiry": "#E3B341",
    "Safe": "#2FBF8F",
}
SEVERITY_COLORS_DARK = {
    "Critical": "#F06868",
    "High": "#F08A4B",
    "Medium": "#E3B341",
    "Info": "#9DB3A8",
}
CAT_PALETTE_DARK = ["#3EC9A7", "#6EA8FE", "#B7A6F5", "#E3B341", "#2FBF8F",
                    "#F06868", "#5BC0DE", "#A8C686", "#D0A6E8", "#D9A45B"]


def is_dark() -> bool:
    """True when the experimental dark-mode toggle is on (safe outside a session)."""
    try:
        return bool(st.session_state.get("dark_mode", False))
    except Exception:
        return False


# ---------- number formatting (Indian digit grouping: 1,10,508) ----------
def _indian_group(n: int) -> str:
    """Format an integer the Indian way: last 3 digits, then pairs."""
    s = str(abs(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    pairs = []
    while len(head) > 2:
        pairs.append(head[-2:])
        head = head[:-2]
    pairs.append(head)
    return ",".join(reversed(pairs)) + "," + tail


def fmt_inr(x) -> str:
    """Full rupee value, e.g. ₹1,10,508. Missing -> em dash."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    sign = "-" if x < 0 else ""
    return f"{sign}₹{_indian_group(int(round(abs(x))))}"


def fmt_inr_short(x) -> str:
    """Compact KPI value, e.g. ₹3.91 Cr / ₹11.05 L / ₹45.2K."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    ax = abs(x)
    if ax >= 1e7:
        return f"₹{x / 1e7:,.2f} Cr"
    if ax >= 1e5:
        return f"₹{x / 1e5:,.2f} L"
    if ax >= 1e3:
        return f"₹{x / 1e3:,.1f}K"
    return fmt_inr(x)


def fmt_num(x, decimals: int = 0) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return f"{x:,.{decimals}f}"


def fmt_delta(pct) -> str:
    """Signed percentage for KPI comparisons, e.g. ▲ 4.2% / ▼ 1.1% / —."""
    if pct is None or (isinstance(pct, float) and pd.isna(pct)):
        return "—"
    arrow = "▲" if pct > 0 else ("▼" if pct < 0 else "●")
    return f"{arrow} {abs(pct):.1f}%"


# ---------- Plotly styling (consistent charts, no modebar clutter) ----------
def style_fig(fig, height: int = 320, dark: bool = False):
    """Apply the PharmaTrack chart theme (light or dark variant)."""
    if dark:
        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter, Arial, sans-serif", size=12, color="#C7D5CC"),
            title=dict(font=dict(size=15, color="#EAF2ED")),
            hoverlabel=dict(bgcolor="#16211C", bordercolor="#33463B", font_color="#EAF2ED"),
        )
        grid = "#26332D"
    else:
        fig.update_layout(
            template="plotly_white",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter, Arial, sans-serif", size=12, color="#41544B"),
            title=dict(font=dict(size=15, color="#14201C")),
            hoverlabel=dict(bgcolor="white", bordercolor="#D8D5CC", font_color="#14201C"),
        )
        grid = "#E9E7E0"
    fig.update_layout(
        height=height,
        margin=dict(l=16, r=16, t=48, b=16),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(gridcolor=grid, zeroline=False)
    fig.update_yaxes(gridcolor=grid, zeroline=False)
    return fig


def render_chart(fig, height: int = 320, dark: bool | None = None):
    if dark is None:
        dark = is_dark()
    st.plotly_chart(style_fig(fig, height, dark=dark), width="stretch",
                    config={"displayModeBar": False})


def _hex_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def sparkline(x, y, color: str = TEAL, height: int = 110, dark: bool | None = None):
    """Tiny axis-free area chart for KPI cards. Caller passes REAL series data."""
    if dark is None:
        dark = is_dark()
    fig = px.area(x=x, y=y)
    fig.update_traces(line=dict(color=color, width=2), fill="tozeroy",
                      fillcolor=_hex_rgba(color, 0.14))
    fig.update_layout(height=height, margin=dict(l=4, r=4, t=6, b=4), showlegend=False)
    fig.update_xaxes(showticklabels=False, showgrid=False, zeroline=False)
    fig.update_yaxes(showticklabels=False, showgrid=False, zeroline=False)
    return style_fig(fig, height, dark=dark)


# ---------- small widgets / components ----------
VELOCITY_COLORS = {"Fast-moving": "#12805C", "Moderate": "#2F5AA6", "Slow-moving": "#B7791F"}
VELOCITY_COLORS_DARK = {"Fast-moving": "#2FBF8F", "Moderate": "#6EA8FE", "Slow-moving": "#E3B341"}


def status_dot_text(s) -> str:
    """Monochrome status cell for native dataframes (per-cell colours aren't supported)."""
    return f"● {s}" if pd.notna(s) else "—"


def section_header(title: str, subtitle: str = ""):
    """Consistent premium page heading (Manrope) + muted description, gentle fade-up."""
    html = f'<div class="pt-page-title pt-fade-up">{title}</div>'
    if subtitle:
        html += f'<div class="pt-page-sub">{subtitle}</div>'
    st.markdown(html, unsafe_allow_html=True)


def download_csv(df: pd.DataFrame, filename: str, label: str = "⬇ Download CSV"):
    """Streamlit download button for a dataframe (current filtered view)."""
    st.download_button(
        label,
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=filename,
        mime="text/csv",
        key=f"dl_{filename}",
        width="stretch",
    )


def table_header(title: str, df: pd.DataFrame, filename: str):
    """Table title on the left, its CSV download button on the right."""
    c1, c2 = st.columns([4, 1])
    c1.markdown(f"**{title}**")
    with c2:
        download_csv(df, filename)


def toast_success(msg: str):
    """Small confirmation popup (falls back gracefully in older Streamlit)."""
    try:
        st.toast(msg, icon="✓")
    except Exception:
        st.success(msg)


def empty_state(title: str, hint: str):
    """Friendly zero-result panel with a named next action."""
    st.info(f"**{title}**\n\n{hint}")


def attention_row_html(severity: str, title: str, metric: str) -> str:
    """One 'Needs attention' row: severity stripe + title/metric (CSS in app.py)."""
    cls = {"Critical": "pt-attn-critical", "High": "pt-attn-high",
           "Medium": "pt-attn-medium", "Info": "pt-attn-info"}.get(severity, "pt-attn-info")
    return (f'<div class="pt-attn {cls}"><div><div class="pt-attn-title">{title}</div>'
            f'<div class="pt-attn-metric">{metric}</div></div></div>')
