"""Verify the frozen question order, client messages, citation IDs and trace offline."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import absence
import atlas
import premises
import routing
from tools.verify import digest, require


def fingerprint(trials):
    """Hash the ordered messages before server-side template rendering."""
    checksum = hashlib.sha256()
    n = 0
    for case, mode, repeat, messages, ids in trials:
        row = [case, mode, repeat, messages, ids]
        encoded = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        checksum.update((encoded + "\n").encode())
        n += 1
    return {"attempts": n, "requests_sha256": checksum.hexdigest()}


def p1():
    for case, mode, repeat in premises.schedule():
        messages, rows = premises.prepare(premises.question(case), premises.snapshot(case), mode)
        yield case.key, mode, repeat, messages, [r["id"] for r in rows]


def p2():
    for case, mode, repeat in absence.schedule():
        messages, rows = absence.prepare(absence.question(case), absence.snapshot(case), mode)
        yield case.key, mode, repeat, messages, [r["id"] for r in rows]


def p3():
    for case, mode, repeat in routing.schedule():
        text = absence.question(case)
        messages, rows = premises.prepare(text, absence.snapshot(case), "field")
        if mode == "direct" or len(rows) != 1:
            messages = []
        # Direct reads still need their question and selected evidence covered.
        yield case.key, mode, repeat, [text, messages], [r["id"] for r in rows]


def verify(folder, trials):
    root = ROOT / "results" / folder
    saved = json.loads((root / "run.json").read_bytes(), object_pairs_hook=atlas.unique)
    require(fingerprint(trials) == saved["schedule"], "request sequence changed")
    require(digest(root / "trace.jsonl") == saved["sha256"]["trace"], "trace changed")
    require(saved["sha256"]["atlas.py"] == digest("atlas.py"), "inference protocol changed")
    print(folder, saved["schedule"]["attempts"], "scheduled requests and trace match the frozen run")


if __name__ == "__main__":
    verify("premises", p1())
    verify("absence", p2())
    verify("routing", p3())
