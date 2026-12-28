"""Paired questions with a plausible but misplaced observation from a second object."""
from dataclasses import dataclass
import json
from pathlib import Path
import re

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
        return ".".join((self.item, self.lang, self.wording, self.view))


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
        return dict(state="missing", answer=None, refs=[])
    if case.view == "both":
        return dict(state="conflict", answer=None, refs=sorted(refs))
    return dict(state="known", answer=RECORDS[refs[0]]["value"], refs=refs[:1])


def select(text):
    """A narrow grammar for one explicit code and one requested attribute."""
    codes = re.findall(r"(?<!\w)[A-Za-z]+-\d+[A-Za-z]?(?!\w)", text)
    fields = [name for name, pattern in FIELDS.items() if re.search(rf"\b(?:{pattern})\b", text, re.I)]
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
