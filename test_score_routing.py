"""Verify trace integrity against the actual read implementation, including negative outcomes."""
import unittest

import absence
import routing
from tools import score_routing as score


def control():
    rows = []
    for case, mode, repeat in routing.schedule():
        call = mode == "hybrid" and case.view == "single"
        expected = absence.expected(case)
        rows.append({"q": case.key, "mode": mode, "repeat": repeat, "ms": 1000,
                     "calls": int(call), "form": "bare" if call else "lookup",
                     "proposal": expected if call else None, "output": expected})
    return rows


class RoutingScoreTests(unittest.TestCase):
    def test_denominators_and_misses_after_replay(self):
        rows = control()
        result = score.analyze(rows)
        self.assertTrue(result["hybrid_matches_expectation"])
        self.assertEqual(result["hybrid_to_direct"]["both"], 864)
        self.assertTrue(result["prefer_direct"])
        measured = [r for r in rows if r["calls"]]
        measured[0].update(output=None, proposal=None, form="limit", ms=2001)
        measured[1].update(output=None, proposal={"state": "clarify", "answer": None, "refs": []})
        second = score.analyze(rows)
        self.assertFalse(second["hybrid_matches_expectation"])
        self.assertEqual(second["modes"]["hybrid"]["calls"], 432)
        self.assertEqual(second["modes"]["hybrid"]["exact_by_1s"], 862)
        self.assertEqual(second["modes"]["hybrid"]["blocked"], 2)
        self.assertEqual(second["hybrid_to_direct"]["gained"], 2)
        self.assertEqual(second["modes"]["direct"]["exact"], 864)

    def test_wrong_release_or_fabricated_call_counts_stop_scoring(self):
        rows = control()
        for bad in ({"ms": False}, {"calls": True}, {"calls": 2}, {"mode": "bad"},
                    {"raw": "unknown"}, {"output": None}, {"proposal": {"unknown": "text"}}):
            with self.assertRaises(ValueError):
                next(score.grade([{**rows[0], **bad}]))
        row = next(r for r in rows if r["calls"])
        row.update(calls=0, form="lookup", proposal=None)
        with self.assertRaisesRegex(ValueError, "policy replay"):
            score.analyze(rows)
        with self.assertRaises(ValueError):
            score.analyze(control()[:-1])


if __name__ == "__main__":
    unittest.main()
