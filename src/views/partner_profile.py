"""Partner Profile page: one partner, everything in one place."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.analytics import detect_monthly_anomalies, generate_recommendations
from src.comparisons import month_window
from src.context import ALL_PARTNERS, Context, forecast_results
from src.insights import partner_profile_insights
from src.ui import theme
from src.ui.components import Kpi, action_card, badge, context_bar, insight_grid, kpi_grid, page_header, section
from src.ui.formatting import gap_label, money, pct


def _pick_partner(ctx: Context, partners: list[str], default: str) -> str:
    requested = st.query_params.get("partner")
    if requested in partners:
        st.session_state["profile_partner"] = requested
        st.query_params.clear()
    elif ctx.partner != ALL_PARTNERS and ctx.partner in partners:
        st.session_state.setdefault("profile_partner", ctx.partner)
    if st.session_state.get("profile_partner") not in partners:
        st.session_state["profile_partner"] = default
    return st.selectbox("Partner", partners, key="profile_partner")


def render(ctx: Context) -> None:
    period = month_window(ctx.data, ctx.start, ctx.end)  # all partners, selected period
    if period.empty:
        st.warning("No data in the selected period.")
        return
    totals = period.groupby("partner")[["premium_actual_idr", "premium_target_idr"]].sum()
    totals["att"] = totals["premium_actual_idr"] / totals["premium_target_idr"]
    partners = sorted(totals.index)
    default = totals["att"].idxmin()  # start with the partner most in need of attention

    page_header(
        "Partner Profile",
        "Trend, alerts, recommended actions and next-month forecast for a single partner.",
        eyebrow="Partner deep dive",
    )
    c1, c2 = st.columns([1, 2.2], gap="medium")
    with c1:
        partner = _pick_partner(ctx, partners, default)
    pdf = period[period["partner"] == partner]
    channel = pdf["channel"].iloc[0]
    rank = int(totals["premium_actual_idr"].rank(ascending=False, method="min")[partner])
    with c2:
        tone = theme.attainment_tone(totals.loc[partner, "att"], ctx.threshold)
        status = {"good": "Above target", "info": "On track", "bad": "Needs attention"}.get(tone, "No target")
        st.markdown(
            f'<div style="padding-top:1.9rem">{badge(channel, "neutral")} {badge(status, "warn" if tone == "info" else tone)} '
            f'{badge(f"#{rank} of {len(partners)} by premium", "info")}</div>',
            unsafe_allow_html=True,
        )
    context_bar([("Reporting period", ctx.period_label), ("Channel", channel), ("Attention threshold", f"{ctx.threshold:.0%}")])

    actual, target = pdf["premium_actual_idr"].sum(), pdf["premium_target_idr"].sum()
    leads, policies = pdf["leads"].sum(), pdf["policies_issued"].sum()
    port_conv = period["policies_issued"].sum() / period["leads"].sum()
    port_pers = period["persistency_rate"].mean()
    port_att = period["premium_actual_idr"].sum() / period["premium_target_idr"].sum()
    kind, amount = gap_label(target, actual)
    conv = policies / leads if leads else None
    pers = pdf["persistency_rate"].mean()
    kpi_grid([
        Kpi("Premium", money(actual), f"{actual / period['premium_actual_idr'].sum():.1%} of portfolio premium"),
        Kpi("Target attainment", pct(actual / target if target else None), f"{kind} {amount}", tone=tone,
            rows=[("Portfolio", pct(port_att), "neutral")]),
        Kpi("Policy conversion", pct(conv), f"{int(policies):,} policies / {int(leads):,} leads",
            rows=[("Portfolio", pct(port_conv), "neutral")]),
        Kpi("Avg persistency", pct(pers), "Unweighted monthly mean",
            rows=[("Portfolio", pct(port_pers), "neutral")]),
    ])
    insight_grid(partner_profile_insights(pdf, period, ctx.threshold))

    m = (
        pdf.assign(month=pdf["month"].dt.to_period("M").dt.to_timestamp())
        .groupby("month", as_index=False)[["premium_actual_idr", "premium_target_idr"]].sum()
    )
    m["att"] = m["premium_actual_idr"] / m["premium_target_idr"]
    left, right = st.columns([1.4, 1], gap="medium")
    with left:
        section("Premium vs target", "Monthly, Rp billions.")
        fig = go.Figure()
        fig.add_scatter(x=m["month"], y=m["premium_target_idr"] / 1e9, name="Target", mode="lines",
                        line=dict(color=theme.TARGET, dash="dot", width=2), hovertemplate="Target Rp %{y:,.2f}B<extra></extra>")
        fig.add_scatter(x=m["month"], y=m["premium_actual_idr"] / 1e9, name="Actual", mode="lines+markers",
                        line=dict(color=theme.channel_color(channel), width=2.5),
                        marker=dict(size=7, line=dict(color="#fff", width=1.5)),
                        hovertemplate="Actual Rp %{y:,.2f}B<extra></extra>")
        theme.idr_axis(fig, decimals=2)
        fig.update_xaxes(tickformat="%b %Y")
        fig.update_layout(hovermode="x unified")
        theme.show(fig, 320)
    with right:
        section("Monthly attainment", f"Red = below the {ctx.threshold:.0%} threshold.")
        fig = go.Figure(go.Bar(x=m["month"], y=m["att"],
                               marker=dict(color=[theme.attainment_color(v, ctx.threshold) for v in m["att"]], cornerradius=4),
                               hovertemplate="%{x|%b %Y}<br>%{y:.1%}<extra></extra>"))
        fig.add_hline(y=1, line=dict(color=theme.MUTED, dash="dash", width=1))
        fig.update_yaxes(tickformat=".0%", range=[0, max(1.15, m["att"].max() * 1.05)])
        fig.update_xaxes(tickformat="%b %Y")
        theme.show(fig, 320, legend=False)

    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        section("Alerts and recommended actions", "Rule-based prompts for this partner in the selected period.")
        recs = generate_recommendations(pdf, ctx.threshold)
        if not recs:
            st.success("No rule-based alert for this partner in the selected period.")
        for i, r in enumerate(recs[:4], start=1):
            action_card(i, r["signal"], r["priority"], r["basis"], [r["suggested_action"]])
        drops = detect_monthly_anomalies(pdf)
        if not drops.empty:
            st.caption(f"{len(drops)} month(s) with premium down 30% or more versus the previous month.")
    with right:
        section("Next-month forecast", "Random Forest on this partner's full monthly history.")
        history = ctx.data[ctx.data["partner"] == partner]
        try:
            _, fc = forecast_results(history)
        except ValueError:
            fc = pd.DataFrame()
        if fc.empty:
            st.info("Not enough history to forecast this partner.")
        else:
            row = fc.iloc[0]
            change = row["forecast_premium_idr"] / row["last_actual_premium_idr"] - 1 if row["last_actual_premium_idr"] else None
            kpi_grid([
                Kpi(f"Forecast · {row['forecast_month']:%b %Y}", money(row["forecast_premium_idr"]),
                    rows=[(f"vs {row['last_actual_month']:%b %Y} actual", f"{change:+.1%}" if change is not None else "N/A",
                           "good" if (change or 0) >= 0 else "bad")]),
            ], cols=1)
            st.caption("Experimental estimate on synthetic data, without uncertainty intervals. See the Machine Learning page for evaluation.")
