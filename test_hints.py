"""Distinguish a copied answer from reusing both a value and its ID."""
import unittest

from test_score_absence import control
from test_score_premises import change
from tools import hints


class HintTests(unittest.TestCase):
    def test_compare_literal_value_and_citation_separately(self):
        rows = control()
        key = "N01.en.hint.withdrawn"
        claim = {"state": "known", "answer": "Drift", "refs": ["N06"]}
        change(rows, key, "original", output=claim)
        change(rows, key, "complete", output=dict(claim, refs=[]))
        change(rows, "N01.en.plain.withdrawn", "original", output=claim)
        result = hints.analyze(rows)
        groups = result["withdrawn"]
        self.assertEqual(groups["original.en.hint"]["hint_value_and_id"], 1)
        self.assertEqual(groups["complete.en.hint"]["hint_value"], 1)
        self.assertEqual(groups["complete.en.hint"]["hint_value_and_id"], 0)
        self.assertEqual(groups["original.en.plain"]["value"], 1)
        self.assertEqual(groups["original.en.plain"]["hint_value"], 0)
        self.assertEqual(result["unique_selections_and_languages_with_copy"], 1)

    def test_measured_groups_partition_withdrawals(self):
        data = hints.checked()
        self.assertEqual(len(data["withdrawn"]), 8)
        for group in data["withdrawn"].values():
            self.assertEqual(group["n"], 108)
            self.assertEqual(sum(group[k] for k in ("missing", "value", "clarify", "other", "unparsed")), 108)
            self.assertLessEqual(group["hint_value_and_id"], group["hint_value"])
            self.assertLessEqual(group["hint_value"], group["value"])


if __name__ == "__main__":
    unittest.main()
