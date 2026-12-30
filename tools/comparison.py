"""Compare two fictional pocket charts in the reader's order, offline."""
from __future__ import annotations

from dataclasses import dataclass, replace

if __package__:
    from .pickup import NORTH, POCKET, SOUTH, Edition, Offer, quote
else:
    from pickup import NORTH, POCKET, SOUTH, Edition, Offer, quote


@dataclass(frozen=True)
class Comparison:
    first: Edition
    second: Edition

    def __post_init__(self):
        if self.first.code == self.second.code or self.first.format != self.second.format:
            raise ValueError("choose two different chart codes in one format")

    def prices(self, rows: tuple[Offer, ...], counter: str, copies: int = 1):
        """Price the same number of copies of either chart, in whole credits."""
        totals = []
        for edition in (self.first, self.second):
            answer = quote(edition, rows, counter, copies)
            if answer.status != "available":
                return f"{edition.code} {answer.status}"
            totals.append(answer.offer.unit_price * copies)
        a, b = totals
        cheaper = self.first if a < b else self.second
        result = "equal" if a == b else f"{cheaper.code} costs {abs(a - b)} less"
        return f"{self.first.code} {a}, {self.second.code} {b} ({result})"


OTHER = Edition("R3", "spring", "pocket")
PAIR = Comparison(POCKET, OTHER)
# The cheaper wall chart at North and the reversed row order at South
# must have no effect on which two editions appear in the comparison.
ROWS = NORTH + (Offer(OTHER, "North", 4, 10), Offer(OTHER, "South", 2, 6)) + SOUTH


if __name__ == "__main__":
    print("North", PAIR.prices(ROWS, "North"))
    print("South", PAIR.prices(ROWS, "South"))
    print("Two copies", PAIR.prices(ROWS, "South", 2))
    print("Three copies", PAIR.prices(ROWS, "South", 3))
    revised = tuple(replace(x, unit_price=7) if x.edition == OTHER else x for x in ROWS)
    print("New prices", PAIR.prices(revised, "South", 2))
