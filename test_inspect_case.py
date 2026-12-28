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

    def test_only_fixed_question_keys_are_accepted(self):
        with self.assertRaises(ValueError):
            inspect_case("N34.extra")


if __name__ == "__main__":
    unittest.main()
