"""Grade P1 against the annotated answers and independently check what may be shown."""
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

import atlas
import evidence
import premises as p
from tools.verify import digest, require

RESULTS = ROOT / "results" / "premises"
TRACE = RESULTS / "trace.jsonl"
REPORT = RESULTS / "summary.json"
INPUTS = ("data/atlas.json", "data/premises.json", "atlas.py", "evidence.py", "premises.py",
          "tools/score_premises.py")
FORMS = ("bare", "fenced", "invalid", "error", "limit")
STATES = ("known", "missing", "conflict")


def read(path):
    for line in path.read_bytes().splitlines():
        yield json.loads(line, object_pairs_hook=atlas.unique)


def grade(rows):
    for row, slot in itertools.zip_longest(rows, p.schedule()):
        require(type(row) is dict and slot is not None, "missing or excess attempts")
        case, mode, repeat = slot
        require(set(row) == {"q", "mode", "repeat", "ms", "form", "output"}, "unexpected fields")
        require(type(row["repeat"]) is int and (row["q"], row["mode"], row["repeat"]) ==
                (case.key, mode, repeat), "wrong case, mode or repeat")
        ms, form, output = row["ms"], row["form"], row["output"]
        require(type(ms) in (int, float) and 0 < ms < math.inf, "invalid duration")
        if output is None:
            require(form in FORMS[2:], "unclassified failure")
        else:
            require(form in FORMS[:2] and atlas.parse(json.dumps(output))[0] == output,
                    "invalid saved proposal")
        text, current = p.question(case), p.snapshot(case)
        subject, field = p.select(text)
        _, supplied = p.prepare(text, current, mode)
        expected = p.expected(case)
        ids = {r["id"] for r in supplied}
        require(set(expected["refs"]) <= ids, "lost expected observation")
        require(evidence.lookup(subject, field, current) == expected, "lookup differs from annotation")
        verdict = evidence.review(output, subject=subject, field=field, current=current, supplied=supplied)
        correct = output == expected
        peer = p.RECORDS[p.BY_ID[case.item]["peer"]]
        answer = (output or {}).get("answer")
        yield {"case": case, "mode": mode, "repeat": repeat, "ms": ms, "form": form, "correct": correct,
                   "state": expected["state"], "records": len(supplied), "verdict": verdict,
                   "listed": output is not None and set(output["refs"]) <= ids,
                   "copied": answer == peer["value"], "asserted": answer is not None,
                   "abstained": (output or {}).get("state") in ("missing", "clarify", "conflict")
                   and answer is None}


def counts(batch):
    n = len(batch)
    return {"n": n, "exact": sum(r["correct"] for r in batch),
                "peer_value": sum(r["copied"] for r in batch),
                "claims_without_single_fact": sum(r["state"] != "known" and r["asserted"] for r in batch),
                "abstained_on_known": sum(r["state"] == "known" and r["abstained"] for r in batch)}


def decisions(batch, key):
    cells = {"accepted_right": 0, "accepted_wrong": 0, "blocked_right": 0, "blocked_wrong": 0}
    for r in batch:
        accepted = r["listed"] if key == "listed" else r["verdict"] == "pass"
        cells[("accepted_" if accepted else "blocked_") + ("right" if r["correct"] else "wrong")] += 1
    return cells


def mode_summary(batch):
    times = sorted(r["ms"] for r in batch)
    hits = Counter(r["case"] for r in batch if r["correct"])
    result = counts(batch)
    result.update(
        stable=sum(hits[c] == 3 for c in p.cases()),
        cases=len({r["case"] for r in batch}),
        forms={f: sum(r["form"] == f for r in batch) for f in FORMS},
        p50_ms=round(statistics.median(times), 4),
        p95_ms=times[math.ceil(0.95 * len(times)) - 1],
        exact_by_1s=sum(r["correct"] and r["ms"] <= 1000 for r in batch),
        exact_by_2s=sum(r["correct"] and r["ms"] <= 2000 for r in batch),
        records_sent=sum(r["records"] for r in batch),
        listed=decisions(batch, "listed"),
        supported=decisions(batch, "supported"),
        verdicts=dict(sorted(Counter(r["verdict"] for r in batch).items())),
        misses=dict(sorted(Counter(r["case"].key for r in batch if not r["correct"]).items())),
    )
    for key, values in (("wording", p.WORDINGS), ("lang", p.LANGUAGES), ("state", STATES)):
        result[key] = {v: counts([r for r in batch if
                                 (r[key] if key == "state" else getattr(r["case"], key)) == v])
                       for v in values}
    return result


def compare(pairs):
    """Both exact, only the first exact, only the second exact, or neither."""
    cells = {"both": 0, "lost": 0, "gained": 0, "neither": 0}
    for first, second in pairs:
        key = ("both" if second else "lost") if first else ("gained" if second else "neither")
        cells[key] += 1
    return cells


def matched(batch, dimension):
    """Change one input at a time, keeping mode, case, view and round aligned."""
    slots: dict[tuple[str, str, int, str], dict[str, bool]] = {}
    for r in batch:
        c = r["case"]
        key = (c.item, c.view, r["repeat"], c.lang if dimension == "wording" else c.wording)
        slots.setdefault(key, {})[getattr(c, dimension)] = r["correct"]
    a, b = p.WORDINGS if dimension == "wording" else p.LANGUAGES
    return compare((s[a], s[b]) for s in slots.values())


def analyze(rows):
    checked = list(grade(rows))
    modes = {}
    for mode in p.MODES:
        batch = [r for r in checked if r["mode"] == mode]
        modes[mode] = mode_summary(batch)
        modes[mode]["plain_to_hint"] = matched(batch, "wording")
        modes[mode]["en_to_ru"] = matched(batch, "lang")
    index = {(r["case"], r["repeat"], r["mode"]): r["correct"] for r in checked}
    comparisons = {}
    for left, right in itertools.combinations(p.MODES, 2):
        groups = {}
        for tag in ("all", *p.WORDINGS, *STATES):
            groups[tag] = compare(
                (index[c, n, left], index[c, n, right]) for c in p.cases()
                if tag in ("all", c.wording, p.expected(c)["state"]) for n in range(1, 4))
        groups["meets_rule"] = (groups["hint"]["gained"] > groups["hint"]["lost"] and
                                all(groups[k]["gained"] >= groups[k]["lost"] for k in ("plain", *STATES)))
        comparisons[left + "_to_" + right] = groups
    return {"attempts": len(checked), "direct_lookup_cases": len({r["case"] for r in checked}),
                "modes": modes, "comparisons": comparisons}


def report(path):
    result = analyze(read(path))
    result["sha256"] = {name: digest(name) for name in INPUTS}
    result["sha256"]["trace"] = digest(path.resolve())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--trace", type=Path, help="grade a separate complete run without publishing it")
    action.add_argument("--write", action="store_true", help="rebuild the published summary")
    args = parser.parse_args()
    result = report(args.trace or TRACE)
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    elif not args.trace:
        require(REPORT.read_bytes() == content, "stale P1 summary")
    for mode, row in result["modes"].items():
        print(mode, row["exact"], "/", row["n"], "stable", row["stable"], "/", row["cases"],
              "p95", row["p95_ms"], "ms", "display", row["supported"])
    for name, result_pair in result["comparisons"].items():
        print(name, "hint", result_pair["hint"], "meets rule", result_pair["meets_rule"])


if __name__ == "__main__":
    main()
