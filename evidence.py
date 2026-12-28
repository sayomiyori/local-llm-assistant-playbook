"""Check a structured proposal against the currently readable astronomy log."""
import json

import atlas

# An observation may be revised or withdrawn. Its ID cannot move to another field.
IDENTITY = {r["id"]: (r["object"], r["field"]) for r in atlas.NOTES}
OBJECTS = {obj for obj, _ in IDENTITY.values()}
FIELDS = {field for _, field in IDENTITY.values()}
VALUES = {(r["field"], r["value"]) for r in atlas.NOTES}


def index(records):
    """Fail closed on inconsistent application data, before drawing any conclusion."""
    if type(records) not in (list, tuple):
        raise ValueError("expected an observation list")
    by_id = {}
    facts = set()
    for row in records:
        if type(row) is not dict or set(row) != {"id", "object", "field", "value"}:
            raise ValueError("unexpected record")
        if any(type(v) is not str for v in row.values()):
            raise ValueError("invalid record type")
        ref = row["id"]
        if ref in by_id or IDENTITY.get(ref) != (row["object"], row["field"]):
            raise ValueError("ambiguous or unknown source identity")
        if (row["field"], row["value"]) not in VALUES:
            raise ValueError("unknown observation value")
        # A snapshot must be usable as a whole, even for fields we have not read yet.
        fact = row["object"], row["field"], row["value"]
        if fact in facts:
            raise ValueError("duplicate observations outside this contract")
        facts.add(fact)
        by_id[ref] = row
    return by_id


def lookup(subject, field, records):
    """Resolve a trusted, explicit selection using all current authorized rows."""
    return _resolve(subject, field, index(records))


def _resolve(subject, field, by_id):
    if subject not in OBJECTS or field not in FIELDS:
        raise ValueError("resolve the selection before lookup")
    matches = [r for r in by_id.values()
               if (r["object"], r["field"]) == (subject, field)]
    if not matches:
        return {"state": "missing", "answer": None, "refs": []}
    if len(matches) == 1:
        return {"state": "known", "answer": matches[0]["value"], "refs": [matches[0]["id"]]}
    return {"state": "conflict", "answer": None, "refs": sorted(r["id"] for r in matches)}


def normalize(proposal):
    """Return only closed-set fields, including on the diagnostic path."""
    if type(proposal) is not dict or type(proposal.get("refs")) is not list:
        return None
    try:
        cleaned, _ = atlas.parse(json.dumps(proposal, allow_nan=False))
    except (ValueError, TypeError, RecursionError):
        return None
    return cleaned


def review(proposal, *, subject, field, current, supplied):
    """Return one decision. Only 'pass' permits display of the structured answer.

    current is the authorized snapshot, supplied is the subset sent to the model.
    Both come from the application. Neither is extracted from the model's JSON.
    """
    proposal = normalize(proposal)
    if proposal is None:
        return "format"

    latest = index(current)
    expected = _resolve(subject, field, latest)
    visible = index(supplied)
    if any(latest.get(k) != row for k, row in visible.items()):
        return "changed_context"
    if not set(proposal["refs"]) <= visible.keys():
        return "not_supplied"
    if any(visible[k]["object"] != subject for k in proposal["refs"]):
        return "other_object"
    if any(visible[k]["field"] != field for k in proposal["refs"]):
        return "other_field"
    for key in ("state", "answer", "refs"):
        if proposal[key] != expected[key]:
            return key
    return "pass"
