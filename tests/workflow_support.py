"""Shared checks for the GitHub workflow tests -- packet 020-setup-uv-line.

setup-uv publishes only full version tags, so the workflows pin `vX.Y.Z`. The tests accept any
tag on the 10 line. A major update still fails on purpose (DEC-11).
"""

from __future__ import annotations

import re

SETUP_UV = "astral-sh/setup-uv@<v10 line>"
_SETUP_UV_LINE = re.compile(r"astral-sh/setup-uv@v10\.[0-9]+\.[0-9]+")


def is_setup_uv_line(uses: str) -> bool:
    """Whether a `uses` value is a full setup-uv tag on the 10 line."""
    return _SETUP_UV_LINE.fullmatch(uses) is not None


def mask_setup_uv(uses: list[str]) -> list[str]:
    """Replace each setup-uv value on the 10 line with SETUP_UV. Other values stay unchanged."""
    return [SETUP_UV if is_setup_uv_line(value) else value for value in uses]
