"""Check a dialogue split using only user turns. No model or network required."""
from __future__ import annotations

import argparse
import io
import json
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

Turns = tuple[str, ...]
MAX_LINE = 1024 * 1024
MAX_TURNS = 64


class InvalidInput(ValueError):
    """Fixed labels and line numbers only, even when a row contains sensitive text."""


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def _normalized(s: str) -> str:
    if not isinstance(s, str) or not s.strip() or "\0" in s:
        raise ValueError
    s.encode("utf-8")  # Reject escaped lone surrogates.
    return unicodedata.normalize("NFC", " ".join(s.split()).casefold())


def _turns(row, side: str) -> Turns:
    field = "messages" if side == "train" else "prompts"
    if not isinstance(row, dict) or set(row) != {field} or not isinstance(row[field], list):
        raise ValueError
    entries = row[field]
    if field == "prompts":
        if not 1 <= len(entries) <= MAX_TURNS:
            raise ValueError
        return tuple(_normalized(s) for s in entries)
    if not entries or len(entries) % 2 or len(entries) > 2 * MAX_TURNS:
        raise ValueError
    prompts = []
    for i, message in enumerate(entries):
        if not isinstance(message, dict) or set(message) != {"role", "content"}:
            raise ValueError
        if message["role"] != ("assistant" if i % 2 else "user"):
            raise ValueError
        value = _normalized(message["content"])
        if not i % 2:
            prompts.append(value)
    return tuple(prompts)


def _records(stream: BinaryIO, side: str):
    line = 0
    while raw := stream.readline(MAX_LINE + 1):
        line += 1
        try:
            if len(raw) > MAX_LINE:
                raise ValueError
            row = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
            turns = _turns(row, side)
        except (ValueError, RecursionError):
            raise InvalidInput(f"Invalid {side} row {line}") from None
        yield line, turns
    if not line:
        raise InvalidInput(f"Empty {side} file")


@dataclass(frozen=True)
class Report:
    train: int
    holdout: int
    findings: tuple[tuple[str, int, int], ...]
    shared_openings: int

    def summary(self) -> str:
        counts = Counter(kind for kind, _, _ in self.findings)
        return (
            f"train={self.train} holdout={self.holdout} "
            f"train_duplicates={counts['train_duplicate']} holdout_duplicates={counts['holdout_duplicate']} "
            f"same={counts['same']} train_prefix={counts['train_prefix']} "
            f"holdout_prefix={counts['holdout_prefix']} shared_openings={self.shared_openings}"
        )


def audit(train: BinaryIO, holdout: BinaryIO) -> Report:
    """Compare complete sequences and proper prefixes. Report one match per distinct holdout path."""
    paths: dict[Turns, int] = {}
    prefixes: dict[Turns, int] = {}
    controls: dict[Turns, int] = {}
    openings = set()
    issues = []
    shared = n = m = 0
    for n, turns in _records(train, "train"):
        if turns in paths:
            issues.append(("train_duplicate", paths[turns], n))
            continue
        paths[turns] = n
        openings.add(turns[0])
        for end in range(1, len(turns)):
            prefixes.setdefault(turns[:end], n)
    for m, turns in _records(holdout, "holdout"):
        if turns in controls:
            issues.append(("holdout_duplicate", controls[turns], m))
            continue
        controls[turns] = m
        if turns in paths:
            issues.append(("same", paths[turns], m))
        elif turns in prefixes:
            issues.append(("holdout_prefix", prefixes[turns], m))
        else:
            for end in range(len(turns) - 1, 0, -1):
                if turns[:end] in paths:
                    issues.append(("train_prefix", paths[turns[:end]], m))
                    break
            else:
                shared += int(turns[0] in openings)
    return Report(n, m, tuple(issues), shared)


def _stream(rows) -> io.BytesIO:
    return io.BytesIO(b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows))


def demo() -> tuple[Report, Report]:
    question = "Which star comes second, Luma or Fenn?"
    longer = "Spell its name backwards."
    sample = {"messages": [
        {"role": "user", "content": question},
        {"role": "assistant", "content": "Fenn."},
        {"role": "user", "content": longer},
        {"role": "assistant", "content": "nneF."},
    ]}
    reused = [{"prompts": [question.upper(), longer]}, {"prompts": [question]}]
    fresh = [{"prompts": ["In the list Sol, Nova, Vega, which entry follows Nova?"]}]
    return audit(_stream([sample]), _stream(reused)), audit(_stream([sample]), _stream(fresh))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="Run the embedded synthetic example")
    parser.add_argument("train", type=Path, nargs="?")
    parser.add_argument("holdout", type=Path, nargs="?")
    args = parser.parse_args(argv)
    if args.demo:
        if args.train or args.holdout:
            parser.error("Use --demo on its own")
        reused, fresh = demo()
        print("Reused", reused.summary())
        print("Separate", fresh.summary())
        return int(reused.findings != (("same", 1, 1), ("holdout_prefix", 1, 2)) or bool(fresh.findings))
    if args.train is None or args.holdout is None:
        parser.error("Pass both files or use --demo")
    try:
        if not (args.train.is_file() and args.holdout.is_file()):
            raise OSError
        with args.train.open("rb") as left, args.holdout.open("rb") as right:
            report = audit(left, right)
    except OSError:
        print("Could not read the two local files", file=sys.stderr)
        return 2
    except InvalidInput as exc:
        print(exc, file=sys.stderr)
        return 2
    print(report.summary())
    for issue in report.findings[:10]:
        print(*issue)
    return int(bool(report.findings))


if __name__ == "__main__":
    sys.exit(main())
