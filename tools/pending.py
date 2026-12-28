"""Replay correct P2 proposals across host events, without starting a model."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import absence
import atlas
import premises
from scopes import ReadingRoom
from tools import score_absence as p2
from tools.score_premises import read
from tools.verify import digest, require

REPORT = p2.RESULTS / "pending.json"
EVENTS = ("unchanged", "other_log", "republish", "unrelated_field", "regrant",
          "correction", "switch_log", "withdrawal", "revoke", "partial", "duplicate")
CONTROLS = {"unchanged", "other_log"}


def proposals(rows):
    checked = list(p2.grade(rows))
    selected = {}
    for raw, trial in zip(rows, checked, strict=True):
        case = trial["case"]
        if (trial["mode"], trial["repeat"], case.lang, case.wording, case.view) != (
                "original", 1, "en", "plain", "single"):
            continue
        require(trial["correct"] and case.item not in selected, "invalid baseline reply")
        selected[case.item] = raw["output"]
    require(set(selected) == {row["id"] for row in absence.HELD}, "missing selection")
    return selected


def intervene(room, event, record, revised):
    subject, ref = record["object"], record["id"]
    if event == "unchanged":
        return
    if event == "other_log":
        room.publish("dusk", [], complete=True)
    elif event == "republish":
        room.publish("dawn", atlas.NOTES, complete=True)
    elif event in {"unrelated_field", "withdrawal"}:
        removed = ref
        if event == "unrelated_field":
            removed = next(r["id"] for r in atlas.NOTES if r["object"] == subject and r["field"] != record["field"])
        room.publish("dawn", [r for r in atlas.NOTES if r["id"] != removed], complete=True)
    elif event in {"revoke", "regrant"}:
        room.revoke("A")
        if event == "regrant":
            room.grant("A", "dawn", [subject])
    elif event == "correction":
        room.publish("dawn", revised, complete=True)
    elif event == "switch_log":
        room.grant("A", "dusk", [subject])
    elif event in {"partial", "duplicate"}:
        # Even an unrelated malformed observation makes this log unsuitable for reads.
        duplicate = [dict(r, value="blue") if r["id"] in {"N33", "N61"} else r for r in atlas.NOTES]
        try:
            room.publish("dawn", duplicate if event == "duplicate" else [], complete=event == "duplicate")
        except ValueError:
            return
        raise ValueError("invalid publication accepted")
    else:
        raise ValueError("unknown event")


def exercise(ref, reply, event):
    record = premises.RECORDS[ref]
    subject, field = record["object"], record["field"]
    original = {"state": "known", "answer": record["value"], "refs": [ref]}
    other = next(r["value"] for r in atlas.NOTES if r["field"] == field and r["value"] != record["value"])
    revised = [dict(r, value=other) if r["id"] == ref else r for r in atlas.NOTES]
    room = ReadingRoom()
    room.publish("dawn", atlas.NOTES, complete=True)
    room.publish("dusk", revised, complete=True)
    room.grant("A", "dawn", [subject])
    request = {"operation": "read", "subject": subject, "field": field}
    handle, rows = room.begin("A", request)
    require(rows == [record], "unexpected initial evidence")
    intervene(room, event, record, revised)
    try:
        shown = room.finish("A", handle, reply)
    except PermissionError:
        released = False
    else:
        require(shown == original, "unexpected pending result")
        released = True
    require(released == (event in CONTROLS), "wrong pending decision")

    # Grade the fresh request from the edit itself, without consulting the prior decision.
    try:
        current = room.read("A", request)
    except PermissionError:
        require(event in {"partial", "duplicate", "revoke"}, "unexpected denial")
        return released, "unavailable"
    require(event not in {"partial", "duplicate", "revoke"}, "unavailable log was readable")
    if event == "withdrawal":
        require(current == {"state": "missing", "answer": None, "refs": []}, "withdrawal ignored")
        return released, "missing"
    if event in {"correction", "switch_log"}:
        require(current == {"state": "known", "answer": other, "refs": [ref]}, "stale value")
        return released, "revised"
    require(current == original, "control value changed")
    return released, "same"


def report():
    manifest = json.loads((p2.RESULTS / "run.json").read_bytes(), object_pairs_hook=atlas.unique)
    require(digest(p2.TRACE) == manifest["sha256"]["trace"], "changed P2 archive")
    selected = proposals(list(read(p2.TRACE)))
    by_event = {}
    held: Counter[str] = Counter()
    for event in EVENTS:
        counts: Counter[str] = Counter()
        for ref, reply in selected.items():
            released, outcome = exercise(ref, reply, event)
            counts["released" if released else "cancelled"] += 1
            counts["fresh_" + outcome] += 1
            if not released:
                held[outcome] += 1
        by_event[event] = dict(counts)
    inputs = ("data/atlas.json", "scopes.py", "evidence.py", "tools/pending.py", "results/absence/trace.jsonl")
    return {"selections": list(selected), "events": by_event, "fresh_after_cancellation": dict(held),
            "sha256": {name: digest(name) for name in inputs}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild the saved offline replay")
    args = parser.parse_args()
    result = report()
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    else:
        require(REPORT.read_bytes() == content, "stale pending report")
    print(len(result["selections"]), "proposals across", len(result["events"]), "events")
    print("New requests after cancellation", result["fresh_after_cancellation"])


if __name__ == "__main__":
    main()
