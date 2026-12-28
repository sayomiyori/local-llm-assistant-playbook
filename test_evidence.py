"""Counterexamples for each boundary in the structured answer check."""
import unittest
from unittest.mock import patch

import atlas
import evidence as ev


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.rows = [r.copy() for r in atlas.NOTES]
        self.valid = {"state": "known", "answer": "West", "refs": ["N05"]}

    def check(self, proposal, supplied=None, **changes):
        args = {"subject": "Mica-7", "field": "sector", "current": self.rows,
                    "supplied": self.rows if supplied is None else supplied}
        return ev.review(proposal, **{**args, **changes})

    def test_right_citation_wrong_question(self):
        self.assertEqual(self.check(self.valid), "pass")
        other = dict(self.valid, answer="East", refs=["N10"])
        self.assertTrue(set(other["refs"]) <= atlas.IDS)
        self.assertEqual(self.check(other), "other_object")
        self.assertEqual(self.check(dict(self.valid, refs=["N03"])), "other_field")
        self.assertEqual(self.check(dict(self.valid, answer="East")), "answer")
        self.assertEqual(self.check(dict(self.valid, refs=[])), "refs")
        self.assertEqual(self.check(self.valid, supplied=[]), "not_supplied")

    def test_current_snapshot_is_independent_of_shortlist(self):
        args = {"subject": "Lyra-9", "field": "filter"}
        both = {"state": "conflict", "answer": None, "refs": ["N33", "N61"]}
        one = {"state": "known", "answer": "rose", "refs": ["N33"]}
        short = [r for r in self.rows if r["id"] != "N61"]
        self.assertEqual(self.check(both, **args), "pass")
        self.assertEqual(self.check(dict(both, refs=["N61", "N33"]), **args), "pass")
        self.assertEqual(self.check(dict(both, refs=("N33", "N61")), **args), "format")
        self.assertEqual(self.check(dict(both, refs=["N33", "N33"]), **args), "format")
        self.assertEqual(self.check(one, short, **args), "state")
        self.assertEqual(self.check(both, short, **args), "not_supplied")
        self.assertEqual(self.check(dict(both, refs=["N33"]), **args), "refs")
        self.assertEqual(self.check(dict(both, answer="blue"), **args), "answer")

    def test_withdrawal_and_revision_under_stable_id(self):
        old = [r.copy() for r in self.rows]
        next(r for r in self.rows if r["id"] == "N05")["value"] = "South"
        self.assertEqual(self.check(self.valid, old), "changed_context")
        self.assertEqual(self.check(self.valid), "answer")
        self.assertEqual(self.check(dict(self.valid, answer="South")), "pass")
        self.rows = [r for r in self.rows if r["id"] != "N05"]
        missing: dict[str, object] = {"state": "missing", "answer": None, "refs": []}
        self.assertEqual(self.check(missing), "pass")
        self.assertEqual(self.check(self.valid), "not_supplied")
        self.assertEqual(self.check(dict(missing, answer="East")), "answer")

    def test_closed_output_and_unresolved_selection(self):
        for value in (None, {}, "West", dict(self.valid, refs=["N05", "N05"]),
                      dict(self.valid, tool="read"), dict(self.valid, state="ok"),
                      dict(self.valid, answer=1), dict(self.valid, refs=[{}])):
            self.assertEqual(self.check(value), "format")
        for subject, field in (("Mica", "sector"), ("Mica-7", "mass")):
            with self.assertRaises(ValueError):
                self.check(self.valid, subject=subject, field=field)

    def test_broken_source_identity_has_no_fallback(self):
        row = self.rows[0]
        for rows in ([row, row], [dict(row, id="N00")], [dict(row, object="Mica-7B")],
                     [dict(row, value="unknown")], [dict(row, value=None)],
                     [dict(row, value="West")], [dict(row, role="editor")]):
            with self.assertRaises(ValueError):
                self.check(self.valid, current=rows)

    def test_duplicate_matching_values_are_outside_the_contract(self):
        same = [dict(r, value="blue") for r in self.rows if r["id"] in {"N33", "N61"}]
        with self.assertRaises(ValueError):
            ev.lookup("Lyra-9", "filter", same)
        snapshot = [r for r in self.rows if r["id"] == "N05"] + same
        with self.assertRaises(ValueError):
            ev.index(snapshot)
        with self.assertRaises(ValueError):
            self.check(self.valid, current=snapshot, supplied=snapshot[:1])
        # Repeated values on distinct objects and conflicting values on one field are legal.
        self.assertEqual(len(ev.index(self.rows)), len(self.rows))

    def test_no_answer_key_or_model_needed(self):
        with patch.object(atlas, "GOLD", {}), patch.object(atlas, "infer", side_effect=AssertionError):
            self.assertEqual(ev.lookup("Mica-7", "sector", self.rows), self.valid)
            self.assertEqual(self.check(self.valid), "pass")


if __name__ == "__main__":
    unittest.main()
