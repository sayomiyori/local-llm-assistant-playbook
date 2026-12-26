"""Offline checks for the benchmark plots, cover and linked badges."""
import json
from pathlib import Path
import re
import sys
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import render  # noqa: E402


class ArtworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.images = render.artwork()

    def test_self_contained_svg(self):
        self.assertEqual(len(self.images), 8)
        for name, body in self.images.items():
            with self.subTest(asset=name):
                root = ElementTree.fromstring(body)
                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
                self.assertEqual(root.get("role"), "img")
                nodes = {e.get("id"): e for e in root.iter() if e.get("id")}
                self.assertEqual(len(nodes), sum("id" in e.attrib for e in root.iter()))
                for key in root.get("aria-labelledby").split():
                    self.assertTrue(nodes[key].text)
                for key in re.findall(r'url\(#([^)]+)\)', body):
                    self.assertIn(key, nodes)
                self.assertNotRegex(body, r"(?i)<(?:script|image|foreignObject)|@import|\bhref=|\bon\w+=|url\((?!#)")
                self.assertEqual((ROOT / name).read_bytes(), body.encode("utf-8"))

    def test_flat_theme_and_wordmark(self):
        title = ElementTree.fromstring(self.images["assets/hero.svg"])[0].text
        self.assertEqual(title, "sayomiyori")
        for name, body in self.images.items():
            with self.subTest(asset=name):
                self.assertIn("prefers-color-scheme:dark", body)
                self.assertNotRegex(body, r"(?i)gradient|<filter|<animate|shadow|blur|turbulence|@keyframes")

    def test_badges_and_alt_text(self):
        for file in ("README.md", "README.ru.md"):
            doc = (ROOT / file).read_text(encoding="utf-8")
            images = re.findall(r'<img src="([^"]+)" [^>]*alt="([^"]+)"', doc)
            self.assertCountEqual([src for src, _ in images], self.images)
            links = re.findall(r'<a href="([^"]+)"><img src="assets/(\w+)\.svg"', doc)
            self.assertCountEqual([key for _, key in links if key != "hero"], render.BADGES)
            for path, _ in links:
                self.assertTrue((ROOT / path).is_file())

    def test_correct_by_deadline(self):
        reference = {"qwen4": [92, 92, 92, 92, 92], "glimmer": [0, 0, 24, 90, 96],
                     "glimmer-fast": [12, 51, 93, 93, 93], "qwen3": [9, 81, 81, 81, 81]}
        guide = (ROOT / "docs/experiments.md").read_text(encoding="utf-8")
        for p, values in render.deadline_data().items():
            counts = [sum(v <= t for v in values) for t in (250, 500, 1000, 2000, 4000)]
            self.assertEqual(counts, reference[p])
            self.assertIn("| " + render.SHORT[p] + " | " + " | ".join(map(str, counts)) + " |", guide)

    def test_miss_map_against_individual_traces(self):
        grouped = render.misses((ROOT / "results/cases.csv").read_text(encoding="utf-8"))
        for profile in render.NAMES:
            bad = [0] * 32
            for line in (ROOT / f"results/{profile}.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                bad[int(r["q"][1:])-1] += r["verdict"] != "pass"
            self.assertEqual(grouped[profile], bad)
        self.assertEqual(grouped["glimmer-fast"][15], 9)
        self.assertEqual(sum(grouped["qwen3"][16:24]), 48)
