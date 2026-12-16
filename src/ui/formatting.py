"""Number formatting shared by the app and the exported summary (no Streamlit)."""
from __future__ import annotations

import math


def _missing(value) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def money(value: float | None, decimals: int = 2) -> str:
    """Rupiah in billions, e.g. 57_260_000_000 -> 'Rp 57.26B'. Negatives keep a minus sign."""
    if _missing(value):
        return "N/A"
    sign = "-" if value < 0 else ""
    return f"{sign}Rp {abs(value) / 1e9:,.{decimals}f}B"


def pct(value: float | None, decimals: int = 1) -> str:
    if _missing(value):
        return "N/A"
    return f"{value:.{decimals}%}"


def signed_pct(value: float | None, decimals: int = 1) -> str:
    if _missing(value):
        return "N/A"
    return f"{value:+.{decimals}%}"


def pp(value: float | None, decimals: int = 1) -> str:
    """Difference between two ratios, in percentage points."""
    if _missing(value):
        return "N/A"
    return f"{value * 100:+.{decimals}f} pp"


def gap_label(target: float, actual: float) -> tuple[str, str]:
    """Return ('Shortfall'|'Surplus'|'On target', amount) for target vs actual."""
    gap = target - actual
    if gap > 0:
        return "Shortfall", money(gap)
    if gap < 0:
        return "Surplus", money(-gap)
    return "On target", money(0)
