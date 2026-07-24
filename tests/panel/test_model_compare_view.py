from __future__ import annotations

import unittest

import pandas as pd

from frontend.views.panel.model_compare import _radar_scores


class ModelCompareViewTests(unittest.TestCase):
    def test_radar_scores_normalise_each_metric_independently(self):
        comparison = pd.DataFrame({
            "IC": [-0.1, 0.0, 0.1],
            "ICIR": [2.0, 1.0, 0.0],
            "RankIC": [0.2, 0.2, 0.2],
        })

        scores = _radar_scores(comparison, ["IC", "ICIR", "RankIC"])

        self.assertEqual(scores["IC"].tolist(), [0.0, 0.5, 1.0])
        self.assertEqual(scores["ICIR"].tolist(), [1.0, 0.5, 0.0])
        self.assertEqual(scores["RankIC"].tolist(), [0.5, 0.5, 0.5])


if __name__ == "__main__":
    unittest.main()
