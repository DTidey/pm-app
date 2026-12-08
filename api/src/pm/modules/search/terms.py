"""The search term of FND-01 (packet 037): its record-type scope and the display-number ranges.

No table and no SQL here, so the rules are unit-tested on their own.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pm.common.pagination import BIGINT_MAX

# FND-01: `T-104` matches task display IDs only, `P-104` project display IDs only. ASCII digits
# only: `\d` would accept other Unicode digits. Any other term is text (`T-`, `T-12a`, `RI-3`).
_PREFIXED = re.compile(r"([tp])-([0-9]+)", re.IGNORECASE)
_NUMBER = re.compile(r"[0-9]+")


@dataclass(frozen=True)
class SearchTerm:
    """What one trimmed term searches.

    `digits` is the display-number part, or None when no display ID is compared. `text` is
    True when names and titles are matched against the whole term.
    """

    term: str
    projects: bool
    tasks: bool
    digits: str | None
    text: bool


def parse_term(term: str) -> SearchTerm:
    prefixed = _PREFIXED.fullmatch(term)
    if prefixed is not None:
        tasks = prefixed.group(1).lower() == "t"
        return SearchTerm(term, not tasks, tasks, prefixed.group(2), text=False)
    if _NUMBER.fullmatch(term):
        return SearchTerm(term, True, True, term, text=True)
    return SearchTerm(term, True, True, None, text=True)


@dataclass(frozen=True)
class NumberMatch:
    """The exact display number and the inclusive ranges of the longer numbers that start with
    the same digits. A display ID never starts with 0, so such digits match nothing."""

    exact: int
    prefix_ranges: tuple[tuple[int, int], ...]


def number_match(digits: str) -> NumberMatch | None:
    """None when no display number can match: a leading zero, or a value over BIGINT."""
    if digits.startswith("0") or len(digits) > len(str(BIGINT_MAX)):
        return None
    value = int(digits)
    if value > BIGINT_MAX:
        return None
    ranges: list[tuple[int, int]] = []
    scale = 10
    while value * scale <= BIGINT_MAX:
        ranges.append((value * scale, min((value + 1) * scale - 1, BIGINT_MAX)))
        scale *= 10
    return NumberMatch(value, tuple(ranges))
