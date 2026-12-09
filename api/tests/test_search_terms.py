"""The search term parser -- packet 037 AC2 to AC4 (FND-01 display-ID lookup rules)."""

from __future__ import annotations

import pytest

from pm.common.pagination import BIGINT_MAX
from pm.modules.search.terms import NumberMatch, SearchTerm, number_match, parse_term


# AC2: `T-` searches task display IDs only and `P-` project display IDs only, in any case
@pytest.mark.parametrize(
    ("term", "projects", "tasks"),
    [("T-1042", False, True), ("t-1042", False, True), ("P-7", True, False), ("p-7", True, False)],
)
def test_prefixed_terms(term: str, projects: bool, tasks: bool) -> None:
    parsed = parse_term(term)
    assert parsed == SearchTerm(term, projects, tasks, term[2:], text=False)


# AC3: a number alone searches both display numbers and the text
def test_number_alone() -> None:
    assert parse_term("104") == SearchTerm("104", True, True, "104", text=True)


# AC2, round 2 (FND-01): every `T-` or `P-` term is a display-ID term. An empty suffix matches
# every display ID of that type. Any other suffix that is not ASCII digits matches nothing
@pytest.mark.parametrize(("term", "projects", "tasks"), [("T-", False, True), ("p-", True, False)])
def test_empty_suffix_matches_every_id(term: str, projects: bool, tasks: bool) -> None:
    assert parse_term(term) == SearchTerm(term, projects, tasks, None, text=False, every_id=True)


@pytest.mark.parametrize(
    "term", ["T-12a", "T-12 report", "t- 12", "P-x", "T-\u0661\u0662", "T--1", "P-12.5", "T-%"]
)
def test_invalid_suffix_matches_nothing(term: str) -> None:
    parsed = parse_term(term)
    assert parsed.digits is None
    assert not parsed.text
    assert not parsed.every_id


# AC4: RI-, mixed terms, a UUID and other Unicode digits are text only
@pytest.mark.parametrize(
    "term",
    [
        "RI-12",
        "T 12",
        "TP-12",
        "١٢",  # Arabic-Indic digits are not display-ID digits
        "-12",
    ],
)
def test_text_terms(term: str) -> None:
    assert parse_term(term) == SearchTerm(term, True, True, None, text=True)


# AC4, round 4 (FND-01, David, PM-19 A): a term in the canonical UUID form is no search term.
# It matches no display ID and no text. Near-UUID text stays text
@pytest.mark.parametrize(
    "term",
    ["019ae4c0-0000-7000-8000-000000000201", "019AE4C0-0000-7000-8000-00000000020A"],
)
def test_uuid_term_matches_nothing(term: str) -> None:
    assert parse_term(term) == SearchTerm(term, True, True, None, text=False)


@pytest.mark.parametrize("term", ["019ae4c0-0000-7000-8000", "019ae4c00000700080000000000000201"])
def test_near_uuid_is_text(term: str) -> None:
    assert parse_term(term) == SearchTerm(term, True, True, None, text=True)


def test_number_ranges() -> None:
    found = number_match("104")
    assert found is not None
    assert found.exact == 104
    assert found.prefix_ranges[:3] == ((1040, 1049), (10400, 10499), (104000, 104999))
    # Every range stays inside BIGINT, and the last one is clipped to it.
    assert all(low <= high <= BIGINT_MAX for low, high in found.prefix_ranges)


# Adversarial: a leading zero matches no display ID, because no display ID has one
@pytest.mark.parametrize("digits", ["0", "0104", "00"])
def test_leading_zero_matches_nothing(digits: str) -> None:
    assert number_match(digits) is None


# Adversarial: digits beyond BIGINT never reach PostgreSQL as an integer (no overflow error)
@pytest.mark.parametrize("digits", [str(BIGINT_MAX + 1), "9" * 19, "1" * 20, "1" * 200])
def test_too_large_matches_nothing(digits: str) -> None:
    assert number_match(digits) is None


def test_largest_number_has_no_prefix_range() -> None:
    assert number_match(str(BIGINT_MAX)) == NumberMatch(BIGINT_MAX, ())


def test_prefix_ranges_are_exactly_the_longer_numbers() -> None:
    """Brute force on small numbers: a range member starts with the digits and is longer."""
    found = number_match("12")
    assert found is not None
    covered = {n for low, high in found.prefix_ranges[:3] for n in range(low, high + 1)}
    expected = {n for n in range(1, 100_000) if str(n).startswith("12") and n != 12}
    assert covered == expected
