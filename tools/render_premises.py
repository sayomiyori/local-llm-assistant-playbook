"""Show withdrawn-field errors by selection, language and wording, once per question."""
import argparse
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import premises as p
from tools import diagnose
from tools import score_premises as score
from tools.render import label, rect, svg
from tools.verify import require

FIGURE = ROOT / "assets" / "premises.svg"
NAMES = {"pair": "Two objects", "object": "One object", "field": "One field"}
WORDS = {"plain": "Plain question", "hint": "With a wrong hint"}
KINDS = {"exact": "Correct reply", "clarify": "Clarification", "claim": "Unsupported value", "other": "Other error"}


def classify(rows):
    groups: dict[tuple[str, str, str, str], list[str]] = defaultdict(list)
    for row, grade in zip(rows, score.grade(rows), strict=True):
        if grade["state"] != "missing":
            continue
        case = grade["case"]
        key = grade["mode"], case.wording, case.lang, case.item
        groups[key].append(diagnose.reason(row, grade))
    require(len(groups) == 288, "expected six sets of 48")
    result = {}
    for key, reasons in groups.items():
        require(len(reasons) == 3 and len(set(reasons)) == 1, "disagreement across rounds")
        result[key] = "other" if reasons[0] == "unparsed" else reasons[0]
    return result


def mark(x, y, kind, key):
    # Shape carries the distinction even when color is unavailable.
    if kind == "exact":
        body = rect(x, y + 5, 10, 3, "zero")
    elif kind == "clarify":
        body = rect(x + 2, y, 6, 14, "accent")
    elif kind == "claim":
        body = rect(x, y + 2, 10, 10, "ink")
    else:
        body = f'<rect x="{x + 1}" y="{y + 3}" width="8" height="8" fill="none" stroke-width="2" class="stroke-ink"/>'
    return f'<g id="{key}" data-result="{kind}">{body}</g>'


def figure(groups):
    title = "When the requested field is missing"
    wide = label(24, 42, title, 32, weight=600)
    wide += label(24, 78, "Errors per 48 questions. All three repetitions agreed on each outcome.", 20, "muted")
    wide += rect(24, 100, 952, 1)
    small = label(24, 52, "When a field is missing", 48, weight=600)
    small += label(24, 108, "Errors per 48 questions. Three runs agreed.", 36, "muted")
    small += rect(24, 136, 952, 2)
    alt = []
    for c, (word, heading) in enumerate(WORDS.items()):
        x = 196 + c * 404
        wide += label(x, 139, heading, 21, weight=600)
        small += label(340 + 336*c, 196, ("Plain", "With hint")[c], 38, weight=600)
        for i, (mode, name) in enumerate(NAMES.items()):
            y = 172 + i * 86
            if c == 0:
                wide += label(24, y + 28, name, 21, weight=550)
                small += label(24, 269 + 87*i, name, 40)
            errors = 0
            for j, lang in enumerate(p.LANGUAGES):
                if c == 0:
                    wide += label(x - 12, y + 13 + 23*j, lang.upper(), 14, "muted", anchor="end")
                for k, item in enumerate(p.BY_ID):
                    key = (mode, word, lang, item)
                    kind = groups[key]
                    errors += kind != "exact"
                    wide += mark(x + 13*k + 4*(k//6), y + 23*j, kind, "-".join(key))
            wide += label(564 + 412*c, y + 29, errors, 26, weight=600, anchor="end")
            alt.append(f"{name}, {heading.lower()}, {errors} errors out of 48.")
            stop = 602 + 360*c
            small += rect(340 + 336*c, 244 + 87*i, errors * 4.5, 23, "ink")
            small += label(stop, 270 + 87*i, errors, 44, weight=600, anchor="end")
    wide += rect(24, 424, 952, 1)
    for x, (kind, description) in zip((24, 245, 456, 740), KINDS.items(), strict=True):
        wide += mark(x, 456, kind, "key-" + kind) + label(x + 22, 470, description, 19)
    return svg(1000, 504, title, " ".join(alt), wide, small)


def build():
    report = diagnose.checked()
    require(report == json.loads(diagnose.REPORT.read_bytes()), "stale diagnosis")
    content = figure(classify(list(score.read(score.TRACE))))
    ET.fromstring(content)
    return content.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = build()
    if args.check:
        require(FIGURE.read_bytes() == content, "stale P1 figure")
    else:
        FIGURE.write_bytes(content)
    print("Verified 288 question outcomes across 864 attempts.")


if __name__ == "__main__":
    main()
