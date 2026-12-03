"""Dockerfile and .dockerignore -- packet 003-local-stack (AC1, AC6).

Static checks of the text. `test_container_image.py` checks the built image.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

DOCKERFILE = Path("Dockerfile")
DOCKERIGNORE = Path(".dockerignore")
FROM = re.compile(r"^FROM\s+(?P<image>\S+)(?:\s+AS\s+(?P<stage>\S+))?\s*$", re.M)
COPY_FROM_IMAGE = re.compile(r"^COPY\s+--from=(?P<image>\S+[:@]\S+)\s", re.M)
PINNED = re.compile(r"^(?P<name>[a-z0-9./-]+):(?P<tag>[A-Za-z0-9._-]+)@sha256:[0-9a-f]{64}$")
STAGES = ["web-deps", "web-build", "web-dev", "proxy-base", "proxy-dev", "proxy"]
STAGES += ["app-build", "app"]


def _text() -> str:
    return DOCKERFILE.read_text(encoding="utf-8")


def _stages(text: str) -> list[tuple[str, str]]:
    return [(m["image"], m["stage"]) for m in FROM.finditer(text)]


def external_images(text: str) -> list[str]:
    """Every image that a FROM or a COPY --from pulls, not the names of earlier stages."""
    stages = {stage for _, stage in _stages(text)}
    froms = [image for image, _ in _stages(text) if image not in stages]
    copies = [m["image"] for m in COPY_FROM_IMAGE.finditer(text)]
    return froms + copies


def pin_problems(text: str) -> list[str]:
    problems = []
    for image in external_images(text):
        match = PINNED.fullmatch(image)
        if match is None or match["tag"] == "latest":
            problems.append(f"not pinned by tag and digest: {image}")
    return problems


def _tag(text: str, name: str) -> str:
    tags = {PINNED.fullmatch(i)["tag"] for i in external_images(text) if i.startswith(name + ":")}
    assert len(tags) == 1, f"{name}: {tags}"
    return tags.pop()


def version_problems(text: str) -> list[str]:
    problems = []
    python = Path(".python-version").read_text(encoding="utf-8").strip()
    if _tag(text, "python") != f"{python}-slim-trixie":
        problems.append(f"python tag {_tag(text, 'python')} does not match {python}")
    node = Path("web/.nvmrc").read_text(encoding="utf-8").strip()
    if _tag(text, "node") != f"{node}-trixie-slim":
        problems.append(f"node tag {_tag(text, 'node')} does not match {node}")
    return problems


def _final_stage(text: str) -> str:
    return text[text.rindex("\nFROM ") :]


# AC1, AC6: the stages, in order. `app` is last, so `docker build .` builds it.
def test_stage_order() -> None:
    assert [stage for _, stage in _stages(_text())] == STAGES


# AC6 (DEC-11): every external image is pinned by version tag and digest
def test_external_images_pinned() -> None:
    images = external_images(_text())
    assert {image.split(":")[0] for image in images} == {
        "node",
        "nginxinc/nginx-unprivileged",
        "python",
        "ghcr.io/astral-sh/uv",
    }
    assert pin_problems(_text()) == []


# AC6: the Python and Node tags agree with .python-version and web/.nvmrc
def test_versions_agree_with_pins() -> None:
    assert version_problems(_text()) == []


# AC1: the final stage runs as UID 10001, has a health check and the entry point, and no uv
def test_final_stage() -> None:
    final = _final_stage(_text())
    assert "\nUSER 10001:10001\n" in final
    assert "useradd --system --uid 10001" in final
    assert "HEALTHCHECK" in final and "http://127.0.0.1:8000/healthz" in final
    assert 'ENTRYPOINT ["pm-entrypoint"]' in final
    assert "CMD [" not in final.split("HEALTHCHECK")[0], "no default command"
    assert "uv" not in re.findall(r"\b\w+\b", final.replace("urllib", ""))
    assert "COPY --from=web-build" not in final


# AC1: uv installs the locked runtime dependencies only
def test_uv_sync_locked_no_dev() -> None:
    syncs = re.findall(r"uv sync[^\n]*", _text())
    assert syncs == [
        "uv sync --locked --no-dev --no-install-project",
        "uv sync --locked --no-dev",
    ]


# AC1: no ADD, and no secret build arguments
def test_no_add_or_secret_args() -> None:
    text = _text()
    assert not re.search(r"^ADD\s", text, re.M)
    assert not re.search(r"^ARG\s", text, re.M)
    assert not re.search(r"(?i)password|secret|token", text)


# AC1: the build context is an allowlist. Secrets, tests and certificates stay out.
def test_dockerignore_is_allowlist() -> None:
    lines = [
        line
        for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]
    assert lines[0] == "*"
    allowed = [line[1:] for line in lines if line.startswith("!")]
    assert allowed == [
        ".python-version",
        "pyproject.toml",
        "uv.lock",
        "README.md",
        "api/alembic.ini",
        "api/src/",
        "web/package.json",
        "web/package-lock.json",
        "web/index.html",
        "web/vite.config.ts",
        "web/tsconfig.json",
        "web/src/",
        "web/scripts/check-no-eval.mjs",
        "deploy/app/entrypoint.sh",
        "deploy/nginx/",
    ]
    for denied in ["**/.env", "**/.env.*", "**/*.test.ts", "**/*.test.tsx"]:
        assert denied in lines, denied
    assert lines.index("**/.env") > lines.index("!api/src/")


# AC6 adversarial: an image without a digest, with `latest`, or without a tag is detected
@pytest.mark.parametrize(
    ("old", "new"),
    [
        (r"(nginx-unprivileged:[^@]+)@sha256:[0-9a-f]{64}", r"\1"),
        (r"node:[^@]+@", "node:latest@"),
        (r"ghcr.io/astral-sh/uv:[^@]+@", "ghcr.io/astral-sh/uv@"),
        (r"(FROM python:[^@]+@sha256:)[0-9a-f]{64}", r"\g<1>abc"),
    ],
    ids=["no-digest", "latest", "no-tag", "short-digest"],
)
def test_adversarial_unpinned_image_detected(old: str, new: str) -> None:
    changed = re.sub(old, new, _text(), count=1)
    assert changed != _text()
    assert pin_problems(changed) != []


# AC6 adversarial: a Python or Node tag that drifts from the repository pins is detected
@pytest.mark.parametrize(
    ("old", "new"),
    [("python:3.14.10-slim-trixie", "python:3.14.9-slim-trixie"), ("node:22.", "node:24.")],
)
def test_adversarial_version_drift_detected(old: str, new: str) -> None:
    changed = _text().replace(old, new)
    assert changed != _text()
    assert version_problems(changed) != []
