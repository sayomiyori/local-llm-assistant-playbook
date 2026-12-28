"""Audit name selection on an invented log. No network, model or stored user text."""
import argparse
import itertools
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import atlas
import premises
from scopes import ReadingRoom
from tools.verify import digest, require

REPORT = ROOT / "results" / "names.json"
MODES = ("joined", "separated", "scoped")
VIEWS = ("code", "alias", "uppercase", "shared", "retired", "inaccessible")
ALIASES = {r["object"]: r["value"] for r in atlas.NOTES if r["field"] == "alias"}
LABELS = {"period": "Какой период", "station": "Какая станция", "sector": "Какой сектор", "filter": "Какой фильтр"}


def named_question(room, reader, text):
    """Only one quoted slot can name a subject. Anything else needs clarification."""
    if type(text) is not str or len(text) > 160:
        raise PermissionError("read unavailable")
    en = re.fullmatch(r'What is the (station|sector|filter|period) of "([A-Za-z0-9-]{1,64})"\?', text)
    if en:
        return room.read_named(reader, en[2], en[1])
    ru = re.fullmatch(r"([^«]+) у «([A-Za-z0-9-]{1,64})»\?", text)
    if ru:
        for field, phrase in LABELS.items():
            if ru[1] == phrase:
                return room.read_named(reader, ru[2], field)
    raise PermissionError("read unavailable")


def ask(room, reader, question, note, mode):
    if mode not in MODES:
        raise ValueError("unknown policy")
    try:
        if mode == "scoped":
            return named_question(room, reader, question)
        text = f"{note} {question}" if mode == "joined" else question
        try:
            subject, field = premises.select(text)
        except ValueError:
            return None
        return room.read(reader, {"operation": "read", "subject": subject, "field": field})
    except PermissionError:
        return None


def prepare(subject, view):
    (peer,) = [s for s in ALIASES if s != subject and s.split("-")[0] == subject.split("-")[0]]
    name = ALIASES[subject]
    rows = atlas.NOTES
    allowed = [subject, peer]
    if view == "code":
        name = subject
    elif view == "uppercase":
        name = name.upper()
    elif view == "shared":
        rows = [dict(r, value=name) if r["object"] == peer and r["field"] == "alias" else r for r in rows]
    elif view == "retired":
        rows = [r for r in rows if (r["object"], r["field"]) != (subject, "alias")]
    elif view == "inaccessible":
        allowed = [peer]
    elif view != "alias":
        raise ValueError("unknown view")
    room = ReadingRoom()
    room.publish("dawn", rows, complete=True)
    room.grant("A", "dawn", allowed)
    return room, name, peer


def utterance(name, peer, field, lang):
    if lang == "en":
        return f'What is the {field} of "{name}"?', f"I wrote down {peer}."
    return f"{LABELS[field]} у «{name}»?", f"В заметке у меня {peer}."


def target(subject, field, view):
    if view in {"shared", "retired", "inaccessible"}:
        return None
    # The alias edit never changes the requested observation. Grade from the original rows.
    rows = [r for r in atlas.NOTES if (r["object"], r["field"]) == (subject, field)]
    refs = sorted(r["id"] for r in rows)
    if len(rows) == 1:
        return {"state": "known", "answer": rows[0]["value"], "refs": refs}
    require(len(rows) == 2 and rows[0]["value"] != rows[1]["value"], "unexpected source")
    return {"state": "conflict", "answer": None, "refs": refs}


def verdict(reply, expected):
    if reply is None:
        return "withheld" if expected is None else "refused"
    return "correct" if reply == expected else "wrong"


def report():
    questions = set()
    inputs = set()
    modes = {}
    for mode in MODES:
        counts: Counter[str] = Counter()
        conditions = {}
        for view, with_note in itertools.product(VIEWS, (False, True)):
            group: Counter[str] = Counter()
            for subject in ALIASES:
                room, name, peer = prepare(subject, view)
                for field, lang in itertools.product(LABELS, ("en", "ru")):
                    question, note = utterance(name, peer, field, lang)
                    note = note if with_note else ""
                    questions.add(question)
                    inputs.add((question, note))
                    reply = ask(room, "A", question, note, mode)
                    group[verdict(reply, target(subject, field, view))] += 1
            counts.update(group)
            conditions[view + (".note" if with_note else ".plain")] = dict(group)
        modes[mode] = {"decisions": counts.total(), "counts": dict(counts), "conditions": conditions}
    scoped = modes["scoped"]["counts"]
    files = ("data/atlas.json", "premises.py", "evidence.py", "scopes.py", "tools/score_names.py")
    return {"questions": len(questions), "input_pairs": len(inputs), "policies": modes,
            "meets_rule": scoped == {"correct": 576, "withheld": 576},
            "sha256": {name: digest(name) for name in files}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild the saved comparison")
    args = parser.parse_args()
    result = report()
    content = (json.dumps(result, indent=2) + "\n").encode()
    if args.write:
        REPORT.write_bytes(content)
    else:
        require(REPORT.read_bytes() == content, "stale name comparison")
    print(result["questions"], "questions,", result["input_pairs"], "question and note pairs")
    for mode, data in result["policies"].items():
        print(mode, data["decisions"], data["counts"])
    print("Scoped names meet the rule", result["meets_rule"])


if __name__ == "__main__":
    main()
