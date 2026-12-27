"""Paired Glimmer experiment for two-object references in a fictional log."""
import argparse
import collections
import http.client
import itertools
import json
import math
from pathlib import Path
import random
import re
import statistics
import time

import atlas
from tools.verify import digest, require

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "results/ordinals"
TRACE = DATA / "trace.jsonl"
FIELDS = {"sector": "сектор", "filter": "фильтр", "alias": "псевдоним",
          "period": "период", "station": "станцию"}
# The expected subject and its citations are specified independently of the parser.
PAIRS = [
    ("Mica-7", "Mica-7B", "sector", ("N05",), ("N10", "N63")),
    ("Opal-2", "Opal-12", "filter", ("N13",), ("N18",)),
    ("Ibis-4", "Ibis-14", "alias", ("N21",), ("N51",)),
    ("Foam-3", "Foam-13", "period", ("N29", "N64"), ("N49",)),
    ("Lyra-9", "Lyra-19", "filter", ("N33", "N61"), ("N43",)),
    ("Vale-5", "Vale-15", "station", ("N37", "N62"), ("N57",)),
]
RECORDS = {r["id"]: r for r in atlas.NOTES}
MODES = ("literal", "resolved")
CODE = r"([A-Za-z]+-\d+[A-Za-z]?)"
GRAMMAR = [
    (re.compile(rf"Compare {CODE} and {CODE}\.", re.I),
     re.compile(r"Read the (sector|filter|alias|period|station) of the (first|second) object\.", re.I)),
    (re.compile(rf"Сопоставь {CODE} и {CODE}\.", re.I),
     re.compile(r"Укажи (сектор|фильтр|псевдоним|период|станцию) (первого|второго) объекта\.", re.I)),
]


def resolve(turns):
    """Expand only an unambiguous reference. Preserve history and evidence."""
    if len(turns) != 2:
        return turns
    for pair, request in GRAMMAR:
        ids = pair.fullmatch(turns[0])
        last = request.fullmatch(turns[1])
        if ids and last and ids[1].casefold() != ids[2].casefold():
            selected = ids[1 if last[2].casefold() in {"first", "первого"} else 2]
            start = last.start(2)
            if turns[1][:start].casefold().endswith("the "):
                start -= 4
            return [turns[0], turns[1][:start] + selected + "."]
    return turns


def cases():
    rows = []
    for a, b, field, left, right in PAIRS:
        refs = {a: left, b: right}
        for order, pos, lang in itertools.product(((a, b), (b, a)), range(2), ("en", "ru")):
            if lang == "en":
                turns = [f"Compare {order[0]} and {order[1]}.",
                         f"Read the {field} of the {('first', 'second')[pos]} object."]
            else:
                turns = [f"Сопоставь {order[0]} и {order[1]}.",
                         f"Укажи {FIELDS[field]} {('первого', 'второго')[pos]} объекта."]
            obj = order[pos]
            expected = refs[obj]
            actual = tuple(r["id"] for r in atlas.NOTES if r["object"] == obj and r["field"] == field)
            require(actual == expected, "observation drift")
            conflict = len(expected) > 1
            target = dict(state="conflict" if conflict else "known",
                          answer=None if conflict else RECORDS[expected[0]]["value"], refs=list(expected))
            rows.append(dict(id=f"O{len(rows)+1:02}", turns=turns, subject=obj, lang=lang,
                             position=pos+1, target=target))
    return rows


def schedule():
    # Keep both versions adjacent and give each version the first slot equally often.
    for rep in range(1, 4):
        questions = cases()
        random.Random(1837 + rep).shuffle(questions)
        for i, case in enumerate(questions):
            for mode in MODES if (rep+i) % 2 else MODES[::-1]:
                yield case, mode, rep


def prepare(case, mode):
    require(mode in MODES, "unknown mode")
    turns = case["turns"] if mode == "literal" else resolve(case["turns"])
    return atlas.prepare({"turns": turns}, "lookup")


def run(path, port):
    require(1 <= port <= 65535, "invalid port")
    if path.exists():
        raise FileExistsError(path)
    for mode in MODES:
        messages, _ = prepare(cases()[0], mode)
        _, done = atlas.infer("glimmer-fast", port, messages)
        require(done, "warm-up failed")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        for i, (case, mode, rep) in enumerate(schedule(), 1):
            start = time.perf_counter()
            messages, _ = prepare(case, mode)
            try:
                reply, done = atlas.infer("glimmer-fast", port, messages)
                output, form = atlas.parse(reply) if done else (None, "limit")
            except (OSError, ValueError, TypeError, KeyError, IndexError, http.client.HTTPException):
                output, form = None, "error"
            elapsed = round(1000 * (time.perf_counter() - start), 2)
            record = dict(q=case["id"], mode=mode, repeat=rep, ms=elapsed, output=output, form=form)
            print(json.dumps(record, separators=(",", ":")), file=file)
            if not i % 48:
                file.flush()
                print(i, "attempts", flush=True)


def score(rows):
    by_mode = collections.defaultdict(list)
    for row, expected in itertools.zip_longest(rows, schedule()):
        require(type(row) is dict and expected is not None, "wrong attempt count")
        case, mode, rep = expected
        require(set(row) == {"q", "mode", "repeat", "ms", "output", "form"}, "unexpected fields")
        require((row["q"], row["mode"], row["repeat"]) == (case["id"], mode, rep)
                and type(row["repeat"]) is int, "schedule drift")
        ms, value = row["ms"], row["output"]
        require(type(ms) in {int, float} and math.isfinite(ms) and ms > 0, "invalid time")
        if value is None:
            require(row["form"] in {"invalid", "error", "limit"}, "missing outcome")
        else:
            require(row["form"] in {"bare", "fenced"} and atlas.parse(json.dumps(value))[0] == value,
                    "invalid vocabulary")
        _, evidence = prepare(case, mode)
        require(set(case["target"]["refs"]) <= set(evidence), "unreachable target")
        by_mode[mode].append((case, value == case["target"], ms))
    result = {}
    for mode in MODES:
        scores = by_mode[mode]
        times = sorted(ms for _, _, ms in scores)
        result[mode] = dict(attempts=len(scores), passed=sum(ok for _, ok, _ in scores),
                            correct_by_1s=sum(ok and ms <= 1000 for _, ok, ms in scores),
                            p50_ms=round(statistics.median(times), 2),
                            p95_ms=times[math.ceil(.95 * len(times))-1],
                            misses=dict(sorted(collections.Counter(
                                c["id"] for c, ok, _ in scores if not ok).items())))
        for key in ("lang", "position"):
            result[mode][key] = {str(k): sum(ok and c[key] == k for c, ok, _ in scores)
                                 for k in sorted({c[key] for c, _, _ in scores})}
        result[mode]["conflicts_passed"] = sum(ok and c["target"]["state"] == "conflict"
                                               for c, ok, _ in scores)
    paired = collections.Counter()
    for (a, old, _), (b, new, _) in zip(by_mode["literal"], by_mode["resolved"]):
        require(a["id"] == b["id"], "broken pair")
        paired[("both" if new else "lost") if old else ("gained" if new else "neither")] += 1
    result["paired"] = {k: paired[k] for k in ("both", "lost", "gained", "neither")}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--run", type=Path, help="execute a new paired run into a new file")
    parser.add_argument("--write", action="store_true", help="rebuild the canonical comparison offline")
    args = parser.parse_args()
    require(not (args.run and args.write), "choose one operation")
    if args.run:
        run(args.run, args.port)
    trace = args.run or TRACE
    rows = [json.loads(s, object_pairs_hook=atlas.unique) for s in trace.read_text(encoding="utf-8").splitlines()]
    result = score(rows)
    result["sha256"] = {p: digest(p) for p in ("atlas.py", "ordinals.py", "data/atlas.json")}
    result["sha256"]["trace"] = digest(trace)
    saved = DATA / "comparison.json"
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        saved.write_bytes(content)
    elif not args.run:
        require(saved.read_bytes() == content, "stale comparison")
    for mode in MODES:
        print(mode, result[mode]["passed"], "/", result[mode]["attempts"], result[mode]["p95_ms"], "ms p95")
    print(result["paired"])


if __name__ == "__main__":
    main()
