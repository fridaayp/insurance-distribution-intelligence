"""Executive Overview page."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.comparisons import comparison_windows, complete_window_summary, delta, summarize
from src.context import Context
from src.ui.nav import profile_link
from src.insights import portfolio_insights
from src.report import build_executive_summary
from src.ui import theme
from src.ui.components import Kpi, action_card, context_bar, insight_grid, kpi_grid, page_header, section
from src.ui.formatting import gap_label, money, pct

PRIORITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _kpis(ctx: Context, df: pd.DataFrame) -> None:
    current = summarize(df)
    windows = comparison_windows(ctx.start, ctx.end)
    prev = {name: complete_window_summary(ctx.scoped, *w) for name, w in windows.items()}

    def rows(metric: str):
        return [
            ("vs previous period", *delta(current, prev["previous_period"], metric)),
            ("vs previous year", *delta(current, prev["previous_year"], metric)),
        ]

    gap_kind, gap_amount = gap_label(current["target"], current["actual"])
    att = current["attainment"]
    kpi_grid([
        Kpi("Total premium", money(current["actual"]), f"Target {money(current['target'])}", rows=rows("actual")),
        Kpi("Target attainment", pct(att), "Actual premium as a share of target",
            tone=theme.attainment_tone(att, ctx.threshold), rows=rows("attainment")),
        Kpi(f"Premium {gap_kind.lower()}", gap_amount, "Target minus actual premium",
            tone="bad" if gap_kind == "Shortfall" else "good", rows=rows("gap")),
        Kpi("Active partners", f"{current['partners']:,}", f"{current['policies']:,} policies issued", rows=rows("partners")),
    ])
    missing = [label for label, key in (("previous period", "previous_period"), ("previous year", "previous_year")) if prev[key] is None]
    if missing:
        st.caption(f"Comparison with the {' and '.join(missing)} is unavailable: that window is not fully covered by the data history.")


def _trend_chart(df: pd.DataFrame) -> None:
    t = (
        df.assign(month=df["month"].dt.to_period("M").dt.to_timestamp())
        .groupby("month", as_index=False)[["premium_actual_idr", "premium_target_idr"]].sum()
    )
    fig = go.Figure()
    fig.add_scatter(
        x=t["month"], y=t["premium_target_idr"] / 1e9, name="Target", mode="lines",
        line=dict(color=theme.TARGET, width=2, dash="dot"),
        hovertemplate="Target: Rp %{y:,.2f}B<extra></extra>",
    )
    fig.add_scatter(
        x=t["month"], y=t["premium_actual_idr"] / 1e9, name="Actual", mode="lines+markers",
        line=dict(color=theme.PRIMARY, width=2.5), marker=dict(size=7, line=dict(color="#fff", width=1.5)),
        hovertemplate="Actual: Rp %{y:,.2f}B<extra></extra>",
    )
    theme.idr_axis(fig)
    fig.update_xaxes(tickformat="%b %Y", dtick="M1" if len(t) <= 9 else "M3")
    fig.update_layout(hovermode="x unified")
    theme.show(fig, 330)


def _channel_chart(df: pd.DataFrame, threshold: float) -> None:
    ch = df.groupby("channel", as_index=False)[["premium_actual_idr", "premium_target_idr"]].sum()
    ch["att"] = ch["premium_actual_idr"] / ch["premium_target_idr"].where(ch["premium_target_idr"] > 0)
    ch = ch.dropna(subset=["att"]).sort_values("att")
    if ch.empty:
        st.info("Channel attainment is unavailable: no positive targets in this selection.")
        return
    fig = go.Figure(go.Bar(
        x=ch["att"], y=ch["channel"], orientation="h",
        marker=dict(color=[theme.attainment_color(v, threshold) for v in ch["att"]], cornerradius=4),
        text=[pct(v) for v in ch["att"]], textposition="outside", cliponaxis=False,
        textfont=dict(color=theme.INK, size=11),
        hovertemplate="%{y}<br>Attainment %{x:.1%}<extra></extra>",
    ))
    fig.add_vline(x=1, line=dict(color=theme.MUTED, dash="dash", width=1))
    fig.add_vline(x=threshold, line=dict(color=theme.BAD, dash="dot", width=1))
    fig.update_xaxes(tickformat=".0%", range=[0, max(1.15, ch["att"].max() * 1.15)], showgrid=True, gridcolor=theme.GRID)
    fig.update_layout(margin=dict(r=56))
    theme.show(fig, 330, legend=False)
    st.caption(f"Green = at or above target · Blue = above the {threshold:.0%} threshold · Red = below threshold. "
               "Dashed line = 100% target.")


def _partner_tables(df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    pv = df.groupby("partner", as_index=False)[["premium_actual_idr", "premium_target_idr"]].sum()
    total = pv["premium_actual_idr"].sum()
    pv["share"] = pv["premium_actual_idr"] / total if total else 0.0
    pv["att"] = pv["premium_actual_idr"] / pv["premium_target_idr"].where(pv["premium_target_idr"] > 0)
    pv["shortfall"] = pv["premium_target_idr"] - pv["premium_actual_idr"]
    pv["status"] = pv["att"].map(lambda v: "Above target" if v >= 1 else "On track" if v >= threshold else "Needs attention")

    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        section("Top partners", "Ranked by actual premium; share of the selected portfolio.")
        top = pv.sort_values("premium_actual_idr", ascending=False).head(5).reset_index(drop=True)
        top.insert(0, "Rank", range(1, len(top) + 1))
        st.dataframe(
            top[["Rank", "partner", "premium_actual_idr", "share", "att", "status"]].assign(
                premium_actual_idr=top["premium_actual_idr"] / 1e9, share=top["share"] * 100, att=top["att"] * 100),
            hide_index=True, width="stretch",
            column_config={
                "Rank": st.column_config.NumberColumn(width="small"),
                "partner": "Partner",
                "premium_actual_idr": st.column_config.NumberColumn("Premium", format="Rp %.2fB"),
                "share": st.column_config.ProgressColumn("Share", format="%.1f%%", min_value=0, max_value=float(max(top["share"].max() * 100, 1))),
                "att": st.column_config.NumberColumn("Attainment", format="%.1f%%"),
                "status": "Status",
            },
        )
    with right:
        section("Shortfall priority", f"Partners below {threshold:.0%} attainment, largest shortfall first.")
        attention = pv[(pv["att"] < threshold) & (pv["shortfall"] > 0)].sort_values("shortfall", ascending=False).head(5)
        if attention.empty:
            st.success("No partner is below the threshold with a premium shortfall.")
        else:
            st.dataframe(
                attention[["partner", "att", "shortfall", "share"]].assign(shortfall=attention["shortfall"] / 1e9, att=attention["att"] * 100, share=attention["share"] * 100),
                hide_index=True, width="stretch",
                column_config={
                    "partner": "Partner",
                    "att": st.column_config.NumberColumn("Attainment", format="%.1f%%"),
                    "shortfall": st.column_config.NumberColumn("Shortfall", format="Rp %.2fB"),
                    "share": st.column_config.NumberColumn("Portfolio share", format="%.1f%%"),
                },
            )
            profile_link("Open a partner profile")
    return pv


def _actions(actions: list[dict], pv: pd.DataFrame) -> None:
    section("Recommended actions", "Rule-based review prompts, grouped by partner. Validate the data before acting.")
    if not actions:
        st.success("No rule-based actions were triggered for this selection.")
        return
    shortfall = pv.set_index("partner")["shortfall"].clip(lower=0).to_dict()
    grouped: dict[str, dict] = {}
    for a in actions:
        g = grouped.setdefault(a["partner"], {"rank": 9, "priority": a["priority"], "signals": [], "actions": []})
        rank = PRIORITY_RANK.get(str(a["priority"]).lower(), 4)
        if rank < g["rank"]:
            g["rank"], g["priority"] = rank, a["priority"]
        if a["signal"] not in g["signals"]:
            g["signals"].append(a["signal"])
        if a["suggested_action"] not in g["actions"]:
            g["actions"].append(a["suggested_action"])
    ordered = sorted(grouped.items(), key=lambda kv: (kv[1]["rank"], -shortfall.get(kv[0], 0)))[:4]
    cols = st.columns(2, gap="medium")
    for i, (partner, g) in enumerate(ordered, start=1):
        with cols[(i - 1) % 2]:
            action_card(i, partner, str(g["priority"]), " · ".join(g["signals"]), g["actions"])


def render(ctx: Context) -> None:
    df = ctx.df
    a = ctx.analytics()
    page_header(
        "Executive Overview",
        "Premium delivery against target, channel and partner contribution, and where to focus next.",
        eyebrow="Distribution performance",
    )
    context_bar(ctx.context_items())
    _kpis(ctx, df)
    insight_grid(portfolio_insights(df, ctx.threshold))

    left, right = st.columns([1.45, 1], gap="medium")
    with left:
        section("Premium vs target", "Monthly actual premium against target.")
        _trend_chart(df)
    with right:
        section("Channel attainment", "Actual premium as a share of target, by channel.")
        _channel_chart(df, ctx.threshold)

    pv = _partner_tables(df, ctx.threshold)
    _actions(a["actions"], pv)

    section("Executive summary", "A one-page, print-ready summary of the current selection.")
    st.download_button(
        "Download executive summary (HTML · print to PDF)",
        data=build_executive_summary(df, ctx.threshold, ctx.period_label, ctx.partner, ctx.channel).encode("utf-8"),
        file_name=f"executive_summary_{ctx.start}_{ctx.end}.html",
        mime="text/html",
        icon=":material/description:",
        type="primary",
    )
