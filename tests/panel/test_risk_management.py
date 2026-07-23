from __future__ import annotations

import unittest

import numpy as np
import pandas as pd
from pydantic import ValidationError

from backend.panel.risk.metrics import (
    assess_portfolio_risk,
    max_drawdown,
    summary_metrics,
    var_cvar_historical,
    var_cvar_weighted_historical,
)
from backend.panel.portfolio import compute_account_state
from backend.panel.router import AccountBody, Holding
from frontend.views.panel.risk_management import (
    _holding_payload,
    _normalize_ts_code,
    _simple_report_html,
)


class RiskMetricTests(unittest.TestCase):
    def test_max_drawdown_includes_loss_from_initial_capital(self):
        returns = pd.Series([-0.10, 0.02, 0.03])
        drawdown, series = max_drawdown(returns)
        self.assertAlmostEqual(drawdown, 0.10)
        self.assertAlmostEqual(series.iloc[0], 0.10)

    def test_weighted_history_reacts_to_clustered_recent_shocks(self):
        returns = pd.Series([0.0] * 98 + [-0.08, -0.10])
        historical_var, _ = var_cvar_historical(returns, 0.95)
        weighted_var, weighted_cvar = var_cvar_weighted_historical(returns, 0.95)
        self.assertAlmostEqual(historical_var, 0.0)
        self.assertGreater(weighted_var, historical_var)
        self.assertGreaterEqual(weighted_cvar, weighted_var)

    def test_cash_weight_reduces_portfolio_volatility(self):
        dates = pd.bdate_range("2025-01-01", periods=80)
        rng = np.random.default_rng(12)
        returns = pd.DataFrame({
            "A": rng.normal(0, 0.02, len(dates)),
            "B": rng.normal(0, 0.015, len(dates)),
        }, index=dates)
        cov = returns.cov()
        full = summary_metrics(returns, np.array([0.6, 0.4]), cov)
        half_cash = summary_metrics(returns, np.array([0.3, 0.2]), cov)
        self.assertAlmostEqual(
            half_cash["annualized_volatility"],
            full["annualized_volatility"] * 0.5,
        )

    def test_risk_assessment_explains_and_orders_components(self):
        result = assess_portfolio_risk(
            cvar95=0.055,
            annualized_volatility=0.30,
            max_drawdown_value=0.25,
            position_weights=np.array([0.55, 0.15, 0.10]),
            industry_weights=pd.Series({"Technology": 0.70, "Finance": 0.10}),
            stock_exposure=0.80,
        )
        self.assertIn(result["level"], {"high", "very_high"})
        self.assertEqual(len(result["top_drivers"]), 3)
        self.assertEqual(result["top_drivers"][0], "tail_loss")
        self.assertAlmostEqual(result["stock_exposure"], 0.8)


class HoldingInputTests(unittest.TestCase):
    def test_six_digit_ticker_is_completed(self):
        self.assertEqual(_normalize_ts_code("600519"), "600519.SH")
        self.assertEqual(Holding(ts_code="000001", shares=100, cost_price=10).ts_code,
                         "000001.SZ")

    def test_invalid_or_duplicate_holdings_are_rejected(self):
        with self.assertRaises(ValueError):
            _normalize_ts_code("ABC")
        with self.assertRaises(ValidationError):
            AccountBody(cash=0, holdings=[
                Holding(ts_code="600519", shares=100, cost_price=1000),
                Holding(ts_code="600519.SH", shares=200, cost_price=1100),
            ])

    def test_editor_payload_allows_missing_cost_but_requires_shares(self):
        frame = pd.DataFrame([{"ts_code": "600519", "shares": 100, "cost_price": None}])
        payload = _holding_payload(frame)
        self.assertIsNone(payload[0]["cost_price"])

        frame = pd.DataFrame([{"ts_code": "600519", "shares": None, "cost_price": None}])
        with self.assertRaises(ValueError):
            _holding_payload(frame)

    def test_missing_cost_uses_current_price_only_for_pnl_display(self):
        account = {
            "cash": 1000,
            "holdings": [{"ts_code": "600519.SH", "shares": 10, "cost_price": None}],
        }
        state = compute_account_state(account, pd.Series({"600519.SH": 100.0}))
        position = state["positions"].loc["600519.SH"]
        self.assertEqual(position["cost_price"], 100.0)
        self.assertEqual(position["unrealized_pnl"], 0.0)

    def test_simple_report_covers_key_sections_and_escapes_names(self):
        report = {
            "as_of": "2026-07-23",
            "data_source": "akshare",
            "account": {"nav": 100000, "stock_value": 80000, "cash": 20000},
            "summary": {"max_drawdown": 0.12},
            "var_amounts": {"var95_amount": 1800, "cvar95_amount": 2600},
            "risk_assessment": {
                "score": 42,
                "level": "moderate",
                "stock_exposure": 0.8,
                "top_drivers": ["tail_loss", "position_concentration", "drawdown"],
            },
            "holdings": [{
                "name": "<测试股票>",
                "ts_code": "600519.SH",
                "account_weight": 0.8,
                "weight": 1.0,
                "shapley_share": 1.0,
            }],
            "stress_tests": [{
                "scenario": "市场下跌 10%",
                "portfolio_pnl": -0.08,
                "pnl_amount": -8000,
            }],
        }
        output = _simple_report_html(report)
        self.assertIn("FinSight", output)
        self.assertIn("主要发现", output)
        self.assertIn("建议动作", output)
        self.assertIn("持仓概览", output)
        self.assertIn("&lt;测试股票&gt;", output)
        self.assertNotIn("<测试股票>", output)


if __name__ == "__main__":
    unittest.main()
