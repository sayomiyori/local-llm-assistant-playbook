import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from tools import split_check as check


def rows(*values):
    return io.BytesIO(b"".join((json.dumps(v, ensure_ascii=False) + "\n").encode() for v in values))


def training(*turns, answer="sample response"):
    return {"messages": [
        {"role": role, "content": content}
        for question in turns
        for role, content in (("user", question), ("assistant", answer))
    ]}


def held(*turns):
    return {"prompts": list(turns)}


class SplitChecks(unittest.TestCase):
    def test_synthetic_example(self):
        reused, fresh = check.demo()
        self.assertEqual(reused.findings, (("same", 1, 1), ("holdout_prefix", 1, 2)))
        self.assertFalse(fresh.findings)

    def test_an_edited_answer_does_not_make_a_new_question(self):
        train = rows(training("Что  было первым?"), training(" ЧТО было\nпервым? ", answer="New reply."))
        report = check.audit(train, rows(held("что было первым?"), held("Что было первым?")))
        self.assertEqual(report.findings, (
            ("train_duplicate", 1, 2), ("same", 1, 1), ("holdout_duplicate", 1, 2),
        ))
        self.assertEqual((report.train, report.holdout), (2, 2))

    def test_match_and_both_prefix_directions(self):
        report = check.audit(rows(training("A"), training("B", "C", "D"), training("A", "B")),
                             rows(held("A", "B"), held("B", "C"), held("A", "B", "C")))
        self.assertEqual(report.findings, (
            ("same", 3, 1), ("holdout_prefix", 2, 2), ("train_prefix", 3, 3),
        ))

    def test_split_turns_do_not_collapse_to_a_flat_string(self):
        report = check.audit(rows(training("A", "B")), rows(held("A B"), held("A", "C")))
        self.assertEqual(report.findings, ())
        self.assertEqual(report.shared_openings, 1)

    def test_no_punctuation_stripping_or_implicit_translation(self):
        report = check.audit(rows(training("A-1"), training("Звезда"), training("Café")),
                             rows(held("A1"), held("Star"), held("CAFE\u0301")))
        self.assertEqual(report.findings, (("same", 3, 3),))

    def test_refuse_drafts_and_message_metadata(self):
        extra = training("A")
        extra["messages"][0]["id"] = 1
        for item in [dict(training("A"), topic="draft"), dict(training("A"), status="review"), extra,
                     {"messages": []}, held("A"), {"messages": [{"role": "user", "content": "A"}]},
                     training("A", answer=" \n"), training(False), training("A", answer=["A"])]:
            with self.subTest(item=item), self.assertRaisesRegex(check.InvalidInput, "train row 1"):
                check.audit(rows(item), rows(held("B")))

    def test_wrong_role_order_and_duplicate_keys(self):
        malformed = training("A")
        malformed["messages"].reverse()
        with self.assertRaises(check.InvalidInput):
            check.audit(rows(malformed), rows(held("A")))
        for raw in [b'{"prompts":["A"],"prompts":["B"]}', b'{"prompts":["\\ud800"]}',
                    b"\x80", b"\n", b" " * (check.MAX_LINE + 1), b"[" * 2000]:
            with self.subTest(size=len(raw)), self.assertRaisesRegex(check.InvalidInput, "holdout row 2"):
                check.audit(rows(training("A")), io.BytesIO(rows(held("C")).getvalue() + raw))

    def test_no_empty_sets_or_malformed_controls(self):
        for value in [held(), held("x", ""), held(7), held("\0"), held(["z"]), held(*(["a"] * 65)),
                      dict(held("foo"), rubric="bar"), training("A")]:
            with self.subTest(value=value), self.assertRaises(check.InvalidInput):
                check.audit(rows(training("A")), rows(value))
        with self.assertRaisesRegex(check.InvalidInput, "Empty train"):
            check.audit(rows(), rows(held("B")))
        with self.assertRaisesRegex(check.InvalidInput, "Empty holdout"):
            check.audit(rows(training("A")), rows())

    def test_cli_returns_distinct_codes_without_echoing_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            left, right = Path(tmp) / "sensitive-train", Path(tmp) / "sensitive-eval"
            original = rows(training("private sample")).getvalue()
            left.write_bytes(original)
            for raw, code, fragment in [
                (rows(held("unrelated")).getvalue(), 0, "same=0"),
                (rows(held("private sample")).getvalue(), 1, "same 1 1"),
                (b'{"prompts": ["private sample"]}\ninvalid', 2, "Invalid holdout row 2"),
                (None, 2, "Could not read"),
            ]:
                if raw is None:
                    right.unlink()
                else:
                    right.write_bytes(raw)
                output = io.StringIO()
                with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                    self.assertEqual(check.main([str(left), str(right)]), code)
                self.assertIn(fragment, output.getvalue())
                self.assertNotIn("sensitive-", output.getvalue())
                self.assertNotIn("private sample", output.getvalue())
                self.assertEqual(left.read_bytes(), original)
                if raw is not None:
                    self.assertEqual(right.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
