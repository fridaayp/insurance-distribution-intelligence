"""Period-over-period comparison windows (pure pandas, unit tested)."""
from __future__ import annotations

import pandas as pd


def scope(data: pd.DataFrame, partner: str | None = None, channel: str | None = None) -> pd.DataFrame:
    """Apply partner/channel scope. None means 'all'."""
    out = data
    if partner:
        out = out[out["partner"] == partner]
    if channel:
        out = out[out["channel"] == channel]
    return out


def month_window(frame: pd.DataFrame, start, end) -> pd.DataFrame:
    months = frame["month"].dt.to_period("M")
    return frame.loc[(months >= pd.Period(start, freq="M")) & (months <= pd.Period(end, freq="M"))].copy()


def summarize(frame: pd.DataFrame | None) -> dict | None:
    if frame is None or frame.empty:
        return None
    actual = float(frame["premium_actual_idr"].sum())
    target = float(frame["premium_target_idr"].sum())
    return {
        "actual": actual,
        "target": target,
        "attainment": actual / target if target else None,
        "gap": target - actual,  # positive = shortfall
        "partners": int(frame["partner"].nunique()),
        "policies": int(frame["policies_issued"].sum()),
    }


def complete_window_summary(scoped: pd.DataFrame, start, end) -> dict | None:
    """Summary for [start, end] only if every calendar month has data in scope."""
    start, end = pd.Period(start, freq="M"), pd.Period(end, freq="M")
    if start > end:
        return None
    window = month_window(scoped, start, end)
    if window.empty:
        return None
    expected = {str(p) for p in pd.period_range(start, end, freq="M")}
    observed = set(window["month"].dt.to_period("M").astype(str))
    if not expected.issubset(observed):
        return None
    return summarize(window)


def comparison_windows(start, end) -> dict[str, tuple[pd.Period, pd.Period]]:
    """Previous period of equal length, and the same window one year earlier."""
    start, end = pd.Period(start, freq="M"), pd.Period(end, freq="M")
    length = end.ordinal - start.ordinal + 1
    prev_end = start - 1
    return {
        "previous_period": (prev_end - (length - 1), prev_end),
        "previous_year": (start - 12, end - 12),
    }


def delta(current: dict, previous: dict | None, metric: str) -> tuple[str, str]:
    """Return (text, tone) describing the change in a metric."""
    if previous is None or current.get(metric) is None or previous.get(metric) is None:
        return "N/A", "neutral"
    c, p = current[metric], previous[metric]
    if metric == "attainment":
        diff = c - p
        return f"{diff * 100:+.1f} pp", "good" if diff > 0 else "bad" if diff < 0 else "neutral"
    if metric == "gap":
        if c == p:
            return "No change", "neutral"
        narrowed = c < p
        return (
            f"{'Narrowed' if narrowed else 'Widened'} Rp {abs(p - c) / 1e9:,.2f}B",
            "good" if narrowed else "bad",
        )
    if metric == "partners":
        diff = int(c - p)
        return f"{diff:+d}", "neutral" if diff == 0 else ("good" if diff > 0 else "bad")
    if p == 0:
        return "N/A", "neutral"
    change = c / p - 1
    return f"{change:+.1%}", "good" if change > 0 else "bad" if change < 0 else "neutral"
