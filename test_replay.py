"""Keep permissive and overly strict controls in the archived replay."""
import json
import unittest

import ordinals
import refresh
from tools import replay


class ReplayTests(unittest.TestCase):
    def test_selects_from_turns_in_both_languages(self):
        for case in refresh.cases():
            p = case["prompt"]
            self.assertEqual(replay.selection(p["turns"]), (p["subject"], case["pair"][2]))
        with self.assertRaises(ValueError):
            replay.selection(["Which one?"])

    def test_membership_and_nonempty_are_different_errors(self):
        pair = ordinals.PAIRS[0]
        turns = ["Compare Mica-7 and Mica-7B.", "Read the sector of the first object."]
        notes = refresh.records(pair, "remove-A")
        correct: dict[str, object] = {"state": "missing", "answer": None, "refs": []}
        wrong = {"state": "conflict", "answer": None, "refs": ["N10", "N63"]}
        self.assertEqual(replay.decisions(correct, turns, notes),
                         ("pass", {"listed": True, "nonempty": False, "supported": True}))
        self.assertEqual(replay.decisions(wrong, turns, notes),
                         ("other_object", {"listed": True, "nonempty": True, "supported": False}))
        self.assertFalse(any(replay.decisions(None, turns, notes)[1].values()))

    def test_complete_replay_and_incomplete_input(self):
        rows = [json.loads(line) for line in refresh.TRACE.read_bytes().splitlines()]
        with self.assertRaises(ValueError):
            replay.analyze(rows[:-1])
        result = replay.analyze(rows)
        for policies in result["decisions"].values():
            for cells in policies.values():
                self.assertEqual(sum(cells.values()), 720)
            self.assertEqual(policies["supported"]["blocked_right"], 0)
            self.assertEqual(policies["supported"]["accepted_wrong"], 0)
            self.assertGreater(policies["nonempty"]["blocked_right"], 0)
        self.assertEqual(result["decisions"]["literal"]["listed"]["accepted_wrong"], 201)


if __name__ == "__main__":
    unittest.main()
