"""Check equal targets without relying on prompt identifiers to infer the subject."""
import json
import unittest

from tools import wording


class WordingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(line) for line in wording.refresh.TRACE.read_text(encoding="utf-8").splitlines()]
        cls.summary = wording.analyze(cls.rows)

    def test_pair_direction_and_denominator(self):
        forms = {(f, n): f == "ru2" for f in wording.FORMS for n in wording.ROUNDS}
        self.assertEqual(wording.paired([forms], (("ru2", "en2"), ("ru1", "en1"))),
                         dict(both=0, left_only=3, right_only=0, neither=3))
        self.assertEqual(wording.paired([forms], (("en2", "ru2"),))["right_only"], 3)
        for arm in self.summary.values():
            for key in ("first_vs_second", "en_vs_ru"):
                table = arm[key]
                self.assertEqual(sum(table.values()), 360)
                self.assertEqual(2*table["both"] + table["left_only"] + table["right_only"],
                                 arm["attempts_passed"])
            self.assertEqual(sum(arm["correct_forms_per_round"].values()), 180)

    def test_mica_and_full_trace(self):
        for arm, n in (("literal", 12), ("resolved", 60)):
            self.assertEqual(self.summary[arm]["all_twelve"], n)
            self.assertEqual(len(self.summary[arm]["per_target"]), 60)
        mica = [r for r in self.summary["literal"]["per_target"]
                if r["subject"] == "Mica-7" and r["edit"] == "same"]
        self.assertEqual(mica, [dict(subject="Mica-7", field="sector", edit="same",
                                    passed=dict(en1=3, en2=0, ru1=3, ru2=0))])
        saved = json.loads(wording.REPORT.read_bytes())
        self.assertEqual(saved.pop("trace_sha256"), wording.digest(wording.refresh.TRACE))
        self.assertEqual(saved, self.summary)

    def test_missing_duplicate_and_swapped_trials_fail(self):
        for data in (self.rows[:-1], self.rows + self.rows[-1:], [self.rows[1], self.rows[0], *self.rows[2:]]):
            with self.assertRaises(ValueError):
                wording.analyze(data)

    def test_absent_output_still_counts_as_a_miss(self):
        edited = self.rows.copy()
        idx = next(i for i, row in enumerate(edited) if row["arm"] == "resolved")
        edited[idx] = dict(edited[idx], output=None, form="limit")
        result = wording.analyze(edited)["resolved"]
        self.assertEqual((result["attempts_passed"], result["all_twelve"]), (719, 59))
        self.assertEqual(result["correct_forms_per_round"]["4"], 179)
