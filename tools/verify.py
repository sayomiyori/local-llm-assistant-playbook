"""Verify every checked-in outcome and rebuild the tables without a GPU."""
import argparse
import collections
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import atlas  # noqa: E402

KEYS = {"q", "mode", "records", "ms", "form", "output", "verdict", "profile", "workers", "repeat", "block_ms"}
OPS = ["full", "lookup"]
NAMES = {"qwen4": "Qwen4 35B-A3B", "glimmer": "Glimmer 1.5 30B",
         "glimmer-fast": "Glimmer · prefix", "qwen3": "Qwen3 14B AWQ"}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def validate(profile, rows):
    groups = {q["id"]: q for q in atlas.QUESTIONS}
    expected = {(q, m, w, rep) for q in groups for m in OPS for w in [1, 3] for rep in [1, 2, 3]}
    elapsed = {}
    for i, r in enumerate(rows):
        info = f"{profile} line {i + 1}"
        require(set(r) == KEYS and r["profile"] == profile, info + " fields")
        key = (r["q"], r["mode"], r["workers"], r["repeat"])
        require(key in expected, info + " duplicate or unexpected request")
        expected.remove(key)
        for k in ("records", "workers", "repeat"):
            require(type(r[k]) is int, info + " type")
        for k in ("ms", "block_ms"):
            require(type(r[k]) in (int, float) and math.isfinite(r[k]) and r[k] > 0, info + " invalid time")
        require(r["ms"] <= r["block_ms"], info + " request longer than block")
        require(elapsed.setdefault(key[1:], r["block_ms"]) == r["block_ms"], info + " mixed block times")
        _, available = atlas.prepare(groups[r["q"]], r["mode"])
        require(len(available) == r["records"], info + " context drift")
        output = r["output"]
        if output is None:
            require(r["form"] in {"invalid", "limit", "error"}, info + " unclassified error")
        else:
            require(r["form"] in {"fenced", "bare"}, info + " format")
            cleaned, _ = atlas.parse(json.dumps(output))
            require(cleaned == output, info + " output outside vocabulary")
        require(r["verdict"] == atlas.evaluate(r["q"], output, available), info + " verdict")
    require(not expected, profile + " missing rows")


def detail(rows):
    summary = atlas.summarize(rows)
    summary["stable"] = 32 - len({r["q"] for r in rows if r["verdict"] != "pass"})
    summary["verdicts"] = dict(sorted(collections.Counter(r["verdict"] for r in rows).items()))
    summary["wrong_ids"] = sorted({r["q"] for r in rows if r["verdict"] != "pass"})
    by_group = {q["id"]: q["group"] for q in atlas.QUESTIONS}
    summary["by_group"] = {g: sum(r["verdict"] == "pass" and by_group[r["q"]] == g for r in rows)
                           for g in sorted(set(by_group.values()))}
    summary["answers_on_uncertain"] = sum(atlas.GOLD[r["q"]]["state"] != "known" and
                                          r["output"] is not None and r["output"]["answer"] is not None
                                          for r in rows)
    return summary


def build():
    meta = json.loads((ROOT / "profiles.json").read_text(encoding="utf-8"))
    require(set(meta["profiles"]) == set(NAMES) == set(atlas.PROFILES), "wrong profiles")
    inputs = ["atlas.py", "profiles.json", "data/atlas.json", "data/questions.json"]
    results = {"suite": meta["suite"], "inputs_sha256": {p: digest(p) for p in inputs}, "runs": {}}
    grouped = collections.defaultdict(list)
    for model in NAMES:
        rel = f"results/{model}.jsonl"
        rows = [json.loads(s, object_pairs_hook=atlas.unique) for s in (ROOT / rel).read_text(encoding="utf-8").splitlines()]
        validate(model, rows)
        report = {"sha256": digest(rel)}
        for mode in OPS:
            for n in (1, 3):
                subset = [r for r in rows if r["workers"] == n and r["mode"] == mode]
                report[f"{mode}-{n}"] = detail(subset)
                for r in subset:
                    grouped[model, mode, n, r["q"]].append(r)
        results["runs"][model] = report
    text = io.StringIO()
    writer = csv.writer(text, lineterminator="\n")
    writer.writerow(["profile", "mode", "concurrency", "id", "passes", "n", "median_ms", "verdicts"])
    for key, group in sorted(grouped.items()):
        s = atlas.summarize(group)
        writer.writerow([*key, s["passed"], s["n"], s["p50_ms"], " ".join(r["verdict"] for r in group)])
    return {"results/summary.json": json.dumps(results, indent=2, ensure_ascii=False) + "\n",
            "results/cases.csv": text.getvalue()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild summary and CSV from validated rows")
    args = parser.parse_args()
    outputs = build()
    for path, data in outputs.items():
        if args.write:
            (ROOT / path).write_bytes(data.encode("utf-8"))
        else:
            require((ROOT / path).read_bytes() == data.encode("utf-8"), f"stale {path}")
    print("Verified 1,536 measurements, 512 grouped cases and 4 result files.")


if __name__ == "__main__":
    main()
