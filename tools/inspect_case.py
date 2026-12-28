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


def inspect_case(key, *, both_languages=False):
    fixture = premises if key.startswith("P") else absence
    case = next((c for c in fixture.cases() if c.key == key), None)
    if case is None:
        raise ValueError("choose a published case key")
    title = fixture.question(case)
    subject, field = premises.select(title)
    goal = fixture.expected(case)
    cases = [case]
    if both_languages:
        cases = [premises.Case(case.item, lang, case.wording, case.view) for lang in premises.LANGUAGES]
    languages = {c.key: c.lang.upper() for c in cases}
    lines = []
    for c in cases:
        question = fixture.question(c)
        if premises.select(question) != (subject, field) or fixture.expected(c) != goal:
            raise ValueError("the two languages do not refer to the same selection")
        lines.extend([c.key, question])
    lines.extend([f"Selection    {subject} / {field}", "Expected     " + describe(goal, "")])
    refs = set(goal["refs"])
    scorers = (("P1", score_premises),) if fixture is premises else (("P2", score_absence), ("P3", score_routing))
    for label, scorer in scorers:
        rows = list(score_premises.read(scorer.TRACE))
        lines.append("")
        language = "lang  " if both_languages else ""
        if label == "P3":
            lines.append(f"P3  policy      round   {language}released answer                route")
        else:
            lines.append(f"{label}  context     round   {language}proposed answer                offline review")
        # Validate the archived schedule before aligning independently shuffled questions.
        selected = [(r, g) for r, g in zip(rows, scorer.grade(rows), strict=True) if r["q"] in languages]
        if both_languages:
            selected.sort(key=lambda pair: (pair[0]["mode"], pair[0]["repeat"], pair[0]["q"]))
        for row, result in selected:
            if label == "P3":
                verdict = "Glimmer" if row["calls"] else "direct"
            else:
                verdict = result["verdict"]
            reply = describe(row["output"], "blocked" if label == "P3" else row["form"])
            if row["output"]:
                refs.update(row["output"]["refs"])
            lang = f'{languages[row["q"]]:<6}' if both_languages else ""
            lines.append(f'    {row["mode"]:<12}{row["repeat"]:>3}     {lang}{reply:<30} {verdict}')
    if refs:
        lines.extend(["", "Referenced observations in the base log"])
        for ref in sorted(refs):
            r = premises.RECORDS[ref]
            lines.append(f'{ref}  {r["object"]} / {r["field"]} / {r["value"]}')
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", nargs="?", default=DEFAULT, help="e.g. P14.ru.hint.withdrawn or N34.en.hint.withdrawn")
    parser.add_argument("--both-languages", action="store_true",
                        help="pair English and Russian answers by experiment, context and round")
    args = parser.parse_args()
    print(inspect_case(args.key, both_languages=args.both_languages))


if __name__ == "__main__":
    main()
