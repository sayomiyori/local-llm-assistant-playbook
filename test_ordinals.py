"""Check the binding, controls, evidence and paired score before using a GPU."""
import json
import unittest

import ordinals as o


class ReferenceTests(unittest.TestCase):
    def test_only_the_last_reference_changes(self):
        cases = o.cases()
        self.assertEqual(len({tuple(c["turns"]) for c in cases}), 48)
        self.assertEqual(sum(c["target"]["state"] == "conflict" for c in cases), 16)
        for c in cases:
            literal, first = o.prepare(c, "literal")
            resolved, second = o.prepare(c, "resolved")
            self.assertEqual(first, second)
            self.assertEqual(literal[0], resolved[0])
            self.assertEqual(first, [n["id"] for n in o.atlas.retrieve(c["turns"], "lookup")])
            request = json.loads(resolved[1]["content"])
            self.assertEqual(set(request), {"turns"})
            self.assertEqual(request["turns"][0], c["turns"][0])
            self.assertEqual(request["turns"][1].split()[-1], c["subject"] + ".")
            self.assertEqual(c["target"]["refs"], sorted(c["target"]["refs"]))

    def test_out_of_grammar_and_negation_are_preserved(self):
        for turns in [
            ["Read the sector of the second object."],
            ["Compare Ibis-4 and Ibis-4.", "Read the alias of the second object."],
            ["Compare Ibis-4 and Ibis-14.", "Read the alias of the first or second object."],
            ["Compare Ibis-4 and Ibis-14.", "Read the alias of Ibis-4."],
            ["Сопоставь Mica-7B и Mica-7.", "Нужен сектор второго."],
            ["Сопоставь Mica-7B и Mica-7.", "Укажи сектор не второго объекта."],
            ["Compare Ibis-4 and Ibis-14.", "Read the alias of the second object.", "Stop."],
        ]:
            self.assertIs(o.resolve(turns), turns)
        pair = ["Compare Ibis-4 and Ibis-14.", "READ THE ALIAS OF THE SECOND OBJECT."]
        self.assertEqual(o.resolve(pair)[1], "READ THE ALIAS OF Ibis-14.")

    def perfect(self):
        return [dict(q=c["id"], mode=m, repeat=r, ms=50, output=c["target"], form="bare")
                for c, m, r in o.schedule()]

    def test_balanced_pairs(self):
        rows = self.perfect()
        self.assertEqual(len(rows), 288)
        self.assertEqual(sum(r["mode"] == "literal" for r in rows[::2]), 72)
        perfect = o.score(rows)
        self.assertEqual(perfect["paired"]["both"], 144)
        self.assertEqual(perfect["literal"]["conflicts_passed"], 48)
        self.assertEqual(perfect["literal"]["lang"], {"en": 72, "ru": 72})
        # The first attempts of successive pairs use opposite arms.
        for r in rows[:1] + rows[2:3]:
            r.update(output=None, form="limit")
        self.assertEqual(o.score(rows)["paired"], dict(both=142, lost=1, gained=1, neither=0))

    def test_reject_dropped_or_tampered_rows(self):
        rows = self.perfect()
        for changed in (rows[:-1], rows + rows[:1], rows[::-1], [dict(rows[0], ms=0)] + rows[1:],
                        [dict(rows[0], raw="unexpected")] + rows[1:]):
            with self.assertRaises(ValueError):
                o.score(changed)
