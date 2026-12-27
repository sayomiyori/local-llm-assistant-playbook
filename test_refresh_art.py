"""Verify every visible mark against the corresponding observation revision."""
from collections import Counter
import json
import unittest
from xml.etree import ElementTree

from tools import render_refresh as plot


class RefreshFigure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(x) for x in plot.refresh.TRACE.read_text(encoding="utf-8").splitlines()]
        cls.svg, cls.summary = plot.plot(cls.rows)
        cls.root = ElementTree.fromstring(cls.svg)

    def test_exact_artifacts_and_safe_theme(self):
        self.assertEqual(self.svg.encode("utf-8"), plot.FIGURE.read_bytes())
        self.assertEqual(self.summary, json.loads(plot.REPORT.read_text(encoding="utf-8")))
        self.assertIn("prefers-color-scheme:dark", self.svg)
        self.assertIn("max-width:600px", self.svg)
        self.assertNotRegex(self.svg, r"(?i)gradient|<filter|<animate|shadow|blur|turbulence|@keyframes")
        self.assertNotRegex(self.svg, r"(?i)<(?:script|image|foreignObject)|@import|\bhref=|\bon\w+=|url\(")
        self.assertEqual(self.root.get("role"), "img")
        for key in self.root.get("aria-labelledby").split():
            self.assertTrue(self.root.find(f".//*[@id='{key}']").text)
        self.assertIn("../assets/refresh.svg", (plot.ROOT/"docs/refresh.md").read_text(encoding="utf-8"))

    def test_marks_match_the_opposite_subject(self):
        # The paired question at the other position has its own independent answer key.
        cases = plot.refresh.cases()
        keys = {(c["prompt"]["id"], c["edit"]): c for c in cases}
        colors = {node.get("id"): node.get("class") for node in self.root.iter()
                  if node.get("id") and node.tag.endswith("rect")}
        self.assertEqual(len(colors), 720)
        totals = Counter()
        for row in self.rows:
            if row["arm"] != "literal":
                continue
            c = keys[row["q"], row["edit"]]
            index = int(row["q"][1:])-1
            peer = keys[f"O{(index ^ 2)+1:02}", row["edit"]]
            self.assertNotEqual(c["prompt"]["subject"], peer["prompt"]["subject"])
            self.assertEqual(c["prompt"]["turns"][0], peer["prompt"]["turns"][0])
            color = ("rule" if row["output"] == c["target"] else
                     "accent" if row["output"] == peer["target"] else "ink")
            self.assertEqual(colors[f'{c["group"]}-{row["q"]}-{row["repeat"]}'],color)
            totals[color] += 1
        self.assertEqual(totals,{"rule":519,"accent":164,"ink":37})
        self.assertEqual(self.summary["peer_with_citations"],136)
        self.assertEqual(self.summary["missed_all_three"],65)
