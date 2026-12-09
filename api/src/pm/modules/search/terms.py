"""The search term of FND-01 (packet 037): its record-type scope and the display-number ranges.

No table and no SQL here, so the rules are unit-tested on their own.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from pm.common.pagination import BIGINT_MAX

# FND-01: a term with the `T-` prefix matches task display IDs only, a term with `P-` project
# display IDs only, in any case. Round 2: the prefix decides the scope of every such term. ASCII
# digits only: `\d` would accept other Unicode digits. `RI-3` and other terms are text.
_PREFIXES = {"t-": "task", "p-": "project"}
_NUMBER = re.compile(r"[0-9]+")
# FND-01: a canonical ID must not operate as a search term. Round 4 (David, PM-19 A): a term in
# the canonical UUID form, in any case, matches no display ID and no text.
_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE)


@dataclass(frozen=True)
class SearchTerm:
    """What one trimmed term searches.

    `digits` is the display-number part, or None when no display number is compared. `text` is
    True when names and titles are matched against the whole term. `every_id` is True for `T-`
    or `P-` alone: every display ID of that type starts with it. A prefixed term with neither
    digits nor `every_id` matches nothing. So does a term in the canonical UUID form.
    """

    term: str
    projects: bool
    tasks: bool
    digits: str | None
    text: bool
    every_id: bool = False


def parse_term(term: str) -> SearchTerm:
    record_type = _PREFIXES.get(term[:2].lower())
    if record_type is not None:
        tasks = record_type == "task"
        suffix = term[2:]
        if suffix == "":
            return SearchTerm(term, not tasks, tasks, None, text=False, every_id=True)
        digits = suffix if _NUMBER.fullmatch(suffix) else None
        return SearchTerm(term, not tasks, tasks, digits, text=False)
    if _UUID.fullmatch(term):
        return SearchTerm(term, True, True, None, text=False)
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
