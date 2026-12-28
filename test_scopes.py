"""These tests use two invented logs with deliberately colliding observation IDs."""
import unittest

import atlas
from scopes import ReadingRoom


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.room = ReadingRoom()
        self.room.publish("dawn", atlas.NOTES)
        self.alternate = [dict(r, value="South") if r["id"] == "N05" else r for r in atlas.NOTES]
        self.room.publish("dusk", self.alternate)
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
        self.room.publish("dawn", self.alternate)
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


if __name__ == "__main__":
    unittest.main()
