"""Release branches of the owner in the auto-approve workflow -- packet 145-release-auto-approve."""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import pytest
import yaml

OWN_PRS = Path(".github/workflows/auto-approve-own-prs.yml")
OWNER_CHECK = "github.event.pull_request.user.login == github.repository_owner"
PREFIX_TERM = re.compile(r"startsWith\(github\.event\.pull_request\.head\.ref, '([^']*)'\)")
ALLOWED_PREFIXES = ["hermes/", "codex/", "release/"]
OWNER = "DTidey"


def _condition() -> str:
    workflow = yaml.safe_load(OWN_PRS.read_text(encoding="utf-8"))
    condition = workflow["jobs"]["auto-approve"]["if"]
    assert isinstance(condition, str)
    return condition


def approved_prefixes(condition: str) -> list[str]:
    """Prefixes of `<owner check> && (<prefix> || ...)`. Any other shape fails."""
    head = f"{OWNER_CHECK} && ("
    assert condition.startswith(head) and condition.endswith(")"), condition
    terms = condition[len(head) : -1].split(" || ")
    matches = [PREFIX_TERM.fullmatch(term) for term in terms]
    assert all(matches), terms
    return [match.group(1) for match in matches if match]


def approves(condition: str, author: str, head_ref: str) -> bool:
    """What the job condition decides for one PR of the repository owner `OWNER`."""
    prefixes = approved_prefixes(condition)
    return author == OWNER and any(head_ref.startswith(prefix) for prefix in prefixes)


# AC1, AC2: the owner check stays and the prefixes are exactly hermes/, codex/ and release/
def test_condition_has_owner_check_and_three_prefixes() -> None:
    assert approved_prefixes(_condition()) == ALLOWED_PREFIXES


# AC1: a release PR of the owner is approved, as are hermes/ and codex/ PRs
@pytest.mark.parametrize("head_ref", ["release/0.3.0", "hermes/packet-145-x", "codex/fix"])
def test_owner_branches_approved(head_ref: str) -> None:
    assert approves(_condition(), OWNER, head_ref)


# AC2 adversarial: other authors and other prefixes are not approved
@pytest.mark.parametrize(
    ("author", "head_ref"),
    [
        ("someone-else", "release/0.3.0"),
        ("dependabot[bot]", "release/0.3.0"),
        (OWNER, "release-0.3.0"),
        (OWNER, "releases/0.3.0"),
        (OWNER, "feature/release/0.3.0"),
        (OWNER, "main"),
    ],
    ids=["other-user", "bot", "no-slash", "plural", "nested", "main"],
)
def test_adversarial_other_prs_not_approved(author: str, head_ref: str) -> None:
    assert not approves(_condition(), author, head_ref)


# AC2 adversarial: a widened or weakened condition is detected
@pytest.mark.parametrize(
    "mutate",
    [
        lambda c: c.replace("'release/'", "'release'"),
        lambda c: c.replace("'release/'", "''"),
        lambda c: c[:-1] + " || startsWith(github.event.pull_request.head.ref, 'feature/'))",
    ],
    ids=["release-no-slash", "empty-prefix", "extra-prefix"],
)
def test_adversarial_widened_prefixes_detected(mutate: Callable[[str], str]) -> None:
    mutated = mutate(_condition())
    assert mutated != _condition()
    assert approved_prefixes(mutated) != ALLOWED_PREFIXES


# AC2 adversarial: an owner check joined with || or dropped fails the shape check
@pytest.mark.parametrize(
    "mutate",
    [
        lambda c: c.replace(" && (", " || (", 1),
        lambda c: c.split(" && ", 1)[1],
        lambda c: c.replace("github.repository_owner", "github.actor"),
    ],
    ids=["or-owner", "owner-lost", "actor"],
)
def test_adversarial_owner_check_detected(mutate: Callable[[str], str]) -> None:
    with pytest.raises(AssertionError):
        approved_prefixes(mutate(_condition()))
