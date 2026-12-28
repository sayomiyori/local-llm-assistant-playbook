"""Every P2 pair differs only by one constant sentence in the system message."""
import json
import unittest
from collections import Counter
from unittest.mock import patch

import absence as a
import atlas
import evidence
import premises as p


class AbsenceTests(unittest.TestCase):
    def test_remaining_selection_set(self):
        old = {(x["subject"], x["field"]) for x in p.ITEMS}
        new = {(r["object"], r["field"]) for r in a.HELD}
        self.assertEqual(len(a.HELD), 36)
        self.assertFalse(old & new)
        self.assertEqual(old | new, set(evidence.IDENTITY.values()))
        self.assertEqual(len({a.question(c) for c in a.cases()}), 144)
        self.assertEqual(len({c.key for c in a.cases()}), 288)
        self.assertFalse({p.question(c) for c in p.cases()} & {a.question(c) for c in a.cases()})

    def test_only_the_system_notice_changes(self):
        for case in a.cases():
            text = a.question(case)
            log = a.snapshot(case)
            subject, field = p.select(text)
            self.assertEqual((subject, field), evidence.IDENTITY[case.item])
            original, rows = a.prepare(text, log, "original")
            changed, other = a.prepare(text, log, "complete")
            self.assertEqual(rows, other)
            self.assertEqual(original[1], changed[1])
            self.assertEqual(json.loads(original[1]["content"]), {"turns": [text]})
            self.assertEqual(changed[0]["content"].count(a.NOTICE), 1)
            self.assertEqual(changed[0]["content"].replace(a.NOTICE, ""), original[0]["content"])
            self.assertEqual(len(rows), int(case.view == "single"))
            self.assertEqual(evidence.lookup(subject, field, log), a.expected(case))

    def test_order_balances_first_position_within_each_state(self):
        plan = list(a.schedule())
        self.assertEqual(len(set(plan)), 1728)
        self.assertEqual(plan, list(a.schedule()))
        first: Counter[tuple[int, str, str, str, str]] = Counter()
        for i in range(0, len(plan), 2):
            (c, arm, n), (other, second, m) = plan[i:i + 2]
            self.assertEqual((c, n), (other, m))
            self.assertNotEqual(arm, second)
            first[n, c.view, c.lang, c.wording, arm] += 1
        self.assertEqual(set(first.values()), {18})
        self.assertEqual(len(first), 48)

    def test_limits_and_errors_do_not_save_text(self):
        failures = [("ignored", False), ("ignored", True), ("x" * 8300, True), TimeoutError("ignored")]
        with patch.object(atlas, "infer", side_effect=failures) as infer:
            for label in ("limit", "invalid", "invalid", "error"):
                row = a.measure("Mica-7 sector", atlas.NOTES, "complete", 8080)
                self.assertEqual(row["form"], label)
                self.assertIsNone(row["output"])
                self.assertNotIn("ignored", str(row))
            self.assertEqual(infer.call_count, 4)
        with patch.object(atlas, "infer") as infer:
            with self.assertRaises(ValueError):
                next(a.samples(False))
            infer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
