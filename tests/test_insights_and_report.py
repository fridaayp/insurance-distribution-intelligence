import sys
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analytics import prepare_data
from src.comparisons import comparison_windows, complete_window_summary, delta, month_window, scope, summarize
from src.insights import (
    channel_insight, delivery_insight, momentum_insight, partner_profile_insights,
    performance_insights, portfolio_insights,
)
from src.report import build_executive_summary
from src.ui.formatting import gap_label, money, pct, pp


def _rows():
    rows = []
    for month, a_actual, b_actual, c_actual in [
        ("2025-12-01", 100, 100, 100),
        ("2026-01-01", 80, 120, 90),
        ("2026-02-01", 40, 130, 95),
    ]:
        rows += [
            {"month": month, "partner": "A", "channel": "Bank", "premium_target_idr": 100,
             "premium_actual_idr": a_actual, "leads": 10, "policies_issued": 2, "persistency_rate": 0.70},
            {"month": month, "partner": "B", "channel": "Digital", "premium_target_idr": 100,
             "premium_actual_idr": b_actual, "leads": 10, "policies_issued": 5, "persistency_rate": 0.90},
            {"month": month, "partner": "C <script>", "channel": "Digital", "premium_target_idr": 100,
             "premium_actual_idr": c_actual, "leads": 10, "policies_issued": 3, "persistency_rate": 0.85},
        ]
    return prepare_data(pd.DataFrame(rows))


class FormattingTests(unittest.TestCase):
    def test_money_and_percent(self):
        self.assertEqual(money(57_260_000_000), "Rp 57.26B")
        self.assertEqual(money(-1_590_000_000), "-Rp 1.59B")
        self.assertEqual(money(float("nan")), "N/A")
        self.assertEqual(pct(0.973), "97.3%")
        self.assertEqual(pp(-0.014), "-1.4 pp")

    def test_gap_label(self):
        self.assertEqual(gap_label(100e9, 90e9), ("Shortfall", "Rp 10.00B"))
        self.assertEqual(gap_label(90e9, 100e9), ("Surplus", "Rp 10.00B"))
        self.assertEqual(gap_label(5, 5)[0], "On target")


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.df = _rows()

    def test_windows(self):
        w = comparison_windows("2026-01", "2026-02")
        self.assertEqual(w["previous_period"], (pd.Period("2025-11", "M"), pd.Period("2025-12", "M")))
        self.assertEqual(w["previous_year"], (pd.Period("2025-01", "M"), pd.Period("2025-02", "M")))

    def test_incomplete_window_is_none(self):
        self.assertIsNone(complete_window_summary(self.df, "2025-11", "2025-12"))
        self.assertIsNotNone(complete_window_summary(self.df, "2025-12", "2025-12"))

    def test_scope_and_summary(self):
        s = summarize(month_window(scope(self.df, partner="A"), "2026-01", "2026-02"))
        self.assertEqual(s["actual"], 120)
        self.assertEqual(s["gap"], 80)
        self.assertAlmostEqual(s["attainment"], 0.6)

    def test_delta_tones(self):
        cur = {"actual": 110, "attainment": 0.9, "gap": 10, "partners": 3}
        prev = {"actual": 100, "attainment": 0.95, "gap": 20, "partners": 3}
        self.assertEqual(delta(cur, prev, "actual"), ("+10.0%", "good"))
        self.assertEqual(delta(cur, prev, "attainment"), ("-5.0 pp", "bad"))
        self.assertEqual(delta(cur, prev, "gap")[1], "good")
        self.assertEqual(delta(cur, None, "actual"), ("N/A", "neutral"))


class InsightTests(unittest.TestCase):
    def setUp(self):
        self.df = _rows()
        self.period = month_window(self.df, "2026-01", "2026-02")

    def test_delivery_shortfall(self):
        i = delivery_insight(self.period)
        self.assertIn("short of target", i["body"])
        self.assertEqual(i["tone"], "bad")

    def test_channel_spread_names_weakest(self):
        i = channel_insight(self.period, 0.85)
        self.assertTrue(i["body"].startswith("Bank is the weakest channel"))

    def test_momentum_requires_consecutive_months(self):
        i = momentum_insight(self.period)
        self.assertIn("Feb 2026", i["body"])
        gap = self.df[self.df["month"] != "2026-01-01"]
        self.assertIsNone(momentum_insight(gap))

    def test_portfolio_insights_are_capped(self):
        items = portfolio_insights(self.period, 0.85)
        self.assertTrue(1 <= len(items) <= 3)
        self.assertTrue(all({"title", "body", "tone"} <= set(i) for i in items))

    def test_performance_and_profile(self):
        perf = performance_insights(self.df)
        self.assertTrue(any(i["title"] == "Persistency" for i in perf))
        profile = partner_profile_insights(self.period[self.period["partner"] == "A"], self.period, 0.85)
        self.assertEqual(profile[0]["tone"], "bad")


class ReportTests(unittest.TestCase):
    def test_summary_is_complete_and_escaped(self):
        html = build_executive_summary(_rows(), 0.85, "Dec 2025 – Feb 2026", "All partners", "All channels",
                                       generated=date(2026, 12, 16))
        self.assertTrue(html.startswith("<!doctype html>"))
        self.assertIn("Executive Summary", html)
        self.assertIn("Generated 16 Dec 2026", html)
        self.assertIn("C &lt;script&gt;", html)
        self.assertNotIn("C <script>", html)


if __name__ == "__main__":
    unittest.main()
