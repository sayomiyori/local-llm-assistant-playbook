"""Event ordering and negative controls for the fictional observation replay."""
import unittest
from unittest.mock import patch

import atlas
from tools import selection as s


class SelectionTests(unittest.TestCase):
    def trace(self, case, wait=40, policy="selection"):
        return list(s.replay(case, wait, policy))

    def test_exact_choice_survives_every_delivery_and_keeps_citations(self):
        for case, choices in s.CASES.items():
            for wait in s.WAITS:
                with self.subTest(case=case, wait=wait):
                    events = self.trace(case, wait)
                    self.assertFalse(any(e.stale for e in events))
                    self.assertEqual(events[-1].visible, len(choices) - 1)
                    self.assertEqual(events[-1].result, s.EXPECTED[choices[-1][1]])
                    self.assertEqual(sum(e.action == "send" for e in events),
                                     sum(e.action in {"show", "drop"} for e in events))

    def test_repeated_target_and_citation_can_hide_a_correction(self):
        before = [r.copy() for r in atlas.NOTES]
        old = self.trace("return", policy="target")
        recent = self.trace("return")
        self.assertEqual([(e.ms, e.action) for e in recent[-3:]],
                         [(420, "show"), (480, "drop"), (590, "drop")])
        self.assertEqual(old[-1].result, {"state": "known", "answer": "29", "refs": ["N04"]})
        self.assertTrue(old[-1].stale)
        self.assertEqual(recent[-1].result, {"state": "known", "answer": "31", "refs": ["N04"]})
        self.assertEqual(atlas.NOTES, before)

    def test_tie_selects_first_even_while_next_read_is_waiting(self):
        for wait in (0, 40, 120):
            events = self.trace("tie", wait, "any")
            first_stale = next(e for e in events if e.stale)
            self.assertEqual(first_stale.ms, 150 + wait)
            self.assertFalse(events[-1].stale)  # Final state alone misses this failure.
            self.assertEqual([e.action for e in events if e.ms == 150 + wait][-2:], ["send", "show"])
        with patch.dict(s.CASES, test=((0, "A", 125), (150, "B", 50))):
            # The first delivery at 165 precedes the second dispatch at 190.
            at_165 = next(e for e in self.trace("test") if e.ms == 165)
            self.assertEqual((at_165.action, at_165.visible, at_165.stale), ("drop", None, False))

    def test_a_timer_cancelled_at_its_deadline_does_not_dispatch(self):
        with patch.dict(s.CASES, test=((0, "A", 80), (40, "B", 50))):
            events = self.trace("test")
            self.assertEqual([(e.ms, e.source) for e in events if e.action == "send"], [(80, 1)])
        self.assertEqual([e.source for e in self.trace("burst") if e.action == "skip"], [0, 1])
        self.assertEqual(sum(e.action == "send" for e in self.trace("burst", 0)), 3)

    def test_a_denial_cannot_be_overwritten_by_a_late_success(self):
        events = self.trace("denied")
        self.assertEqual([e.action for e in events[-2:]], ["show", "drop"])
        self.assertEqual(events[-1].result, {"state": "unavailable"})
        self.assertTrue(self.trace("denied", policy="any")[-1].stale)

    def test_a_new_selection_clears_an_already_visible_answer(self):
        with patch.dict(s.CASES, test=((0, "A", 10), (100, "S", 50))):
            visible, pending = self.trace("test")[2:4]
            self.assertEqual(visible.result["answer"], "29")
            self.assertEqual((pending.action, pending.visible, pending.result), ("select", None, None))

    def test_invalid_host_evidence_is_never_scored_as_success(self):
        with patch.object(s.ReadingRoom, "read", return_value=dict(s.EXPECTED["A"], refs=["N09"])):
            with self.assertRaisesRegex(ValueError, "host result"):
                self.trace("single")
        with patch.object(s.ReadingRoom, "read", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.trace("single")

    def test_failure_counts_distinguish_temporary_and_permanent_errors(self):
        self.assertEqual(list(s.summary()), [
            (0, 15, 80, {"any": 6, "target": 2, "selection": 0}),
            (40, 13, 120, {"any": 5, "target": 1, "selection": 0}),
            (120, 13, 200, {"any": 5, "target": 1, "selection": 0}),
        ])
        with patch.object(s, "accept", return_value=True):
            with self.assertRaisesRegex(ValueError, "stale reply"):
                list(s.summary())


if __name__ == "__main__":
    unittest.main()
