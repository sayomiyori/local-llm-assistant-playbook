"""In-memory, single-threaded illustration of a one-use, read-only log operation."""
import json
from dataclasses import dataclass

import evidence


@dataclass(frozen=True)
class _Pending:
    handle: object
    book: str
    subject: str
    field: str
    supplied: str


class ReadingRoom:
    """The host supplies the authenticated reader separately from all request data.

    Grant, revoke and publish are host operations. One pending read per reader.
    Handles stay in process and never appear in prompts or model responses.
    """

    def __init__(self):
        self._books = {}
        self._access = {}
        self._pending = {}

    def publish(self, book, rows, *, complete):
        """Only a host-verified complete snapshot can establish absence."""
        if type(book) is not str or not book:
            raise ValueError("invalid log")
        # A partial or malformed refresh must also cancel any pending release.
        self._books.pop(book, None)
        for reader, pending in list(self._pending.items()):
            if pending.book == book:
                del self._pending[reader]
        if complete is not True:
            raise ValueError("snapshot unavailable")
        self._books[book] = tuple(row.copy() for row in evidence.index(rows).values())

    def grant(self, reader, book, subjects):
        allowed = frozenset(subjects)
        if (type(reader) is not str or not reader or book not in self._books
                or not allowed or not allowed <= evidence.OBJECTS):
            raise ValueError("invalid grant")
        self.revoke(reader)
        self._access[reader] = (book, allowed)

    def revoke(self, reader):
        self._access.pop(reader, None)
        self._pending.pop(reader, None)

    def _visible(self, reader, subject, field):
        grant = self._access.get(reader)
        if grant is None or grant[0] not in self._books or subject not in grant[1]:
            raise PermissionError("read unavailable")
        book, _ = grant
        # The grant covers the whole object. Do not cut a disagreement in half.
        return book, [row for row in self._books[book] if row["object"] == subject and row["field"] == field]

    def begin(self, reader, request):
        if (type(request) is not dict or set(request) != {"operation", "subject", "field"}
                or any(type(v) is not str for v in request.values())
                or request["operation"] != "read" or request["field"] not in evidence.FIELDS):
            raise PermissionError("read unavailable")
        subject, field = request["subject"], request["field"]
        book, rows = self._visible(reader, subject, field)
        pending = _Pending(object(), book, subject, field, json.dumps(rows))
        self._pending[reader] = pending
        return pending.handle, json.loads(pending.supplied)

    def finish(self, reader, handle, proposal):
        pending = self._pending.get(reader)
        if pending is None or pending.handle is not handle:
            raise PermissionError("read unavailable")
        del self._pending[reader]
        book, rows = self._visible(reader, pending.subject, pending.field)
        if book != pending.book:
            raise PermissionError("read unavailable")
        verdict = evidence.review(proposal, subject=pending.subject, field=pending.field,
                                  current=rows, supplied=json.loads(pending.supplied))
        if verdict != "pass":
            return None
        return evidence.lookup(pending.subject, pending.field, rows)

    def read(self, reader, request, *, propose=None):
        """Resolve empty or disputed selections locally. A model is optional for single facts."""
        handle, rows = self.begin(reader, request)
        try:
            if len(rows) == 1 and propose is not None:
                proposal = propose(rows)
            else:
                proposal = evidence.lookup(request["subject"], request["field"], rows)
            return self.finish(reader, handle, proposal)
        finally:
            # A failed callback may have started a newer read. Retire only this one.
            pending = self._pending.get(reader)
            if pending is not None and pending.handle is handle:
                del self._pending[reader]
