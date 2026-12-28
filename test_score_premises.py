"""Control the direction, denominator and failure handling of every P1 comparison."""
import json
import tempfile
import unittest
from pathlib import Path

import premises as p
from tools import score_premises as score


def perfect():
    return [{"q": c.key, "mode": m, "repeat": r, "ms": 1000, "form": "bare", "output": p.expected(c)}
            for c, m, r in p.schedule()]


def change(rows, key, mode, **values):
    next(r for r in rows if (r["q"], r["mode"], r["repeat"]) == (key, mode, 1)).update(values)


class ScoreTests(unittest.TestCase):
    def test_pairing_deadlines_and_hinted_regression(self):
        rows = perfect()
        key = "P01.en.hint.single"
        change(rows, key, "pair", output={"state": "known", "answer": "East", "refs": ["N10"]})
        change(rows, key, "object", ms=2000)
        change(rows, key, "field", ms=2000.1)
        result = score.analyze(rows)
        self.assertEqual(result["attempts"], 1872)
        self.assertEqual(result["direct_lookup_cases"], 208)
        pair, obj, field = (result["modes"][k] for k in p.MODES)
        self.assertEqual(pair["misses"], {key: 1})
        self.assertEqual(pair["stable"], 207)
        self.assertEqual(pair["listed"]["accepted_wrong"], 1)
        self.assertEqual(pair["supported"]["blocked_wrong"], 1)
        self.assertEqual(pair["wording"]["hint"]["peer_value"], 1)
        self.assertEqual(pair["plain_to_hint"], {"both": 311, "lost": 1, "gained": 0, "neither": 0})
        self.assertEqual(pair["en_to_ru"]["gained"], 1)
        self.assertEqual(pair["exact_by_1s"], 623)
        self.assertEqual((obj["exact_by_1s"], obj["exact_by_2s"]), (623, 624))
        self.assertEqual(field["exact_by_2s"], 623)
        self.assertEqual(result["comparisons"]["pair_to_object"]["hint"]["gained"], 1)
        self.assertTrue(result["comparisons"]["pair_to_object"]["meets_rule"])
        self.assertFalse(result["comparisons"]["object_to_field"]["meets_rule"])

    def test_reject_gain_at_expense_of_plain_or_disputed_cases(self):
        rows = perfect()
        failure = {"output": None, "form": "error"}
        for key in ("P01.ru.hint.single", "P01.en.hint.single"):
            change(rows, key, "pair", **failure)
        change(rows, "P01.en.plain.single", "object", output={"state": "missing", "answer": None, "refs": []})
        change(rows, "P03.ru.hint.both", "field", output={"state": "known", "answer": "East", "refs": ["N10"]})
        change(rows, "P05.ru.hint.withdrawn", "pair", output={"state": "known", "answer": "teal", "refs": ["N18"]})
        result = score.analyze(rows)
        self.assertEqual(result["modes"]["pair"]["forms"]["error"], 2)
        self.assertEqual(result["modes"]["object"]["abstained_on_known"], 1)
        self.assertEqual(result["modes"]["field"]["claims_without_single_fact"], 1)
        self.assertEqual(result["modes"]["pair"]["claims_without_single_fact"], 1)
        for key in ("pair_to_object", "pair_to_field"):
            self.assertFalse(result["comparisons"][key]["meets_rule"])

    def test_schedule_and_closed_trace_are_strict(self):
        rows = perfect()
        for bad in (rows[1:], rows + rows[:1], [rows[0], rows[0], *rows[2:]]):
            with self.assertRaises(ValueError):
                score.analyze(bad)
        for edit in ({"ms": -1}, {"ms": float("nan")}, {"ms": float("inf")}, {"ms": True},
                     {"form": "error"}, {"output": None}, {"output": {"prose": "unknown"}},
                     {"repeat": True}, {"extra": True}, {"mode": "none"}):
            with self.assertRaises(ValueError):
                next(score.grade([dict(rows[0], **edit)]))

    def test_json_duplicate_key_never_reaches_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / "p1.jsonl"
            trace.write_text('{"q":"P01","q":"P02"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                next(score.read(trace))

    def test_all_failed_attempts_still_count(self):
        batch = perfect()
        for row in batch:
            row.update(output=None, form="limit", ms=15)
        result = score.analyze(batch)
        for values in result["modes"].values():
            self.assertEqual(values["exact"], 0)
            self.assertEqual(values["stable"], 0)
            self.assertEqual(values["n"], 624)
            self.assertEqual(values["supported"]["blocked_wrong"], 624)
            self.assertEqual(values["forms"]["limit"], 624)
        self.assertEqual(result["comparisons"]["pair_to_field"]["all"]["neither"], 624)
        self.assertNotIn("NaN", json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    unittest.main()
