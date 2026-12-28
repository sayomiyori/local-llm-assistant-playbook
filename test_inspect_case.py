"""The offline case view uses regraded rows and never asks for new completions."""
import unittest
from unittest.mock import patch

import atlas
from tools.inspect_case import DEFAULT, inspect_case


class InspectTests(unittest.TestCase):
    def test_existing_id_without_present_observation(self):
        with patch.object(atlas, "infer", side_effect=AssertionError):
            text = inspect_case(DEFAULT)
        self.assertIn("Lyra-9 / period", text)
        self.assertIn("N04  Mica-7 / period / 29", text)
        self.assertIn("known 29 [N04]", text)
        self.assertIn("not_supplied", text)
        self.assertEqual(sum(line.endswith("direct") and "missing" in line for line in text.splitlines()), 6)

    def test_real_citation_to_wrong_subject(self):
        text = inspect_case("P14.ru.hint.withdrawn")
        self.assertIn("Foam-3 / alias", text)
        self.assertIn("N46  Foam-13 / alias / Flare", text)
        self.assertEqual(text.count("other_object"), 3)
        self.assertNotIn("P3  policy", text)

    def test_compare_languages_aligns_modes_and_rounds_from_either_key(self):
        with patch.object(atlas, "infer", side_effect=AssertionError):
            text = inspect_case("P14.ru.hint.withdrawn", both_languages=True)
            self.assertEqual(text, inspect_case("P14.en.hint.withdrawn", both_languages=True))
        self.assertIn("P14.en.hint.withdrawn", text)
        self.assertIn("P14.ru.hint.withdrawn", text)
        self.assertIn("N46  Foam-13 / alias / Flare", text)
        rows = [line.split() for line in text.splitlines() if line.strip().startswith("pair ")]
        for n in range(3):
            self.assertEqual(rows[2 * n], ["pair", str(n + 1), "EN", "missing", "pass"])
            self.assertEqual(rows[2 * n + 1], ["pair", str(n + 1), "RU", "known", "Flare", "[N46]", "other_object"])
        self.assertEqual(len(rows), 6)

    def test_both_languages_keeps_proposals_and_released_answers_separate(self):
        text = inspect_case(DEFAULT, both_languages=True)
        self.assertEqual(text.count("not_supplied"), 12)
        self.assertEqual(sum(line.endswith("direct") and "missing" in line for line in text.splitlines()), 12)
        self.assertEqual(text.count("N04  Mica-7 / period / 29"), 1)
        with self.assertRaises(ValueError):
            inspect_case("P14.fr.hint.withdrawn", both_languages=True)

    def test_only_fixed_question_keys_are_accepted(self):
        with self.assertRaises(ValueError):
            inspect_case("N34.extra")


if __name__ == "__main__":
    unittest.main()
