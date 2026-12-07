"""The setup-uv line check -- packet 020-setup-uv-line (AC1, AC2, AC4)."""

from __future__ import annotations

import pytest
from workflow_support import SETUP_UV, is_setup_uv_line, mask_setup_uv

ACTION = "astral-sh/setup-uv"


# AC1, AC4: every full tag on the 10 line passes
@pytest.mark.parametrize("tag", ["v10.4.1", "v10.4.2", "v10.5.0", "v10.10.12"])
def test_setup_uv_line_accepts(tag: str) -> None:
    assert is_setup_uv_line(f"{ACTION}@{tag}")


# AC1, AC4: another major line, a short tag, a pre-release, a SHA, a branch or another owner fails
@pytest.mark.parametrize(
    "uses",
    [
        f"{ACTION}@v11.0.0",
        f"{ACTION}@v9.9.9",
        f"{ACTION}@v10",
        f"{ACTION}@v10.4",
        f"{ACTION}@v10.4.2-rc1",
        f"{ACTION}@v10.4.2.1",
        f"{ACTION}@0c5e2b8115b80b4c7c5ddf6ffdd634974642d182",
        f"{ACTION}@main",
        "astral-sh-fork/setup-uv@v10.4.2",
        "fork/astral-sh/setup-uv@v10.4.2",
        f"{ACTION}-fork@v10.4.2",
        f"{ACTION}@10.4.2",
        f"{ACTION}@V10.4.2",
        f"{ACTION}@v10.4.2\n",
        f" {ACTION}@v10.4.2",
        f"{ACTION}@v1\u0660.4.2",  # Arabic-Indic digit zero: `\d` would accept it
    ],
)
def test_adversarial_setup_uv_line_rejects(uses: str) -> None:
    assert not is_setup_uv_line(uses)


# AC2: only the setup-uv value is masked, and the order stays
def test_mask_setup_uv() -> None:
    uses = ["actions/checkout@v7", f"{ACTION}@v10.4.2", "actions/setup-node@v7"]
    assert mask_setup_uv(uses) == ["actions/checkout@v7", SETUP_UV, "actions/setup-node@v7"]


# Review round 2: no text a workflow can hold equals the placeholder, not even its own repr or
# the old string placeholder of round 1
@pytest.mark.parametrize("text", [f"{ACTION}@<v10 line>", repr(SETUP_UV), f"{ACTION}@{SETUP_UV!r}"])
def test_adversarial_placeholder_text_is_not_the_placeholder(text: str) -> None:
    assert not is_setup_uv_line(text)
    assert text != SETUP_UV
    uses = ["actions/checkout@v7", text, "actions/setup-node@v7"]
    assert mask_setup_uv(uses) == uses
    assert mask_setup_uv(uses) != ["actions/checkout@v7", SETUP_UV, "actions/setup-node@v7"]


# AC4: a tag off the 10 line stays unmasked, so the list comparison of a workflow test fails
@pytest.mark.parametrize("tag", ["v11.0.0", "v10.4", "main"])
def test_adversarial_mask_keeps_other_lines(tag: str) -> None:
    uses = ["actions/checkout@v7", f"{ACTION}@{tag}", "actions/setup-node@v7"]
    assert mask_setup_uv(uses) == uses
    assert SETUP_UV not in mask_setup_uv(uses)
