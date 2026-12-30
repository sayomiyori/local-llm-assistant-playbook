from dataclasses import replace
from itertools import permutations
import unittest

from tools.comparison import Comparison, OTHER, PAIR, POCKET, ROWS
from tools.pickup import WALL


class ComparisonTests(unittest.TestCase):
    def test_row_order_and_other_formats_do_not_choose_the_winner(self):
        for rows in permutations(ROWS):
            self.assertEqual(PAIR.prices(rows, "North"), "P7 8, R3 10 (P7 costs 2 less)")
            self.assertEqual(PAIR.prices(rows, "South"), "P7 7, R3 6 (R3 costs 1 less)")

    def test_reader_can_reverse_the_order(self):
        self.assertEqual(Comparison(OTHER, POCKET).prices(ROWS, "South", 2),
                         "R3 12, P7 14 (R3 costs 2 less)")

    def test_shortage_blocks_the_whole_comparison_until_corrected(self):
        self.assertEqual(PAIR.prices(ROWS, "South", 3), "R3 short")
        self.assertEqual(PAIR.prices(ROWS, "South", 2), "P7 14, R3 12 (R3 costs 2 less)")

    def test_reprint_is_not_the_requested_edition(self):
        reprint = replace(OTHER, printing="winter")
        rows = tuple(replace(r, edition=reprint) if r.edition == OTHER else r for r in ROWS)
        self.assertEqual(PAIR.prices(rows, "South"), "R3 changed")

    def test_tie_after_price_change(self):
        rows = tuple(replace(r, unit_price=7) for r in ROWS)
        self.assertEqual(PAIR.prices(rows, "South", 2), "P7 14, R3 14 (equal)")

    def test_invalid_pairs(self):
        for other in (WALL, POCKET, replace(POCKET, printing="winter")):
            with self.assertRaises(ValueError):
                Comparison(POCKET, other)
