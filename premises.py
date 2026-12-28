"""Paired questions with a plausible but misplaced observation from a second object."""
import argparse
import http.client
import json
import random
import re
import time
from dataclasses import dataclass
from pathlib import Path

import atlas
import evidence

ROOT = Path(__file__).resolve().parent
ITEMS = json.loads((ROOT / "data" / "premises.json").read_bytes(), object_pairs_hook=atlas.unique)
RECORDS = evidence.index(atlas.NOTES)
MODES = ("pair", "object", "field")
LANGUAGES = ("en", "ru")
WORDINGS = ("plain", "hint")
FIELDS = {
    "sector": r"sector|сектор(?:е)?",
    "alias": r"alias|псевдоним(?:ом)?",
    "filter": r"filter|фильтр(?:е)?",
    "period": r"period|период(?:е)?",
    "station": r"station|станци[яию]",
}


@dataclass(frozen=True)
class Case:
    item: str
    lang: str
    wording: str
    view: str

    @property
    def key(self):
        return f"{self.item}.{self.lang}.{self.wording}.{self.view}"


def cases():
    for item in ITEMS:
        multiple = sum((r["object"], r["field"]) == (item["subject"], item["field"])
                       for r in atlas.NOTES) > 1
        views = ("single", "withdrawn", "both") if multiple else ("single", "withdrawn")
        for view in views:
            for lang in LANGUAGES:
                for wording in WORDINGS:
                    yield Case(item["id"], lang, wording, view)


BY_ID = {item["id"]: item for item in ITEMS}


def question(case):
    text = BY_ID[case.item][case.lang]
    return (text["hint"] + " " if case.wording == "hint" else "") + text["question"]


def snapshot(case):
    """Build the public log version independently of the model input parser."""
    item = BY_ID[case.item]
    key = item["subject"], item["field"]
    rows = []
    matched = 0
    for row in atlas.NOTES:
        if (row["object"], row["field"]) == key:
            matched += 1
            if case.view == "withdrawn" or (case.view == "single" and matched > 1):
                continue
        rows.append(row)
    return rows


def expected(case):
    """Only the scorer reads the hand-annotated citation list."""
    refs = BY_ID[case.item]["refs"]
    if case.view == "withdrawn":
        return {"state": "missing", "answer": None, "refs": []}
    if case.view == "both":
        return {"state": "conflict", "answer": None, "refs": sorted(refs)}
    return {"state": "known", "answer": RECORDS[refs[0]]["value"], "refs": refs[:1]}


def select(text):
    """A narrow grammar for one explicit code and one requested attribute."""
    codes = re.findall(r"(?<!\w)[A-Za-z]+-\d+[A-Za-z]?(?!\w)", text)
    fields = [name for name, pattern in FIELDS.items() if re.search(rf"\b(?:{pattern})\b", text, re.IGNORECASE)]
    if len(codes) != 1 or codes[0] not in evidence.OBJECTS or len(fields) != 1:
        raise ValueError("unresolved selection")
    return codes[0], fields[0]


def prepare(text, readable, mode):
    """The same authorized log and same visible question feed all three modes."""
    subject, field = select(text)
    if mode == "pair":
        family = subject.split("-")[0]
        rows = [r for r in readable if r["object"].split("-")[0] == family]
    elif mode == "object":
        rows = [r for r in readable if r["object"] == subject]
    elif mode == "field":
        rows = [r for r in readable if (r["object"], r["field"]) == (subject, field)]
    else:
        raise ValueError("unexpected retrieval mode")
    lines = [" | ".join(r[k] for k in ("id", "object", "field", "value")) for r in rows]
    messages = [{"role": "system", "content": atlas.PROMPT + "\n".join(lines)},
                {"role": "user", "content": json.dumps({"turns": [text]}, ensure_ascii=False)}]
    return messages, rows


def schedule():
    """Each mode leads once per case. Shuffle whole triples, keeping comparisons adjacent."""
    for repeat in range(1, 4):
        batch = list(enumerate(cases()))
        random.Random(8120 + repeat).shuffle(batch)
        for i, case in batch:
            start = (i + repeat - 1) % len(MODES)
            for mode in MODES[start:] + MODES[:start]:
                yield case, mode, repeat


def measure(text, readable, mode, port):
    started = time.perf_counter()
    messages, _ = prepare(text, readable, mode)
    result, form = None, "error"
    try:
        body, done = atlas.infer("glimmer-fast", port, messages)
        if not done:
            form = "limit"
        elif not isinstance(body, str) or len(body) > 8192:
            form = "invalid"
        else:
            result, form = atlas.parse(body)
    except (OSError, ValueError, TypeError, KeyError, IndexError, http.client.HTTPException):
        pass
    ms = round(1000 * (time.perf_counter() - started), 3)
    return {"ms": ms, "form": form, "output": result}


def samples(port):
    """Emit every attempt exactly once. No model text or exception message leaves measure."""
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid loopback port")
    for mode in MODES:
        warm = measure("Which station observed Foam-3?", atlas.NOTES, mode, port)
        if warm["output"] is None:
            raise RuntimeError("local warm-up failed")
    for case, mode, repeat in schedule():
        row = measure(question(case), snapshot(case), mode, port)
        yield dict(q=case.key, mode=mode, repeat=repeat, **row)


def run(path, port):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for i, row in enumerate(samples(port), 1):
            print(json.dumps(row, separators=(",", ":"), allow_nan=False), file=out)
            if i % 156 == 0:
                out.flush()
                print(i, "attempts", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="write a new trace from an already running local model")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.run is None:
        print(len({question(c) for c in cases()}), "strings,", len(list(cases())), "cases,",
              len(list(schedule())), "scheduled attempts. No inference.")
        return
    run(args.run, args.port)


if __name__ == "__main__":
    main()
