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
DEPENDENCIES = {"react": "19.3.1", "react-dom": "19.3.1"}
DEV_DEPENDENCIES = {
    "@testing-library/dom": "10.4.2",
    "@testing-library/react": "16.3.3",
    "@types/react": "19.3.3",
    "@types/react-dom": "19.3.0",
    "@vitejs/plugin-react": "6.3.1",
    "jsdom": "29.1.1",
    "typescript": "7.0.2",
    "vite": "8.4.1",
    "vitest": "5.1.2",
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


def _unpinned_or_unknown(package: dict) -> list[str]:
    """Dependencies that are not in the agreed set or not pinned to an exact version."""
    problems = []
    for key, expected in (("dependencies", DEPENDENCIES), ("devDependencies", DEV_DEPENDENCIES)):
        for name, version in package.get(key, {}).items():
            if expected.get(name) != version or not EXACT_VERSION.fullmatch(version):
                problems.append(f"{key}:{name}@{version}")
        problems += [f"{key}:{name} missing" for name in expected.keys() - package.get(key, {})]
    return problems


# AC9: the agreed libraries only, each pinned to an exact version (DEC-11)
def test_web_dependencies_are_exact_and_agreed() -> None:
    package = _package()
    assert _unpinned_or_unknown(package) == []
    assert package["private"] is True
    assert package["engines"] == {"node": "^22.13.0"}


# AC9 adversarial: a range version or an extra routing or state library is detected
@pytest.mark.parametrize(
    ("key", "name", "version"),
    [
        ("dependencies", "react", "^19.3.1"),
        ("dependencies", "@tanstack/react-router", "1.0.0"),
        ("dependencies", "zustand", "5.0.0"),
        ("devDependencies", "vite", "~8.4.1"),
        ("devDependencies", "tailwindcss", "4.0.0"),
    ],
)
def test_adversarial_dependency_drift_detected(key: str, name: str, version: str) -> None:
    package = _package()
    package[key][name] = version
    assert _unpinned_or_unknown(package) != []


# AC9: the lock file is committed and matches package.json
def test_package_lock_matches_package_json() -> None:
    lock = json.loads((WEB / "package-lock.json").read_text(encoding="utf-8"))
    package = _package()
    root = lock["packages"][""]
    assert lock["lockfileVersion"] == 3
    assert root["dependencies"] == package["dependencies"]
    assert root["devDependencies"] == package["devDependencies"]
    for name, version in {**DEPENDENCIES, **DEV_DEPENDENCIES}.items():
        assert lock["packages"][f"node_modules/{name}"]["version"] == version


# AC9: Node 22 LTS, and the scripts that the Makefile calls
def test_node_version_and_scripts() -> None:
    assert (WEB / ".nvmrc").read_text(encoding="utf-8") == "22.23.5\n"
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
