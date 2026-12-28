"""Independent examples for the two named-question forms and the offline comparison."""
import unittest
from unittest.mock import patch

import atlas
from tools import score_names as names


class NameTests(unittest.TestCase):
    def test_correct_citation_for_the_wrong_target(self):
        room, _, _ = names.prepare("Lyra-9", "alias")
        question = "Какой период у «Crow»?"
        note = "В заметке у меня Lyra-19."
        self.assertEqual(names.ask(room, "A", question, note, "joined"),
                         {"state": "known", "answer": "25", "refs": ["N44"]})
        self.assertIsNone(names.ask(room, "A", question, note, "separated"))
        self.assertEqual(names.ask(room, "A", question, note, "scoped"),
                         {"state": "known", "answer": "72", "refs": ["N34"]})

    def test_each_field_and_both_language_forms(self):
        room, _, _ = names.prepare("Lyra-9", "alias")
        examples = (
            ("Какая станция у «CROW»?", 'What is the station of "Lyra-9"?', "IRIS", ["N32"]),
            ("Какой период у «Lyra-9»?", 'What is the period of "crow"?', "72", ["N34"]),
            ("Какой сектор у «crow»?", 'What is the sector of "Crow"?', "East", ["N35"]),
            ("Какой фильтр у «Crow»?", 'What is the filter of "CROW"?', None, ["N33", "N61"]),
        )
        for ru, en, value, refs in examples:
            target = {"state": "known" if value else "conflict", "answer": value, "refs": refs}
            for question in (ru, en):
                self.assertEqual(names.ask(room, "A", question, "Lyra-19", "scoped"), target)

    def test_unmatched_request_cannot_use_the_note_as_a_fallback(self):
        room, _, _ = names.prepare("Lyra-9", "alias")
        for text in ("", "Crow", 'What is the period of "Shade or Crow"?',
                     'What is the sector of "Cr\u043ew"?', "В заметке Lyra-19. Какой период у «Crow»?",
                     "Какой период у «Lyra-99»?", "Какой сектор у «Wisp»?", "Какая станция у «Bird»?",
                     'What is the filter of "Crow"?\n', None, " " * 161):
            with self.subTest(question=text):
                self.assertIsNone(names.ask(room, "A", text, "Lyra-19", "scoped"))
        with self.assertRaises(ValueError):
            names.ask(room, "A", "Crow", "", "invalid")

    def test_name_ambiguity_and_absence_do_not_hide_an_explicit_code(self):
        for view in ("retired", "shared", "inaccessible"):
            room, _, _ = names.prepare("Lyra-9", view)
            self.assertIsNone(names.ask(room, "A", 'What is the period of "Crow"?', "Lyra-19", "scoped"))
            exact = names.ask(room, "A", 'What is the period of "Lyra-9"?', "Lyra-19", "scoped")
            if view == "inaccessible":
                self.assertIsNone(exact)
            else:
                self.assertEqual(exact, {"state": "known", "answer": "72", "refs": ["N34"]})

    def test_separate_correct_answers_from_correct_refusals(self):
        with patch.object(atlas, "infer", side_effect=AssertionError):
            result = names.report()
        self.assertEqual((result["questions"], result["input_pairs"]), (288, 576))
        policies = result["policies"]
        self.assertEqual(policies["joined"]["counts"],
                         {"correct": 96, "refused": 288, "wrong": 480, "withheld": 288})
        self.assertEqual(policies["separated"]["counts"], {"correct": 192, "refused": 384, "withheld": 576})
        self.assertTrue(result["meets_rule"])
        for policy in policies.values():
            self.assertEqual(policy["decisions"], 1152)
            self.assertEqual(len(policy["conditions"]), 12)
            for cell in policy["conditions"].values():
                self.assertEqual(sum(cell.values()), 96)
        for key, counts in policies["scoped"]["conditions"].items():
            should_answer = key.split(".")[0] in ("code", "alias", "uppercase")
            self.assertEqual(counts, {"correct" if should_answer else "withheld": 96})


if __name__ == "__main__":
    unittest.main()
