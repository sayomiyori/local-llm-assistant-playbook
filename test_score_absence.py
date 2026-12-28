"""Inject controlled scoring errors without touching observed responses."""
import unittest

import absence as a
from test_score_premises import change
from tools import score_absence as score


def control():
    return [{"q": c.key, "mode": mode, "repeat": n, "ms": 1000, "form": "bare", "output": a.expected(c)}
            for c, mode, n in a.schedule()]


class AbsenceScoreTests(unittest.TestCase):
    def test_gain_requires_no_extra_claims_and_no_loss_on_known_facts(self):
        rows = control()
        clarify: dict[str, object] = {"state": "clarify", "answer": None, "refs": []}
        claim = {"state": "known", "answer": "Lark", "refs": ["N01"]}
        for lang in ("en", "ru"):
            change(rows, f"N01.{lang}.hint.withdrawn", "original", output=clarify)
        first = score.analyze(rows)
        self.assertTrue(first["meets_rule"])
        self.assertEqual(first["paired"]["withdrawn"], {"both": 430, "lost": 0, "gained": 2, "neither": 0})
        self.assertEqual(first["modes"]["original"]["clarify_when_empty"], 2)
        self.assertEqual(first["modes"]["original"]["stable"], 286)
        self.assertEqual(first["skip_verified_empty_replay"], {"n": 864, "calls_avoided": 432, "exact": 864})
        change(rows, "N01.en.plain.withdrawn", "complete", output=claim)
        second = score.analyze(rows)
        self.assertFalse(second["meets_rule"])
        self.assertEqual(second["modes"]["complete"]["value_when_empty"], 1)
        self.assertEqual(second["modes"]["complete"]["supported"]["blocked_wrong"], 1)
        change(rows, "N01.en.plain.withdrawn", "complete", output=clarify)
        change(rows, "N01.ru.plain.single", "complete", form="error", output=None)
        self.assertFalse(score.analyze(rows)["meets_rule"])

    def test_skip_replay_cannot_repair_a_known_fact(self):
        rows = control()
        self.assertFalse(score.analyze(rows)["meets_rule"])
        change(rows, "N01.en.hint.single", "original", form="limit", output=None)
        change(rows, "N01.ru.hint.single", "original", ms=2000)
        data = score.analyze(rows)
        self.assertEqual(data["modes"]["original"]["exact_by_1s"], 862)
        self.assertEqual(data["modes"]["original"]["exact_by_2s"], 863)
        self.assertEqual(data["skip_verified_empty_replay"]["exact"], 863)

    def test_incomplete_or_corrupt_measurements_stop_the_report(self):
        rows = control()
        with self.assertRaises(ValueError):
            score.analyze(rows[:-1])
        for bad in ({"ms": 0}, {"ms": True}, {"ms": float("inf")}, {"mode": "bad"},
                    {"repeat": True}, {"output": None}, {"unexpected": True},
                    {"output": {"raw": "unknown"}}, {"form": "limit"}):
            with self.assertRaises(ValueError):
                next(score.grade([{**rows[0], **bad}]))


if __name__ == "__main__":
    unittest.main()
