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
    assert package["engines"] == {"node": "^22.13.0"}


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
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html, flags=re.S)
    assert scripts == [""]
    assert '<script type="module" src="/src/main.tsx"></script>' in html


# AC15: credentials, dependencies and build output are ignored. The example file is not
def test_gitignore_entries() -> None:
    lines = Path(".gitignore").read_text(encoding="utf-8").splitlines()
    for entry in [".env", ".env.*", "!.env.example", "node_modules/", "web/dist/"]:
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
