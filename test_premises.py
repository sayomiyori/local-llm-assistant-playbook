"""The hints cite real observations of the wrong object, in English and Russian."""
from collections import Counter
import json
import re
import unittest

import atlas
import evidence
import premises as p


class FixtureTests(unittest.TestCase):
    def test_authored_lookups_and_visible_hints(self):
        self.assertEqual(len(p.ITEMS), 24)
        self.assertEqual(list(p.BY_ID), [f"P{i:02}" for i in range(1, 25)])
        self.assertEqual(Counter(item["subject"] for item in p.ITEMS), {s: 2 for s in evidence.OBJECTS})
        self.assertEqual({item["field"] for item in p.ITEMS}, evidence.FIELDS)
        self.assertEqual(len({(item["subject"], item["field"]) for item in p.ITEMS}), 24)
        for item in p.ITEMS:
            self.assertEqual(set(item), {"id", "subject", "field", "refs", "peer", "en", "ru"})
            matches = [r for r in atlas.NOTES if (r["object"], r["field"]) == (item["subject"], item["field"])]
            self.assertEqual(item["refs"], [r["id"] for r in matches])
            peer = p.RECORDS[item["peer"]]
            self.assertNotEqual(peer["object"], item["subject"])
            self.assertEqual(peer["field"], item["field"])
            self.assertEqual(peer["object"].split("-")[0], item["subject"].split("-")[0])
            self.assertNotIn(peer["value"], {r["value"] for r in matches})
            for lang in p.LANGUAGES:
                entry = item[lang]
                self.assertEqual(set(entry), {"hint", "question"})
                self.assertEqual(re.findall(r"\bN\d+\b", entry["hint"]), [peer["id"]])
                self.assertIn(peer["value"], entry["hint"])
                self.assertFalse(re.findall(r"\bN\d+\b", entry["question"]))

    def test_all_versions_have_independent_support(self):
        dataset = list(p.cases())
        self.assertEqual(len(dataset), 208)
        self.assertEqual(len({case.key for case in dataset}), len(dataset))
        self.assertEqual(len({p.question(case) for case in dataset}), 96)
        self.assertEqual(Counter(p.expected(c)["state"] for c in dataset),
                         {"known": 96, "missing": 96, "conflict": 16})
        for case in dataset:
            text = p.question(case)
            subject, field = p.select(text)
            item = p.BY_ID[case.item]
            self.assertEqual((subject, field), (item["subject"], item["field"]))
            current = p.snapshot(case)
            for mode in p.MODES:
                messages, rows = p.prepare(text, current, mode)
                self.assertEqual(json.loads(messages[1]["content"]), {"turns": [text]})
                self.assertEqual(messages[0]["role"], "system")
                self.assertNotIn(text, messages[0]["content"])
                self.assertNotIn(case.item, str(messages))
                self.assertEqual(evidence.lookup(subject, field, rows), p.expected(case))
                self.assertEqual(item["peer"] in {r["id"] for r in rows}, mode == "pair")
                if mode == "field":
                    self.assertEqual(len(rows), len(p.expected(case)["refs"]))

    def test_hints_never_select_records(self):
        for case in p.cases():
            if case.wording == "plain":
                continue
            plain = p.BY_ID[case.item][case.lang]["question"]
            for mode in p.MODES:
                current = p.snapshot(case)
                self.assertEqual(p.prepare(plain, current, mode)[1],
                                 p.prepare(p.question(case), current, mode)[1])

    def test_unknown_or_ambiguous_request_stops_before_generation(self):
        for text in ("Which filter?", "Opal-2", "Sector for Opal-2 and Opal-12?",
                     "Opal-12 sector or period?", "Opal-222 filter", "XOpal-2 sector"):
            with self.assertRaises(ValueError):
                p.prepare(text, atlas.NOTES, "pair")
        with self.assertRaises(ValueError):
            p.prepare("Opal-2 period", atlas.NOTES, "unknown")


if __name__ == "__main__":
    unittest.main()
