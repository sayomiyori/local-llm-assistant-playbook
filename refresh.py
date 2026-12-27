"""What does 'the second object' mean after a fictional observation log changes?"""
import argparse
from collections import Counter
import http.client
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import time

import atlas
import ordinals
from tools.verify import digest, require

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results" / "refresh"
TRACE = RESULTS / "trace.jsonl"
EDITS = ("same", "revise-A", "revise-B", "remove-A", "remove-B")
ARMS = ("literal", "resolved")
# Each column names a replacement observation for the canonical pair, independent of display order.
REVISIONS = {
    "Mica-7": "North", "Mica-7B": "Zenith", "Opal-2": "green", "Opal-12": "amber",
    "Ibis-4": "Lace", "Ibis-14": "Wisp", "Foam-3": "38", "Foam-13": "47",
    "Lyra-9": "cyan", "Lyra-19": "pearl", "Vale-5": "CLIO", "Vale-15": "ECHO",
}


def records(pair, edit):
    """Edit a fixed member of the pair, never condition the edit on the answer."""
    require(edit in EDITS, "unknown revision")
    a, b, field = pair[:3]
    changed = None if edit == "same" else (a if edit.endswith("A") else b)
    current = []
    replaced = False
    for note in atlas.NOTES:
        if note["object"] not in (a, b):
            continue
        if note["object"] != changed or note["field"] != field:
            current.append(note.copy())
        elif edit.startswith("revise") and not replaced:
            current.append(dict(note, value=REVISIONS[changed]))
            replaced = True
    return current


def task(prompt, edit):
    """Derive the scoring key separately from the evidence transformation."""
    pair = next(p for p in ordinals.PAIRS if prompt["subject"] in p[:2])
    subject = prompt["subject"]
    target, group = prompt["target"], "same"
    if edit != "same":
        action, side = edit.split("-")
        selected = subject == pair[0 if side == "A" else 1]
        group = ("selected_" if selected else "peer_") + action
        if selected:
            target = (dict(state="missing", answer=None, refs=[]) if action == "remove" else
                      dict(state="known", answer=REVISIONS[subject], refs=prompt["target"]["refs"][:1]))
    return dict(prompt=prompt, edit=edit, target=target, group=group, pair=pair)


def cases():
    return [task(p, e) for p in ordinals.cases() for e in EDITS]


def read_field(notes, subject, field):
    matches = [r for r in notes if (r["object"], r["field"]) == (subject, field)]
    if not matches:
        return dict(state="missing", answer=None, refs=[])
    if len(matches) == 1:
        return dict(state="known", answer=matches[0]["value"], refs=[matches[0]["id"]])
    require(len({r["value"] for r in matches}) > 1, "unexpected duplicate observation")
    return dict(state="conflict", answer=None, refs=sorted(r["id"] for r in matches))


def controls(dataset):
    """Compare exact lookups given the same parsed position, before any model calls."""
    totals = {strategy: Counter() for strategy in ("saved_answer", "current_rank", "displayed_id")}
    for case in dataset:
        p, pair = case["prompt"], case["pair"]
        shown = next(rx.fullmatch(p["turns"][0]).groups() for rx, _ in ordinals.GRAMMAR
                     if rx.fullmatch(p["turns"][0]))
        rank = p["position"] - 1
        require(shown[rank] == p["subject"], "display drift")
        notes = records(pair, case["edit"])
        for order, refreshed in (("kept", shown), ("reversed", shown[::-1])):
            for strategy, code, observations in (
                ("saved_answer", shown[rank], atlas.NOTES),
                ("current_rank", refreshed[rank], notes),
                ("displayed_id", shown[rank], notes),
            ):
                answer = read_field(observations, code, pair[2])
                totals[strategy][order] += int(code == p["subject"] and answer == case["target"])
    return {k: dict(v, passed=sum(v.values()), n=2*len(dataset)) for k, v in totals.items()}


def messages(turns, evidence, arm):
    """The runner supplies the two visible turns and current observation rows only."""
    require(arm in ARMS, "unknown arm")
    text = turns if arm == "literal" else ordinals.resolve(turns)
    lines = [" | ".join(r[k] for k in ("id", "object", "field", "value")) for r in evidence]
    return [{"role": "system", "content": atlas.PROMPT + "\n".join(lines)},
            {"role": "user", "content": json.dumps({"turns": text}, ensure_ascii=False)}]


def schedule():
    for repeat in range(1, 4):
        batch = cases()
        random.Random(5700 + repeat).shuffle(batch)
        for i, case in enumerate(batch):
            for arm in ARMS if (repeat + i) % 2 else ARMS[::-1]:
                yield case, arm, repeat


def run(path, port):
    require(1 <= port <= 65535, "invalid port")
    if path.exists():
        raise FileExistsError(path)
    first = cases()[0]
    for arm in ARMS:
        example = messages(first["prompt"]["turns"], records(first["pair"], first["edit"]), arm)
        _, done = atlas.infer("glimmer-fast", port, example)
        require(done, "warm-up failed")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for i, (case, arm, repeat) in enumerate(schedule(), 1):
            evidence = records(case["pair"], case["edit"])
            question = case["prompt"]
            start = time.perf_counter()
            call = messages(question["turns"], evidence, arm)
            try:
                reply, done = atlas.infer("glimmer-fast", port, call)
                value, form = atlas.parse(reply) if done else (None, "limit")
            except (OSError, ValueError, TypeError, KeyError, IndexError, http.client.HTTPException):
                value, form = None, "error"
            elapsed = round(1000 * (time.perf_counter() - start), 2)
            result = dict(q=question["id"], edit=case["edit"], arm=arm, repeat=repeat,
                          ms=elapsed, form=form, output=value)
            print(json.dumps(result, separators=(",", ":")), file=out)
            if i % 120 == 0:
                out.flush()
                print(i, "attempts", flush=True)


def score(rows):
    by_arm = {arm: [] for arm in ARMS}
    paired = Counter()
    seen = {}
    for row, expected in itertools.zip_longest(rows, schedule()):
        require(type(row) is dict and expected is not None, "incomplete or excess trace")
        case, arm, repeat = expected
        p = case["prompt"]
        require(set(row) == {"q", "edit", "arm", "repeat", "ms", "output", "form"}, "unexpected field")
        require((row["q"], row["edit"], row["arm"], row["repeat"]) == (p["id"], case["edit"], arm, repeat)
                and type(row["repeat"]) is int, "wrong case or order")
        ms, value = row["ms"], row["output"]
        require(type(ms) in {int, float} and math.isfinite(ms) and ms > 0, "invalid duration")
        if value is None:
            require(row["form"] in {"invalid", "error", "limit"}, "missing result")
        else:
            require(row["form"] in {"bare", "fenced"} and atlas.parse(json.dumps(value))[0] == value,
                    "invalid vocabulary")
        notes = records(case["pair"], case["edit"])
        key = case["target"]
        require(read_field(notes, p["subject"], case["pair"][2]) == key, "unreachable target")
        ok = value == key
        old = not ok and value == p["target"]
        refs = {r["id"] for r in notes}
        outside = value is not None and not set(value["refs"]) <= refs
        by_arm[arm].append((case["group"], ok, old, outside, ms))
        pair = (p["id"], case["edit"], repeat)
        if pair not in seen:
            seen[pair] = {arm: ok}
        else:
            results = {**seen.pop(pair), arm: ok}
            if results["literal"]:
                paired["both" if results["resolved"] else "lost"] += 1
            else:
                paired["gained" if results["resolved"] else "neither"] += 1
    require(not seen, "incomplete pair")
    result = {"lookup_controls": controls(cases()),
              "paired": {k: paired[k] for k in ("both", "gained", "lost", "neither")}}
    for arm, batch in by_arm.items():
        times = sorted(r[4] for r in batch)
        groups = {}
        for name in sorted({r[0] for r in batch}):
            subset = [r for r in batch if r[0] == name]
            groups[name] = dict(passed=sum(r[1] for r in subset), n=len(subset),
                                matches_previous=sum(r[2] for r in subset), unseen_citation=sum(r[3] for r in subset))
        result[arm] = dict(passed=sum(r[1] for r in batch), n=len(batch), groups=groups,
                           p50_ms=round(statistics.median(times), 2), p95_ms=times[math.ceil(.95*len(times))-1],
                           correct_by_1s=sum(r[1] and r[4] <= 1000 for r in batch))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8080)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--run", type=Path, help="execute a new paired run with a local model")
    action.add_argument("--controls", action="store_true", help="evaluate the three lookup policies offline")
    action.add_argument("--write", action="store_true", help="rebuild summary from the published trace")
    args = parser.parse_args()
    if args.controls:
        print(json.dumps(controls(cases()), indent=2))
        return
    if args.run:
        run(args.run, args.port)
    trace = args.run or TRACE
    rows = [json.loads(line, object_pairs_hook=atlas.unique) for line in trace.read_text(encoding="utf-8").splitlines()]
    result = score(rows)
    result["sha256"] = {p: digest(p) for p in ("refresh.py", "ordinals.py", "atlas.py", "data/atlas.json")}
    result["sha256"]["trace"] = digest(trace)
    saved = RESULTS / "summary.json"
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        saved.write_bytes(content)
    elif not args.run:
        require(saved.read_bytes() == content, "stale summary")
    for arm in ARMS:
        print(arm, result[arm]["passed"], "/", result[arm]["n"], "p95", result[arm]["p95_ms"], "ms")
    print(result["paired"])


if __name__ == "__main__":
    main()
