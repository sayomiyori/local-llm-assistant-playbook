"""After P1, distinguish unnecessary clarification from a claim with no supporting row."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import premises as p  # noqa: E402
from tools import score_premises as score  # noqa: E402
from tools.verify import require  # noqa: E402

REPORT = score.RESULTS / "errors.json"
CATEGORIES = ("exact", "clarify", "claim", "other", "unparsed")


def reason(row, graded):
    if graded["correct"]:
        return "exact"
    value = row["output"]
    if value is None:
        return "unparsed"
    if value["answer"] is not None:
        return "claim"
    if value["state"] == "clarify" and not value["refs"]:
        return "clarify"
    return "other"


def diagnose(rows):
    groups: dict[tuple[str, str], Counter[str]] = {
        (mode, wording): Counter() for mode in p.MODES for wording in p.WORDINGS
    }
    other_misses: Counter[str] = Counter()
    for row, graded in zip(rows, score.grade(rows), strict=True):
        if graded["state"] == "missing":
            groups[graded["mode"], graded["case"].wording][reason(row, graded)] += 1
        elif not graded["correct"]:
            other_misses[graded["mode"]] += 1
    result = {}
    for mode in p.MODES:
        breakdown = {w: {key: groups[mode, w][key] for key in CATEGORIES} for w in p.WORDINGS}
        result[mode] = {"withdrawn": breakdown, "errors_on_present_rows": other_misses[mode]}
    return result


def checked():
    original = score.report(score.TRACE)
    require(score.REPORT.read_bytes() == (json.dumps(original, indent=2) + "\n").encode(),
            "P1 summary differs")
    result = diagnose(list(score.read(score.TRACE)))
    for mode, data in result.items():
        total = original["modes"][mode]
        breakdown = data["withdrawn"]
        misses = sum(n for group in breakdown.values() for k, n in group.items() if k != "exact")
        require(misses + data["errors_on_present_rows"] == total["n"] - total["exact"],
                "diagnosis does not reconcile")
    return {"withdrawal_analysis": result, "trace_sha256": original["sha256"]["trace"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = checked()
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    else:
        require(REPORT.read_bytes() == content, "stale diagnosis")
    for mode, data in result["withdrawal_analysis"].items():
        print(mode, data)


if __name__ == "__main__":
    main()
