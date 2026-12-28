"""Bind every chart mark and small-screen bar to the published P1 outcomes."""
import json
import re
import unittest
from collections import Counter
from xml.etree import ElementTree

from tools import render_premises as plot


class PremiseFigureTests(unittest.TestCase):
    rows: list[dict]
    svg: bytes
    root: ElementTree.Element

    @classmethod
    def setUpClass(cls):
        cls.rows = list(plot.score.read(plot.score.TRACE))
        cls.svg = plot.build()
        cls.root = ElementTree.fromstring(cls.svg)

    def test_self_contained_and_accessible(self):
        self.assertEqual(self.svg, plot.FIGURE.read_bytes())
        text = self.svg.decode()
        self.assertIn("prefers-color-scheme:dark", text)
        self.assertIn("max-width:600px", text)
        self.assertNotRegex(text, r"(?i)gradient|<filter|<animate|shadow|blur|turbulence|@keyframes")
        self.assertNotRegex(text, r"(?i)<(?:script|image|foreignObject)|@import|\bhref=|\bon\w+=|url\(")
        self.assertEqual(self.root.get("role"), "img")
        for key in self.root.attrib["aria-labelledby"].split():
            node = self.root.find(f".//*[@id='{key}']")
            self.assertTrue(node is not None and node.text)
        ids = re.findall(r' id="([^"]+)"', text)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("../assets/premises.svg", (plot.ROOT / "docs/premises.md").read_text(encoding="utf-8"))

    def test_each_outcome_matches_three_attempts(self):
        cells = {el.attrib["id"]: el.attrib["data-result"] for el in self.root.iter()
                 if el.get("data-result") and not el.attrib["id"].startswith("key-")}
        seen: Counter[str] = Counter()
        for row in self.rows:
            item, lang, wording, view = row["q"].split(".")
            if view != "withdrawn":
                continue
            key = "-".join((row["mode"], wording, lang, item))
            out = row["output"]
            kind = "other"
            if out == {"state": "missing", "answer": None, "refs": []}:
                kind = "exact"
            elif out == {"state": "clarify", "answer": None, "refs": []}:
                kind = "clarify"
            elif out and out["answer"] is not None:
                kind = "claim"
            self.assertEqual(cells[key], kind)
            seen[key] += 1
        self.assertEqual(len(cells), 288)
        self.assertEqual(seen, {key: 3 for key in cells})

    def test_compact_bar_lengths_are_distinct_question_counts(self):
        report = json.loads(plot.diagnose.REPORT.read_bytes())["withdrawal_analysis"]
        small = self.root.find(".//*[@class='compact']")
        if small is None:
            self.fail("compact layout missing")
        bars = [float(node.attrib["width"]) for node in small if node.tag.endswith("rect")
                and node.get("class") == "ink"]
        counts = [48 - report[mode]["withdrawn"][word]["exact"] // 3
                  for word in ("plain", "hint") for mode in ("pair", "object", "field")]
        self.assertEqual(bars, [count * 4.5 for count in counts])

    def test_disagreeing_rounds_cannot_be_collapsed(self):
        rows = [r.copy() for r in self.rows]
        next(r for r in rows if r["q"] == "P01.en.plain.withdrawn" and r["mode"] == "pair").update(
            form="limit", output=None)
        with self.assertRaisesRegex(ValueError, "disagreement"):
            plot.classify(rows)


if __name__ == "__main__":
    unittest.main()
