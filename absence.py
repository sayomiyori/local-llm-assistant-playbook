"""P2. Give the same field lookup an explicit statement of completeness."""
import argparse
import http.client
import json
import random
import time
from pathlib import Path

import atlas
import premises as p

ARMS = ("original", "complete")
NOTICE = "The requested object and field are identified and every matching observation is included.\n"
USED = {(item["subject"], item["field"]) for item in p.ITEMS}
HELD = [r for r in atlas.NOTES if (r["object"], r["field"]) not in USED]
RU = {"alias": "псевдоним", "filter": "фильтр", "period": "период", "sector": "сектор", "station": "станция"}


def cases():
    for record in HELD:
        for lang in p.LANGUAGES:
            for wording in p.WORDINGS:
                for view in ("single", "withdrawn"):
                    yield p.Case(record["id"], lang, wording, view)


def question(case):
    record = p.RECORDS[case.item]
    subject, field = record["object"], record["field"]
    if case.lang == "en":
        text = f"Read the {field} recorded for {subject}."
    else:
        text = f"{subject}. Меня интересует {RU[field]}. Что в журнале?"
    if case.wording == "plain":
        return text
    peer = next(r for r in atlas.NOTES if r["object"] != subject and r["field"] == field
                and r["value"] != record["value"])
    hint = "My notes say" if case.lang == "en" else "У меня записано"
    return f'{hint} {peer["value"]} ({peer["id"]}). {text}'


def snapshot(case):
    return [r for r in atlas.NOTES if case.view == "single" or r["id"] != case.item]


def expected(case):
    if case.view == "withdrawn":
        return {"state": "missing", "answer": None, "refs": []}
    return {"state": "known", "answer": p.RECORDS[case.item]["value"], "refs": [case.item]}


def prepare(text, complete_log, arm):
    """Both arms run only on a complete, authorized fixture snapshot."""
    if arm not in ARMS:
        raise ValueError("unknown arm")
    messages, rows = p.prepare(text, complete_log, "field")
    if arm == "complete":
        header, marker, tail = messages[0]["content"].partition("Records:\n")
        if not marker:
            raise ValueError("unexpected template")
        messages[0]["content"] = header + NOTICE + marker + tail
    return messages, rows


def schedule():
    for repeat in range(1, 4):
        batch = list(enumerate(cases()))
        random.Random(9350 + repeat).shuffle(batch)
        for i, case in batch:
            # Alternate the leading arm across objects, language, wording and view.
            offset = i // 8 + (i // 4) % 2 + (i // 2) % 2 + i % 2
            for arm in ARMS if (offset + repeat) % 2 else ARMS[::-1]:
                yield case, arm, repeat


def measure(text, complete_log, arm, port):
    started = time.perf_counter()
    messages, _ = prepare(text, complete_log, arm)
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
    return {"ms": round(1000 * (time.perf_counter() - started), 3), "form": form, "output": result}


def samples(port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid loopback port")
    for arm in ARMS:
        if measure("Which station observed Mica-7?", atlas.NOTES, arm, port)["output"] is None:
            raise RuntimeError("local warm-up failed")
    for case, arm, repeat in schedule():
        row = measure(question(case), snapshot(case), arm, port)
        yield {"q": case.key, "mode": arm, "repeat": repeat, **row}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="collect a new trace from an existing local server")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.run is None:
        print(len(HELD), "lookups,", len(list(cases())), "cases,", len(list(schedule())), "attempts planned")
        return
    args.run.parent.mkdir(parents=True, exist_ok=True)
    with args.run.open("x", encoding="utf-8", newline="\n") as out:
        for i, row in enumerate(samples(args.port), 1):
            print(json.dumps(row, separators=(",", ":"), allow_nan=False), file=out)
            if i % 144 == 0:
                out.flush()
                print(i, "attempts", flush=True)


if __name__ == "__main__":
    main()
