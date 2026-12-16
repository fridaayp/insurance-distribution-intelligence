"""Machine Learning page: next-month premium forecast and model evaluation."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.context import Context, forecast_results
from src.ui import theme
from src.ui.components import Kpi, context_bar, insight_grid, kpi_grid, page_header, section
from src.ui.formatting import money


def render(ctx: Context) -> None:
    page_header(
        "Machine Learning",
        "Next-month premium forecast by partner, validated against a simple last-month baseline.",
        eyebrow="Forecasting · Random Forest",
    )
    context_bar([("Partner scope", ctx.partner), ("Channel scope", ctx.channel),
                 ("Training history", "All available months")])
    st.caption("The forecast uses each partner's full history; the reporting-period filter does not apply on this page.")

    history = ctx.scoped
    if history.empty:
        st.warning("No historical records match the selected filters.")
        return
    try:
        evaluation, fc = forecast_results(history)
    except ValueError as exc:
        st.warning(f"The model could not be evaluated with the available data: {exc}")
        return
    if fc.empty:
        st.warning("Not enough history to produce a forecast.")
        return

    total_fc, total_last = fc["forecast_premium_idr"].sum(), fc["last_actual_premium_idr"].sum()
    fc_month, last_month = pd.to_datetime(fc["forecast_month"]).max(), pd.to_datetime(fc["last_actual_month"]).max()
    change = total_fc / total_last - 1 if total_last else None
    ml_mae, base_mae = evaluation["ml_mae"], evaluation["baseline_mae"]
    improvement = (base_mae - ml_mae) / base_mae if base_mae else None

    kpi_grid([
        Kpi(f"Forecast · {fc_month:%b %Y}", money(total_fc), f"Sum of {len(fc)} partner forecasts", tone="info"),
        Kpi(f"Latest actual · {last_month:%b %Y}", money(total_last), "Observed premium"),
        Kpi("Forecast vs latest actual", f"{change:+.1%}" if change is not None else "N/A",
            f"{'+' if total_fc >= total_last else '-'}{money(abs(total_fc - total_last))}",
            tone="good" if (change or 0) >= 0 else "bad"),
        Kpi("Error vs baseline", f"{-improvement:+.1%}" if improvement is not None else "N/A",
            f"MAE {money(ml_mae)} vs {money(base_mae)} baseline",
            tone="good" if (improvement or 0) > 0 else "bad",
            help="Mean absolute error on held-out months. Negative = the model is more accurate than the baseline."),
    ])

    insight_grid([
        {"title": "Model accuracy",
         "body": (f"On {evaluation['evaluation_months']} held-out months the model's error is {abs(improvement):.1%} "
                  f"{'lower' if improvement > 0 else 'higher'} than simply repeating last month's premium.")
         if improvement is not None else "Baseline error is zero; relative accuracy is unavailable.",
         "tone": "good" if (improvement or 0) > 0 else "warn"},
        {"title": "Direction",
         "body": f"Total premium is forecast to move {change:+.1%} in {fc_month:%B %Y} versus {last_month:%B %Y}."
         if change is not None else "Comparison unavailable.",
         "tone": "good" if (change or 0) >= 0 else "bad"},
        {"title": "Use with care",
         "body": "Synthetic data, short history and no external drivers or uncertainty intervals. "
                 "Treat as a planning prompt, not a target.",
         "tone": "neutral"},
    ])

    detail = fc.assign(change=fc["forecast_premium_idr"] / fc["last_actual_premium_idr"].where(fc["last_actual_premium_idr"] > 0) - 1)
    detail = detail.sort_values("forecast_premium_idr")
    left, right = st.columns([1.4, 1], gap="medium")
    with left:
        section("Partner forecast", f"{last_month:%b %Y} actual vs {fc_month:%b %Y} forecast, Rp billions.")
        fig = go.Figure()
        fig.add_bar(y=detail["partner"], x=detail["last_actual_premium_idr"] / 1e9, orientation="h", name=f"Actual {last_month:%b %Y}",
                    marker=dict(color=theme.TARGET, cornerradius=3), hovertemplate="%{y}<br>Actual Rp %{x:,.2f}B<extra></extra>")
        fig.add_bar(y=detail["partner"], x=detail["forecast_premium_idr"] / 1e9, orientation="h", name=f"Forecast {fc_month:%b %Y}",
                    marker=dict(color=theme.PRIMARY, cornerradius=3), hovertemplate="%{y}<br>Forecast Rp %{x:,.2f}B<extra></extra>")
        fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.08)
        theme.idr_axis(fig, "x", 1)
        fig.update_xaxes(showgrid=True, gridcolor=theme.GRID)
        theme.show(fig, max(360, 34 * len(detail) + 80))
    with right:
        section("Biggest expected moves", "Change from the latest actual month.")
        moves = detail.reindex(detail["change"].abs().sort_values(ascending=False).index).head(6)
        fig = go.Figure(go.Bar(
            x=moves["change"], y=moves["partner"], orientation="h",
            marker=dict(color=[theme.GOOD if v >= 0 else theme.BAD for v in moves["change"]], cornerradius=3),
            text=[f"{v:+.1%}" for v in moves["change"]], textposition="outside", cliponaxis=False,
            textfont=dict(color=theme.INK, size=11), hovertemplate="%{y}<br>%{x:+.1%}<extra></extra>",
        ))
        lim = max(0.05, moves["change"].abs().max() * 1.35)
        fig.update_xaxes(tickformat=".0%", range=[-lim, lim], showgrid=True, gridcolor=theme.GRID, zeroline=True, zerolinecolor=theme.LINE)
        fig.update_yaxes(autorange="reversed")
        theme.show(fig, 360, legend=False)

    section("Forecast detail", "Partner-level estimates.")
    table = detail.sort_values("forecast_premium_idr", ascending=False)
    st.dataframe(
        table[["partner", "last_actual_month", "last_actual_premium_idr", "forecast_month", "forecast_premium_idr", "change"]].assign(
            last_actual_premium_idr=table["last_actual_premium_idr"] / 1e9,
            forecast_premium_idr=table["forecast_premium_idr"] / 1e9, change=table["change"] * 100),
        hide_index=True, width="stretch", height=36 * (len(table) + 1) + 4,
        column_config={
            "partner": "Partner",
            "last_actual_month": st.column_config.DateColumn("Latest month", format="MMM YYYY"),
            "last_actual_premium_idr": st.column_config.NumberColumn("Latest actual", format="Rp %.2fB"),
            "forecast_month": st.column_config.DateColumn("Forecast month", format="MMM YYYY"),
            "forecast_premium_idr": st.column_config.NumberColumn("Forecast", format="Rp %.2fB"),
            "change": st.column_config.NumberColumn("Change", format="%.1f%%"),
        },
    )
    st.download_button("Download forecast (CSV)", fc.to_csv(index=False).encode("utf-8"), "premium_forecast.csv",
                       "text/csv", icon=":material/download:")

    with st.expander("Methodology and limitations"):
        st.markdown(
            """
- **Model:** Random Forest regression (200 trees, max depth 4), one model per partner.
- **Features:** premium lagged 1, 2 and 3 months, trailing three-month mean, calendar month.
- **Evaluation:** each partner's last three observed months are held out; one-step-ahead predictions.
- **Baseline:** previous month's actual premium. **Metric:** mean absolute error (MAE); lower is better.
- **Limitations:** synthetic data, limited history, no external business drivers, no uncertainty intervals.
  Better historical accuracy does not guarantee future accuracy.
"""
        )
