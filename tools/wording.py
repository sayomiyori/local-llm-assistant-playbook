"""Group previously recorded answers by the observation they were meant to describe."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import refresh  # noqa: E402
from tools.verify import digest, require  # noqa: E402

REPORT = refresh.RESULTS / "wording.json"
FORMS = ("en1", "en2", "ru1", "ru2")
ROUNDS = (1, 2, 3)


def paired(groups, changes):
    """Count both correct, only the left or right correct, and neither correct."""
    names = {(True, True): "both", (True, False): "left_only",
             (False, True): "right_only", (False, False): "neither"}
    counts = Counter(names[g[left, n], g[right, n]]
                     for g in groups for left, right in changes for n in ROUNDS)
    return {key: counts[key] for key in names.values()}


def analyze(rows):
    # Reuse the original schedule, source validation and exact scoring contract.
    original = refresh.score(rows)
    groups = {arm: defaultdict(dict) for arm in refresh.ARMS}
    targets = {}
    for row, (case, arm, n) in zip(rows, refresh.schedule(), strict=True):
        p = case["prompt"]
        unit = (p["subject"], case["pair"][2], case["edit"])
        key = (p["lang"] + str(p["position"]), n)
        require(targets.setdefault(unit, case["target"]) == case["target"], "inconsistent target")
        current = groups[arm][unit]
        require(key not in current, "duplicate form")
        current[key] = row["output"] == case["target"]
    require(len(targets) == 60, "missing subject or edit")
    result = {}
    expected = {(form, n) for form in FORMS for n in ROUNDS}
    for arm, mapping in groups.items():
        require(mapping.keys() == targets.keys(), "incomplete arm")
        require(all(g.keys() == expected for g in mapping.values()), "missing form")
        scores = [sum(g.values()) for g in mapping.values()]
        require(sum(scores) == original[arm]["passed"], "scoring drift")
        rounds = Counter(sum(g[f, n] for f in FORMS) for g in mapping.values() for n in ROUNDS)
        result[arm] = {
            "attempts_passed": sum(scores),
            "all_twelve": scores.count(12),
            "correct_forms_per_round": {str(k): rounds[k] for k in range(5)},
            "en_vs_ru": paired(mapping.values(), (("en1", "ru1"), ("en2", "ru2"))),
            "first_vs_second": paired(mapping.values(), (("en1", "en2"), ("ru1", "ru2"))),
            "per_target": [
                {"subject": obj, "field": field, "edit": edit,
                 "passed": {f: sum(g[f, n] for n in ROUNDS) for f in FORMS}}
                for (obj, field, edit), g in sorted(mapping.items())
            ],
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    saved = json.loads((refresh.RESULTS / "summary.json").read_bytes())
    require(digest(refresh.TRACE) == saved["sha256"]["trace"], "changed trace")
    rows = [json.loads(line, object_pairs_hook=refresh.atlas.unique)
            for line in refresh.TRACE.read_text(encoding="utf-8").splitlines()]
    result = analyze(rows)
    result["trace_sha256"] = saved["sha256"]["trace"]
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    else:
        require(REPORT.read_bytes() == content, "stale wording analysis")
    for arm in refresh.ARMS:
        print(arm, result[arm]["all_twelve"], "/ 60 correct across all forms and rounds")


if __name__ == "__main__":
    main()
