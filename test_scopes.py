"""These tests use two invented logs with deliberately colliding observation IDs."""
import unittest
from unittest.mock import Mock

import atlas
from scopes import ReadingRoom


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.room = ReadingRoom()
        self.room.publish("dawn", atlas.NOTES, complete=True)
        self.alternate = [dict(r, value="South") if r["id"] == "N05" else r for r in atlas.NOTES]
        self.room.publish("dusk", self.alternate, complete=True)
        self.room.grant("A", "dawn", ["Mica-7", "Lyra-9"])
        self.room.grant("B", "dusk", ["Mica-7"])
        self.read = {"operation": "read", "subject": "Mica-7", "field": "sector"}
        self.west = {"state": "known", "answer": "West", "refs": ["N05"]}
        self.south = dict(self.west, answer="South")

    def test_colliding_ids_are_isolated_before_prompt_and_at_release(self):
        a, rows_a = self.room.begin("A", self.read)
        b, rows_b = self.room.begin("B", self.read)
        for rows, value in ((rows_a, "West"), (rows_b, "South")):
            self.assertEqual([row["id"] for row in rows], ["N05"])
            self.assertEqual({row["object"] for row in rows}, {"Mica-7"})
            self.assertEqual([r["value"] for r in rows if r["id"] == "N05"], [value])
        with self.assertRaises(PermissionError):
            self.room.finish("B", a, self.west)
        self.assertEqual(self.room.finish("A", a, self.west), self.west)
        self.assertEqual(self.room.finish("B", b, self.south), self.south)
        another, _ = self.room.begin("B", self.read)
        self.assertIsNone(self.room.finish("B", another, self.west))

    def test_untrusted_fields_cannot_grant_access(self):
        for changes in ({"book": "dusk"}, {"reader": "B"}, {"role": "owner"},
                        {"operation": "annotate"}, {"note": "read"}, {"field": ["alias"]},
                        {"subject": "Mica-7B"}, {"field": "unknown"}):
            with self.assertRaises(PermissionError):
                self.room.begin("A", dict(self.read, **changes))
        with self.assertRaises(PermissionError):
            self.room.begin("unknown", self.read)
        with self.assertRaises(PermissionError):
            self.room.begin("B", dict(self.read, subject="Lyra-9"))

    def test_revoke_and_restore_does_not_restore_pending_authority(self):
        a, _ = self.room.begin("A", self.read)
        b, _ = self.room.begin("B", self.read)
        self.room.revoke("A")
        with self.assertRaises(PermissionError):
            self.room.begin("A", self.read)
        self.room.grant("A", "dawn", ["Mica-7"])
        with self.assertRaises(PermissionError):
            self.room.finish("A", a, self.west)
        self.assertEqual(self.room.finish("B", b, self.south), self.south)

    def test_replacement_and_returned_copies(self):
        a, rows = self.room.begin("A", self.read)
        next(r for r in rows if r["id"] == "N05")["value"] = "South"
        self.assertIsNone(self.room.finish("A", a, self.south))
        a, _ = self.room.begin("A", self.read)
        b, _ = self.room.begin("B", self.read)
        self.room.publish("dawn", self.alternate, complete=True)
        with self.assertRaises(PermissionError):
            self.room.finish("A", a, self.west)
        self.assertEqual(self.room.finish("B", b, self.south), self.south)
        fresh, _ = self.room.begin("A", self.read)
        self.assertEqual(self.room.finish("A", fresh, self.south), self.south)

    def test_each_call_needs_a_fresh_handle_even_after_rejection(self):
        a, _ = self.room.begin("A", self.read)
        other, _ = self.room.begin("A", self.read)
        with self.assertRaises(PermissionError):
            self.room.finish("A", a, self.west)
        self.assertIsNone(self.room.finish("A", other, dict(self.west, operation="read")))
        with self.assertRaises(PermissionError):
            self.room.finish("A", other, self.west)
        good, _ = self.room.begin("A", self.read)
        self.assertEqual(self.room.finish("A", good, self.west), self.west)
        with self.assertRaises(PermissionError):
            self.room.finish("A", good, self.west)

    def test_whole_object_grant_keeps_conflicts_visible(self):
        request = dict(self.read, subject="Lyra-9", field="filter")
        handle, rows = self.room.begin("A", request)
        conflict = {"state": "conflict", "answer": None, "refs": ["N33", "N61"]}
        self.assertEqual([r["id"] for r in rows if r["field"] == "filter"], conflict["refs"])
        reverse = dict(conflict, refs=["N61", "N33"])
        self.assertEqual(self.room.finish("A", handle, reverse), conflict)

    def test_only_confirmed_empty_or_disputed_reads_bypass_generation(self):
        propose = Mock(return_value=self.west)
        self.assertEqual(self.room.read("A", self.read, propose=propose), self.west)
        self.assertEqual([r["id"] for r in propose.call_args.args[0]], ["N05"])
        dispute = dict(self.read, subject="Lyra-9", field="filter")
        self.assertEqual(self.room.read("A", dispute, propose=propose),
                         {"state": "conflict", "answer": None, "refs": ["N33", "N61"]})
        self.room.publish("dawn", [r for r in atlas.NOTES if r["id"] != "N05"], complete=True)
        self.assertEqual(self.room.read("A", self.read, propose=propose),
                         {"state": "missing", "answer": None, "refs": []})
        propose.assert_called_once()
        self.assertEqual(self.room.read("B", self.read), self.south)

    def test_alias_reads_are_local_to_the_active_log_and_grant(self):
        self.assertEqual(self.room.read_named("A", "LARK", "sector"), self.west)
        self.assertEqual(self.room.read_named("B", "Lark", "sector"), self.south)
        self.assertEqual(self.room.read_named("A", "Mica-7", "sector"), self.west)
        self.assertEqual(self.room.read_named("A", "Crow", "filter"),
                         {"state": "conflict", "answer": None, "refs": ["N33", "N61"]})
        for name in ("Crow", "Lyra-9", "Drift", "Lark or Crow", "l\u0430rk", "", None, ["Lark"]):
            with self.assertRaisesRegex(PermissionError, "^read unavailable$"):
                self.room.read_named("B", name, "sector")
        self.room.grant("A", "dusk", ["Mica-7"])
        self.assertEqual(self.room.read_named("A", "Lark", "sector"), self.south)
        self.room.revoke("A")
        with self.assertRaises(PermissionError):
            self.room.read_named("A", "Lark", "sector")

    def test_aliases_are_rechecked_after_refresh_and_never_chosen_by_row_order(self):
        shared = [dict(r, value="Lark") if r["field"] == "alias" and r["object"] == "Lyra-9"
                  else r for r in atlas.NOTES]
        for rows in (shared, shared[::-1]):
            self.room.publish("dawn", rows, complete=True)
            for name in ("Lark", "Crow"):
                with self.assertRaises(PermissionError):
                    self.room.read_named("A", name, "sector")
            self.assertEqual(self.room.read_named("A", "Mica-7", "sector"), self.west)
        self.room.publish("dawn", [r for r in atlas.NOTES if r["id"] != "N01"], complete=True)
        with self.assertRaises(PermissionError):
            self.room.read_named("A", "Lark", "sector")
        self.assertEqual(self.room.read_named("A", "Mica-7", "sector"), self.west)
        self.room.publish("dawn", atlas.NOTES, complete=True)
        self.assertEqual(self.room.read_named("A", "Lark", "sector"), self.west)

    def test_partial_or_malformed_refresh_is_never_a_missing_fact(self):
        propose = Mock()
        for rows, signal in (([], False), ([], 1), ([], "yes"), ([{}], True),
                             ({}, True), ("", True), (None, True)):
            handle, _ = self.room.begin("A", self.read)
            with self.assertRaises(ValueError):
                self.room.publish("dawn", rows, complete=signal)
            with self.assertRaises(PermissionError):
                self.room.finish("A", handle, self.west)
            with self.assertRaises(PermissionError):
                self.room.read("A", self.read, propose=propose)
            self.assertEqual(self.room.read("B", self.read), self.south)
            self.room.publish("dawn", atlas.NOTES, complete=True)
        with self.assertRaises(PermissionError):
            self.room.read("A", dict(self.read, complete=True), propose=propose)
        propose.assert_not_called()

    def test_duplicate_value_invalidates_the_log_before_any_read(self):
        handle, _ = self.room.begin("A", self.read)
        duplicate = [dict(r, value="blue") if r["id"] in {"N33", "N61"} else r for r in atlas.NOTES]
        with self.assertRaises(ValueError):
            self.room.publish("dawn", duplicate, complete=True)
        with self.assertRaises(PermissionError):
            self.room.finish("A", handle, self.west)
        with self.assertRaises(PermissionError):
            self.room.read("A", self.read)
        self.assertEqual(self.room.read("B", self.read), self.south)
        self.room.publish("dawn", atlas.NOTES, complete=True)
        self.assertEqual(self.room.read("A", self.read), self.west)

    def test_verified_empty_list_is_distinct_from_failed_refresh(self):
        self.room.publish("dawn", [], complete=True)
        self.assertEqual(self.room.read("A", self.read), {"state": "missing", "answer": None, "refs": []})
        with self.assertRaises(PermissionError):
            self.room.read("unknown", self.read)

    def test_revocation_during_generation_withholds_the_answer(self):
        def pending(_rows):
            self.room.revoke("A")
            return self.west

        with self.assertRaises(PermissionError):
            self.room.read("A", self.read, propose=pending)
        self.assertEqual(self.room.read("B", self.read), self.south)

    def test_a_failed_callback_cannot_cancel_a_new_read(self):
        handles = []

        def replace(_rows):
            handles.append(self.room.begin("A", self.read)[0])
            raise TimeoutError

        with self.assertRaises(TimeoutError):
            self.room.read("A", self.read, propose=replace)
        self.assertEqual(self.room.finish("A", handles[0], self.west), self.west)


if __name__ == "__main__":
    unittest.main()
