"""Control the order, evidence and grading of the observation refresh experiment."""
from collections import Counter
import json
import unittest

import refresh as r


class RefreshTests(unittest.TestCase):
    def test_exact_lookup_controls(self):
        data = r.cases()
        self.assertEqual(len(data), 240)
        self.assertEqual(Counter(x["group"] for x in data), {
            "selected_revise": 48, "selected_remove": 48, "same": 48, "peer_revise": 48, "peer_remove": 48})
        controls = r.controls(data)
        self.assertEqual([controls[k]["passed"] for k in ("saved_answer", "current_rank", "displayed_id")],
                         [288, 240, 480])
        self.assertEqual(controls["current_rank"]["reversed"], 0)

    def test_evidence_depends_on_revision_only(self):
        unchanged = json.dumps(r.atlas.NOTES)
        snapshots = {}
        for case in r.cases():
            p = case["prompt"]
            notes = r.records(case["pair"], case["edit"])
            key = (case["pair"], case["edit"])
            self.assertEqual(notes, snapshots.setdefault(key, notes))
            self.assertEqual(r.read_field(notes, p["subject"], case["pair"][2]), case["target"])
            self.assertEqual(case["group"].startswith("selected_"), case["target"] != p["target"])
            calls = [r.messages(p["turns"], notes, arm) for arm in r.ARMS]
            self.assertEqual(calls[0][0], calls[1][0])
            self.assertEqual(calls[0][1]["content"], json.dumps({"turns":p["turns"]}, ensure_ascii=False))
            self.assertEqual(set(json.loads(calls[1][1]["content"])), {"turns"})
            self.assertTrue(json.loads(calls[1][1]["content"])["turns"][-1].endswith(" "+p["subject"]+"."))
            if case["edit"] == "same":
                self.assertEqual(calls, [r.ordinals.prepare(p, arm)[0] for arm in r.ARMS])
            self.assertEqual(r.atlas.parse(json.dumps(case["target"]))[0], case["target"])
        self.assertEqual(len(snapshots), 30)
        self.assertEqual(unchanged, json.dumps(r.atlas.NOTES))

    def test_withdrawal_keeps_the_object_and_revising_resolves_a_conflict(self):
        first = r.ordinals.PAIRS[0]
        amended = r.records(first, "revise-B")
        self.assertEqual(r.read_field(amended, "Mica-7B", "sector"),
                         dict(state="known", answer="Zenith", refs=["N10"]))
        withdrawn = r.records(first, "remove-B")
        self.assertEqual(r.read_field(withdrawn, "Mica-7B", "sector"),
                         dict(state="missing", answer=None, refs=[]))
        self.assertTrue(any(note["object"] == "Mica-7B" for note in withdrawn))
        self.assertEqual(r.read_field(withdrawn, "Mica-7", "sector")["answer"], "West")
        with self.assertRaises(ValueError):
            r.records(first, "other")

    def rows(self):
        return [dict(q=c["prompt"]["id"], edit=c["edit"], arm=arm, repeat=n, output=c["target"],
                     form="bare", ms=100) for c, arm, n in r.schedule()]

    def test_paired_score_and_stale_answers(self):
        rows = self.rows()
        self.assertEqual(len(rows), 1440)
        self.assertEqual(sum(row["arm"] == "resolved" for row in rows[::2]), 360)
        i, case = next((i, c) for i, (c, a, _) in enumerate(r.schedule())
                       if c["group"]=="selected_remove" and a=="resolved")
        rows[i]["output"] = case["prompt"]["target"]
        j = next(j for j, x in enumerate(rows) if x["arm"]=="literal" and j//2 != i//2)
        rows[j].update(output=None, form="limit", ms=1500)
        result = r.score(rows)
        self.assertEqual(result["paired"], dict(both=718, gained=1, lost=1, neither=0))
        self.assertEqual(result["resolved"]["groups"]["selected_remove"],
                         dict(n=144, passed=143, matches_previous=1, unseen_citation=1))
        self.assertEqual(result["literal"]["correct_by_1s"],719)

    def test_trace_has_a_closed_vocabulary_and_a_complete_schedule(self):
        rows = self.rows()
        for bad in (rows[:-1], rows+[rows[-1]], rows[::-1], [dict(rows[0], text="raw")]+rows[1:],
                    [dict(rows[0], ms=True)]+rows[1:], [dict(rows[0], repeat=True)]+rows[1:],
                    [dict(rows[0], output=dict(state="known", answer="unexpected", refs=["N05"]))]+rows[1:]):
            with self.assertRaises(ValueError):
                r.score(bad)
