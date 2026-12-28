"""Keep cautious questions distinct from assertions on absent evidence."""
import unittest

from test_score_premises import change, perfect
from tools import diagnose


class DiagnosisTests(unittest.TestCase):
    def test_disjoint_withdrawal_outcomes_and_separate_known_misses(self):
        rows = perfect()
        key = "P01.en.hint.withdrawn"
        change(rows, key, "field", output={"state": "clarify", "answer": None, "refs": []})
        change(rows, key, "pair", output={"state": "known", "answer": "East", "refs": ["N10"]})
        change(rows, key, "object", form="invalid", output=None)
        change(rows, "P01.ru.plain.withdrawn", "object", output={"state": "missing", "answer": None, "refs": ["N03"]})
        change(rows, "P01.ru.plain.single", "field", output={"state": "missing", "answer": None, "refs": []})
        data = diagnose.diagnose(rows)
        self.assertEqual(data["pair"]["withdrawn"]["hint"]["claim"], 1)
        self.assertEqual(data["field"]["withdrawn"]["hint"]["clarify"], 1)
        self.assertEqual(data["object"]["withdrawn"]["hint"]["unparsed"], 1)
        self.assertEqual(data["object"]["withdrawn"]["plain"]["other"], 1)
        self.assertEqual(data["field"]["errors_on_present_rows"], 1)
        for group in data.values():
            for counts in group["withdrawn"].values():
                self.assertEqual(sum(counts.values()), 144)
        with self.assertRaises(ValueError):
            diagnose.diagnose(rows[:-1])


if __name__ == "__main__":
    unittest.main()
