"""P3. Measure a read that bypasses generation on verified absence against direct lookup."""
import argparse
import json
import time
from pathlib import Path

import absence
import atlas
import evidence
import premises
from scopes import ReadingRoom

MODES = ("hybrid", "direct")


def schedule():
    # Keep the P2 cases and original-arm ordering. Alternate which policy runs first.
    slot = 0
    for case, arm, n in absence.schedule():
        if arm == "original":
            for mode in MODES if slot % 2 == 0 else MODES[::-1]:
                yield case, mode, n
            slot += 1


def room_for(rows):
    """Load a complete, generated fixture. Never use a ranked retrieval page here."""
    room = ReadingRoom()
    room.publish("log", rows, complete=True)
    room.grant("reader", "log", evidence.OBJECTS)
    return room


def dispatch(room, text, mode, generate):
    """The host binds a reader. Only a selected, readable single fact reaches generate."""
    if mode not in MODES:
        raise ValueError("unexpected policy")
    subject, field = premises.select(text)
    request = {"operation": "read", "subject": subject, "field": field}
    call = None

    def propose(rows):
        nonlocal call
        if call is not None:
            raise RuntimeError("only one proposal is allowed")
        raw = generate(text, rows)
        call = {"form": "invalid", "output": None}
        if type(raw) is dict:
            form = raw.get("form")
            if form in ("limit", "error", "invalid"):
                call["form"] = form
            elif form in ("bare", "fenced"):
                clean = evidence.normalize(raw.get("output"))
                if clean is not None:
                    call = {"form": form, "output": clean}
        return call["output"]

    output = room.read("reader", request, propose=propose if mode == "hybrid" else None)
    if call is None:
        return {"calls": 0, "form": "lookup", "proposal": None, "output": output}
    return {"calls": 1, "form": call["form"], "proposal": call["output"], "output": output}


def samples(port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid loopback port")

    def generate(text, rows):
        return premises.measure(text, rows, "field", port)

    warm = room_for(atlas.NOTES)
    for mode in MODES:
        if dispatch(warm, "Which station observed Mica-7?", mode, generate)["output"] is None:
            raise RuntimeError("warm-up failed")
    for case, mode, n in schedule():
        text = absence.question(case)
        room = room_for(absence.snapshot(case))
        start = time.perf_counter_ns()
        response = dispatch(room, text, mode, generate)
        ms = (time.perf_counter_ns() - start) / 1_000_000
        yield {"q": case.key, "mode": mode, "repeat": n, "ms": ms, **response}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, help="execute a new local paired run")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    if args.run is None:
        print(len(list(schedule())), "reads scheduled. No inference.")
        return
    args.run.parent.mkdir(parents=True, exist_ok=True)
    with args.run.open("x", encoding="utf-8", newline="\n") as out:
        for i, row in enumerate(samples(args.port), 1):
            print(json.dumps(row, separators=(",", ":"), allow_nan=False), file=out)
            if i % 144 == 0:
                out.flush()
                print(i, "reads", flush=True)


if __name__ == "__main__":
    main()
