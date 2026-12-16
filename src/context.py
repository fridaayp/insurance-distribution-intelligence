"""Filtered data and cached analytics shared by every page."""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import pandas as pd
import streamlit as st

from src.analytics import (
    detect_monthly_anomalies,
    detect_underperformance,
    generate_recommendations,
    kpi_summary,
    monthly_trend,
    partner_scorecard,
    prepare_data,
)
from src.comparisons import month_window, scope
from src.ml.forecasting import evaluate_forecast, forecast_next_month

ROOT = Path(__file__).resolve().parents[1]
ALL_PARTNERS = "All partners"
ALL_CHANNELS = "All channels"


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    return prepare_data(pd.read_csv(ROOT / "data" / "synthetic_distribution_performance.csv"))


@st.cache_data(show_spinner=False)
def _analytics(df: pd.DataFrame, threshold: float) -> dict:
    return {
        "kpis": kpi_summary(df),
        "score": partner_scorecard(df),
        "trend": monthly_trend(df),
        "under": detect_underperformance(df, threshold),
        "anomalies": detect_monthly_anomalies(df),
        "actions": generate_recommendations(df, threshold),
    }


@st.cache_data(show_spinner="Training forecasting model…")
def forecast_results(history: pd.DataFrame):
    return evaluate_forecast(history), forecast_next_month(history)


@dataclass
class Context:
    data: pd.DataFrame          # full prepared dataset
    partner: str                # sidebar label, e.g. "All partners"
    channel: str
    start: pd.Period
    end: pd.Period
    threshold: float

    @property
    def partner_filter(self) -> str | None:
        return None if self.partner == ALL_PARTNERS else self.partner

    @property
    def channel_filter(self) -> str | None:
        return None if self.channel == ALL_CHANNELS else self.channel

    @cached_property
    def scoped(self) -> pd.DataFrame:
        """Partner/channel scope across all months (used for comparisons and forecasts)."""
        return scope(self.data, self.partner_filter, self.channel_filter)

    @cached_property
    def df(self) -> pd.DataFrame:
        """Scope plus the selected reporting period."""
        return month_window(self.scoped, self.start, self.end)

    @property
    def period_label(self) -> str:
        return f"{self.start.strftime('%b %Y')} – {self.end.strftime('%b %Y')}"

    def analytics(self) -> dict:
        return _analytics(self.df, self.threshold)

    def context_items(self) -> list[tuple[str, str]]:
        return [
            ("Reporting period", self.period_label),
            ("Partner scope", self.partner),
            ("Channel scope", self.channel),
            ("Attention threshold", f"{self.threshold:.0%}"),
        ]
