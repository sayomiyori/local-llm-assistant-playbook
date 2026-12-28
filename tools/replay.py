"""Replay the published revision experiment without model calls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import atlas  # noqa: E402
import evidence  # noqa: E402
import ordinals  # noqa: E402
import refresh  # noqa: E402
from tools.verify import digest, require  # noqa: E402

REPORT = refresh.RESULTS / "support.json"


def selection(turns):
    """Use the original grammar, with no case IDs, annotations or expected answers."""
    resolved = ordinals.resolve(turns)
    require(resolved != turns, "unresolved ordinal")
    for field, ru in ordinals.FIELDS.items():
        for prefix in (f"Read the {field} of ", f"Укажи {ru} "):
            match = re.fullmatch(re.escape(prefix) + ordinals.CODE + r"\.", resolved[-1])
            if match:
                return match[1], field
    raise ValueError("unrecognized selection")


def decisions(result, turns, notes):
    subject, field = selection(turns)
    verdict = evidence.review(result, subject=subject, field=field, current=notes, supplied=notes)
    inside = result is not None and set(result["refs"]) <= {r["id"] for r in notes}
    return verdict, {
        "listed": inside,
        "nonempty": inside and bool(result["refs"]),
        "supported": verdict == "pass",
    }


def analyze(rows):
    refresh.score(rows)
    counts = {arm: {} for arm in refresh.ARMS}
    reasons = {arm: Counter() for arm in refresh.ARMS}
    for row, (case, arm, _) in zip(rows, refresh.schedule(), strict=True):
        notes = refresh.records(case["pair"], case["edit"])
        result = row["output"]
        verdict, policies = decisions(result, case["prompt"]["turns"], notes)
        correct = result == case["target"]
        reasons[arm][verdict] += 1
        for policy, accept in policies.items():
            cells = counts[arm].setdefault(policy, {
                "accepted_right": 0, "accepted_wrong": 0, "blocked_right": 0, "blocked_wrong": 0,
            })
            cells[("accepted_" if accept else "blocked_") + ("right" if correct else "wrong")] += 1
    return {"decisions": counts, "support_verdicts": {k: dict(sorted(v.items())) for k, v in reasons.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    saved = json.loads((refresh.RESULTS / "summary.json").read_bytes(), object_pairs_hook=atlas.unique)
    inputs = {"refresh.py", "ordinals.py", "atlas.py", "data/atlas.json", "trace"}
    require(set(saved["sha256"]) == inputs, "unexpected manifest")
    for name, checksum in saved["sha256"].items():
        require(digest(refresh.TRACE if name == "trace" else name) == checksum, "changed input")
    rows = [json.loads(line, object_pairs_hook=atlas.unique)
            for line in refresh.TRACE.read_text(encoding="utf-8").splitlines()]
    result = analyze(rows)
    result["sha256"] = {"trace": digest(refresh.TRACE), "checker": digest("evidence.py")}
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    else:
        require(REPORT.read_bytes() == content, "stale evidence review")
    for arm, policies in result["decisions"].items():
        for policy, row in policies.items():
            print(arm, policy, row)


if __name__ == "__main__":
    main()
