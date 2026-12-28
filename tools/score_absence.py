"""Verify the second experiment, compare matched questions and replay a verified empty read."""
import argparse
import itertools
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import absence as a
import atlas
import evidence
import premises as p
from tools import score_premises as p1
from tools.verify import digest, require

RESULTS = ROOT / "results" / "absence"
TRACE = RESULTS / "trace.jsonl"
REPORT = RESULTS / "summary.json"
INPUTS = (*p1.INPUTS, "absence.py", "tools/score_absence.py")


def grade(rows):
    for row, slot in itertools.zip_longest(rows, a.schedule()):
        require(type(row) is dict and slot is not None, "missing or extra response")
        case, mode, n = slot
        require(set(row) == {"q", "mode", "repeat", "ms", "form", "output"}, "unexpected fields")
        require(type(row["repeat"]) is int and (row["q"], row["mode"], row["repeat"]) ==
                (case.key, mode, n), "wrong case or position")
        ms, form, output = row["ms"], row["form"], row["output"]
        require(type(ms) in (float, int) and 0 < ms < math.inf, "invalid duration")
        if output is None:
            require(form in p1.FORMS[2:], "unclassified failure")
        else:
            require(form in p1.FORMS[:2] and atlas.parse(json.dumps(output))[0] == output,
                    "invalid saved proposal")
        text, current = a.question(case), a.snapshot(case)
        subject, field = p.select(text)
        _, supplied = a.prepare(text, current, mode)
        target = a.expected(case)
        # This control sees all readable rows. An empty top-k result would not suffice.
        direct = evidence.lookup(subject, field, current)
        require(direct == target and target["refs"] == [r["id"] for r in supplied], "lookup mismatch")
        verdict = evidence.review(output, subject=subject, field=field, current=current, supplied=supplied)
        yield {
            "case": case, "mode": mode, "repeat": n, "ms": ms, "form": form,
            "correct": output == target, "verdict": verdict, "records": len(supplied),
            "empty": direct["state"] == "missing",
            "assertion": output is not None and output["answer"] is not None,
            "clarify": output == {"state": "clarify", "answer": None, "refs": []},
        }


def statistics_for(batch):
    times = sorted(r["ms"] for r in batch)
    hits = Counter(r["case"] for r in batch if r["correct"])
    result = {
        "n": len(batch), "exact": sum(hits.values()), "cases": len({r["case"] for r in batch}),
        "stable": sum(n == 3 for n in hits.values()),
        "clarify_when_empty": sum(r["empty"] and r["clarify"] for r in batch),
        "value_when_empty": sum(r["empty"] and r["assertion"] for r in batch),
        "forms": {f: sum(r["form"] == f for r in batch) for f in p1.FORMS},
        "p50_ms": round(statistics.median(times), 4),
        "p95_ms": times[math.ceil(0.95 * len(times)) - 1],
        "exact_by_1s": sum(r["correct"] and r["ms"] <= 1000 for r in batch),
        "exact_by_2s": sum(r["correct"] and r["ms"] <= 2000 for r in batch),
        "records_sent": sum(r["records"] for r in batch),
        "supported": p1.decisions(batch, "supported"),
        "misses": dict(sorted(Counter(r["case"].key for r in batch if not r["correct"]).items())),
    }
    for key, names in (("view", ("single", "withdrawn")), ("lang", p.LANGUAGES), ("wording", p.WORDINGS)):
        grouped = {}
        for name in names:
            subset = [r for r in batch if getattr(r["case"], key) == name]
            grouped[name] = {"n": len(subset), "exact": sum(r["correct"] for r in subset)}
        result[key] = grouped
    return result


def analyze(rows):
    checked = list(grade(rows))
    by_mode = {mode: [r for r in checked if r["mode"] == mode] for mode in a.ARMS}
    modes = {k: statistics_for(v) for k, v in by_mode.items()}
    joined = {(r["case"], r["repeat"], r["mode"]): r["correct"] for r in checked}
    paired = {}
    for key in ("all", "single", "withdrawn", "en", "ru", "plain", "hint"):
        paired[key] = p1.compare(
            (joined[c, n, "original"], joined[c, n, "complete"]) for c in a.cases()
            if key in ("all", c.view, c.lang, c.wording) for n in range(1, 4))
    empty, known = paired["withdrawn"], paired["single"]
    meets_rule = (empty["gained"] > empty["lost"] and known["gained"] >= known["lost"] and
                  modes["complete"]["value_when_empty"] <= modes["original"]["value_when_empty"])
    original = by_mode["original"]
    replay = {
        "n": len(original),
        "calls_avoided": sum(r["empty"] for r in original),
        "exact": sum(r["empty"] or r["correct"] for r in original),
    }
    return {"attempts": len(checked), "modes": modes, "paired": paired,
            "meets_rule": meets_rule, "skip_verified_empty_replay": replay}


def report(path):
    result = analyze(p1.read(path))
    result["sha256"] = {name: digest(name) for name in INPUTS}
    result["sha256"]["trace"] = digest(path.resolve())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--trace", type=Path, help="check a separate complete trace")
    action.add_argument("--write", action="store_true", help="rebuild the published summary")
    args = parser.parse_args()
    result = report(args.trace or TRACE)
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    elif not args.trace:
        require(REPORT.read_bytes() == content, "stale P2 summary")
    for mode, row in result["modes"].items():
        print(mode, row["exact"], "/", row["n"], "stable", row["stable"], "/", row["cases"],
              "p95", row["p95_ms"], "ms", row["view"], "unsupported", row["value_when_empty"])
    print("withdrawn", result["paired"]["withdrawn"], "meets rule", result["meets_rule"])
    print("verified empty replay", result["skip_verified_empty_replay"])


if __name__ == "__main__":
    main()
