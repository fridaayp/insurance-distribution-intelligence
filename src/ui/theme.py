"""Design tokens, Plotly template, and global CSS for the dashboard.

Every colour used by the app is defined here so that pages and charts stay
consistent. Change a value once and it updates everywhere.
"""
from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------------------------
# Tokens
# ---------------------------------------------------------------------------
NAVY = "#0F2742"
INK = "#1B2B41"
MUTED = "#66788F"
SUBTLE = "#8A99AD"
LINE = "#E1E7F0"
GRID = "#EDF1F6"
SURFACE = "#FFFFFF"
PRIMARY = "#1F5BD8"
PRIMARY_SOFT = "#EAF1FF"
TARGET = "#9AABC0"  # neutral reference series (targets, baselines)

# Status colours are reserved for state, never reused as a series colour.
GOOD = "#13795B"
WARN = "#B7791F"
BAD = "#C2453D"
NEUTRAL = "#7B8BA1"

TONE_COLORS = {"good": GOOD, "warn": WARN, "bad": BAD, "neutral": NEUTRAL, "info": PRIMARY}

# One fixed colour per distribution channel. Colour follows the entity, so a
# channel keeps its colour on every chart and under every filter.
# Validated (adjacent CVD ΔE ≥ 12.6) with the dataviz palette validator.
CHANNEL_COLORS = {
    "Bancassurance": "#257DE0",
    "Agency Partnership": "#F47230",
    "Digital Partnership": "#00B894",
    "Financing Partner": "#6A4CE2",
    "Affinity": "#EE7FAC",
}
CHANNEL_SYMBOLS = {
    "Bancassurance": "circle",
    "Agency Partnership": "square",
    "Digital Partnership": "diamond",
    "Financing Partner": "triangle-up",
    "Affinity": "hexagon",
}
FALLBACK_SERIES = ["#257DE0", "#F47230", "#00B894", "#6A4CE2", "#EE7FAC"]


def channel_color(channel: str) -> str:
    return CHANNEL_COLORS.get(channel, NEUTRAL)


def channel_order(channels) -> list[str]:
    """Known channels in their fixed order, then any unknown ones."""
    present = list(dict.fromkeys(channels))
    known = [c for c in CHANNEL_COLORS if c in present]
    return known + sorted(c for c in present if c not in CHANNEL_COLORS)


def attainment_tone(value: float | None, threshold: float) -> str:
    if value is None or value != value:  # NaN check
        return "neutral"
    if value >= 1:
        return "good"
    if value >= threshold:
        return "info"
    return "bad"


def attainment_color(value: float | None, threshold: float) -> str:
    return TONE_COLORS[attainment_tone(value, threshold)]


# ---------------------------------------------------------------------------
# Plotly
# ---------------------------------------------------------------------------
FONT_FAMILY = '"Source Sans Pro", "Source Sans 3", system-ui, -apple-system, "Segoe UI", sans-serif'

_template = go.layout.Template()
_template.layout = go.Layout(
    font=dict(family=FONT_FAMILY, color=MUTED, size=12),
    paper_bgcolor=SURFACE,
    plot_bgcolor=SURFACE,
    colorway=FALLBACK_SERIES,
    margin=dict(l=14, r=22, t=40, b=14),
    hoverlabel=dict(bgcolor=NAVY, bordercolor=NAVY, font=dict(color="#FFFFFF", size=12, family=FONT_FAMILY)),
    legend=dict(
        orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
        bgcolor="rgba(0,0,0,0)", font=dict(size=11, color=INK), title=dict(text=""),
    ),
    xaxis=dict(
        showgrid=False, zeroline=False, linecolor=LINE, ticks="",
        tickfont=dict(size=11, color=MUTED), title=dict(font=dict(size=11, color=SUBTLE)), automargin=True,
    ),
    yaxis=dict(
        gridcolor=GRID, zeroline=False, linecolor="rgba(0,0,0,0)", ticks="",
        tickfont=dict(size=11, color=MUTED), title=dict(font=dict(size=11, color=SUBTLE)), automargin=True,
    ),
    bargap=0.32,
)
pio.templates["idi"] = _template
pio.templates.default = "plotly_white+idi"

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def finish(fig: go.Figure, height: int = 340, legend: bool | None = None) -> go.Figure:
    """Apply final sizing; the shared template already handles styling."""
    fig.update_layout(height=height, legend_title_text="")
    if legend is not None:
        fig.update_layout(showlegend=legend)
    return fig


def show(fig: go.Figure, height: int = 340, legend: bool | None = None) -> None:
    st.plotly_chart(finish(fig, height, legend), width="stretch", config=PLOTLY_CONFIG, theme=None)


def idr_axis(fig: go.Figure, axis: str = "y", decimals: int = 1) -> None:
    """Format an axis whose values are in billions of rupiah."""
    kwargs = dict(tickprefix="Rp ", ticksuffix="B", tickformat=f",.{decimals}f")
    (fig.update_yaxes if axis == "y" else fig.update_xaxes)(**kwargs)


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
_CSS = f"""
<style>
:root {{
  --idi-navy: {NAVY}; --idi-ink: {INK}; --idi-muted: {MUTED}; --idi-subtle: {SUBTLE};
  --idi-line: {LINE}; --idi-surface: {SURFACE}; --idi-primary: {PRIMARY};
  --idi-primary-soft: {PRIMARY_SOFT}; --idi-good: {GOOD}; --idi-warn: {WARN}; --idi-bad: {BAD};
  --idi-shadow: 0 1px 2px rgba(15,39,66,.04), 0 4px 14px rgba(15,39,66,.04);
}}

/* ---------- Layout ---------- */
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1320px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
#MainMenu, footer {{ visibility: hidden; }}

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, #0B1E36 0%, #102B49 62%, #0B1E36 100%);
  border-right: 1px solid rgba(255,255,255,.06);
}}
section[data-testid="stSidebar"] hr {{ border-color: rgba(180,205,240,.14); margin: .9rem 0; }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a {{
  border-radius: 9px; padding: .45rem .7rem; margin: 1px 0;
}}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.07); }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a span {{ color: #C7D5E8; font-weight: 550; font-size: .9rem; }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"],
section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {{
  background: #1E467F; box-shadow: inset 0 0 0 1px rgba(132,177,255,.22);
}}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] span {{ color: #FFFFFF; font-weight: 700; }}
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color: #A9BCD5; font-size: .8rem; font-weight: 600; }}
.idi-side-label {{ color: #8FA8C8; font-size: .68rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; margin: .2rem 0 .55rem; }}
.idi-brand {{ display: flex; align-items: center; gap: 11px; padding: 2px 0 4px; }}
.idi-brand img {{ width: 46px; height: 50px; object-fit: contain; }}
.idi-brand-name {{ color: #F6F9FF; font-size: 1.02rem; font-weight: 750; line-height: 1.22; letter-spacing: -.01em; }}
.idi-brand-tag {{ color: #8FA8C8; font-size: .72rem; margin-top: 2px; }}
.idi-author {{ display: flex; align-items: center; gap: 10px; }}
.idi-avatar {{ width: 38px; height: 38px; min-width: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(145deg,#315EB2,#203B75); border: 1px solid #5E8EEA; color: #fff; font-size: .8rem; font-weight: 800; }}
.idi-author-name {{ color: #F2F6FD; font-size: .84rem; font-weight: 700; }}
.idi-author-role {{ color: #8FA8C8; font-size: .72rem; }}
.idi-author-note {{ color: #7F99B9; font-size: .7rem; margin-top: 8px; }}

/* ---------- Page header ---------- */
.idi-eyebrow {{ color: var(--idi-primary); font-size: .72rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; margin-bottom: .35rem; }}
.idi-title {{ color: var(--idi-navy); font-size: clamp(1.9rem, 2.6vw, 2.35rem); font-weight: 800; letter-spacing: -.035em; line-height: 1.1; margin: 0; }}
.idi-subtitle {{ color: var(--idi-muted); font-size: .98rem; margin: .45rem 0 0; max-width: 760px; }}
.idi-header {{ margin-bottom: 1.25rem; }}

/* ---------- Context bar ---------- */
.idi-context {{ display: grid; grid-template-columns: repeat(4, minmax(0,1fr)); background: var(--idi-surface);
  border: 1px solid var(--idi-line); border-radius: 12px; box-shadow: var(--idi-shadow); margin-bottom: 1.4rem; overflow: hidden; }}
.idi-context > div {{ padding: .7rem 1rem; border-right: 1px solid var(--idi-line); min-width: 0; }}
.idi-context > div:last-child {{ border-right: none; }}
.idi-context-label {{ color: var(--idi-subtle); font-size: .68rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }}
.idi-context-value {{ color: var(--idi-ink); font-size: .9rem; font-weight: 650; margin-top: 2px; overflow-wrap: anywhere; }}

/* ---------- Section titles ---------- */
.idi-section {{ margin: 1.6rem 0 .7rem; }}
.idi-section h3 {{ color: var(--idi-navy); font-size: 1.2rem; font-weight: 760; letter-spacing: -.02em; margin: 0; padding: 0; }}
.idi-section p {{ color: var(--idi-muted); font-size: .88rem; margin: .2rem 0 0; }}

/* ---------- KPI cards ---------- */
.idi-kpis {{ display: grid; grid-template-columns: repeat(var(--cols, 4), minmax(0,1fr)); gap: 14px; margin-bottom: .4rem; }}
.idi-kpi {{ background: var(--idi-surface); border: 1px solid var(--idi-line); border-radius: 14px; padding: 16px 17px 13px;
  box-shadow: var(--idi-shadow); display: flex; flex-direction: column; min-width: 0; position: relative; overflow: hidden; }}
.idi-kpi::before {{ content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px; background: var(--accent, transparent); }}
.idi-kpi-label {{ color: var(--idi-muted); font-size: .7rem; font-weight: 750; letter-spacing: .08em; text-transform: uppercase; }}
.idi-kpi-value {{ color: var(--idi-navy); font-size: clamp(1.45rem, 2vw, 1.9rem); font-weight: 800; letter-spacing: -.03em; line-height: 1.15; margin: 8px 0 4px; overflow-wrap: anywhere; }}
.idi-kpi-value.small {{ font-size: clamp(1.1rem, 1.5vw, 1.35rem); line-height: 1.25; }}
.idi-kpi-note {{ color: var(--idi-subtle); font-size: .78rem; line-height: 1.4; }}
.idi-kpi-rows {{ margin-top: auto; padding-top: 8px; }}
.idi-kpi-row {{ display: flex; justify-content: space-between; gap: 8px; border-top: 1px solid #EEF2F7; padding-top: 6px; margin-top: 6px; font-size: .76rem; }}
.idi-kpi-row span {{ color: var(--idi-subtle); }}
.idi-kpi-row strong {{ font-weight: 700; text-align: right; }}
.tone-good {{ color: var(--idi-good) !important; }} .tone-bad {{ color: var(--idi-bad) !important; }}
.tone-warn {{ color: var(--idi-warn) !important; }} .tone-neutral {{ color: var(--idi-subtle) !important; }}
.tone-info {{ color: var(--idi-primary) !important; }}

/* ---------- Insights ---------- */
.idi-insights {{ display: grid; grid-template-columns: repeat(var(--cols, 3), minmax(0,1fr)); gap: 12px; margin: .9rem 0 .2rem; }}
.idi-insight {{ background: var(--idi-surface); border: 1px solid var(--idi-line); border-radius: 12px; padding: 12px 14px; display: flex; gap: 10px; }}
.idi-dot {{ width: 8px; height: 8px; min-width: 8px; border-radius: 50%; margin-top: 7px; }}
.idi-insight-title {{ color: var(--idi-navy); font-size: .82rem; font-weight: 760; }}
.idi-insight-body {{ color: #4A5D75; font-size: .84rem; line-height: 1.5; margin-top: 2px; }}
.idi-insight-tag {{ font-size: .64rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; }}

/* ---------- Badges & action cards ---------- */
.idi-badge {{ display: inline-block; border-radius: 6px; padding: 2px 8px; font-size: .68rem; font-weight: 800; letter-spacing: .04em; }}
.idi-badge.bad {{ background: #FDECEA; color: #A23A33; }} .idi-badge.warn {{ background: #FDF3E1; color: #8A5B12; }}
.idi-badge.good {{ background: #E6F4EE; color: #0F6248; }} .idi-badge.info {{ background: var(--idi-primary-soft); color: #1B4DB5; }}
.idi-badge.neutral {{ background: #EEF2F7; color: #4A5D75; }}
.idi-action {{ background: var(--idi-surface); border: 1px solid var(--idi-line); border-radius: 12px; padding: 13px 15px; margin-bottom: 10px; }}
.idi-action-head {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
.idi-action-partner {{ color: var(--idi-navy); font-weight: 760; font-size: .92rem; }}
.idi-action-signal {{ color: var(--idi-muted); font-size: .8rem; margin: 3px 0 8px; }}
.idi-action ol {{ margin: 0; padding-left: 18px; color: #3A4E68; font-size: .84rem; line-height: 1.55; }}

/* ---------- Native widgets ---------- */
[data-testid="stPlotlyChart"] {{ background: var(--idi-surface); border: 1px solid var(--idi-line); border-radius: 14px; box-shadow: var(--idi-shadow); overflow: hidden; }}
[data-testid="stTabs"] [data-baseweb="tab-list"] {{ gap: 4px; }}
[data-testid="stTabs"] button[role="tab"] p {{ font-weight: 650; }}
[data-testid="stExpander"] details {{ background: var(--idi-surface); border-radius: 12px; }}

@media (max-width: 1100px) {{
  .idi-kpis {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
  .idi-insights {{ grid-template-columns: 1fr; }}
}}
@media (max-width: 640px) {{
  .idi-kpis, .idi-context {{ grid-template-columns: 1fr; }}
  .idi-context > div {{ border-right: none; border-bottom: 1px solid var(--idi-line); }}
}}
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)
