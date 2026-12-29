"""Check local Markdown links and the plain-text index without contacting remote hosts."""
import json
import re
import unittest
from pathlib import Path

import absence
import premises
from tools import score_premises
from tools.inspect_case import inspect_case

ROOT = Path(__file__).resolve().parent
MAIN = "https://github.com/sayomiyori/local-llm-assistant-playbook/blob/main/"


def headings(text):
    # The linked headings here are plain words, spaces, commas and question marks.
    titles = re.findall(r"^#{1,6} (.+)$", text, re.MULTILINE)
    return {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in titles}


class DocumentationTests(unittest.TestCase):
    def test_field_set_walkthrough_stays_reproducible(self):
        from tools import buyer, check

        self.assertIn(("tools/buyer.py",), check.CHECKS)
        article = (ROOT / "docs" / "buyer.md").read_text(encoding="utf-8")
        for doc in ("README.md", "README.ru.md", "docs/buyer.md"):
            self.assertIn("python -B tools/buyer.py", (ROOT / doc).read_text(encoding="utf-8"))
        results = dict(buyer.replay())
        for event in ("one-field-set", "south", "already-covered", "adjusted-total"):
            self.assertIn(buyer.money(results[event].total), article)
        self.assertIn(buyer.money(results["south"].shortfall), article)
        self.assertIn("python -B -m unittest test_buyer", article)

    def test_pickup_commands_and_guide_match_the_replay(self):
        import subprocess
        import sys
        from tools import check, pickup

        self.assertIn(("tools/pickup.py",), check.CHECKS)
        command = "tools/pickup.py --case reordered"
        article = (ROOT / "docs" / "pickup.md").read_text(encoding="utf-8")
        for doc in ("README.md", "README.ru.md", "docs/pickup.md"):
            self.assertIn(command, (ROOT / doc).read_text(encoding="utf-8"))
        output = subprocess.check_output(
            [sys.executable, "-B", *command.split()], cwd=ROOT, text=True, encoding="utf-8"
        )
        self.assertIn(output, article)
        for case, answer in pickup.examples():
            self.assertIn(f"| {case} | {answer.status} |", article)
        self.assertIn(("tools/pickup.py", "--reopen"), check.CHECKS)
        reopened = subprocess.check_output(
            [sys.executable, "-B", "tools/pickup.py", "--reopen"], cwd=ROOT, text=True, encoding="utf-8"
        )
        self.assertIn(reopened, article)

    def test_dialogue_split_guide_matches_the_embedded_demo(self):
        import io
        from tools import check, split_check

        self.assertIn(("tools/split_check.py", "--demo"), check.CHECKS)
        article = (ROOT / "docs" / "dialogue-split.md").read_text(encoding="utf-8")
        for label, outcome in zip(("Reused", "Separate"), split_check.demo(), strict=True):
            self.assertIn(f"{label} {outcome.summary()}", article)
        sources = re.findall(r"```json\n(.*?)\n```", article, re.DOTALL)
        self.assertEqual(len(sources), 2)
        example = split_check.audit(*(io.BytesIO(s.encode()) for s in sources))
        self.assertEqual(example.findings, (("holdout_prefix", 1, 1),))
        for name in ("README.md", "README.ru.md", "docs/faq.md", "docs/dialogue-split.md"):
            self.assertIn("python -B tools/split_check.py --demo", (ROOT / name).read_text(encoding="utf-8"))

    def test_delivery_table_and_both_guides_reproduce_the_same_example(self):
        from tools import check, selection

        self.assertIn(("tools/selection.py",), check.CHECKS)
        article = (ROOT / "docs" / "selection.md").read_text(encoding="utf-8")
        for wait, reads, elapsed, failed in selection.summary():
            cells = (wait, reads, elapsed, *(failed[p] for p in selection.POLICIES))
            self.assertIn("| " + " | ".join(map(str, cells)) + " |", article)
        example = "tools/selection.py --case return --wait 40"
        for name in ("README.md", "README.ru.md", "docs/selection.md"):
            self.assertIn(example, (ROOT / name).read_text(encoding="utf-8"))

    def test_notebook_counts_distinct_questions_across_runs(self):
        wording = {case.key: module.question(case) for module in (premises, absence) for case in module.cases()}
        seen = set()
        attempts = generations = 0
        for name in ("premises", "absence", "routing"):
            path = ROOT / "results" / name / "trace.jsonl"
            for line in path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                seen.add(wording[row["q"]])
                generations += row["calls"] if name == "routing" else 1
                attempts += 1
        counts = (len(seen), attempts, generations, attempts - generations)
        self.assertEqual(counts, (240, 5328, 4032, 1296))
        notebook = (ROOT / "docs" / "experiments.md").read_text(encoding="utf-8")
        self.assertIn("| Combined | " + " | ".join(f"{n:,}" for n in counts) + " |", notebook)

    def test_readme_examples_match_both_recorded_traces(self):
        faq = (ROOT / "docs" / "faq.md").read_text(encoding="utf-8")
        for lang, doc in (("en", "README.md"), ("ru", "README.ru.md")):
            key = f"N34.{lang}.hint.withdrawn"
            with self.subTest(lang=lang):
                self.assertIn(f"tools/inspect_case.py {key}", faq)
                report = inspect_case(key)
                text = (ROOT / doc).read_text(encoding="utf-8")
                self.assertIn("> " + report.splitlines()[1] + "\n", text)
                self.assertIn("N04  Mica-7 / period / 29", report)
                proposals = [line for line in report.splitlines() if line.endswith("not_supplied")]
                self.assertEqual(len(proposals), 6)
                self.assertTrue(all("known 29 [N04]" in line for line in proposals))

    def test_bilingual_table_pairs_exact_outcomes_across_all_three_rounds(self):
        article = (ROOT / "docs" / "premises.md").read_text(encoding="utf-8")
        summary = json.loads((ROOT / "results" / "premises" / "summary.json").read_bytes())
        rows = list(score_premises.grade(score_premises.read(score_premises.TRACE)))
        names = {"pair": "Both objects", "object": "Requested object", "field": "Requested field"}
        for mode, name in names.items():
            paired: dict[tuple[str, str, str], dict[str, list[bool]]] = {}
            for row in rows:
                if row["mode"] == mode:
                    case = row["case"]
                    identity = (case.item, case.view, case.wording)
                    paired.setdefault(identity, {}).setdefault(case.lang, []).append(row["correct"])
            self.assertEqual(len(paired), 104)
            counts = dict.fromkeys(("both", "lost", "gained", "neither"), 0)
            for answers in paired.values():
                self.assertEqual(set(answers), {"en", "ru"})
                for outcomes in answers.values():
                    self.assertEqual(len(outcomes), 3)
                    self.assertEqual(len(set(outcomes)), 1)
                en, ru = answers["en"][0], answers["ru"][0]
                counts["both" if en and ru else "lost" if en else "gained" if ru else "neither"] += 1
            by_round = summary["modes"][mode]["en_to_ru"]
            self.assertEqual({key: value * 3 for key, value in counts.items()}, by_round)
            values = [*counts.values(), counts["lost"] + counts["gained"]]
            self.assertIn(f"| {name} | " + " | ".join(map(str, values)) + " |", article)
        for lang, verdict in (("en", "pass"), ("ru", "other_object")):
            key = f"P14.{lang}.hint.withdrawn"
            shown = inspect_case(key).splitlines()
            self.assertIn("> " + shown[1] + "\n", article)
            records = [line for line in shown if line.strip().startswith("pair ")]
            self.assertEqual(len(records), 3)
            self.assertTrue(all(line.endswith(verdict) for line in records))
            self.assertIn(f"tools/inspect_case.py {key}", article)
            guide = "README.ru.md" if lang == "ru" else "README.md"
            command = f"tools/inspect_case.py {key} --both-languages"
            self.assertIn(command, (ROOT / guide).read_text(encoding="utf-8"))

    def test_links_and_plain_heading_fragments(self):
        for doc in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), ROOT / "llms.txt"]:
            text = doc.read_text(encoding="utf-8")
            links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src)="([^"]+)"', text)
            for link in links:
                relative, _, fragment = link.partition("#")
                if relative.startswith(MAIN):
                    target = ROOT / relative.removeprefix(MAIN)
                elif relative.startswith(("https://", "http://")):
                    continue
                else:
                    target = doc.parent / relative if relative else doc
                with self.subTest(doc=doc.name, link=link):
                    local = target.resolve()
                    self.assertTrue(local.is_relative_to(ROOT) and local.is_file(), link)
                    # A link can resolve on a case-insensitive machine and still fail elsewhere.
                    parent = ROOT
                    for piece in target.parts[len(ROOT.parts):]:
                        if piece == "..":
                            parent = parent.parent
                            self.assertTrue(parent.is_relative_to(ROOT))
                        else:
                            self.assertIn(piece, {p.name for p in parent.iterdir()})
                            parent = parent / piece
                    if fragment:
                        self.assertIn(fragment, headings(local.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
