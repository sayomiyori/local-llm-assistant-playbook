"""Replay a pickup question with a reordered list of fictional star charts.

The caller supplies the visible order and a monotonic clock. No model or network.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Edition:
    code: str
    printing: str
    format: str


@dataclass(frozen=True)
class Offer:
    edition: Edition
    location: str
    available: int
    unit_price: int  # whole credits in this example


@dataclass(frozen=True)
class Choice:
    edition: Edition
    copies: int
    expires_at: int  # virtual seconds on the same clock as the displayed list


@dataclass(frozen=True)
class Answer:
    status: str
    offer: Offer | None = None


def choose(shown: tuple[Offer, ...], rank: int, copies: int, expires_at: int) -> Choice:
    """Resolve the one-based rank once, while the actual list is available."""
    if type(rank) is not int or rank < 1 or rank > len(shown):
        raise ValueError("rank outside the displayed list")
    if type(copies) is not int or copies < 1:
        raise ValueError("expected a positive copy count")
    return Choice(shown[rank - 1].edition, copies, expires_at)


def check(choice: Choice, rows: tuple[Offer, ...], location: str, now: int) -> Answer:
    """Return a quote only for the same edition at the requested counter."""
    if now >= choice.expires_at:
        return Answer("expired")
    matches = [row for row in rows
               if row.location == location and row.edition.code == choice.edition.code]
    if len(matches) != 1:
        return Answer("missing" if not matches else "ambiguous")
    row = matches[0]
    if row.edition != choice.edition:
        return Answer("changed")
    if type(row.available) is not int or row.available < 0:
        return Answer("unknown-stock")
    if not row.available:
        return Answer("sold-out", row)
    if row.available < choice.copies:
        return Answer("short", row)
    if type(row.unit_price) is not int or row.unit_price <= 0:
        return Answer("unknown-price")
    return Answer("available", row)


POCKET = Edition("P7", "spring", "pocket")
WALL = Edition("W2", "spring", "wall")
NORTH = (Offer(WALL, "North", 5, 6), Offer(POCKET, "North", 1, 8))
SOUTH = (Offer(POCKET, "South", 3, 7), Offer(WALL, "South", 8, 9))


def examples():
    # A question about the binding changes neither the requested format nor the count.
    pick = choose(NORTH, rank=2, copies=2, expires_at=60)
    pocket, wall = SOUTH
    reissued = replace(pocket, edition=replace(POCKET, printing="autumn"))
    empty = replace(pocket, available=0)
    cases = (
        ("original", NORTH, "North", 2),
        ("reordered", SOUTH, "South", 7),
        ("sold-out", (empty, wall), "South", 8),
        ("missing", (wall,), "South", 9),
        ("reissued", (reissued, wall), "South", 10),
        ("duplicate", (pocket, empty, wall), "South", 11),
        ("boundary", SOUTH, "South", 60),
    )
    for name, rows, place, now in cases:
        yield name, check(pick, rows, place, now)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=["all", *(name for name, _ in examples())], default="all")
    args = parser.parse_args()
    north = " ".join(row.edition.code for row in NORTH)
    south = " ".join(row.edition.code for row in SOUTH)
    print(f"North: {north} | select #2, two copies | South: {south}")
    print("Selecting #2 again at South would give", SOUTH[1].edition.code)
    for name, answer in examples():
        if args.case not in ("all", name):
            continue
        row = answer.offer
        result = [name, answer.status]
        if row:
            result.extend((row.edition.code, row.location, f"stock={row.available}"))
            if answer.status == "available":
                result.append(f"unit={row.unit_price}")
        print(" ".join(result))


if __name__ == "__main__":
    main()
