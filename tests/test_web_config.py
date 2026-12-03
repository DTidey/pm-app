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
DEPENDENCIES = {"react": "19", "react-dom": "19"}
DEV_DEPENDENCIES = {
    # ESLint and its parser for TS and TSX (decision D2, AC8).
    "@babel/core": "8",
    "@babel/eslint-parser": "8",
    "eslint": "10",
    "@testing-library/dom": "10",
    "@testing-library/react": "16",
    "@types/react": "19",
    "@types/react-dom": "19",
    "@vitejs/plugin-react": "6",
    "jsdom": "29",
    "typescript": "7",
    "vite": "8",
    "vitest": "5",
}
EXACT_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
ENV_NAMES = [
    "PM_DATABASE_URL",
    "PM_MIGRATION_DATABASE_URL",
    "PM_ENVIRONMENT",
    "PM_DATABASE_TLS_DISABLED_FOR_TESTS",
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
    # Packet 003 AC14: Babel 8 needs Node 22.18 or later.
    assert package["engines"] == {"node": "^22.18.0"}
    assert _lock()["packages"][""]["engines"] == {"node": "^22.18.0"}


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
        ("devDependencies", "tailwindcss", "4.0.0"),
        ("dependencies", "react-dom", None),
        ("dependencies", "react", "20.0.0"),
        ("devDependencies", "vite", "9.0.0"),
        ("dependencies", "react", "190.0.0"),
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
