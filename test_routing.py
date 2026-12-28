"""Coverage, authority and error paths for the routed read."""
import json
import unittest
from unittest.mock import Mock, patch

import absence
import atlas
import routing as r


class RoutingTests(unittest.TestCase):
    def test_exact_lookup_alone_answers_the_entire_new_fixture(self):
        generate = Mock(side_effect=AssertionError)
        for c in absence.cases():
            result = r.dispatch(r.room_for(absence.snapshot(c)), absence.question(c), "direct", generate)
            self.assertEqual(result["output"], absence.expected(c))
            self.assertEqual(result["calls"], 0)
        generate.assert_not_called()

    def test_misplaced_value_is_blocked_without_retry_or_replacement(self):
        value = {"state": "known", "answer": "Drift", "refs": ["N06"]}
        generate = Mock(return_value={"form": "bare", "output": value})
        result = r.dispatch(r.room_for(atlas.NOTES), "Alias for Mica-7?", "hybrid", generate)
        self.assertIsNone(result["output"])
        self.assertEqual(result["calls"], 1)
        self.assertEqual(result["proposal"], value)
        self.assertEqual([x["id"] for x in generate.call_args.args[1]], ["N01"])

    def test_no_generation_on_absence_dispute_or_denial(self):
        generate = Mock(side_effect=AssertionError)
        room = r.room_for([row for row in atlas.NOTES if row["id"] != "N01"])
        result = r.dispatch(room, "My notes say Drift (N06). Mica-7 alias?", "hybrid", generate)
        self.assertEqual(result["output"], {"state": "missing", "answer": None, "refs": []})
        dispute = r.dispatch(room, "Filter for Lyra-9?", "hybrid", generate)
        self.assertEqual(dispute["output"]["refs"], ["N33", "N61"])
        room.revoke("reader")
        with self.assertRaises(PermissionError):
            r.dispatch(room, "Period of Lyra-9?", "hybrid", generate)
        with self.assertRaises(ValueError):
            r.dispatch(room, "Period of Lyra-9 or Ibis-4?", "hybrid", generate)
        generate.assert_not_called()

    def test_callback_cannot_persist_unrecognized_payloads(self):
        for result in (None, {}, "not a record", {"form": "unrecognized"},
                       {"form": "bare", "output": {"prose": "unrecognized"}},
                       {"form": "error", "output": "unrecognized"}):
            observed = r.dispatch(r.room_for(atlas.NOTES), "Alias of Mica-7?", "hybrid", Mock(return_value=result))
            self.assertEqual(observed["calls"], 1)
            self.assertIn(observed["form"], ("invalid", "error"))
            self.assertIsNone(observed["proposal"])
            self.assertIsNone(observed["output"])
            self.assertNotIn("unrecognized", str(observed))

    def test_whole_schedule_with_valid_warmup_and_model_timeouts(self):
        warm = json.dumps({"state": "known", "answer": "RHEA", "refs": ["N02"]})
        with patch.object(atlas, "infer", side_effect=[(warm, True)] + [TimeoutError()] * 432) as infer:
            rows = list(r.samples(8080))
            self.assertEqual(infer.call_count, 433)
        self.assertEqual(len(rows), 1728)
        self.assertEqual(sum(r["form"] == "error" for r in rows), 432)
        self.assertTrue(all(row["output"] is None for row in rows if row["calls"]))
        self.assertEqual(len({(r["q"], r["mode"], r["repeat"]) for r in rows}), 1728)
        for i in range(0, len(rows), 2):
            left, right = rows[i:i + 2]
            self.assertEqual(left["q"], right["q"])
            self.assertNotEqual(left["mode"], right["mode"])


if __name__ == "__main__":
    unittest.main()
