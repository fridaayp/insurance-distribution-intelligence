# Insurance Distribution Intelligence

**Turning partner distribution data into decisions: who is behind target, why it matters, and what to do next.**

[![Tests](https://github.com/fridaayp/insurance-distribution-intelligence/actions/workflows/tests.yml/badge.svg)](https://github.com/fridaayp/insurance-distribution-intelligence/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-1F5BD8)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68%2B-1F5BD8)
![Data](https://img.shields.io/badge/data-100%25%20synthetic-7B8BA1)

[🚀 Launch the live dashboard](https://fridaayp-insurance-distribution-intelligence-app-f2ueqo.streamlit.app/) · [💼 Portfolio](https://fridaayp.github.io/fridaayp/) · [💻 Source code](https://github.com/fridaayp/insurance-distribution-intelligence)

![Dashboard tour](docs/demo.gif)

> **Data disclaimer:** every partner, figure and result in this project is synthetic. Nothing represents the actual performance of any insurer, bank or business.

## At a glance

| | |
|---|---|
| **Scope** | 12 fictional partners · 5 distribution channels · 21 months (Jan 2025 – Sep 2026) |
| **Pages** | Executive Overview · Performance Analysis · Partnership Intelligence · Partner Profile · Machine Learning · Project Management |
| **Decision support** | Auto-generated insights, rule-based alerts, grouped recommended actions, one-page executive summary |
| **Forecasting** | Random Forest next-month premium forecast, validated against a last-month baseline (≈20% lower error on held-out months) |
| **Quality** | Input validation, 29 unit tests, GitHub Actions CI |

## Business questions

- Are distribution partners and channels meeting premium targets, and how does this compare with the previous period and the previous year?
- Which partners and channels drive premium, and how concentrated is the portfolio?
- Which partners need attention, from low attainment, sharp monthly drops or weak persistency?
- What should be reviewed first, and on what evidence?
- What does next month look like, and how far can the forecast be trusted?

## What each page does

| Page | Purpose |
|---|---|
| **Executive Overview** | KPI cards with previous-period and previous-year comparisons, three auto-generated insights, premium-vs-target trend, channel attainment, top partners, shortfall priority, recommended actions, and a **downloadable one-page executive summary** (HTML, print to PDF). |
| **Performance Analysis** | Tabs for premium, new business (conversion), productivity (policies per 100 leads), persistency (against the 78% review floor) and channel mix over time. |
| **Partnership Intelligence** | Partner performance matrix, top partners, full scorecard, partners below threshold and monthly-drop alerts, with a link to the partner profile. |
| **Partner Profile** | Everything about one partner: status, rank, KPIs against the portfolio, monthly trend and attainment, alerts with actions, and its own next-month forecast. |
| **Machine Learning** | Next-month premium forecast by partner, model error vs baseline, biggest expected moves, methodology and limitations. |
| **Project Management** | Illustrative initiative portfolio: execution progress, risk profile, attention queue, editable tracker and decision log. |

Global filters (partner, channel, period, underperformance threshold) apply to every page, and each page has its own URL that can be shared.

<table>
<tr>
<td><img src="docs/screenshots/partnership-intelligence.png" alt="Partnership Intelligence"></td>
<td><img src="docs/screenshots/partner-profile.png" alt="Partner Profile"></td>
</tr>
<tr>
<td align="center">Partnership Intelligence</td>
<td align="center">Partner Profile</td>
</tr>
</table>

## Metric definitions

- **Premium attainment:** total actual premium ÷ total target premium.
- **Premium shortfall:** target − actual; shown as a *surplus* when actual exceeds target.
- **Policy conversion:** total policies issued ÷ total leads.
- **Persistency:** unweighted mean of monthly row-level persistency rates.
- **Underperformance alert:** cumulative partner attainment below the selected threshold (default 85%).
- **Monthly drop alert:** partner premium down at least 30% versus the immediately preceding calendar month. Months with missing observations are not treated as consecutive, and no change is calculated when the previous month's premium is zero.
- **Comparisons:** the previous period has the same length and ends the month before the selection; the previous year is the same months one year earlier. A comparison is shown only when every month of that window has data.

Insights, alerts and recommendations are transparent rules that prompt investigation; they are not proof of cause. In production, KPI definitions would be agreed with Distribution, Finance and Actuarial stakeholders, data lineage and quality checks strengthened, and persistency weighted by cohort or exposure.

## Forecasting approach

- One Random Forest regression per partner (200 trees, max depth 4).
- Features: premium lagged 1, 2 and 3 months, trailing three-month mean, calendar month.
- Evaluation: each partner's last three months held out, one-step-ahead predictions, compared with "repeat last month" using mean absolute error.
- Limitations: synthetic data, short history, no external drivers, no uncertainty intervals.

## Run locally

Requires Python 3.10 or newer.

```bash
git clone https://github.com/fridaayp/insurance-distribution-intelligence.git
```

```bash
cd insurance-distribution-intelligence
```

```bash
python -m venv .venv
```

Activate the environment: `source .venv/bin/activate` on macOS/Linux, or `.venv\Scripts\Activate.ps1` in Windows PowerShell.

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

Run the tests:

```bash
python -m unittest discover -s tests -v
```

## Project structure

```text
app.py                      Entry point: page config, navigation, sidebar, footer
.streamlit/config.toml      Theme (colours, sidebar, chart palette)
src/
  analytics.py              Data validation, KPIs, scorecards, alerts, recommendations
  comparisons.py            Previous-period / previous-year windows and deltas
  insights.py               Auto-generated insight sentences
  report.py                 One-page executive summary export
  context.py                Filter state and cached analytics shared by pages
  ml/forecasting.py         Random Forest forecast and baseline evaluation
  ui/theme.py               Design tokens, channel colours, Plotly template, CSS
  ui/components.py          KPI cards, insight cards, action cards, headers
  ui/formatting.py          Rupiah and percentage formatting
  ui/sidebar.py             Brand, navigation and global filters
  views/                    One module per page
tests/                      Unit tests (analytics, forecasting, insights, report)
data/                       Synthetic dataset
docs/                       Screenshots and demo GIF
```

## Technology

Python · pandas · Streamlit · Plotly · scikit-learn · unittest · GitHub Actions

## Portfolio positioning

This project shows how distribution performance data can become structured partner monitoring and decision support:

- **Partnership and distribution strategy:** partner scorecards, channel contribution, target-attainment monitoring.
- **Commercial analytics:** KPI definitions, period comparisons, trends, rule-based anomaly detection, forecasting.
- **Decision support:** prioritized, explainable actions and an executive summary ready to share.
- **Execution:** modular code, data validation, automated tests and CI.

**Scope and limitations:** a portfolio prototype built entirely on synthetic data. It demonstrates analytical design and implementation, not validated business outcomes. No real revenue uplift, cost saving or insurer performance is claimed.

## Possible extensions

CSV upload with schema validation, configurable KPI rules, partner business-review exports, and forecast uncertainty intervals. Any connection to real business data would require proper authorization and privacy safeguards.
