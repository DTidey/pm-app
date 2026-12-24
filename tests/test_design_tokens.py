"""Design system: Tailwind CSS v4, shadcn/ui on Base UI and the Studio look -- packet 064.

jsdom applies no stylesheet, so the Vitest tests check structure, names and roles. This file
checks the stylesheet, the tokens and their contrast, the components and the dependency list.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

WEB = Path("web")
STYLES = WEB / "src/styles"
UI = WEB / "src/components/ui"

# The Studio values of docs/design/studio-mockup.html ([data-dir="b"], density comfortable).
STUDIO_TOKENS = {
    "--color-background": "#f7f5f1",
    "--color-foreground": "#1f1d1a",
    "--color-card": "#fffdf9",
    "--color-muted": "#efebe3",
    "--color-muted-foreground": "#6b655c",
    "--color-border": "#e2dccf",
    "--color-border-strong": "#cfc6b5",
    "--color-input": "#857d70",
    "--color-primary": "#0f6b62",
    "--color-primary-foreground": "#ffffff",
    "--color-accent": "#dcefeb",
    "--color-ring": "#0f6b62",
    "--color-destructive": "#a8321f",
    "--color-todo": "#0f6b62",
    "--color-todo-soft": "#e5eeec",
    "--color-progress": "#94600a",
    "--color-progress-soft": "#f8ecd2",
    "--color-blocked": "#a8321f",
    "--color-blocked-soft": "#f7e3dd",
    "--color-done": "#2f7a3a",
    "--color-done-soft": "#e4f1e2",
    "--radius-card": "10px",
    "--radius-control": "6px",
    "--spacing-board": "14px",
    "--spacing-card-y": "12px",
    "--spacing-card-x": "14px",
}

# (foreground token, background token, the WCAG 2.2 AA minimum)
CONTRAST_PAIRS = [
    ("foreground", "background", 4.5),
    ("foreground", "card", 4.5),
    ("muted-foreground", "background", 4.5),
    ("muted-foreground", "card", 4.5),
    ("muted-foreground", "muted", 4.5),
    ("primary", "card", 4.5),
    ("primary", "background", 4.5),
    ("primary-foreground", "primary", 4.5),
    ("todo", "todo-soft", 4.5),
    ("progress", "progress-soft", 4.5),
    ("blocked", "blocked-soft", 4.5),
    ("done", "done-soft", 4.5),
    ("done", "background", 4.5),
    ("destructive", "background", 4.5),
    ("destructive", "card", 4.5),
    ("input", "card", 3.0),
    ("input", "background", 3.0),
    ("ring", "muted", 3.0),
    ("ring", "card", 3.0),
    # Round 3: the dashed border of a dragged card against the column.
    ("primary", "muted", 3.0),
]

UI_COMPONENTS = [
    "button",
    "input",
    "textarea",
    "native-select",
    "label",
    "badge",
    "card",
    "collapsible",
]


def _theme() -> dict[str, str]:
    text = (STYLES / "theme.css").read_text("utf-8")
    block = re.search(r"@theme\s*\{(.*?)\n\}", text, re.S)
    assert block, "theme.css has no @theme rule"
    return dict(re.findall(r"(--[a-z0-9-]+):\s*([^;]+);", block.group(1)))


def _index() -> str:
    return (STYLES / "index.css").read_text("utf-8")


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


# AC1: the approved packages only. Radix, clsx, tailwind-merge, class-variance-authority, the
# shadcn CLI package, tw-animate-css and web fonts are absent from package.json and the lock.
@pytest.mark.parametrize(
    "name",
    [
        "radix-ui",
        "clsx",
        "tailwind-merge",
        "class-variance-authority",
        "shadcn",
        "tw-animate-css",
        "@fontsource-variable/geist",
    ],
)
def test_removed_packages_are_absent(name: str) -> None:
    package = json.loads((WEB / "package.json").read_text("utf-8"))
    lock = json.loads((WEB / "package-lock.json").read_text("utf-8"))
    assert name not in package.get("dependencies", {})
    assert name not in package.get("devDependencies", {})
    assert not [key for key in lock["packages"] if key.endswith(f"node_modules/{name}")]
    assert not [key for key in lock["packages"] if "node_modules/@radix-ui/" in key]
    assert "overrides" not in package


# AC2: Tailwind CSS v4 builds the one stylesheet. The Vite plugin is on, and the entry
# stylesheet imports Tailwind and the tokens. The plain styles.css of packet 013 is gone.
def test_tailwind_builds_the_styles() -> None:
    config = (WEB / "vite.config.ts").read_text("utf-8")
    assert 'import tailwindcss from "@tailwindcss/vite";' in config
    assert re.search(r"plugins:\s*\[react\(\),\s*tailwindcss\(\)", config)
    css = _index()
    assert css.index('@import "tailwindcss";') < css.index('@import "./theme.css";')
    assert not (WEB / "src/styles.css").exists()
    main = (WEB / "src/main.tsx").read_text("utf-8")
    assert 'import "./styles/index.css";' in main


# AC2 adversarial: no CDN, no web font and no remote import in the stylesheets (CSP-01).
def test_stylesheets_load_nothing_remote() -> None:
    for path in STYLES.glob("*.css"):
        text = path.read_text("utf-8")
        assert "http" not in text, path
        assert "@font-face" not in text, path
        assert re.findall(r'@import "([^"]+)"', text) in ([], ["tailwindcss", "./theme.css"])


# AC3: the tokens hold the Studio values. The default colour palette is cleared.
def test_tokens_match_the_studio_values() -> None:
    theme = _theme()
    assert "--color-*: initial;" in (STYLES / "theme.css").read_text("utf-8")
    for token, value in STUDIO_TOKENS.items():
        assert theme.get(token) == value, token


# AC3: each main pair meets WCAG 2.2 AA, computed from theme.css.
@pytest.mark.parametrize(("foreground", "background", "minimum"), CONTRAST_PAIRS)
def test_contrast_pairs_meet_wcag_aa(foreground: str, background: str, minimum: float) -> None:
    theme = _theme()
    ratio = contrast(theme[f"--color-{foreground}"], theme[f"--color-{background}"])
    assert ratio >= minimum, f"{foreground} on {background}: {ratio:.2f}"


# AC3 adversarial: the check detects a pair below the minimum, for example the mock-up border
# --line-strong as a control boundary on the card colour.
def test_adversarial_low_contrast_detected() -> None:
    assert contrast("#cfc6b5", "#fffdf9") < 3.0
    assert contrast("#1f1d1a", "#0f6b62") < 3.0
    assert round(contrast("#000000", "#ffffff"), 2) == 21.0


# AC4: the components live in web/src/components/ui/, use the tokens, and use Base UI or native
# elements. No Radix import, no asChild and no class-variance-authority.
@pytest.mark.parametrize("name", UI_COMPONENTS)
def test_ui_components_present_and_themed(name: str) -> None:
    text = (UI / f"{name}.tsx").read_text("utf-8")
    assert "radix" not in text.lower()
    assert "asChild" not in text
    assert "class-variance-authority" not in text.replace("not class-variance-authority", "")
    for colour in re.findall(r"\b(?:bg|text|border)-([a-z]+(?:-[a-z]+)*)", text):
        assert colour in TOKEN_COLOUR_NAMES or colour in UTILITY_WORDS, f"{name}: {colour}"


TOKEN_COLOUR_NAMES = {key.removeprefix("--color-") for key in STUDIO_TOKENS} | {
    "card-foreground",
    "secondary",
    "secondary-foreground",
    "accent-foreground",
    "current",
    "transparent",
}
# Packet 099 (CSP-01): the select option palette, one text and one soft token for each API name.
TOKEN_COLOUR_NAMES |= {
    f"option-{name}{suffix}"
    for name in ("grey", "red", "orange", "yellow", "green", "teal", "blue", "purple", "pink")
    for suffix in ("", "-soft")
}
# Tailwind words after bg-, text- and border- that are no colour.
UTILITY_WORDS = {"base", "sm", "xs", "clip-padding", "t", "b", "l", "r", "x", "y"}


# AC4: components.json records the shadcn/ui CLI settings for Base UI (style base-nova).
def test_components_json_names_base_ui() -> None:
    settings = json.loads((WEB / "components.json").read_text("utf-8"))
    assert settings["style"] == "base-nova"
    assert settings["tailwind"]["css"] == "src/styles/index.css"
    assert settings["aliases"]["ui"] == "@/components/ui"
    assert (WEB / "src/lib/utils.ts").read_text("utf-8").strip() == 'export { cn } from "cn"'


# AC5: the favicon is the mark, a packaged file (img-src 'self'), linked from index.html.
def test_index_links_the_favicon() -> None:
    html = (WEB / "index.html").read_text("utf-8")
    assert '<link rel="icon" type="image/svg+xml" href="/src/assets/favicon.svg" />' in html
    svg = (WEB / "src/assets/favicon.svg").read_text("utf-8")
    assert svg.startswith("<svg") and "<script" not in svg and "href" not in svg


# AC5: brand.ts holds the working name. index.html and the shell read it from there or repeat
# it once in the title. No other source file spells the wordmark.
def test_brand_name_in_one_place() -> None:
    brand = (WEB / "src/brand.ts").read_text("utf-8")
    assert 'export const PRODUCT_NAME = "pm-app";' in brand
    assert "<title>pm-app</title>" in (WEB / "index.html").read_text("utf-8")
    others = [
        path.name
        for path in (WEB / "src").rglob("*.ts*")
        if path.name != "brand.ts"
        and not path.name.endswith((".test.ts", ".test.tsx"))
        and re.search(r"\"pm-app\"|pm·app", path.read_text("utf-8"))
    ]
    assert others == []


# AC7: on a wide screen with hover the card controls show on hover and on focus within the
# card. Opacity only: no display, visibility or pointer-events rule hides them.
def test_card_controls_show_on_hover_or_focus() -> None:
    css = _index()
    rule = re.search(
        r"@media \(hover: hover\) and \(not \(any-pointer: coarse\)\) and \(width > 60rem\) \{\s*"
        r"\.card \.card-tools \{\s*opacity: 0;\s*\}\s*"
        r"\.card:hover \.card-tools,\s*\.card:focus-within \.card-tools \{\s*opacity: 1;\s*\}",
        css,
    )
    assert rule, "no hover and focus rule for the card controls"
    # Round 4: a wide touch device that also has a mouse matches (hover: hover). Without the
    # coarse-pointer condition a tap can hit an invisible control.
    assert css.count("card-tools {\n      opacity: 0;") == 1
    tools = re.findall(r"\.card-tools[^{]*\{([^}]*)\}", css)
    for body in tools:
        assert not re.search(r"display:\s*none|visibility|pointer-events", body)


# AC7 adversarial: the narrow breakpoint and the hover rule use the one board breakpoint.
def test_breakpoints_follow_the_narrow_query() -> None:
    css = _index()
    assert "@custom-variant narrow (@media (max-width: 60rem));" in css
    assert "@custom-variant wide (@media (width > 60rem));" in css
    hook = (WEB / "src/useNarrowView.ts").read_text("utf-8")
    assert 'NARROW_QUERY = "(max-width: 60rem)"' in hook
    widths = set(re.findall(r"(\d+(?:\.\d+)?rem)\)", css))
    assert widths <= {"60rem"}, widths


# AC9: a 3 px focus outline in the ring colour. Short opacity and colour transitions only, and
# prefers-reduced-motion turns them off.
def test_focus_outline_and_reduced_motion() -> None:
    css = _index()
    assert re.search(r":focus-visible \{\s*outline: 3px solid var\(--color-ring\);", css)
    assert re.search(
        r"@media \(prefers-reduced-motion: reduce\) \{.*?transition: none !important;"
        r".*?animation: none !important;",
        css,
        re.S,
    )
    sources = [css] + [path.read_text("utf-8") for path in (WEB / "src").rglob("*.tsx")]
    for text in sources:
        forbidden = r"@keyframes|animate-|\btransition-all\b|\btransition-transform\b"
        assert not re.search(forbidden, text)
        for value in re.findall(r"transition:\s*([^;]+);", text):
            allowed = r"none !important|[\w-]+ \d+ms ease-out(,\s*[\w-]+ \d+ms ease-out)*"
            assert re.fullmatch(allowed, value.strip()), value
            for prop in re.findall(r"([\w-]+) \d+ms", value):
                assert prop in ("opacity", "border-color", "color", "background-color"), prop


# AC11: ARCHITECTURE.md records packet 064 and names Base UI for the component primitives.
def test_architecture_records_packet_064() -> None:
    raw = Path("docs/ARCHITECTURE.md").read_bytes()
    assert b"\r\n" in raw and raw.count(b"\n") == raw.count(b"\r\n")
    text = raw.decode("utf-8")
    assert "| Components | **shadcn/ui** (on Base UI primitives)" in text
    assert "Tailwind CSS v4 (C, DEC-15) came with packet 064" in text
    assert "P: Base UI primitives provide focus management and ARIA." in text
    # Radix stays only in the "Superseded by packet 064" notes of the replaced text.
    for line in text.splitlines():
        if "Radix" in line:
            assert re.search(r'Superseded by packet 064: "[^"]*Radix', line), line[:80]


# AC9, round 2: a disabled or aria-disabled button changes colours, never opacity. An
# aria-disabled button keeps the focus, so its outline keeps full strength (3:1 or more) and its
# text keeps 4.5:1 on the card and on the muted fill.
def test_disabled_buttons_keep_a_full_strength_focus_outline() -> None:
    text = (UI / "button.tsx").read_text("utf-8")
    assert not re.search(r"\b(?:disabled|aria-disabled):opacity-", text)
    assert not re.search(r"(?<![\w-])opacity-\d", text)
    for state in ("disabled", "aria-disabled"):
        assert f"{state}:text-muted-foreground" in text
    theme = _theme()
    for background in ("card", "muted"):
        bg = theme[f"--color-{background}"]
        assert contrast(theme["--color-ring"], bg) >= 3.0
        assert contrast(theme["--color-muted-foreground"], bg) >= 4.5


# AC9, round 2 adversarial: the old look (opacity 0.55 on the whole button) put the outline
# below 3:1 on the card colour.
def test_adversarial_faded_outline_detected() -> None:
    theme = _theme()
    card = theme["--color-card"]
    ring = theme["--color-ring"]
    faded = "#" + "".join(
        f"{round(0.55 * int(ring[i : i + 2], 16) + 0.45 * int(card[i : i + 2], 16)):02x}"
        for i in (1, 3, 5)
    )
    assert contrast(faded, card) < 3.0


# AC12, round 2: Preflight removes list markers, and Safari with VoiceOver then drops the list
# role. Each ul and ol in the source has role="list" or no class, and the stylesheet gives a list
# without role="list" its markers. web/src/testSetup.ts checks every list that a test renders.
def test_lists_keep_markers_or_role() -> None:
    css = _index()
    assert re.search(r'ul:not\(\[role="list"\]\) \{\s*list-style: disc;', css)
    assert re.search(r'ol:not\(\[role="list"\]\) \{\s*list-style: decimal;', css)
    assert "list-style: none" not in css
    # Packet 082: "comments", the list of the Discussion section
    # Packet 096: "bulk-preview", the task list of the bulk preview Dialog
    # Packet 099: "field-options" (the option rows of the field form) and "promotion-options"
    # (the option chips of the promotion preview)
    # Packet 100: "chosen-people" and "people-results", the two lists of the person picker
    unmarked = {
        "cards",
        "inbox",
        "my-tasks",
        "search-results",
        "activity",
        "comments",
        "bulk-preview",
        "field-options",
        "promotion-options",
        "chosen-people",
        "people-results",
    }
    found = set()
    for path in (WEB / "src").glob("*.tsx"):
        if path.name.endswith(".test.tsx"):
            continue
        for tag in re.findall(r"<(?:ul|ol)\b[^>]*>", path.read_text("utf-8")):
            name = re.search(r'className="([^"]*)"', tag)
            if name:
                assert 'role="list"' in tag, f"{path.name}: {tag}"
                found.add(name.group(1))
    assert found == unmarked


# AC13, round 2 (KX-09): every table sits in the scroll box, so the page never scrolls sideways.
def test_tables_scroll_in_their_own_box() -> None:
    assert re.search(r"\.table-scroll \{[^}]*overflow-x: auto;", _index())
    for path in (WEB / "src").glob("*.tsx"):
        text = path.read_text("utf-8")
        if path.name.endswith(".test.tsx") or "<table>" not in text:
            continue
        assert text.count("<table>") == text.count("<TableScroll label="), path.name


# Round 3: the build writes the licence notices of every bundled package (Vite 8
# build.license) into web/dist, which the proxy image copies whole.
def test_build_emits_the_licence_notices() -> None:
    config = (WEB / "vite.config.ts").read_text("utf-8")
    assert 'const LICENCE_FILE = "third-party-licenses.md";' in config
    assert "build: { license: { fileName: LICENCE_FILE } }," in config
    assert "COPY --from=web-build /web/dist/ /srv/pm-web/" in Path("Dockerfile").read_text("utf-8")


# Round 3: the dragged card keeps full opacity, so its text and focus outline keep their
# contrast. A dashed accent border marks the drag state.
def test_dragged_card_keeps_full_opacity() -> None:
    css = _index()
    rule = re.search(r"\.card\.dragging \{([^}]*)\}", css)
    assert rule, "no drag rule"
    assert "opacity" not in rule.group(1)
    assert "border: 2px dashed var(--color-primary);" in rule.group(1)


# Round 3 (WCAG 2.4.11): the top bar is sticky on a wide screen only, and the page keeps a
# focused control below it with scroll-padding-top from the measured bar height.
def test_sticky_top_bar_never_covers_the_focus() -> None:
    css = _index()
    assert re.search(
        r"@media \(width > 60rem\) \{\s*html \{\s*"
        r"scroll-padding-top: calc\(var\(--top-bar-height, 64px\) \+ 8px\);",
        css,
    )
    shell = (WEB / "src/AppShell.tsx").read_text("utf-8")
    assert "wide:sticky wide:top-0" in shell
    assert not re.search(r'className="[^"]*(?<![\w:-])sticky\b', shell)
    assert 'root.style.setProperty("--top-bar-height"' in shell


# AC13, round 4 (KX-09, WCAG 1.4.10): user text without spaces wraps, and the grid and flex
# children of the board and the task page can shrink, so no screen scrolls sideways at 320 px.
def test_long_user_text_wraps() -> None:
    css = _index()
    wrap = re.search(r"h1,\s*h2,\s*h3,\s*h4,\s*p,\s*dd,\s*li,\s*label,\s*legend \{([^}]*)\}", css)
    assert wrap and "overflow-wrap: anywhere;" in wrap.group(1)
    shrink = re.search(r"(\.board > \*,[^{]*)\{\s*min-width: 0;\s*\}", css)
    assert shrink, "no min-width rule"
    for selector in (".board > *", ".card > *", ".task-layout > *", ".panel > *", ".user-bar > *"):
        assert selector in shrink.group(1)


# Round 7 (AC15): the Vite report lists only the packages of the JS chunks. The build adds the
# notices of Tailwind CSS (the CSS bundle), Vite (the preload polyfill) and Rolldown (the runtime
# helpers), and it fails when a notice of a bundled package is missing.
def test_build_adds_and_requires_every_bundled_notice() -> None:
    config = (WEB / "vite.config.ts").read_text("utf-8")
    assert "plugins: [react(), tailwindcss(), licenceNotices()]" in config
    bundled = re.search(r"const BUNDLED = \[([^\]]*)\]", config)
    assert bundled
    names = set(re.findall(r'"([^"]+)"', bundled.group(1)))
    assert names == {
        "@base-ui/react",
        "@base-ui/utils",
        "@floating-ui/utils",
        "cn",
        "lucide-react",
        "react",
        "react-dom",
        "scheduler",
        "tailwindcss",
        "vite",
        "rolldown",
    }
    assert "this.error(`licence notices missing" in config
    assert '"Copyright (c) Tailwind Labs"' in config
