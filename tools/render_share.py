"""Plot three aligned retrieval scopes for the repository link preview."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

from tools import score_premises as score
from tools.render import label, rect, svg, wordmark
from tools.render_premises import NAMES
from tools.verify import require

FILE = ROOT / "assets" / "share.svg"


def figure():
    rows = list(score.grade(score.read(ROOT / "results" / "premises" / "trace.jsonl")))
    keys = sorted({(r["case"].key, r["repeat"]) for r in rows})
    require(len(keys) == 624, "expected 208 questions in three rounds")
    body = label(62, 70, "Local LLM Assistant Playbook", 31, "ink", 650)
    body += '<g transform="translate(974 31) scale(.30)">' + wordmark() + '</g>\n'
    body += rect(64, 102, 1152, 2)
    body += label(59, 194, "How much context helps?", 80, "ink", 700)
    body += label(62, 261, "Glimmer answered 208 questions three times per setting on one RTX 3090.", 31, "muted")
    alt = []
    for column, (mode, name) in enumerate(NAMES.items()):
        results = {(r["case"].key, r["repeat"]): r["correct"] for r in rows if r["mode"] == mode}
        require(results.keys() == set(keys), "unpaired results")
        total = sum(results.values())
        alt.append(f"{name} {total}/624")
        x = 64 + column * 402
        body += label(x - 1, 333, name, 32, "ink", 600)
        body += label(x + 347, 333, f"{total}/624", 32, "accent", 650, "end")
        # Every adjacent triplet represents the same question in each panel.
        marks: dict[bool, list[str]] = {True: [], False: []}
        for index, key in enumerate(keys):
            y, i = divmod(index, 39)
            left, top = x + 8 * i + 3 * (i // 3), 365 + 10 * y
            hit = results[key]
            marks[hit].append(f"M{left} {top}h6v7h-6Z" if hit else f"M{left+2} {top+2}h2v3h-2Z")
        body += f'<g id="{mode}">\n'
        for good, color in ((True, "accent"), (False, "muted")):
            body += f'<path class="{color}" d="{"".join(marks[good])}"/>\n'
        body += '</g>\n'
    body += rect(64, 561, 1152, 2)
    body += rect(64, 592, 17, 18, "accent") + label(94, 610, "Exact answer", 25)
    body += rect(302, 598, 6, 6, "muted") + label(325, 610, "Miss", 25)
    body += label(1216, 610, "Same prompts in English and Russian", 25, "muted", anchor="end")
    return svg(1280, 640, "How much context helps? Local LLM Assistant Playbook",
               "Exact answers by Glimmer on the fictional astronomy log. " + ". ".join(alt) + ".", body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = figure().encode("utf-8")
    if args.check:
        require(FILE.read_bytes() == data, "regenerate share.svg")
    else:
        FILE.write_bytes(data)
