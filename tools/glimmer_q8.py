"""Check a Glimmer Q8 draft run against the original prefix trace, offline."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import verify  # noqa: E402

PROFILE = "glimmer-fast"
BASE = ROOT / "results/glimmer-fast.jsonl"
RUN = ROOT / "results/glimmer-q8"
TRACE = RUN / "trace.jsonl"


def read(path):
    rows = [json.loads(line, object_pairs_hook=verify.atlas.unique)
            for line in path.read_text(encoding="utf-8").splitlines()]
    verify.validate(PROFILE, rows)
    return rows


def metrics(rows):
    report = verify.detail(rows)
    for limit in (1000, 2000):
        report[f"correct_by_{limit}ms"] = sum(
            r["verdict"] == "pass" and r["ms"] <= limit for r in rows)
    return report


def compare(baseline, candidate):
    blocks = {}
    for mode in verify.OPS:
        for workers in (1, 3):
            old, new = [[r for r in run if (r["mode"], r["workers"]) == (mode, workers)]
                        for run in (baseline, candidate)]
            before, after = metrics(old), metrics(new)
            old_misses = set(before["wrong_ids"])
            new_misses = set(after["wrong_ids"])
            blocks[f"{mode}-{workers}"] = {
                "baseline": before, "candidate": after,
                "new_misses": sorted(new_misses - old_misses),
                "recovered": sorted(old_misses - new_misses),
                "p95_delta_ms": round(after["p95_ms"] - before["p95_ms"], 2),
            }
    return blocks


def build(path):
    original = json.loads((ROOT / "results/summary.json").read_text(encoding="utf-8"))
    for name, digest in original["inputs_sha256"].items():
        verify.require(verify.digest(name) == digest, f"input drift in {name}")
    verify.require(verify.digest(BASE) == original["runs"][PROFILE]["sha256"], "baseline drift")
    return {"baseline_sha256": verify.digest(BASE), "candidate_sha256": verify.digest(path),
            "blocks": compare(read(BASE), read(path))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, default=TRACE)
    parser.add_argument("--write", action="store_true", help="rebuild the saved comparison")
    args = parser.parse_args()
    result = build(args.trace.resolve())
    data = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode()
    report = RUN / "comparison.json"
    if args.write:
        verify.require(args.trace.resolve() == TRACE, "only write from the canonical trace")
        report.write_bytes(data)
    elif args.trace.resolve() == TRACE:
        verify.require(report.read_bytes() == data, "stale Q8 comparison")
    for key, block in result["blocks"].items():
        row = block["candidate"]
        print(key, row["passed"], "/", row["n"], "p95", row["p95_ms"], "ms",
              "correct by 1s", row["correct_by_1000ms"], "by 2s", row["correct_by_2000ms"],
              "new misses", block["new_misses"])


if __name__ == "__main__":
    main()
