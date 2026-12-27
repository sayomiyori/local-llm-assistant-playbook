"""Plot a post-run diagnosis of literal Glimmer responses against the two possible subjects."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import refresh  # noqa: E402
from render import label, rect, svg  # noqa: E402
from verify import require  # noqa: E402

FIGURE = ROOT / "assets" / "refresh.svg"
REPORT = refresh.RESULTS / "evidence.json"
GROUPS = {
    "same": ("No change", "No change"),
    "peer_revise": ("Peer field revised", "Peer revised"),
    "peer_remove": ("Peer field removed", "Peer removed"),
    "selected_revise": ("Target field revised", "Target revised"),
    "selected_remove": ("Target field removed", "Target removed"),
}
COLORS = {"correct": "rule", "peer": "accent", "different": "ink"}


def classify(rows):
    scores = refresh.score(rows)
    matrix = {}
    evidence_matches = 0
    for row, (case, arm, n) in zip(rows, refresh.schedule(), strict=True):
        if arm != "literal":
            continue
        p = case["prompt"]
        value = row["output"]
        if value == case["target"]:
            kind = "correct"
        else:
            a, b, field = case["pair"][:3]
            other = b if p["subject"] == a else a
            log = refresh.records(case["pair"], case["edit"])
            peer = refresh.read_field(log, other, field)
            kind = "peer" if value == peer else "different"
            if kind == "peer" and value["refs"]:
                evidence_matches += 1
        key = (case["group"], p["id"], n)
        require(key not in matrix, "duplicate position")
        matrix[key] = kind
    summary = {}
    for group in GROUPS:
        count = Counter(v for k, v in matrix.items() if k[0] == group)
        require(count["correct"] == scores["literal"]["groups"][group]["passed"], "wrong number of passes")
        summary[group] = {k: count[k] for k in COLORS}
    frequencies = Counter((g, q) for (g, q, _), v in matrix.items() if v != "correct")
    totals = Counter(matrix.values())
    report = dict(groups=summary, totals={k: totals[k] for k in COLORS},
                  peer_with_citations=evidence_matches, prompt_edits_with_a_miss=len(frequencies),
                  missed_all_three=sum(x == 3 for x in frequencies.values()))
    return matrix, report


def plot(rows):
    matrix, report = classify(rows)
    total = report["totals"]
    errors = total["peer"] + total["different"]
    width = 1000
    heading = f'{total["peer"]} of {errors} errors matched the other object'
    wide = label(24, 49, heading, 32, weight=650)
    wide += label(24, 85, "Literal references    /    48 prompts × 3 repeats per row", 19, "muted")
    wide += rect(24, 107, 952, 1)
    wide += label(24, 143, "Observation", 18, "muted")
    wide += label(975, 143, "Errors", 18, "muted", anchor="end")
    for j, pair in enumerate(refresh.ordinals.PAIRS):
        name = pair[0].split("-")[0]
        wide += label(269 + j*108, 143, name, 18, "muted", anchor="middle")
    for i, (group, (title, _)) in enumerate(GROUPS.items()):
        y = 165 + i*68
        wide += label(24, y+28, title, 18, weight=550)
        count = report["groups"][group]
        wide += label(975, y+28, count["peer"] + count["different"], 23, weight=650, anchor="end")
        for j in range(48):
            x = 222 + (j//8)*108 + (j%8)*12
            key = f"O{j+1:02}"
            for repeat in range(1, 4):
                kind = matrix[(group, key, repeat)]
                wide += (f'<rect x="{x}" y="{y+(repeat-1)*15}" width="10" height="12" '
                         f'class="{COLORS[kind]}" id="{group}-{key}-{repeat}"/>' + "\n")
    wide += rect(24, 512, 952, 1)
    for x, name, color in [(24, "Correct", "rule"), (179, "Matches the other answer", "accent"),
                           (505, "Other error", "ink")]:
        wide += rect(x, 537, 15, 15, color) + label(x+25, 551, name, 18)
    wide += label(24, 588, "Within each object pair, columns track questions and rows track repeats.", 18, "muted")
    # At phone widths use the exact same counts, aggregated by type of error.
    compact = label(28, 63, f"{errors} errors in {len(matrix)} answers", 49, weight=650)
    compact += label(28, 120, f'{total["peer"]} matched the other object', 37, "accent", weight=600)
    largest = max(v["peer"]+v["different"] for v in report["groups"].values())
    for i, (group, (_, title)) in enumerate(GROUPS.items()):
        count = report["groups"][group]
        y = 168 + i*71
        compact += label(28, y+32, title, 36)
        split = round(500*count["peer"]/max(largest, 1))
        stop = round(500*(count["peer"]+count["different"])/max(largest, 1))
        compact += rect(350, y+3, split, 34, "accent") + rect(350+split, y+3, stop-split, 34, "ink")
        compact += label(968, y+33, count["peer"]+count["different"], 40, weight=650, anchor="end")
    compact += rect(28, 552, 29, 29, "accent") + label(78, 579, "Peer match", 36)
    compact += rect(519, 552, 29, 29, "ink") + label(568, 579, "Other error", 36)
    description = " ".join(
        f'For the row "{GROUPS[k][0]}", {v["peer"]} matched the other answer and {v["different"]} differed from both.'
        for k, v in report["groups"].items())
    figure = svg(width, 610, heading, description, wide, compact)
    ET.fromstring(figure)
    return figure, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = [json.loads(x, object_pairs_hook=refresh.atlas.unique) for x in refresh.TRACE.read_text(encoding="utf-8").splitlines()]
    body, result = plot(rows)
    for path, content in ((FIGURE, body), (REPORT, json.dumps(result, indent=2)+"\n")):
        if args.check:
            require(path.read_bytes() == content.encode("utf-8"), f"stale {path.name}")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    print(result["totals"], "with peer citations", result["peer_with_citations"])


if __name__ == "__main__":
    main()
