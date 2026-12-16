"""Standalone one-page executive summary (HTML, print-ready). No Streamlit."""
from __future__ import annotations

from datetime import date
from html import escape

import pandas as pd

from src.analytics import detect_underperformance, generate_recommendations, kpi_summary, partner_scorecard
from src.insights import portfolio_insights
from src.ui.formatting import gap_label, money, pct

_TONE = {"good": "#13795B", "bad": "#C2453D", "warn": "#B7791F", "info": "#1F5BD8", "neutral": "#7B8BA1"}


def build_executive_summary(
    df: pd.DataFrame,
    threshold: float,
    period_label: str,
    partner_label: str,
    channel_label: str,
    generated: date | None = None,
) -> str:
    k = kpi_summary(df)
    gap_kind, gap_amount = gap_label(k["premium_target_idr"], k["premium_actual_idr"])
    insights = portfolio_insights(df, threshold)
    top = partner_scorecard(df).head(5)
    below = detect_underperformance(df, threshold)
    actions = generate_recommendations(df, threshold)
    seen, unique_actions = set(), []
    for a in actions:
        if a["partner"] not in seen:
            seen.add(a["partner"])
            unique_actions.append(a)
    generated = generated or date.today()

    kpis = [
        ("Total premium", money(k["premium_actual_idr"]), f"Target {money(k['premium_target_idr'])}"),
        ("Target attainment", pct(k["attainment_rate"]), f"{gap_kind} {gap_amount}"),
        ("Policy conversion", pct(k["conversion_rate"]), f"{k['policies_issued']:,} policies / {k['leads']:,} leads"),
        ("Partners below threshold", str(len(below)), f"Threshold {threshold:.0%}"),
    ]
    kpi_html = "".join(
        f'<div class="kpi"><div class="l">{escape(a)}</div><div class="v">{escape(b)}</div><div class="n">{escape(c)}</div></div>'
        for a, b, c in kpis
    )
    insight_html = "".join(
        f'<li><span class="dot" style="background:{_TONE.get(i["tone"], "#7B8BA1")}"></span>'
        f'<b>{escape(i["title"])}.</b> {escape(i["body"])}</li>'
        for i in insights
    )
    rows = "".join(
        f"<tr><td>{n}</td><td>{escape(r.partner)}</td><td>{escape(r.channel)}</td>"
        f"<td class='r'>{money(r.premium_actual_idr)}</td><td class='r'>{pct(r.attainment_rate)}</td>"
        f"<td class='r'>{pct(r.premium_share)}</td></tr>"
        for n, r in enumerate(top.itertuples(), start=1)
    )
    action_html = "".join(
        f"<li><b>{escape(a['partner'])}</b> <span class='tag {escape(a['priority'].lower())}'>{escape(a['priority'])}</span><br>"
        f"<span class='muted'>{escape(a['signal'])}.</span> {escape(a['suggested_action'])}</li>"
        for a in unique_actions[:4]
    ) or "<li>No rule-based actions were triggered for this selection.</li>"

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Executive Summary · Insurance Distribution Intelligence</title>
<style>
@page {{ size: A4; margin: 14mm; }}
* {{ box-sizing: border-box; }}
body {{ font: 13px/1.5 "Segoe UI", system-ui, -apple-system, sans-serif; color: #1B2B41; margin: 0; background: #F5F7FB; }}
.page {{ max-width: 860px; margin: 24px auto; background: #fff; padding: 34px 38px; border-radius: 14px; border: 1px solid #E1E7F0; }}
.top {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 3px solid #0F2742; padding-bottom: 12px; }}
.eyebrow {{ color: #1F5BD8; font-size: 11px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }}
h1 {{ margin: 4px 0 0; font-size: 26px; letter-spacing: -.03em; color: #0F2742; }}
.meta {{ text-align: right; color: #66788F; font-size: 11.5px; }}
.scope {{ display: flex; gap: 22px; margin: 14px 0 18px; color: #66788F; font-size: 12px; }}
.scope b {{ color: #1B2B41; }}
.kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }}
.kpi {{ border: 1px solid #E1E7F0; border-radius: 10px; padding: 11px 12px; }}
.kpi .l {{ font-size: 10px; text-transform: uppercase; letter-spacing: .08em; color: #66788F; font-weight: 700; }}
.kpi .v {{ font-size: 21px; font-weight: 800; color: #0F2742; margin: 3px 0 1px; }}
.kpi .n {{ font-size: 11px; color: #8A99AD; }}
h2 {{ font-size: 14px; color: #0F2742; margin: 22px 0 8px; text-transform: uppercase; letter-spacing: .06em; }}
ul.ins {{ list-style: none; padding: 0; margin: 0; }}
ul.ins li {{ padding: 6px 0; border-bottom: 1px solid #EEF2F7; }}
.dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 8px; }}
table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
th {{ text-align: left; color: #66788F; font-weight: 700; border-bottom: 1px solid #E1E7F0; padding: 6px; }}
td {{ padding: 6px; border-bottom: 1px solid #EEF2F7; }}
.r {{ text-align: right; }}
ol.act {{ margin: 0; padding-left: 18px; }} ol.act li {{ margin-bottom: 7px; }}
.tag.medium, .tag.low {{ background: #FDF3E1; color: #8A5B12; }}
.tag {{ background: #FDECEA; color: #A23A33; font-size: 10px; font-weight: 800; border-radius: 5px; padding: 1px 6px; }}
.muted {{ color: #66788F; }}
.foot {{ margin-top: 22px; font-size: 10.5px; color: #8A99AD; border-top: 1px solid #E1E7F0; padding-top: 10px; }}
.print {{ position: fixed; right: 20px; top: 20px; background: #1F5BD8; color: #fff; border: 0; border-radius: 8px; padding: 9px 14px; font-weight: 700; cursor: pointer; }}
@media print {{ body {{ background: #fff; }} .page {{ margin: 0; border: 0; padding: 0; }} .print {{ display: none; }} }}
</style></head>
<body><button class="print" onclick="window.print()">Print / Save as PDF</button>
<div class="page">
  <div class="top"><div><div class="eyebrow">Insurance Distribution Intelligence</div><h1>Executive Summary</h1></div>
  <div class="meta">Generated {generated:%d %b %Y}<br>Synthetic demonstration data</div></div>
  <div class="scope"><span>Period <b>{escape(period_label)}</b></span><span>Partner <b>{escape(partner_label)}</b></span>
  <span>Channel <b>{escape(channel_label)}</b></span><span>Threshold <b>{threshold:.0%}</b></span></div>
  <div class="kpis">{kpi_html}</div>
  <h2>Key insights</h2><ul class="ins">{insight_html}</ul>
  <h2>Top partners by premium</h2>
  <table><tr><th>#</th><th>Partner</th><th>Channel</th><th class="r">Premium</th><th class="r">Attainment</th><th class="r">Share</th></tr>{rows}</table>
  <h2>Recommended follow-ups</h2><ol class="act">{action_html}</ol>
  <div class="foot">Rule-based prompts for review, not proof of cause. All partners and figures are fictional and do not
  represent any insurer's actual performance. Persistency is an unweighted mean of monthly rates.</div>
</div></body></html>"""
