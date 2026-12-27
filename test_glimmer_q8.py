"""Protect the comparison against timing errors and data leakage."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import glimmer_q8 as q8


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.rows = q8.read(q8.BASE)

    def test_deadlines_include_boundary_but_exclude_incorrect_answers(self):
        good = next(r for r in self.rows if r["verdict"] == "pass")
        bad = next(r for r in self.rows if r["verdict"] != "pass")
        result = q8.metrics([dict(good, ms=t) for t in (1000, 1000.01, 2000, 2000.01)]
                            + [dict(bad, ms=50)])
        self.assertEqual((result["correct_by_1000ms"], result["correct_by_2000ms"]), (1, 3))

    def test_equal_runs_are_order_independent(self):
        blocks = q8.compare(self.rows, self.rows[::-1])
        self.assertEqual(len(blocks), 4)
        for block in blocks.values():
            self.assertEqual(block["p95_delta_ms"], 0)
            self.assertEqual(block["candidate"]["n"], 96)
            self.assertFalse(block["new_misses"] or block["recovered"])

    def test_reject_extra_fields_duplicate_measurements_and_invalid_durations(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.jsonl"
            for replacement in (dict(self.rows[0], note="extra"), self.rows[1],
                                dict(self.rows[0], ms=-1), dict(self.rows[0], block_ms=0)):
                with self.subTest(row=replacement):
                    path.write_text("\n".join(map(json.dumps, [replacement] + self.rows[1:])),
                                    encoding="utf-8")
                    with self.assertRaises(ValueError):
                        q8.read(path)

    def test_missing_block_fails(self):
        with self.assertRaisesRegex(ValueError, "missing rows"):
            q8.verify.validate(q8.PROFILE, self.rows[:-32])
