import unittest
from dataclasses import fields, replace
from itertools import permutations

from tools.pickup import NORTH, POCKET, SOUTH, Choice, Link, check, choose, examples, reopen, visits


class PickupTests(unittest.TestCase):
    def setUp(self):
        self.pick = choose(NORTH, 2, copies=2, expires_at=60)

    def test_select_once_and_refresh_the_shop_facts(self):
        self.assertEqual(self.pick.edition, POCKET)
        self.assertNotEqual(SOUTH[1].edition, self.pick.edition)
        self.assertEqual([f.name for f in fields(Choice)], ["edition", "copies", "expires_at"])
        for rows in permutations(NORTH + SOUTH):
            with self.subTest(order=[(r.location, r.edition.code) for r in rows]):
                first = check(self.pick, rows, "North", now=1)
                other = check(self.pick, rows, "South", now=2)
                self.assertEqual((first.status, first.offer), ("short", NORTH[1]))
                self.assertEqual((other.status, other.offer), ("available", SOUTH[0]))
                self.assertEqual(check(self.pick, rows, "North", now=3), first)

    def test_current_price_and_quantity_win_even_if_the_rank_is_unchanged(self):
        current = replace(SOUTH[0], unit_price=13, available=2)
        self.assertEqual(check(self.pick, (current,), "South", 4).offer, current)
        for count, status in ((1, "short"), (0, "sold-out")):
            item = replace(current, available=count)
            answer = check(self.pick, (SOUTH[1], item), "South", 4)
            self.assertEqual((answer.status, answer.offer), (status, item))

    def test_reused_codes_and_duplicates_stay_unresolved(self):
        pocket, wall = SOUTH
        for change in ({"printing": "winter"}, {"format": "large-print"}):
            recycled = replace(pocket, edition=replace(POCKET, **change))
            answer = check(self.pick, (wall, recycled), "South", 5)
            self.assertEqual((answer.status, answer.offer), ("changed", None))
        duplicate = replace(pocket, available=0)
        self.assertEqual(check(self.pick, (pocket, duplicate), "South", 6).status, "ambiguous")
        self.assertEqual(check(self.pick, NORTH, "South", 6).status, "missing")

    def test_bad_values_and_clock_boundary(self):
        for value in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                choose(NORTH, value, 2, 60)
            with self.assertRaises(ValueError):
                choose(NORTH, 1, value, 60)
        with self.assertRaises(ValueError):
            choose(NORTH, 3, 2, 60)
        for value in (-1, True, 1.5):
            row = replace(SOUTH[0], available=value)
            self.assertEqual(check(self.pick, (row,), "South", 4).status, "unknown-stock")
        row = replace(SOUTH[0], unit_price=0)
        self.assertEqual(check(self.pick, (row,), "South", 4).status, "unknown-price")
        self.assertEqual(check(self.pick, SOUTH, "South", 59).status, "available")
        for now in (60, 61):
            self.assertEqual(check(self.pick, SOUTH, "South", now).status, "expired")

    def test_replay(self):
        self.assertEqual({name: answer.status for name, answer in examples()}, {
            "original": "short", "reordered": "available", "sold-out": "sold-out",
            "missing": "missing", "reissued": "changed", "duplicate": "ambiguous",
            "boundary": "expired",
        })

    def test_link_does_not_restore_the_dialogue_or_the_old_price(self):
        link = Link(self.pick.edition, "South")
        self.assertEqual([f.name for f in fields(Link)], ["edition", "location"])
        latest = replace(SOUTH[0], unit_price=17, available=1)
        self.assertEqual(check(self.pick, (latest,), "South", 70).status, "expired")
        self.assertEqual(reopen(link, (latest,), {8: latest}), 8)
        self.assertEqual(reopen(link, (latest,), {159: latest}), 159)
        self.assertIsNone(reopen(link, (latest,), {159: SOUTH[0]}))

    def test_equal_but_unusable_rows_cannot_select_a_control(self):
        link = Link(POCKET, "South")
        for change in ({"available": 0}, {"unit_price": 0}, {"location": "North"},
                       {"edition": replace(POCKET, printing="new")}):
            stale = replace(SOUTH[0], **change)
            self.assertIsNone(reopen(link, (stale,), {7: stale}))
        for key in (0, -1, True):
            self.assertIsNone(reopen(link, SOUTH, {key: SOUTH[0]}))
        invalid = replace(SOUTH[0], available=False)
        self.assertIsNone(reopen(link, (invalid,), {3: invalid}))
        unit = replace(SOUTH[0], available=1)
        self.assertIsNone(reopen(link, (unit,), {3: replace(unit, available=True)}))
        self.assertIsNone(reopen(link, (SOUTH[0], SOUTH[0]), {7: SOUTH[0]}))

    def test_each_page_disagreement_requires_review(self):
        self.assertEqual(dict(visits()), {
            "updated": 41, "old-price": None, "old-stock": None,
            "wrong-shop": None, "two-controls": None, "no-page": None,
        })


if __name__ == "__main__":
    unittest.main()
