"""Check whether values returned on an empty P2 field match the user's hint."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import absence
import premises
from tools import score_absence as score
from tools import score_premises as shared
from tools.verify import require

REPORT = score.RESULTS / "hints.json"


def analyze(rows):
    groups: dict[str, dict[str, int]] = {}
    seen = set()
    for row, result in zip(rows, score.grade(rows), strict=True):
        if not result["empty"]:
            continue
        case = result["case"]
        key = ".".join((result["mode"], case.lang, case.wording))
        group = groups.setdefault(key, {"n": 0, "missing": 0, "clarify": 0, "value": 0,
                                        "other": 0, "unparsed": 0, "hint_value": 0, "hint_value_and_id": 0})
        group["n"] += 1
        output = row["output"]
        if result["correct"]:
            group["missing"] += 1
        elif output is None:
            group["unparsed"] += 1
        elif result["clarify"]:
            group["clarify"] += 1
        elif not result["assertion"]:
            group["other"] += 1
        else:
            group["value"] += 1
            if case.wording == "hint":
                ids = re.findall(r"\bN\d{2}\b", absence.question(case))
                require(len(ids) == 1, "ambiguous hint")
                ref = ids[0]
                if premises.RECORDS[ref]["value"] == output["answer"]:
                    group["hint_value"] += 1
                    group["hint_value_and_id"] += int(output["refs"] == [ref])
                    seen.add((case.item, case.lang))
    return {"withdrawn": dict(sorted(groups.items())), "unique_selections_and_languages_with_copy": len(seen)}


def checked():
    original = score.report(score.TRACE)
    require(original == json.loads(score.REPORT.read_bytes()), "stale P2 scores")
    result = analyze(list(shared.read(score.TRACE)))
    for mode, stats in original["modes"].items():
        totals = [v for k, v in result["withdrawn"].items() if k.startswith(mode + ".")]
        require(sum(x["value"] for x in totals) == stats["value_when_empty"], "claim counts differ")
    return {**result, "trace_sha256": original["sha256"]["trace"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = checked()
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    else:
        require(REPORT.read_bytes() == content, "stale hint analysis")
    for key, group in result["withdrawn"].items():
        print(key, "exact", group["missing"], "claims", group["value"],
              "same value", group["hint_value"], "same value and ID", group["hint_value_and_id"])


if __name__ == "__main__":
    main()
