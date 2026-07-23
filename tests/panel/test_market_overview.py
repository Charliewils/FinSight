from __future__ import annotations

import unittest
from unittest.mock import patch

from backend.panel import market_overview as market


class MarketOverviewTests(unittest.TestCase):
    def test_fetch_indices_normalises_eastmoney_fields(self):
        payload = {
            "data": {
                "diff": {
                    "0": {
                        "f2": 3200.12,
                        "f3": 0.52,
                        "f4": 16.4,
                        "f6": 520_000_000_000,
                        "f12": "000001",
                        "f14": "上证指数",
                    },
                    "1": {
                        "f2": 10100.8,
                        "f3": -0.21,
                        "f4": -21.2,
                        "f6": 650_000_000_000,
                        "f12": "399001",
                        "f14": "深证成指",
                    },
                    "2": {
                        "f2": 3890.3,
                        "f3": 0.11,
                        "f4": 4.2,
                        "f6": 310_000_000_000,
                        "f12": "000300",
                        "f14": "沪深300",
                    },
                }
            }
        }
        with patch.object(market, "_request_json", return_value=payload):
            rows = market._fetch_indices()

        self.assertEqual(
            [row["code"] for row in rows], ["000001", "399001", "000300"]
        )
        self.assertEqual(rows[0]["change_pct"], 0.52)
        self.assertEqual(rows[1]["amount"], 650_000_000_000)

    def test_sector_bands_and_sentiment_summary(self):
        sectors = [
            {"change_pct": 1.2, "advancers": 8, "decliners": 2, "unchanged": 0},
            {"change_pct": 0.2, "advancers": 5, "decliners": 4, "unchanged": 1},
            {"change_pct": -0.8, "advancers": 2, "decliners": 8, "unchanged": 0},
        ]

        market._add_sector_bands(sectors)
        breadth, sentiment = market._summarise(sectors)

        self.assertEqual(
            [row["band"] for row in sectors], ["leading", "steady", "lagging"]
        )
        self.assertEqual(breadth["leading_sectors"], 1)
        self.assertEqual(breadth["lagging_sectors"], 1)
        self.assertEqual(breadth["up_ratio"], 50.0)
        self.assertGreaterEqual(sentiment, 50)
        self.assertLessEqual(sentiment, 55)

    def test_fetch_sectors_paginates_the_public_endpoint(self):
        calls = []

        def fake_request(_url, params):
            page = params["pn"]
            calls.append(page)
            start = (page - 1) * 10
            return {
                "data": {
                    "total": 110,
                    "diff": [
                        {
                            "f12": f"BK{start + index:04d}",
                            "f14": f"行业{start + index}",
                            "f3": 1 - (start + index) / 100,
                            "f104": 5,
                            "f105": 5,
                        }
                        for index in range(10)
                    ],
                }
            }

        with patch.object(market, "_request_json", side_effect=fake_request):
            rows = market._fetch_sectors()

        self.assertEqual(sorted(calls), [1, 2])
        self.assertEqual(len(rows), 20)

    def test_safe_fetch_returns_explicit_fallback_on_error(self):
        fallback = [{"name": "fallback"}]

        name, rows, warning = market._safe_fetch(
            "news",
            lambda: (_ for _ in ()).throw(RuntimeError("offline")),
            fallback,
        )

        self.assertEqual(name, "news")
        self.assertEqual(rows, fallback)
        self.assertIsNot(rows, fallback)
        self.assertEqual(warning, "news: offline")

    def test_normalise_news_url_accepts_only_http(self):
        self.assertEqual(
            market._normalise_news_url("//example.com/news"),
            "https://example.com/news",
        )
        self.assertEqual(market._normalise_news_url("javascript:alert(1)"), "")


if __name__ == "__main__":
    unittest.main()
