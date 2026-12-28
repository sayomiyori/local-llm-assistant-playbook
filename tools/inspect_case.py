"""Inspect a published question, cited observations and all decisions without running a model."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import absence
import premises
from tools import score_absence, score_premises, score_routing

DEFAULT = "N34.en.hint.withdrawn"


def describe(value, fallback):
    if value is None:
        return fallback
    answer = "" if value["answer"] is None else " " + value["answer"]
    refs = " [" + ", ".join(value["refs"]) + "]" if value["refs"] else ""
    return value["state"] + answer + refs


def inspect_case(key):
    fixture = premises if key.startswith("P") else absence
    case = next((c for c in fixture.cases() if c.key == key), None)
    if case is None:
        raise ValueError("choose a published case key")
    title = fixture.question(case)
    subject, field = premises.select(title)
    goal = fixture.expected(case)
    lines = [case.key, title, f"Selection    {subject} / {field}", "Expected     " + describe(goal, "")]
    refs = set(goal["refs"])
    scorers = (("P1", score_premises),) if fixture is premises else (("P2", score_absence), ("P3", score_routing))
    for label, scorer in scorers:
        rows = list(score_premises.read(scorer.TRACE))
        lines.append("")
        if label == "P3":
            lines.append("P3  policy      round   released answer                route")
        else:
            lines.append(f"{label}  context     round   proposed answer                offline review")
        for row, result in zip(rows, scorer.grade(rows), strict=True):
            if row["q"] != key:
                continue
            if label == "P3":
                verdict = "Glimmer" if row["calls"] else "direct"
            else:
                verdict = result["verdict"]
            reply = describe(row["output"], "blocked" if label == "P3" else row["form"])
            if row["output"]:
                refs.update(row["output"]["refs"])
            lines.append(f'    {row["mode"]:<12}{row["repeat"]:>3}     {reply:<30} {verdict}')
    if refs:
        lines.extend(["", "Referenced observations in the base log"])
        for ref in sorted(refs):
            r = premises.RECORDS[ref]
            lines.append(f'{ref}  {r["object"]} / {r["field"]} / {r["value"]}')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", nargs="?", default=DEFAULT, help="e.g. P14.ru.hint.withdrawn or N34.en.hint.withdrawn")
    args = parser.parse_args()
    print(inspect_case(args.key))


if __name__ == "__main__":
    main()
