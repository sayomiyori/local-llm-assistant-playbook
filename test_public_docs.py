"""Check local Markdown links and the plain-text index without contacting remote hosts."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAIN = "https://github.com/sayomiyori/local-llm-assistant-playbook/blob/main/"


def headings(text):
    # The linked headings here are plain words, spaces, commas and question marks.
    titles = re.findall(r"^#{1,6} (.+)$", text, re.MULTILINE)
    return {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in titles}


class DocumentationTests(unittest.TestCase):
    def test_links_and_plain_heading_fragments(self):
        for doc in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md"), ROOT / "llms.txt"]:
            text = doc.read_text(encoding="utf-8")
            links = re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r'(?:href|src)="([^"]+)"', text)
            for link in links:
                if link.startswith(MAIN):
                    path = ROOT / link.removeprefix(MAIN)
                elif link.startswith(("https://", "http://")):
                    continue
                else:
                    path = doc.parent / link
                target, _, fragment = str(path).partition("#")
                with self.subTest(doc=doc.name, link=link):
                    local = Path(target).resolve()
                    self.assertTrue(local.is_relative_to(ROOT) and local.is_file(), link)
                    # A link can resolve on a case-insensitive machine and still fail elsewhere.
                    parent = ROOT
                    for piece in Path(target).parts[len(ROOT.parts):]:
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
