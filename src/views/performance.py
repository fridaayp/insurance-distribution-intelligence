"""Performance Analysis page."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.context import Context
from src.insights import PERSISTENCY_FLOOR, performance_insights
from src.ui import theme
from src.ui.components import Kpi, context_bar, insight_grid, kpi_grid, page_header, section
from src.ui.formatting import gap_label, money, pct


def _monthly(df: pd.DataFrame) -> pd.DataFrame:
    m = (
        df.assign(month=df["month"].dt.to_period("M").dt.to_timestamp())
        .groupby("month", as_index=False)[["premium_actual_idr", "premium_target_idr", "leads", "policies_issued"]].sum()
    )
    m["att"] = m["premium_actual_idr"] / m["premium_target_idr"].where(m["premium_target_idr"] > 0)
    m["conv"] = m["policies_issued"] / m["leads"].where(m["leads"] > 0)
    return m


def _channel_bar(frame: pd.DataFrame, x: str, fmt: str, hover: str, ref: float | None = None, ref_label: str = "") -> go.Figure:
    frame = frame.sort_values(x)
    fig = go.Figure(go.Bar(
        x=frame[x], y=frame["channel"], orientation="h",
        marker=dict(color=[theme.channel_color(c) for c in frame["channel"]], cornerradius=4),
        text=[fmt.format(v) for v in frame[x]], textposition="outside", cliponaxis=False,
        textfont=dict(color=theme.INK, size=11), hovertemplate=hover,
    ))
    if ref is not None:
        fig.add_vline(x=ref, line=dict(color=theme.BAD, dash="dot", width=1),
                      annotation_text=ref_label, annotation_font=dict(size=10, color=theme.BAD))
    fig.update_xaxes(showgrid=True, gridcolor=theme.GRID, range=[0, frame[x].max() * 1.18])
    fig.update_layout(margin=dict(r=56))
    return fig


def _premium(df: pd.DataFrame, threshold: float) -> None:
    actual, target = df["premium_actual_idr"].sum(), df["premium_target_idr"].sum()
    kind, amount = gap_label(target, actual)
    kpi_grid([
        Kpi("Actual premium", money(actual)),
        Kpi("Target premium", money(target)),
        Kpi(f"Premium {kind.lower()}", amount, tone="bad" if kind == "Shortfall" else "good"),
    ])
    m = _monthly(df)
    left, right = st.columns(2, gap="medium")
    with left:
        section("Actual vs target", "Monthly premium, Rp billions.")
        fig = go.Figure()
        fig.add_scatter(x=m["month"], y=m["premium_target_idr"] / 1e9, name="Target", mode="lines",
                        line=dict(color=theme.TARGET, dash="dot", width=2), hovertemplate="Target Rp %{y:,.2f}B<extra></extra>")
        fig.add_scatter(x=m["month"], y=m["premium_actual_idr"] / 1e9, name="Actual", mode="lines+markers",
                        line=dict(color=theme.PRIMARY, width=2.5), marker=dict(size=7, line=dict(color="#fff", width=1.5)),
                        hovertemplate="Actual Rp %{y:,.2f}B<extra></extra>")
        theme.idr_axis(fig)
        fig.update_xaxes(tickformat="%b %Y")
        fig.update_layout(hovermode="x unified")
        theme.show(fig, 330)
    with right:
        section("Monthly attainment", f"Coloured against the 100% target and the {threshold:.0%} threshold.")
        fig = go.Figure(go.Bar(
            x=m["month"], y=m["att"], marker=dict(color=[theme.attainment_color(v, threshold) for v in m["att"]], cornerradius=4),
            hovertemplate="%{x|%b %Y}<br>Attainment %{y:.1%}<extra></extra>",
        ))
        fig.add_hline(y=1, line=dict(color=theme.MUTED, dash="dash", width=1))
        fig.update_yaxes(tickformat=".0%", range=[0, max(1.15, m["att"].max() * 1.05)])
        fig.update_xaxes(tickformat="%b %Y")
        theme.show(fig, 330, legend=False)


def _new_business(df: pd.DataFrame) -> None:
    leads, policies = int(df["leads"].sum()), int(df["policies_issued"].sum())
    kpi_grid([
        Kpi("Leads", f"{leads:,}"),
        Kpi("Policies issued", f"{policies:,}"),
        Kpi("Policy conversion", pct(policies / leads) if leads else "N/A", "Policies issued ÷ leads"),
    ])
    g = df.groupby("channel", as_index=False)[["leads", "policies_issued"]].sum()
    g["conv"] = g["policies_issued"] / g["leads"].where(g["leads"] > 0)
    m = _monthly(df)
    left, right = st.columns(2, gap="medium")
    with left:
        section("Conversion by channel", "Share of leads that became issued policies.")
        fig = _channel_bar(g.dropna(subset=["conv"]), "conv", "{:.1%}", "%{y}<br>Conversion %{x:.1%}<extra></extra>")
        fig.update_xaxes(tickformat=".0%")
        theme.show(fig, 320, legend=False)
    with right:
        section("Conversion trend", "Portfolio-level monthly conversion rate.")
        fig = go.Figure(go.Scatter(x=m["month"], y=m["conv"], mode="lines+markers", name="Conversion",
                                   line=dict(color=theme.PRIMARY, width=2.5), marker=dict(size=7),
                                   hovertemplate="%{x|%b %Y}<br>Conversion %{y:.1%}<extra></extra>"))
        fig.update_yaxes(tickformat=".0%")
        fig.update_xaxes(tickformat="%b %Y")
        theme.show(fig, 320, legend=False)


def _productivity(df: pd.DataFrame) -> None:
    g = df.groupby(["partner", "channel"], as_index=False)[["leads", "policies_issued", "premium_actual_idr"]].sum()
    g["per100"] = g["policies_issued"] / g["leads"].where(g["leads"] > 0) * 100
    g["premium_per_policy"] = g["premium_actual_idr"] / g["policies_issued"].where(g["policies_issued"] > 0) / 1e6
    g = g.dropna(subset=["per100"]).sort_values("per100")
    section("Policies per 100 leads", "Partner productivity, coloured by channel.")
    order = theme.channel_order(g["channel"])
    fig = px.bar(
        g, x="per100", y="partner", color="channel", orientation="h",
        color_discrete_map=theme.CHANNEL_COLORS, category_orders={"channel": order, "partner": g["partner"].tolist()},
        labels={"per100": "Policies per 100 leads", "partner": "", "channel": "Channel"},
        hover_data={"per100": ":.1f"},
    )
    fig.update_traces(marker_cornerradius=4)
    theme.show(fig, max(320, 30 * len(g) + 90))
    st.dataframe(
        g.sort_values("per100", ascending=False)[["partner", "channel", "leads", "policies_issued", "per100", "premium_per_policy"]],
        hide_index=True, width="stretch",
        column_config={
            "partner": "Partner", "channel": "Channel",
            "leads": st.column_config.NumberColumn("Leads", format="localized"),
            "policies_issued": st.column_config.NumberColumn("Policies", format="localized"),
            "per100": st.column_config.NumberColumn("Policies / 100 leads", format="%.1f"),
            "premium_per_policy": st.column_config.NumberColumn("Premium / policy", format="Rp %.1fM"),
        },
    )


def _persistency(df: pd.DataFrame) -> None:
    g = df.groupby("channel", as_index=False)["persistency_rate"].mean()
    section("Average persistency by channel", f"Dotted line = {PERSISTENCY_FLOOR:.0%} review floor used by the recommendations.")
    fig = _channel_bar(g, "persistency_rate", "{:.1%}", "%{y}<br>Persistency %{x:.1%}<extra></extra>",
                       ref=PERSISTENCY_FLOOR, ref_label=f"{PERSISTENCY_FLOOR:.0%} floor")
    fig.update_xaxes(tickformat=".0%", range=[0, 1.05])
    theme.show(fig, 320, legend=False)
    st.caption("Simple mean of row-level persistency rates; not cohort-based or exposure-weighted.")


def _channel_mix(df: pd.DataFrame) -> None:
    g = df.groupby("channel", as_index=False)["premium_actual_idr"].sum()
    g["share"] = g["premium_actual_idr"] / g["premium_actual_idr"].sum()
    left, right = st.columns([1, 1.3], gap="medium")
    with left:
        section("Premium share", "Share of actual premium by channel.")
        fig = _channel_bar(g, "share", "{:.1%}", "%{y}<br>Share %{x:.1%}<extra></extra>")
        fig.update_xaxes(tickformat=".0%")
        theme.show(fig, 330, legend=False)
    with right:
        section("Mix over time", "Monthly premium by channel, Rp billions.")
        m = (
            df.assign(month=df["month"].dt.to_period("M").dt.to_timestamp())
            .groupby(["month", "channel"], as_index=False)["premium_actual_idr"].sum()
        )
        m["bn"] = m["premium_actual_idr"] / 1e9
        fig = px.bar(m, x="month", y="bn", color="channel", color_discrete_map=theme.CHANNEL_COLORS,
                     category_orders={"channel": theme.channel_order(m["channel"])},
                     labels={"bn": "", "month": "", "channel": "Channel"})
        fig.update_traces(hovertemplate="%{fullData.name}<br>Rp %{y:,.2f}B<extra></extra>", marker_line=dict(color="#fff", width=1))
        theme.idr_axis(fig)
        fig.update_xaxes(tickformat="%b %Y")
        theme.show(fig, 330)


def render(ctx: Context) -> None:
    df = ctx.df
    page_header(
        "Performance Analysis",
        "Premium, new business, productivity, persistency and channel mix for the current selection.",
        eyebrow="Deep dive",
    )
    context_bar(ctx.context_items())
    insight_grid(performance_insights(df))
    tabs = st.tabs(["Premium", "New business", "Productivity", "Persistency", "Channel mix"])
    with tabs[0]:
        _premium(df, ctx.threshold)
    with tabs[1]:
        _new_business(df)
    with tabs[2]:
        _productivity(df)
    with tabs[3]:
        _persistency(df)
    with tabs[4]:
        _channel_mix(df)
