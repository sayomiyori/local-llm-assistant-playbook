"""An editor compares two imaginary pocket charts. Run with plain Python."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Printing:
    chart: str
    season: str


@dataclass(frozen=True)
class Sticker:
    series: str
    number: str
    edition: Printing


def identify(series, number, stickers):
    """Look up one copy by the label on its cover. Ignore shelf and carton labels."""
    if series != "cover" or not isinstance(number, str) or not number.strip():
        return None
    matches = {s.edition for s in stickers if (s.series, s.number) == (series, number)}
    return next(iter(matches)) if len(matches) == 1 else None


def check_cover(printed, number, stickers):
    """Keep a missing scan separate from an actual disagreement with the printed edition."""
    catalogued = identify("cover", number, stickers)
    if not catalogued or not isinstance(printed, Printing) or not printed.chart or not printed.season:
        return "unresolved"
    return "consistent" if catalogued == printed else "conflict"


@dataclass(frozen=True)
class Reading:
    printing: Printing
    feature: str
    page: str
    present: bool
    revision: str = "first proof"


SPRING = Printing("R3", "spring")
AUTUMN = Printing("R3", "autumn")
INSET = Reading(SPRING, "named stars", "inset", True)
KEY = Reading(SPRING, "symbol key", "back cover", True)


def consult(printing, feature, readings, checked):
    """The editor signs off on the precise set of readings for one question."""
    relevant = frozenset(r for r in readings if r.printing == printing and r.feature == feature)
    if not relevant:
        return "unknown"
    answers = {r.present for r in relevant}
    if len(answers) > 1:
        return "disputed"
    if relevant not in checked:
        return "needs review"
    return "yes" if answers == {True} else "no"


if __name__ == "__main__":
    signed = {frozenset([INSET]), frozenset([KEY])}
    shelf = [INSET, KEY]
    print("Spring labels:", consult(SPRING, "named stars", shelf, signed))
    print("Autumn labels:", consult(AUTUMN, "named stars", shelf, signed))
    shelf.append(Reading(SPRING, "named stars", "index", False))
    for feature in ["named stars", "symbol key"]:
        print("Spring", feature, consult(SPRING, feature, shelf, signed))
