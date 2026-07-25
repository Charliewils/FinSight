from __future__ import annotations

from unittest.mock import patch

from frontend.i18n import market_label


def test_market_labels_are_localised_only_for_the_english_interface():
    with patch("frontend.i18n.is_english", return_value=True):
        assert market_label("半导体") == "Semiconductors"
        assert market_label("上证指数") == "Shanghai Composite"
        assert market_label("酿酒行业") == "Alcoholic Beverages"

    with patch("frontend.i18n.is_english", return_value=False):
        assert market_label("半导体") == "半导体"


def test_unknown_market_proper_names_are_preserved():
    with patch("frontend.i18n.is_english", return_value=True):
        assert market_label("未收录名称") == "未收录名称"
