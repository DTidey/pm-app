"""Frontend configuration, ignore rules and the example environment -- packet 002-api-web-skeleton.

AC9 and AC15. The Vitest tests in web/ cover the page and the eval check (AC9, AC10).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

WEB = Path("web")
# The agreed libraries (DEC-11) and their supported major line. The exact patch version lives in
# package.json only, so a Dependabot patch or minor bump does not break this test.
# React 19 is named in ARCHITECTURE.md 3.3. A major jump needs a spec change.
# Packet 064 (David's decision 2026-12-18): shadcn/ui on Base UI, the cn class merger and Lucide
# icons. cn is on the 0.5 line, so a minor jump needs a spec change too.
DEPENDENCIES = {
    "react": "19",
    "react-dom": "19",
    "@base-ui/react": "1",
    "cn": "0.5",
    "lucide-react": "1",
}
DEV_DEPENDENCIES = {
    # ESLint and its parser for TS and TSX (decision D2, packet 002 AC8, packet 003 AC18).
    "eslint": "10",
    "typescript-eslint": "8",
    "@testing-library/dom": "10",
    "@testing-library/react": "16",
    "@types/react": "19",
    "@types/react-dom": "19",
    "@vitejs/plugin-react": "6",
    # Packet 004 AC5 (David's decision 2026-12-03): the jsdom 31 line. It needs Node 22.22.2.
    "jsdom": "31",
    # Packet 003 AC17 (David's decision): TypeScript 6. test_typescript_pin_excludes_version_7
    # narrows this to 6.0.x, the range that typescript-eslint accepts.
    "typescript": "6",
    "vite": "8",
    "vitest": "5",
    # Packet 064: Tailwind CSS v4 (C, DEC-15) and its Vite plugin.
    "tailwindcss": "4",
    "@tailwindcss/vite": "4",
}
EXACT_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
ENV_NAMES = [
    "PM_DATABASE_URL",
    "PM_MIGRATION_DATABASE_URL",
    "PM_ENVIRONMENT",
    "PM_DATABASE_TLS_DISABLED_FOR_TESTS",
    "PM_OIDC_ISSUER",
    "PM_OIDC_CLIENT_ID",
    "PM_OIDC_CLIENT_SECRET",
    "PM_OIDC_REDIRECT_URI",
    "PM_IDENTITY_MODE",
    "PM_SESSION_IDLE_SECONDS",
    "PM_SESSION_ABSOLUTE_SECONDS",
    "PM_RUNTIME_DATABASE_ROLE",
    "PM_OIDC_CA_FILE",
    # Packet 066 (DEC-51): development only, empty by default.
    "PM_DEV_PUBLIC_ORIGIN",
    "PM_OPERATOR_ACCOUNT",
    # Packet 077: the comments deploy step, false by default.
    "PM_COMMENTS_ENABLED",
]


def _package() -> dict:
    return json.loads((WEB / "package.json").read_text(encoding="utf-8"))


def _lock() -> dict:
    return json.loads((WEB / "package-lock.json").read_text(encoding="utf-8"))


def _supported(version: str, line: str) -> bool:
    return bool(EXACT_VERSION.fullmatch(version)) and version.startswith(f"{line}.")


def _dependency_problems(package: dict) -> list[str]:
    """Unknown, missing, not exactly pinned or unsupported-major dependencies."""
    problems = []
    for key, agreed in (("dependencies", DEPENDENCIES), ("devDependencies", DEV_DEPENDENCIES)):
        pins = package.get(key, {})
        problems += [f"{key}:{name} unknown" for name in pins.keys() - agreed.keys()]
        problems += [f"{key}:{name} missing" for name in agreed.keys() - pins.keys()]
        problems += [
            f"{key}:{name}@{version}"
            for name, version in pins.items()
            if name in agreed and not _supported(version, agreed[name])
        ]
    return problems


def _lock_mismatches(package: dict, lock: dict) -> list[str]:
    """Differences between package.json and package-lock.json, read from both files."""
    root = lock["packages"][""]
    problems = [
        f"lock root {key} differs"
        for key in ("dependencies", "devDependencies")
        if root.get(key) != package.get(key)
    ]
    for key in ("dependencies", "devDependencies"):
        for name, version in package.get(key, {}).items():
            locked = lock["packages"].get(f"node_modules/{name}", {}).get("version")
            if locked != version:
                problems.append(f"{name}: package.json {version}, lock {locked}")
    return problems


# AC9: the agreed libraries only, each pinned exactly on a supported major line (DEC-11)
def test_web_dependencies_are_exact_and_agreed() -> None:
    package = _package()
    assert _dependency_problems(package) == []
    assert package["private"] is True
    # Packet 004 AC6: Node 22.22.2 or later, the jsdom 31 floor.
    # test_engines_node_agrees_with_lock checks the lock.
    assert package["engines"] == {"node": "^22.22.2"}
    assert _lock()["packages"][""]["engines"] == {"node": "^22.22.2"}


def _set_pin(package: dict, key: str, name: str, version: str | None) -> None:
    if version is None:
        del package[key][name]
    else:
        package[key][name] = version


# AC9 adversarial: a range, a tag, a URL, an unknown library, a missing library and a major
# jump are each detected
@pytest.mark.parametrize(
    ("key", "name", "version"),
    [
        ("dependencies", "react", "^19.3.1"),
        ("devDependencies", "vite", "~8.4.1"),
        ("devDependencies", "vite", ">=8.0.0 <9"),
        ("dependencies", "react", "latest"),
        ("dependencies", "react", "github:facebook/react"),
        ("dependencies", "@tanstack/react-router", "1.0.0"),
        ("dependencies", "zustand", "5.0.0"),
        # Packet 064: Tailwind CSS 4 is agreed now. Radix, clsx and tailwind-merge are not.
        ("devDependencies", "tailwindcss", "5.0.0"),
        ("dependencies", "radix-ui", "1.9.1"),
        ("dependencies", "clsx", "2.1.1"),
        ("dependencies", "tailwind-merge", "3.7.3"),
        ("dependencies", "cn", "0.6.0"),
        ("dependencies", "react-dom", None),
        ("dependencies", "react", "20.0.0"),
        ("devDependencies", "vite", "9.0.0"),
        ("dependencies", "react", "190.0.0"),
        # Packet 004 AC5: jsdom 29 and 30 are no longer on the agreed line. 32 is not agreed yet.
        ("devDependencies", "jsdom", "29.1.1"),
        ("devDependencies", "jsdom", "30.0.0"),
        ("devDependencies", "jsdom", "32.0.0"),
        ("devDependencies", "jsdom", "^31.0.1"),
    ],
    ids=lambda v: str(v),
)
def test_adversarial_dependency_drift_detected(key: str, name: str, version: str | None) -> None:
    package = _package()
    _set_pin(package, key, name, version)
    assert _dependency_problems(package) != []


# AC9: the lock file is committed and matches package.json
def test_package_lock_matches_package_json() -> None:
    lock = _lock()
    assert lock["lockfileVersion"] == 3
    assert _lock_mismatches(_package(), lock) == []


# AC9 adversarial: a lock file that disagrees with package.json is detected
def test_adversarial_lock_mismatch_detected() -> None:
    package, lock = _package(), _lock()
    pinned = package["devDependencies"]["vite"]
    lock["packages"]["node_modules/vite"]["version"] = _bump_patch(pinned)
    assert _lock_mismatches(package, lock) == [
        f"vite: package.json {pinned}, lock {_bump_patch(pinned)}"
    ]
    package["devDependencies"]["vite"] = _bump_patch(pinned)
    assert "lock root devDependencies differs" in _lock_mismatches(package, _lock())


def _bump_patch(version: str) -> str:
    major, minor, patch = version.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


# AC9: a patch bump applied to package.json and the lock file together passes every check,
# as a Dependabot PR does
def test_consistent_patch_bump_passes() -> None:
    package, lock = _package(), _lock()
    for key in ("dependencies", "devDependencies"):
        for name, version in package[key].items():
            bumped = _bump_patch(version)
            package[key][name] = bumped
            lock["packages"][""][key][name] = bumped
            lock["packages"][f"node_modules/{name}"]["version"] = bumped
    assert _dependency_problems(package) == []
    assert _lock_mismatches(package, lock) == []


# AC9: Node 22 LTS pinned to an exact 22.x.y release, and the scripts that the Makefile calls
def test_node_version_and_scripts() -> None:
    assert re.fullmatch(r"22\.[0-9]+\.[0-9]+\n", (WEB / ".nvmrc").read_text(encoding="utf-8"))
    assert _package()["scripts"] == {
        "dev": "vite",
        "build": "vite build",
        "typecheck": "tsc --noEmit",
        "test": "vitest run",
        "check:no-eval": "node scripts/check-no-eval.mjs dist",
        "lint": "eslint src scripts",
    }


# AC9: TypeScript strict, type check only
def test_tsconfig_is_strict() -> None:
    options = json.loads((WEB / "tsconfig.json").read_text(encoding="utf-8"))["compilerOptions"]
    assert options["strict"] is True
    assert options["noEmit"] is True
    assert options["jsx"] == "react-jsx"


# AC9: the page loads one module script and has no inline script (CSP-01)
def test_index_html_has_no_inline_script() -> None:
    html = (WEB / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script[^>]*>", html, flags=re.S | re.I)
    assert scripts == [""]
    assert '<script type="module" src="/src/main.tsx"></script>' in html


# AC15: credentials, dependencies and build output are ignored. The example file is not
def test_gitignore_entries() -> None:
    lines = Path(".gitignore").read_text(encoding="utf-8").splitlines()
    for entry in [".env", ".env.*", "!.env.example", "node_modules/", "web/dist/", ".dev-certs/"]:
        assert entry in lines, entry
    assert lines.index("!.env.example") > lines.index(".env.*")


# AC15: the example names every variable and holds placeholders only
def test_env_example_has_placeholders_only() -> None:
    values = {}
    for line in Path(".env.example").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, _, value = line.partition("=")
            values[name] = value
    assert list(values) == ENV_NAMES
    for name in ("PM_DATABASE_URL", "PM_MIGRATION_DATABASE_URL"):
        assert "<password>" in values[name]
        assert values[name].endswith("?sslmode=verify-full")
    assert values["PM_DATABASE_TLS_DISABLED_FOR_TESTS"] == "false"
    # Packet 007: placeholders only for the identity values, and the DEC-09 defaults.
    assert values["PM_OIDC_CLIENT_SECRET"] == "<client-secret>"
    assert values["PM_IDENTITY_MODE"] == "okta"
    assert values["PM_DEV_PUBLIC_ORIGIN"] == ""
    assert values["PM_COMMENTS_ENABLED"] == "false"
    assert (values["PM_SESSION_IDLE_SECONDS"], values["PM_SESSION_ABSOLUTE_SECONDS"]) == (
        "1800",
        "28800",
    )


# AC15 adversarial: no tracked file is a real .env file
def test_adversarial_no_env_file_tracked() -> None:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], check=True, capture_output=True
    ).stdout.split(b"\0")
    env_files = [name for name in tracked if re.fullmatch(rb"(.*/)?\.env(\..*)?", name)]
    assert env_files in ([], [b".env.example"])


ESLINT_RULES = ("no-eval", "no-implied-eval", "no-new-func")
ESLINT_SAMPLES = ("src/App.tsx", "src/sample.ts", "scripts/check-no-eval.mjs")
# Ask ESLint for the effective rules of one file of each kind (TSX, TS, MJS).
EFFECTIVE_RULES_SCRIPT = """
import { ESLint } from "eslint";
const eslint = new ESLint({ cwd: process.cwd(), overrideConfigFile: process.argv[1] });
const out = {};
for (const file of JSON.parse(process.argv[2])) {
  out[file] = (await eslint.calculateConfigForFile(file)).rules ?? {};
}
console.log(JSON.stringify(out));
"""


def _effective_rules(config_file: str = "eslint.config.js") -> dict[str, dict]:
    result = subprocess.run(
        ["node", "--input-type=module", "-e", EFFECTIVE_RULES_SCRIPT, config_file]
        + [json.dumps(ESLINT_SAMPLES)],
        cwd=WEB,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def _is_error(setting: object) -> bool:
    severity = setting[0] if isinstance(setting, list) else setting
    return severity in (2, "error")


def _eslint_rule_problems(effective: dict[str, dict]) -> list[str]:
    return [
        f"{file}: {rule}={rules.get(rule)}"
        for file, rules in effective.items()
        for rule in ESLINT_RULES
        if not _is_error(rules.get(rule))
    ]


# AC8: ESLint sets no-eval, no-implied-eval and no-new-func to error for TSX, TS and MJS files
def test_eslint_rules_are_errors() -> None:
    effective = _effective_rules()
    assert set(effective) == set(ESLINT_SAMPLES)
    assert _eslint_rule_problems(effective) == []


def _mutated_config(tmp_name: str, old: str, new: str) -> dict[str, dict]:
    text = (WEB / "eslint.config.js").read_text(encoding="utf-8")
    assert old in text, "mutation did not apply; update the mutation"
    path = WEB / tmp_name
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    try:
        return _effective_rules(tmp_name)
    finally:
        path.unlink()


# AC8 adversarial: a removed rule, or a rule set to warn or off, is detected
@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('  "no-eval": "error",\n', ""),
        ('  "no-implied-eval": "error",\n', ""),
        ('  "no-new-func": "error",\n', ""),
        ('"no-eval": "error"', '"no-eval": "warn"'),
        ('"no-implied-eval": "error"', '"no-implied-eval": "off"'),
        ('"no-new-func": "error"', '"no-new-func": 1'),
    ],
    ids=["drop-no-eval", "drop-implied", "drop-new-func", "warn", "off", "numeric-warn"],
)
def test_adversarial_eslint_rule_mutation_detected(old: str, new: str) -> None:
    effective = _mutated_config(".eslint-mutation.config.js", old, new)
    assert _eslint_rule_problems(effective) != []


# Packet 003 AC10 adversarial: no tracked file holds a private key or a certificate
def test_no_key_or_certificate_tracked() -> None:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], check=True, capture_output=True
    ).stdout.split(b"\0")
    pem = re.compile(rb"-----BEGIN [A-Z ]*(PRIVATE KEY|CERTIFICATE)-----")
    found = [
        name
        for name in tracked
        if name and Path(name.decode()).is_file() and pem.search(Path(name.decode()).read_bytes())
    ]
    assert found == []
    assert not any(name.startswith(b".dev-certs/") for name in tracked)


TYPESCRIPT_PIN = re.compile(r"6\.0\.[0-9]+")


def typescript_pin_problems(version: str) -> list[str]:
    """TypeScript must be an exact 6.0.x pin: no range, no tag and never a 7.x version."""
    return [] if TYPESCRIPT_PIN.fullmatch(version) else [f"typescript@{version}"]


# Packet 003 AC17 (David's decision): TypeScript is an exact 6.0.x pin, and the lock agrees
def test_typescript_pin_excludes_version_7() -> None:
    version = _package()["devDependencies"]["typescript"]
    assert typescript_pin_problems(version) == []
    assert _lock()["packages"]["node_modules/typescript"]["version"] == version


# Packet 003 AC17 adversarial: a 7.x pin, or a range or tag that allows 7.x, is detected
@pytest.mark.parametrize(
    "version", ["7.0.2", "^6.0.3", ">=6.0.3", "6.x", "*", "latest", "6.1.0", "~6.0.3"]
)
def test_adversarial_typescript_pin_allowing_7_detected(version: str) -> None:
    assert typescript_pin_problems(version) != []


PARSER_SCRIPT = """
import { ESLint } from "eslint";
const eslint = new ESLint({ cwd: process.cwd() });
const out = {};
for (const file of JSON.parse(process.argv[1])) {
  const config = await eslint.calculateConfigForFile(file);
  out[file] = config.languageOptions?.parser?.meta?.name ?? null;
}
console.log(JSON.stringify(out));
"""


# Packet 003 AC18: ESLint parses TS and TSX with typescript-eslint. The Babel parser is gone.
def test_eslint_uses_typescript_eslint_parser() -> None:
    files = ["src/App.tsx", "src/sample.ts"]
    result = subprocess.run(
        ["node", "--input-type=module", "-e", PARSER_SCRIPT, json.dumps(files)],
        cwd=WEB,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout) == dict.fromkeys(files, "typescript-eslint/parser")
    package = _package()
    assert not [n for k in ("dependencies", "devDependencies") for n in package[k] if "babel" in n]
    assert "babel" not in (WEB / "eslint.config.js").read_text(encoding="utf-8").lower()


ENGINES_SCRIPT = """
const semver = require("semver");
const lock = require("./package-lock.json");
const [floor, ...others] = process.argv.slice(1);
const range = lock.packages[""].engines.node;
const bad = [];
for (const version of [floor, ...others]) {
  if (!semver.satisfies(version, range)) bad.push(`root ${range} rejects ${version}`);
  for (const [name, entry] of Object.entries(lock.packages)) {
    const needs = entry.engines?.node;
    if (name && needs && !semver.satisfies(version, needs)) bad.push(`${name} ${needs} ${version}`);
  }
}
console.log(JSON.stringify(bad));
"""


def _engines_problems(*versions: str) -> list[str]:
    """Locked engines.node ranges, root included, that reject one of the Node versions."""
    result = subprocess.run(
        ["node", "-e", ENGINES_SCRIPT, *versions],
        cwd=WEB,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


# Packet 003 AC18, packet 004 AC6: the lowest Node that engines.node accepts, and the CI Node,
# satisfy every locked package. semver comes with typescript-eslint. The Dockerfile Node tag
# equals web/.nvmrc (tests/test_dockerfile.py), so this check covers it too.
def test_engines_node_agrees_with_lock() -> None:
    floor = _lock()["packages"][""]["engines"]["node"].removeprefix("^")
    ci_node = (WEB / ".nvmrc").read_text(encoding="utf-8").strip()
    assert _engines_problems(floor, ci_node) == []


# Packet 004 AC6 adversarial: the old floor 22.18.0 and Node 22.22.1 are below the jsdom 31
# floor. The root range and jsdom both reject them.
@pytest.mark.parametrize("version", ["22.18.0", "22.22.1"])
def test_adversarial_node_below_jsdom_floor_rejected(version: str) -> None:
    problems = _engines_problems(version)
    assert f"root ^22.22.2 rejects {version}" in problems
    assert [p for p in problems if p.startswith("node_modules/jsdom ")] != []


# Packet 004 AC8: the README names the engines.node floor as the lowest Node 22 release
def test_readme_names_node_floor() -> None:
    floor = _lock()["packages"][""]["engines"]["node"].removeprefix("^")
    readme = Path("README.md").read_text(encoding="utf-8")
    assert f"- Node {floor} or later within Node 22, with npm." in readme
    assert "`web/.nvmrc` names the version that CI uses." in readme
    assert "Node 22 LTS with npm" not in readme


# Packet 013 AC2: the development server serves index.html for every page path, for example
# /projects/<id>, as the production proxy does with `try_files $uri /index.html`
def test_vite_serves_spa_fallback() -> None:
    config = (WEB / "vite.config.ts").read_text(encoding="utf-8")
    assert re.findall(r"\bappType:\s*\"(\w+)\"", config) == ["spa"]


WEB_SOURCE_FORBIDDEN = {
    "dangerouslySetInnerHTML": re.compile(r"dangerouslySetInnerHTML"),
    "innerHTML": re.compile(r"\b(?:inner|outer)HTML\b|insertAdjacentHTML"),
    "style attribute": re.compile(r"\bstyle=\{|\bstyle=\""),
    "style element": re.compile(r"<style\b"),
}
STYLESHEET_IMPORT = re.compile(r"^import\s+\"(\./[^\"]+\.css)\";", re.M)


def web_source_problems(files: dict[str, str]) -> list[str]:
    """CSP-01 in the source: user text renders as text, and styles come from one stylesheet."""
    problems = [
        f"{name}: {label}"
        for name, text in files.items()
        for label, pattern in WEB_SOURCE_FORBIDDEN.items()
        if pattern.search(text)
    ]
    imports = {name: STYLESHEET_IMPORT.findall(text) for name, text in files.items()}
    stylesheets = [(name, css) for name, found in imports.items() for css in found]
    if stylesheets != [("main.tsx", "./styles/index.css")]:
        problems.append(f"stylesheet imports: {stylesheets}")
    return problems


def _web_source() -> dict[str, str]:
    source = WEB / "src"
    return {
        path.relative_to(source).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(source.rglob("*.ts*"))
        if not path.name.endswith((".test.ts", ".test.tsx")) and path.name != "testSupport.ts"
    }


# Packet 013 AC14 (CSP-01): no HTML injection, no inline style, one packaged stylesheet
def test_web_source_renders_text_only() -> None:
    assert web_source_problems(_web_source()) == []


# Packet 013 AC14 adversarial: each forbidden form, and a second stylesheet, is detected
@pytest.mark.parametrize(
    "extra",
    [
        "<p dangerouslySetInnerHTML={{ __html: title }} />",
        "element.innerHTML = title;",
        'element.insertAdjacentHTML("beforeend", title);',
        "<p style={{ color: 'red' }}>x</p>",
        '<p style="color: red">x</p>',
        "<style>{css}</style>",
        'import "./other.css";',
    ],
)
def test_adversarial_web_source_problem_detected(extra: str) -> None:
    files = _web_source()
    files["Board.tsx"] += "\n" + extra + "\n"
    assert web_source_problems(files) != []


# Packet 037, round 3 (KX-09): the search page lets the term, names and titles wrap, so a phone
# never scrolls sideways. jsdom applies no stylesheet, so this file checks the rule. Packet 064
# moved the rule to styles/index.css.
def test_search_page_text_wraps() -> None:
    css = (WEB / "src/styles/index.css").read_text("utf-8")
    rule = re.search(r"\.search-term,\s*\.search-results p\s*\{([^}]*)\}", css)
    assert rule, "no wrap rule for the search page"
    assert "overflow-wrap: anywhere;" in rule.group(1)
    page = (WEB / "src/Search.tsx").read_text("utf-8")
    assert 'className="search-term"' in page
    assert 'className="search-results"' in page


def test_adversarial_search_wrap_rule_removed() -> None:
    css = (WEB / "src/styles/index.css").read_text("utf-8")
    css = css.replace("overflow-wrap: anywhere;", "")
    rule = re.search(r"\.search-term,\s*\.search-results p\s*\{([^}]*)\}", css)
    assert rule is not None
    assert "overflow-wrap: anywhere;" not in rule.group(1)
