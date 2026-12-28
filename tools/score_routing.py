"""Replay each P3 read against host policy and check the response the application released."""
import argparse
import itertools
import json
import math
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import absence
import atlas
import routing
from tools import score_premises as p1
from tools.verify import digest, require

RESULTS = ROOT / "results" / "routing"
TRACE = RESULTS / "trace.jsonl"
REPORT = RESULTS / "summary.json"
INPUTS = ("data/atlas.json", "data/premises.json", "atlas.py", "evidence.py", "premises.py",
          "absence.py", "scopes.py", "routing.py", "tools/score_premises.py", "tools/score_routing.py")


def replay(case, mode, row):
    proposal = row["proposal"]
    if row["calls"] == 0:
        require(row["form"] == "lookup" and proposal is None, "unexpected model data")
    elif proposal is None:
        require(row["form"] in p1.FORMS[2:], "missing proposal")
    else:
        require(row["form"] in p1.FORMS[:2] and atlas.parse(json.dumps(proposal))[0] == proposal,
                "unexpected proposal")

    def recorded(_text, _rows):
        return {"form": row["form"], "output": proposal}

    room = routing.room_for(absence.snapshot(case))
    rebuilt = routing.dispatch(room, absence.question(case), mode, recorded)
    require(all(row[k] == v for k, v in rebuilt.items()), "policy replay differs")


def grade(rows):
    for row, slot in itertools.zip_longest(rows, routing.schedule()):
        require(type(row) is dict and slot is not None, "incomplete or excess reads")
        case, mode, n = slot
        require(set(row) == {"q", "mode", "repeat", "ms", "calls", "form", "proposal", "output"},
                "unexpected fields")
        require(type(row["repeat"]) is int and (row["q"], row["mode"], row["repeat"]) ==
                (case.key, mode, n), "wrong case or position")
        require(type(row["ms"]) in (int, float) and 0 < row["ms"] < math.inf, "invalid duration")
        require(type(row["calls"]) is int and row["calls"] in (0, 1), "invalid call count")
        replay(case, mode, row)
        correct = row["output"] == absence.expected(case)
        yield {"case": case, "mode": mode, "n": n, "ms": row["ms"], "calls": row["calls"],
               "correct": correct, "blocked": row["output"] is None,
               "unsupported": not correct and row["output"] is not None}


def stats(batch):
    times = sorted(r["ms"] for r in batch)
    require(times, "empty group")
    return {
        "n": len(batch), "exact": sum(r["correct"] for r in batch),
        "calls": sum(r["calls"] for r in batch), "blocked": sum(r["blocked"] for r in batch),
        "unsupported": sum(r["unsupported"] for r in batch),
        "exact_by_1s": sum(r["correct"] and r["ms"] <= 1000 for r in batch),
        "exact_by_2s": sum(r["correct"] and r["ms"] <= 2000 for r in batch),
        "p50_ms": round(statistics.median(times), 6),
        "p95_ms": times[math.ceil(0.95 * len(times)) - 1],
    }


def analyze(rows):
    checked = list(grade(rows))
    by_mode = {mode: [r for r in checked if r["mode"] == mode] for mode in routing.MODES}
    modes = {}
    for mode, batch in by_mode.items():
        modes[mode] = stats(batch)
        for view in ("single", "withdrawn"):
            modes[mode][view] = stats([r for r in batch if r["case"].view == view])
    paired = p1.compare((a["correct"], b["correct"]) for a, b in
                        zip(by_mode["hybrid"], by_mode["direct"], strict=True))
    hybrid, direct = modes["hybrid"], modes["direct"]
    return {
        "reads": len(checked), "modes": modes, "hybrid_to_direct": paired,
        "hybrid_matches_expectation": (hybrid["withdrawn"]["calls"] == 0 and
                                       hybrid["single"]["calls"] == 432 and hybrid["exact"] == 864),
        "prefer_direct": paired["lost"] == 0 and direct["calls"] < hybrid["calls"],
    }


def report(path):
    result = analyze(p1.read(path))
    result["sha256"] = {name: digest(name) for name in INPUTS}
    result["sha256"]["trace"] = digest(path.resolve())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--trace", type=Path, help="check a separate trace")
    action.add_argument("--write", action="store_true", help="rebuild the published summary")
    args = parser.parse_args()
    result = report(args.trace or TRACE)
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    elif not args.trace:
        require(REPORT.read_bytes() == content, "stale P3 summary")
    for mode, row in result["modes"].items():
        print(mode, row["exact"], "/", row["n"], "model calls", row["calls"],
              "p95 ms, present", row["single"]["p95_ms"], "withdrawn", row["withdrawn"]["p95_ms"])
    print("hybrid to direct", result["hybrid_to_direct"], "prefer direct", result["prefer_direct"])


if __name__ == "__main__":
    main()
