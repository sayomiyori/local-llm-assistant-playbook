"""Check the replay with deliberately faulty release and fresh-read policies."""
import unittest
from unittest.mock import patch

import atlas
import premises
from scopes import ReadingRoom
from test_score_absence import control
from test_score_premises import change
from tools import pending


class PendingTests(unittest.TestCase):
    def setUp(self):
        self.ref = "N34"
        self.reply = {"state": "known", "answer": premises.RECORDS[self.ref]["value"], "refs": [self.ref]}

    def test_selected_proposals_must_be_correct_before_the_event(self):
        rows = control()
        change(rows, "N34.en.plain.single", "original", output=dict(self.reply, refs=["N04"]))
        with self.assertRaisesRegex(ValueError, "baseline"):
            pending.proposals(rows)
        with self.assertRaises(ValueError):
            pending.proposals(rows[:-1])

    def test_a_policy_that_always_allows_or_always_denies_fails(self):
        with (
            patch.object(ReadingRoom, "finish", return_value=self.reply),
            self.assertRaisesRegex(ValueError, "pending decision"),
        ):
            pending.exercise(self.ref, self.reply, "regrant")
        with (
            patch.object(ReadingRoom, "finish", side_effect=PermissionError),
            self.assertRaisesRegex(ValueError, "pending decision"),
        ):
            pending.exercise(self.ref, self.reply, "other_log")

    def test_new_read_cannot_reuse_old_value_or_misreport_denial_as_absence(self):
        with (
            patch.object(ReadingRoom, "read", return_value=self.reply),
            self.assertRaisesRegex(ValueError, "stale value"),
        ):
            pending.exercise(self.ref, self.reply, "switch_log")
        missing: dict[str, object] = {"state": "missing", "answer": None, "refs": []}
        with (
            patch.object(ReadingRoom, "read", return_value=missing),
            self.assertRaisesRegex(ValueError, "unavailable log"),
        ):
            pending.exercise(self.ref, self.reply, "partial")

    def test_all_pairs_and_no_generation(self):
        with patch.object(atlas, "infer", side_effect=AssertionError):
            result = pending.report()
        self.assertEqual(len(set(result["selections"])), 36)
        events = result["events"]
        self.assertEqual(len(events), 11)
        for event, counts in events.items():
            decision = "released" if event in ("unchanged", "other_log") else "cancelled"
            self.assertEqual(counts[decision], 36)
            self.assertEqual(sum(v for k, v in counts.items() if k.startswith("fresh_")), 36)
        self.assertEqual(result["fresh_after_cancellation"],
                         {"same": 108, "revised": 72, "missing": 36, "unavailable": 108})


if __name__ == "__main__":
    unittest.main()
