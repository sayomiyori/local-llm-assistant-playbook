"""Check attribution and every plotted response in the 2:1 repository preview."""
import re
import unittest
from xml.etree import ElementTree

from tools import render_share as share


class ShareTests(unittest.TestCase):
    def test_walkthrough_points_to_the_right_question(self):
        trace = list(share.score.read(share.ROOT / "results" / "premises" / "trace.jsonl"))
        rows = list(share.score.grade(trace))
        questions = sorted({r["case"].key for r in rows})
        key = questions[9 * 13]
        self.assertEqual(key, "P14.ru.hint.withdrawn")
        example = [r for r in rows if r["case"].key == key]
        self.assertEqual(len(example), 9)
        self.assertTrue(all(not r["correct"] and r["state"] == "missing" for r in example))
        for r, raw in zip(rows, trace, strict=True):
            if r["case"].key != key:
                continue
            if r["mode"] == "pair":
                self.assertEqual(r["verdict"], "other_object")
                self.assertEqual(raw["output"], {"answer": "Flare", "refs": ["N46"], "state": "known"})
            else:
                self.assertEqual(raw["output"]["state"], "clarify")
        doc = (share.ROOT / "docs" / "premises.md").read_text(encoding="utf-8")
        self.assertIn(f"tools/inspect_case.py {key}", doc)
        self.assertIn("(../assets/share.svg)", doc)

    def test_plot_matches_graded_attempts(self):
        svg = share.figure()
        self.assertEqual(share.FILE.read_bytes(), svg.encode("utf-8"))
        self.assertNotRegex(svg, r"(?i)gradient|<filter|<animate|shadow|blur|<script|@import|\bhref=")
        root = ElementTree.fromstring(svg)
        self.assertEqual(root.get("viewBox"), "0 0 1280 640")
        for group, hits in (("pair", 621), ("object", 585), ("field", 480)):
            panel = root.find(f".//*[@id='{group}']")
            if panel is None:
                self.fail(f"Missing panel {group}")
            self.assertEqual([path.attrib["d"].count("M") for path in panel], [hits, 624 - hits])
            self.assertIn(f">{hits}/624</text>", svg)
            self.assertIn(f"{hits}/624", root[1].text or "")
            cells = set()
            for path, offset in zip(panel, (0, 2), strict=True):
                for x, y in re.findall(r"M(\d+) (\d+)", path.attrib["d"]):
                    cells.add((int(x) - offset, int(y) - offset))
            self.assertEqual(len(cells), 624)
