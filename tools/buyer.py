"""Replay a buyer's changing constraints against fictional chart counters, offline."""
from __future__ import annotations

from dataclasses import dataclass, replace

if __package__:
    from .pickup import NORTH, SOUTH, Choice, Offer, check, choose
else:
    from pickup import NORTH, SOUTH, Choice, Offer, check, choose


@dataclass(frozen=True)
class Plan:
    """The application has already interpreted the buyer's words."""
    choice: Choice
    counter: str
    limit: int | None = None  # hundredths of a credit, unlike pickup's whole credits
    scope: str | None = None  # one complete set or the entire purchase
    use: str = "indoor"
    owns_cover: bool = False
    excluded: frozenset[str] = frozenset()

    def __post_init__(self):
        if self.limit is not None and (type(self.limit) is not int or self.limit < 1):
            raise ValueError("use positive integer minor units")
        if self.scope not in (None, "each", "total") or self.use not in ("indoor", "field"):
            raise ValueError("unknown scope or activity")
        if type(self.owns_cover) is not bool or not isinstance(self.excluded, frozenset):
            raise ValueError("expected ownership and immutable exclusions")
        if type(self.choice.copies) is not int or self.choice.copies < 1:
            raise ValueError("expected a positive quantity")

    def quantity(self, copies: int) -> Plan:
        # Keep the original edition and expiry when changing the count.
        return replace(self, choice=replace(self.choice, copies=copies))

    def budget(self, amount: int | None, scope: str | None = None) -> Plan:
        return replace(self, limit=amount, scope=None if amount is None else (self.scope if scope is None else scope))


@dataclass(frozen=True)
class Cover:
    counter: str
    stock: int
    price: int  # hundredths of a credit


@dataclass(frozen=True)
class Result:
    status: str
    total: int | None = None
    shortfall: int = 0  # for the entire purchase
    lines: tuple[tuple[str, int, int], ...] = ()  # code, count, line amount


def calculate(plan: Plan, offers: tuple[Offer, ...], covers: tuple[Cover, ...], now: int) -> Result:
    """A failed requirement cannot be hidden by quoting the remaining lines."""
    choice = plan.choice
    copies = choice.copies
    if choice.edition.code in plan.excluded:
        return Result("confirm-change")
    if copies > 1 and plan.limit is not None and plan.scope is None:
        return Result("ask-scope")
    current = check(choice, offers, plan.counter, now)
    if current.status != "available" or current.offer is None:
        return Result(current.status)
    lines = [(choice.edition.code, copies, current.offer.unit_price * 100 * copies)]
    if plan.use == "field" and not plan.owns_cover:
        # Fictional shop rule: every field set includes one cover per chart.
        matches = [row for row in covers if row.counter == plan.counter]
        if len(matches) != 1:
            return Result("check-cover")
        row = matches[0]
        if type(row.stock) is not int or row.stock < copies or type(row.price) is not int or row.price < 1:
            return Result("check-cover")
        lines.append(("cover", copies, row.price * copies))
    total = sum(line[2] for line in lines)
    if plan.limit is not None:
        allowed = plan.limit * (copies if plan.scope == "each" else 1)
        if total > allowed:
            return Result("over-budget", total, total - allowed)
    return Result("ready", total, lines=tuple(lines))


def replay():
    offers = NORTH + SOUTH
    covers = (Cover("North", 5, 65), Cover("South", 3, 51))
    plan = Plan(choose(NORTH, 2, copies=1, expires_at=90), "North",
                use="field", excluded=frozenset({"W2"})).budget(1501)
    yield "one-field-set", calculate(plan, offers, covers, now=1)
    plan = plan.quantity(2)
    yield "two-sets", calculate(plan, offers, covers, now=2)
    plan = plan.budget(1501, "total")
    yield "north", calculate(plan, offers, covers, now=3)
    plan = replace(plan, counter="South")
    yield "south", calculate(plan, offers, covers, now=4)
    yield "already-covered", calculate(replace(plan, owns_cover=True), offers, covers, now=5)
    plan = plan.budget(1502)
    yield "adjusted-total", calculate(plan, offers, covers, now=6)
    yield "changed-mind", calculate(replace(plan, excluded=plan.excluded | {"P7"}), offers, covers, now=7)
    yield "at-expiry", calculate(plan, offers, covers, now=90)


def money(amount: int) -> str:
    whole, part = divmod(amount, 100)
    return f"{whole}.{part:02d}"


if __name__ == "__main__":
    for event, result in replay():
        values = [event, result.status]
        if result.total is not None:
            values.append("total=" + money(result.total))
        if result.shortfall:
            values.append("shortfall=" + money(result.shortfall))
        print("  ".join(values))
