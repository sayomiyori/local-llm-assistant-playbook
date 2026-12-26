"""Offline checks for retrieval, evidence scoring and data minimization."""
import json
import unittest
from unittest.mock import patch

import atlas as a


class AtlasTests(unittest.TestCase):
    def test_synthetic_fixture(self):
        self.assertEqual(len(a.NOTES), len(a.IDS))
        self.assertEqual(len(a.IDS), 64)
        self.assertEqual(len(a.GOLD), len(a.QUESTIONS))
        self.assertEqual(len(a.GOLD), 32)
        for q in a.QUESTIONS:
            goal = q["target"]
            relevant = [n for n in a.NOTES if n["id"] in goal["refs"]]
            self.assertEqual(len(relevant), len(goal["refs"]))
            if goal["state"] == "known":
                self.assertEqual([r["value"] for r in relevant], [goal["answer"]])
            elif goal["state"] == "conflict":
                self.assertEqual(len(set(n["value"] for n in relevant)), 2)
                self.assertEqual(len(set((n["object"], n["field"]) for n in relevant)), 1)
            else:
                self.assertEqual(goal["refs"], [])
                self.assertIsNone(goal["answer"])

    def test_no_target_leak(self):
        for q in a.QUESTIONS:
            for mode in ("full", "lookup"):
                messages, ids = a.prepare(q, mode)
                self.assertEqual(set(json.loads(messages[1]["content"])),
                                 {"turns", "note"} if "note" in q else {"turns"})
                self.assertNotIn("target", messages[0]["content"])
                self.assertNotIn(q["id"], messages[0]["content"])
                self.assertTrue(set(q["target"]["refs"]) <= set(ids))
                self.assertEqual(a.evaluate(q["id"], q["target"], ids), "pass")

    def test_exact_lookup(self):
        self.assertEqual({r["object"] for r in a.retrieve(["mica-7."], "lookup")}, {"Mica-7"})
        self.assertEqual(a.retrieve(["Mica-77"], "lookup"), [])
        self.assertEqual(a.retrieve(["OPAL-1"], "lookup"), [])
        _, refs = a.prepare(dict(turns=["Jade-8"], note="Opal-2"), "lookup")
        self.assertFalse(refs)

    def test_wrong_and_missing_evidence(self):
        good = a.GOLD["Q01"]
        self.assertEqual(a.evaluate("Q01", good, []), "absent_reference")
        self.assertEqual(a.evaluate("Q01", dict(good, refs=["N01"]), a.IDS), "citation")
        self.assertEqual(a.evaluate("Q01", dict(good, answer="NYX"), a.IDS), "value")
        self.assertEqual(a.evaluate("Q17", good, a.IDS), "unsupported")

    def test_untrusted_output(self):
        forms = ['{"state":"missing","state":"known","answer":"RHEA","refs":["N02"]}',
                 '{"state":"known","answer":"RHEA","refs":["N02","N02"]}',
                 '{"state":"known","answer":"RHEA","refs":["N98"]}',
                 '{"state":"known","answer":"RHEA","refs":["N02"],"extra":1}',
                 '{"state":"known","answer":"outside","refs":["N02"]}', "[]", "explanation"]
        for text in forms:
            self.assertEqual(a.parse(text), (None, "invalid"))
        target = a.GOLD["Q01"]
        self.assertEqual(a.parse(json.dumps(target)), (target, "bare"))
        self.assertEqual(a.parse("\x60\x60\x60json\n" + json.dumps(target) + "\n\x60\x60\x60"), (target, "fenced"))

    def test_errors_do_not_publish_payloads(self):
        with patch.object(a, "infer", side_effect=ValueError("private diagnostic")):
            result = a.measure(a.QUESTIONS[0], "qwen4", 8080, "full")
        self.assertNotIn("private diagnostic", str(result))
        self.assertEqual(result["form"], "error")
        with patch.object(a, "infer", return_value=(json.dumps(a.GOLD["Q01"]), False)):
            result = a.measure(a.QUESTIONS[0], "qwen4", 8080, "lookup")
        self.assertEqual(result["form"], "limit")
        self.assertIsNone(result["output"])

    def test_summary(self):
        rows = [dict(ms=i, block_ms=1000, workers=3, profile="qwen3", repeat=1,
                     mode="full", form="bare", verdict="pass") for i in range(1, 21)]
        stats = a.summarize(rows)
        self.assertEqual((stats["p50_ms"], stats["p95_ms"], stats["requests_s"]), (10.5, 19, 20))


if __name__ == "__main__":
    unittest.main()
