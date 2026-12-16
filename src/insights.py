"""Auto-generated, rule-based insight sentences (pure pandas, unit tested).

Each insight is a dict: {"title": str, "body": str, "tone": good|bad|warn|info|neutral}.
They describe the data; they are prompts for review, not causal conclusions.
"""
from __future__ import annotations

import pandas as pd

from src.analytics import detect_monthly_anomalies, partner_scorecard
from src.ui.formatting import money, pct

PERSISTENCY_FLOOR = 0.78  # same floor used by generate_recommendations


def _channel_attainment(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("channel", as_index=False)[["premium_actual_idr", "premium_target_idr"]].sum()
    g["attainment"] = g["premium_actual_idr"] / g["premium_target_idr"].where(g["premium_target_idr"] > 0)
    return g.dropna(subset=["attainment"]).sort_values("attainment")


def _monthly(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.assign(m=df["month"].dt.to_period("M"))
        .groupby("m", as_index=False)[["premium_actual_idr", "premium_target_idr", "leads", "policies_issued"]]
        .sum()
        .sort_values("m")
    )


def delivery_insight(df: pd.DataFrame) -> dict:
    actual = df["premium_actual_idr"].sum()
    target = df["premium_target_idr"].sum()
    if target <= 0:
        return {"title": "Target delivery", "body": "No positive target in this selection.", "tone": "neutral"}
    att = actual / target
    gap = target - actual
    if gap > 0:
        body = f"Premium is {money(gap)} short of target ({pct(att)} attainment)."
        tone = "warn" if att >= 0.95 else "bad"
    else:
        body = f"Premium is {money(-gap)} above target ({pct(att)} attainment)."
        tone = "good"
    return {"title": "Target delivery", "body": body, "tone": tone}


def channel_insight(df: pd.DataFrame, threshold: float) -> dict | None:
    ch = _channel_attainment(df)
    if len(ch) < 2:
        return None
    weak, strong = ch.iloc[0], ch.iloc[-1]
    body = (
        f"{weak['channel']} is the weakest channel at {pct(weak['attainment'])}; "
        f"{strong['channel']} leads at {pct(strong['attainment'])}."
    )
    tone = "bad" if weak["attainment"] < threshold else "warn" if weak["attainment"] < 1 else "good"
    return {"title": "Channel spread", "body": body, "tone": tone}


def momentum_insight(df: pd.DataFrame) -> dict | None:
    m = _monthly(df)
    if len(m) < 2:
        return None
    last, prev = m.iloc[-1], m.iloc[-2]
    if (last["m"] - prev["m"]).n != 1 or prev["premium_actual_idr"] <= 0:
        return None
    change = last["premium_actual_idr"] / prev["premium_actual_idr"] - 1
    body = (
        f"{last['m'].strftime('%b %Y')} premium was {money(last['premium_actual_idr'])}, "
        f"{abs(change):.1%} {'up' if change >= 0 else 'down'} on {prev['m'].strftime('%b')}."
    )
    tone = "good" if change >= 0 else ("bad" if change <= -0.10 else "warn")
    return {"title": "Latest month", "body": body, "tone": tone}


def concentration_insight(df: pd.DataFrame) -> dict | None:
    by_partner = df.groupby("partner")["premium_actual_idr"].sum().sort_values(ascending=False)
    total = by_partner.sum()
    if total <= 0 or len(by_partner) < 3:
        return None
    top3 = by_partner.head(3).sum() / total
    leader = by_partner.index[0]
    body = (
        f"{leader} contributes {by_partner.iloc[0] / total:.1%} of premium; "
        f"the top three partners together contribute {top3:.0%}."
    )
    return {"title": "Concentration", "body": body, "tone": "warn" if top3 >= 0.5 else "info"}


def alert_insight(df: pd.DataFrame, threshold: float) -> dict:
    score = partner_scorecard(df)
    below = score[score["attainment_rate"] < threshold]
    anomalies = detect_monthly_anomalies(df)
    if below.empty and anomalies.empty:
        return {
            "title": "Partner alerts",
            "body": f"No partner is below the {threshold:.0%} threshold and no sharp monthly drop was detected.",
            "tone": "good",
        }
    parts = []
    if not below.empty:
        worst = below.sort_values("attainment_rate").iloc[0]
        parts.append(
            f"{len(below)} partner(s) below {threshold:.0%}, lowest {worst['partner']} at {pct(worst['attainment_rate'])}"
        )
    if not anomalies.empty:
        parts.append(f"{len(anomalies)} sharp month-over-month drop(s) of 30% or more")
    return {"title": "Partner alerts", "body": "; ".join(parts) + ".", "tone": "bad"}


def portfolio_insights(df: pd.DataFrame, threshold: float) -> list[dict]:
    items = [
        delivery_insight(df),
        channel_insight(df, threshold),
        momentum_insight(df),
        alert_insight(df, threshold),
        concentration_insight(df),
    ]
    return [i for i in items if i][:3]


def performance_insights(df: pd.DataFrame) -> list[dict]:
    out: list[dict] = []
    g = df.groupby("channel", as_index=False)[["leads", "policies_issued"]].sum()
    g["conv"] = g["policies_issued"] / g["leads"].where(g["leads"] > 0)
    g = g.dropna(subset=["conv"]).sort_values("conv")
    if len(g) >= 2:
        out.append({
            "title": "Conversion",
            "body": f"{g.iloc[-1]['channel']} converts best ({pct(g.iloc[-1]['conv'])}); "
                    f"{g.iloc[0]['channel']} converts least ({pct(g.iloc[0]['conv'])}).",
            "tone": "info",
        })
    p = df.groupby("channel")["persistency_rate"].mean().sort_values()
    if not p.empty:
        low_ch, low = p.index[0], p.iloc[0]
        out.append({
            "title": "Persistency",
            "body": f"Lowest average persistency is {low_ch} at {pct(low)}"
                    + (f", below the {PERSISTENCY_FLOOR:.0%} review floor." if low < PERSISTENCY_FLOOR else "."),
            "tone": "bad" if low < PERSISTENCY_FLOOR else "good",
        })
    m = _monthly(df)
    if len(m) >= 6:
        first3 = m.head(3)["premium_actual_idr"].mean()
        last3 = m.tail(3)["premium_actual_idr"].mean()
        if first3 > 0:
            change = last3 / first3 - 1
            out.append({
                "title": "Trend",
                "body": f"Average monthly premium in the last three months is {abs(change):.1%} "
                        f"{'higher' if change >= 0 else 'lower'} than in the first three months of the period.",
                "tone": "good" if change >= 0 else "warn",
            })
    return out


def partner_profile_insights(partner_df: pd.DataFrame, portfolio_df: pd.DataFrame, threshold: float) -> list[dict]:
    """Compare one partner with the portfolio over the same period."""
    out: list[dict] = []
    pa, pt = partner_df["premium_actual_idr"].sum(), partner_df["premium_target_idr"].sum()
    qa, qt = portfolio_df["premium_actual_idr"].sum(), portfolio_df["premium_target_idr"].sum()
    if pt > 0 and qt > 0:
        att, port = pa / pt, qa / qt
        out.append({
            "title": "Attainment vs portfolio",
            "body": f"{pct(att)} attainment versus {pct(port)} for the portfolio "
                    f"({(att - port) * 100:+.1f} pp).",
            "tone": "good" if att >= 1 else "bad" if att < threshold else "warn",
        })
    pl, ql = partner_df["leads"].sum(), portfolio_df["leads"].sum()
    if pl > 0 and ql > 0:
        conv, pconv = partner_df["policies_issued"].sum() / pl, portfolio_df["policies_issued"].sum() / ql
        out.append({
            "title": "Conversion vs portfolio",
            "body": f"{pct(conv)} of leads become policies, versus {pct(pconv)} for the portfolio.",
            "tone": "good" if conv >= pconv else "warn",
        })
    mom = momentum_insight(partner_df)
    if mom:
        out.append(mom)
    return out
