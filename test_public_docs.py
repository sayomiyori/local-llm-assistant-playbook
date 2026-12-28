"""Check local Markdown links and the plain-text index without contacting remote hosts."""
import json
import re
import unittest
from pathlib import Path

import absence
import premises
from tools.inspect_case import inspect_case

ROOT = Path(__file__).resolve().parent
MAIN = "https://github.com/sayomiyori/local-llm-assistant-playbook/blob/main/"


def headings(text):
    # The linked headings here are plain words, spaces, commas and question marks.
    titles = re.findall(r"^#{1,6} (.+)$", text, re.MULTILINE)
    return {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in titles}


class DocumentationTests(unittest.TestCase):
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
