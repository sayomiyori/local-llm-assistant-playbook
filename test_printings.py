import unittest

from tools.printings import AUTUMN, INSET, KEY, SPRING, Printing, Reading, Sticker, check_cover, consult, identify


class PrintingChecks(unittest.TestCase):
    def setUp(self):
        self.checked = {frozenset([INSET]), frozenset([KEY])}

    def test_change_of_printing_or_question(self):
        self.assertEqual(consult(AUTUMN, "named stars", [INSET], self.checked), "unknown")
        self.assertEqual(consult(SPRING, "font size", [INSET], self.checked), "unknown")

    def test_conflict_stays_local(self):
        rows = [INSET, KEY, INSET, Reading(SPRING, "named stars", "index", False)]
        self.assertEqual(consult(SPRING, "named stars", rows, self.checked), "disputed")
        self.assertEqual(consult(SPRING, "symbol key", rows, self.checked), "yes")

    def test_change_of_page_calls_for_new_reading(self):
        other = Reading(SPRING, "named stars", "foldout", True)
        self.assertEqual(consult(SPRING, "named stars", [INSET, INSET], self.checked), "yes")
        self.assertEqual(consult(SPRING, "named stars", [other], self.checked), "needs review")

    def test_checked_absence(self):
        no = Reading(AUTUMN, "symbol key", "back cover", False)
        self.assertEqual(consult(AUTUMN, "symbol key", [no], {frozenset([no])}), "no")

    def test_a_missing_scan_is_distinct_from_a_conflicting_cover(self):
        shelf = [Sticker("cover", "007", SPRING), Sticker("carton", "7", AUTUMN)]
        self.assertEqual(check_cover(SPRING, "007", shelf), "consistent")
        self.assertEqual(check_cover(AUTUMN, "007", shelf), "conflict")
        self.assertEqual(check_cover(AUTUMN, "7", shelf), "unresolved")
        self.assertEqual(check_cover(Printing("R3", ""), "007", shelf), "unresolved")
        self.assertEqual(check_cover(SPRING, "007", shelf + [Sticker("cover", "007", AUTUMN)]), "unresolved")

    def test_only_a_unique_cover_label_picks_the_edition(self):
        labels = [Sticker("cover", "007", SPRING), Sticker("carton", "007", AUTUMN),
                  Sticker("cover", "7", AUTUMN)]
        for series, value in (("carton", "007"), ("cover", 7), ("cover", ""), ("cover", "07")):
            self.assertIsNone(identify(series, value, labels))
        self.assertEqual(identify("cover", "007", labels * 2), SPRING)
        autumn = identify("cover", "7", labels)
        self.assertEqual(autumn, AUTUMN)
        self.assertEqual(consult(autumn, "named stars", [INSET], self.checked), "unknown")
        labels.append(Sticker("cover", "007", AUTUMN))
        self.assertIsNone(identify("cover", "007", labels))

    def test_blurry_letters_do_not_choose_a_season(self):
        shelf = [Sticker("cover", "007", SPRING)]
        for reading in ("O07", "О07", "0O7", "07"):
            with self.subTest(reading=reading):
                self.assertEqual(check_cover(SPRING, reading, shelf), "unresolved")
        # A printer may use both a letter O and a zero in different series.
        shelf.append(Sticker("cover", "O07", AUTUMN))
        self.assertEqual(check_cover(SPRING, "O07", shelf), "conflict")
        self.assertEqual(check_cover(SPRING, "007", shelf), "consistent")

    def test_corrected_inset_only_reopens_its_own_question(self):
        corrected = Reading(SPRING, "named stars", "inset", True, revision="second proof")
        shelf = [corrected, KEY]
        self.assertEqual(consult(SPRING, "named stars", shelf, self.checked), "needs review")
        self.assertEqual(consult(SPRING, "symbol key", shelf, self.checked), "yes")
        self.checked.add(frozenset([corrected]))
        self.assertEqual(consult(SPRING, "named stars", shelf, self.checked), "yes")
