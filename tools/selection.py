"""Trace delivery after a verified read. All times are synthetic. No network calls."""
import argparse
import heapq
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import atlas
from scopes import ReadingRoom
from tools.verify import require

# Selection time, observation, delivery delay. See docs/selection.md.
CASES = {
    "single": ((0, "A", 90),),
    "burst": ((0, "A", 170), (20, "B", 50), (35, "A", 90)),
    "overtake": ((0, "A", 350), (150, "B", 60)),
    "return": ((0, "A", 550), (160, "B", 280), (310, "A*", 70)),
    "field": ((0, "A", 400), (150, "S", 80)),
    "denied": ((0, "A", 390), (150, "B!", 50)),
    "tie": ((0, "A", 150), (150, "B", 90)),
}
TARGET = {
    "A": ("Mica-7", "period"), "A*": ("Mica-7", "period"),
    "B": ("Mica-7B", "period"), "B!": ("Mica-7B", "period"),
    "S": ("Mica-7", "sector"),
}
# Oracle fixed independently of the host and the display policy.
EXPECTED = {
    "A": {"state": "known", "answer": "29", "refs": ["N04"]},
    "A*": {"state": "known", "answer": "31", "refs": ["N04"]},
    "B": {"state": "known", "answer": "47", "refs": ["N09"]},
    "B!": {"state": "unavailable"},
    "S": {"state": "known", "answer": "West", "refs": ["N05"]},
}
WAITS = (0, 40, 120)
POLICIES = ("any", "target", "selection")
SELECT, SEND, DELIVER = range(3)


@dataclass(frozen=True)
class Event:
    ms: int
    action: str
    source: int
    visible: int | None
    result: dict | None
    stale: bool


def accept(policy, current, source, choices):
    if policy == "any":
        return True
    if policy == "target":
        return TARGET[choices[current][1]] == TARGET[choices[source][1]]
    if policy == "selection":
        return source == current
    raise ValueError("unknown display policy")


def replay(case, wait, policy):
    """The client binds a selection number to the callback before dispatch."""
    choices = CASES[case]
    require(wait in WAITS and policy in POLICIES, "unknown replay setting")
    room = ReadingRoom()
    room.publish("night", atlas.NOTES, complete=True)
    room.grant("reader", "night", ["Mica-7", "Mica-7B"])
    queue = [(ms, SELECT, i) for i, (ms, _, _) in enumerate(choices)]
    heapq.heapify(queue)
    replies = {}
    delivered = set()
    current = visible = None
    while queue:
        ms, kind, i = heapq.heappop(queue)
        _, code, transit = choices[i]
        if kind == SELECT:
            current, visible = i, None
            if code == "A*":
                corrected = [dict(r, value="31") if r["id"] == "N04" else r for r in atlas.NOTES]
                room.publish("night", corrected, complete=True)
            elif code == "B!":
                room.revoke("reader")
            heapq.heappush(queue, (ms + wait, SEND, i))
            action = "select"
        elif kind == SEND and i != current:
            action = "skip"
        elif kind == SEND:
            obj, field = TARGET[code]
            try:
                replies[i] = room.read("reader", {"operation": "read", "subject": obj, "field": field})
            except PermissionError:
                replies[i] = {"state": "unavailable"}
            require(replies[i] == EXPECTED[code], "unexpected host result")
            heapq.heappush(queue, (ms + transit, DELIVER, i))
            action = "send"
        else:
            delivered.add(i)
            if accept(policy, current, i, choices):
                visible = i
                action = "show"
            else:
                action = "drop"

        # Check the display even before a new request has left the client.
        wanted = current if current in delivered else None
        result = replies.get(visible)
        expected = EXPECTED[choices[current][1]] if wanted is not None else None
        yield Event(ms, action, i, visible, result, visible != wanted or result != expected)
    require(len(choices) - 1 in delivered, "missing final delivery")


def summary():
    for wait in WAITS:
        failures = dict.fromkeys(POLICIES, 0)
        reads, elapsed = 0, []
        for name, choices in CASES.items():
            for policy in POLICIES:
                events = list(replay(name, wait, policy))
                failures[policy] += any(event.stale for event in events)
                if policy == "selection":
                    reads += sum(event.action == "send" for event in events)
                    (done,) = (e.ms for e in events if e.source == len(choices) - 1 and e.action == "show")
                    elapsed.append(done - choices[-1][0])
        require(failures["selection"] == 0, "a stale reply was displayed")
        yield wait, reads, median(elapsed), failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--wait", choices=WAITS, type=int, default=40)
    args = parser.parse_args()
    if args.case:
        for policy in POLICIES:
            print(f"\n{policy}  (virtual ms, event, selection, display)")
            for e in replay(args.case, args.wait, policy):
                label = "pending"
                if e.result is not None:
                    label = e.result.get("answer", e.result["state"])
                    label += "".join(f" [{ref}]" for ref in e.result.get("refs", []))
                flag = "  STALE" if e.stale else ""
                print(f"{e.ms:4}  {e.action:6}  #{e.source + 1}  {label}{flag}")
        return
    print(f"Virtual ms. Runs with any stale display out of {len(CASES)} per policy.")
    print("wait  reads  median  any  target  selection")
    for wait, reads, ms, failed in summary():
        print(f"{wait:4}  {reads:5}  {ms:6}  {failed['any']:3}  "
              f"{failed['target']:6}  {failed['selection']:9}")


if __name__ == "__main__":
    main()
