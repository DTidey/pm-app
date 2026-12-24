"""The select option palette of the field screens -- packet 099 AC5 (CSP-01).

The API accepts a palette name only (`OptionColour`, packet 084). The web sends the same names,
and each name maps to a pair of theme tokens with 4.5:1 or more (WCAG 2.2 AA).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from test_design_tokens import contrast

from pm.modules.fields.enums import OptionColour

WEB = Path("web/src")
API_NAMES = [colour.value for colour in OptionColour]


def _theme() -> dict[str, str]:
    text = (WEB / "styles/theme.css").read_text("utf-8")
    return dict(re.findall(r"(--color-option-[a-z-]+):\s*(#[0-9a-f]{6});", text))


def test_web_palette_is_the_api_palette_in_order() -> None:
    source = (WEB / "fieldsApi.ts").read_text("utf-8")
    block = re.search(r"export const OPTION_COLOURS = \[(.*?)\] as const;", source, re.S)
    assert block, "fieldsApi.ts has no OPTION_COLOURS list"
    assert re.findall(r'"([a-z]+)"', block.group(1)) == API_NAMES


@pytest.mark.parametrize("name", API_NAMES)
def test_each_palette_name_has_a_readable_token_pair(name: str) -> None:
    theme = _theme()
    text, soft = theme[f"--color-option-{name}"], theme[f"--color-option-{name}-soft"]
    assert contrast(text, soft) >= 4.5
    assert contrast(text, "#fffdf9") >= 4.5  # the card surface


@pytest.mark.parametrize("name", API_NAMES)
def test_each_palette_name_has_a_badge_variant(name: str) -> None:
    badge = (WEB / "components/ui/badge.tsx").read_text("utf-8")
    assert f'"option-{name}": "bg-option-{name}-soft text-option-{name}"' in badge


def test_the_palette_has_no_other_token() -> None:
    names = {key.removeprefix("--color-option-").removesuffix("-soft") for key in _theme()}
    assert names == set(API_NAMES)


def test_the_field_screens_send_no_css() -> None:
    """CSP-01: no inline style and no colour value in the field screen sources."""
    for path in sorted(WEB.glob("Field*.tsx")) + [WEB / "fieldsApi.ts", WEB / "fieldDraft.ts"]:
        text = path.read_text("utf-8")
        assert "style=" not in text, path
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(|hsl\(", text), path
