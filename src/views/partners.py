"""Partnership Intelligence page."""
from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.context import Context
from src.ui import theme
from src.ui.components import Kpi, context_bar, insight_grid, kpi_grid, page_header, section
from src.ui.formatting import pct
from src.ui.nav import profile_link


def _insights(score, under, anomalies, threshold) -> list[dict]:
    out = []
    if not score.empty:
        best = score.sort_values("attainment_rate", ascending=False).iloc[0]
        out.append({"title": "Strongest delivery",
                    "body": f"{best['partner']} ({best['channel']}) leads attainment at {pct(best['attainment_rate'])}.",
                    "tone": "good"})
    if under.empty:
        out.append({"title": "Below threshold", "body": f"No partner is below {threshold:.0%} attainment.", "tone": "good"})
    else:
        names = ", ".join(under["partner"].head(3))
        out.append({"title": "Below threshold",
                    "body": f"{len(under)} partner(s) below {threshold:.0%}: {names}.", "tone": "bad"})
    if anomalies.empty:
        out.append({"title": "Monthly drops", "body": "No partner premium fell 30% or more month over month.", "tone": "good"})
    else:
        a = anomalies.iloc[0]
        out.append({"title": "Monthly drops",
                    "body": f"Largest drop: {a['partner']}, {a['partner_mom_change']:.0%} in {a['month']:%b %Y}.",
                    "tone": "bad"})
    return out


def render(ctx: Context) -> None:
    a = ctx.analytics()
    score, under, anomalies = a["score"], a["under"], a["anomalies"]
    page_header(
        "Partnership Intelligence",
        "Compare partners, spot who needs attention, and decide where to engage first.",
        eyebrow="Partner portfolio",
    )
    context_bar(ctx.context_items())

    top = score.iloc[0] if not score.empty else None
    kpi_grid([
        Kpi("Partners in view", f"{score['partner'].nunique():,}"),
        Kpi("Below threshold", f"{under['partner'].nunique():,}", f"Attainment under {ctx.threshold:.0%}",
            tone="bad" if not under.empty else "good"),
        Kpi("Monthly drop alerts", f"{len(anomalies):,}", "Premium down ≥30% vs prior month",
            tone="bad" if not anomalies.empty else "good"),
        Kpi("Top partner by premium", top["partner"] if top is not None else "N/A",
            f"{pct(top['premium_share'])} of premium · {top['channel']}" if top is not None else "", small=True),
    ])
    insight_grid(_insights(score, under, anomalies, ctx.threshold))

    left, right = st.columns([1.2, 1], gap="medium")
    order = theme.channel_order(score["channel"])
    with left:
        section("Partner performance matrix", "Premium (x) vs attainment (y); bubble size = leads. Hover for details.")
        plot = score.assign(premium_bn=score["premium_actual_idr"] / 1e9)
        fig = px.scatter(
            plot, x="premium_bn", y="attainment_rate", size="leads", color="channel", symbol="channel",
            hover_name="partner", size_max=24,
            color_discrete_map=theme.CHANNEL_COLORS, symbol_map=theme.CHANNEL_SYMBOLS,
            category_orders={"channel": order},
            labels={"premium_bn": "Actual premium", "attainment_rate": "Attainment", "channel": "Channel", "leads": "Leads"},
            hover_data={"premium_bn": ":,.2f", "attainment_rate": ":.1%", "leads": ":,"},
        )
        fig.update_traces(marker=dict(line=dict(color="#fff", width=1.5), opacity=0.9))
        fig.add_hline(y=1, line=dict(color=theme.MUTED, dash="dash", width=1), annotation_text="100% target", annotation_position="top left",
                      annotation_font=dict(size=10, color=theme.MUTED))
        fig.add_hline(y=ctx.threshold, line=dict(color=theme.BAD, dash="dot", width=1),
                      annotation_text=f"{ctx.threshold:.0%} threshold", annotation_position="bottom left", annotation_font=dict(size=10, color=theme.BAD))
        fig.update_yaxes(tickformat=".0%")
        theme.idr_axis(fig, "x", 0)
        fig.update_xaxes(showgrid=True, gridcolor=theme.GRID)
        theme.show(fig, 420)
    with right:
        section("Top partners by premium", "Top 10 by actual premium, coloured by channel.")
        t = score.nlargest(10, "premium_actual_idr").sort_values("premium_actual_idr")
        t = t.assign(premium_bn=t["premium_actual_idr"] / 1e9)
        fig = px.bar(
            t, x="premium_bn", y="partner", color="channel", orientation="h",
            color_discrete_map=theme.CHANNEL_COLORS,
            category_orders={"channel": order, "partner": t["partner"].tolist()},
            labels={"premium_bn": "", "partner": "", "channel": "Channel"},
        )
        fig.update_traces(marker_cornerradius=4, hovertemplate="%{y}<br>Rp %{x:,.2f}B<extra></extra>")
        theme.idr_axis(fig, "x", 0)
        fig.update_xaxes(showgrid=True, gridcolor=theme.GRID)
        theme.show(fig, 420)

    section("Partner scorecard", "Premium, attainment, conversion, persistency and share for every partner.")
    st.dataframe(
        score[["partner", "channel", "premium_actual_idr", "premium_target_idr", "attainment_rate",
               "conversion_rate", "persistency_rate", "premium_share"]].assign(
            premium_actual_idr=score["premium_actual_idr"] / 1e9, premium_target_idr=score["premium_target_idr"] / 1e9,
            attainment_rate=score["attainment_rate"] * 100, conversion_rate=score["conversion_rate"] * 100,
            persistency_rate=score["persistency_rate"] * 100, premium_share=score["premium_share"] * 100),
        hide_index=True, width="stretch", height=36 * (len(score) + 1) + 4,
        column_config={
            "partner": "Partner", "channel": "Channel",
            "premium_actual_idr": st.column_config.NumberColumn("Premium", format="Rp %.2fB"),
            "premium_target_idr": st.column_config.NumberColumn("Target", format="Rp %.2fB"),
            "attainment_rate": st.column_config.NumberColumn("Attainment", format="%.1f%%"),
            "conversion_rate": st.column_config.NumberColumn("Conversion", format="%.1f%%"),
            "persistency_rate": st.column_config.NumberColumn("Persistency", format="%.1f%%"),
            "premium_share": st.column_config.ProgressColumn("Share", format="%.1f%%", min_value=0,
                                                             max_value=float(max(score["premium_share"].max() * 100, 1))),
        },
    )

    left, right = st.columns(2, gap="medium")
    with left:
        section("Partners requiring review", f"Attainment below {ctx.threshold:.0%}. Rule-based screening only.")
        if under.empty:
            st.success("No partner is below the selected attainment threshold.")
        else:
            st.dataframe(
                under[["partner", "channel", "attainment_rate", "premium_actual_idr", "premium_target_idr"]].assign(
                    gap=(under["premium_target_idr"] - under["premium_actual_idr"]) / 1e9,
                    attainment_rate=under["attainment_rate"] * 100)[
                    ["partner", "channel", "attainment_rate", "gap"]],
                hide_index=True, width="stretch",
                column_config={"partner": "Partner", "channel": "Channel",
                               "attainment_rate": st.column_config.NumberColumn("Attainment", format="%.1f%%"),
                               "gap": st.column_config.NumberColumn("Shortfall", format="Rp %.2fB")},
            )
    with right:
        section("Monthly drop alerts", "Partner premium down 30% or more versus the previous calendar month.")
        if anomalies.empty:
            st.success("No sharp month-over-month premium drop in this selection.")
        else:
            st.dataframe(
                anomalies[["partner", "month", "previous_premium", "premium_actual_idr", "partner_mom_change"]].assign(
                    previous_premium=anomalies["previous_premium"] / 1e9,
                    premium_actual_idr=anomalies["premium_actual_idr"] / 1e9,
                    partner_mom_change=anomalies["partner_mom_change"] * 100),
                hide_index=True, width="stretch",
                column_config={"partner": "Partner",
                               "month": st.column_config.DateColumn("Month", format="MMM YYYY"),
                               "previous_premium": st.column_config.NumberColumn("Previous", format="Rp %.2fB"),
                               "premium_actual_idr": st.column_config.NumberColumn("Current", format="Rp %.2fB"),
                               "partner_mom_change": st.column_config.NumberColumn("Change", format="%.1f%%")},
            )
    focus = under["partner"].iloc[0] if not under.empty else (top["partner"] if top is not None else None)
    if focus:
        profile_link(f"Open the partner profile for {focus}", focus)
