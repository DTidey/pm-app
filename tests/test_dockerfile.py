"""Dockerfile and .dockerignore -- packet 003-local-stack (AC1, AC6).

Static checks of the text. `test_container_image.py` checks the built image.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import pytest

DOCKERFILE = Path("Dockerfile")
DOCKERIGNORE = Path(".dockerignore")
FROM = re.compile(r"^FROM\s+(?P<image>\S+)(?:\s+AS\s+(?P<stage>\S+))?\s*$", re.M)
COPY_FROM_IMAGE = re.compile(r"^COPY\s+--from=(?P<image>\S+[:@]\S+)\s", re.M)
# The BuildKit frontend. Docker pulls it before it reads the rest of the file.
SYNTAX = re.compile(r"^#\s*syntax\s*=\s*(?P<image>\S+)\s*$", re.M | re.I)
PINNED = re.compile(r"^(?P<name>[a-z0-9./-]+):(?P<tag>[A-Za-z0-9._-]+)@sha256:[0-9a-f]{64}$")
# A version tag names at least major.minor, so a moving major tag such as `:1` fails.
VERSION_TAG = re.compile(r"v?[0-9]+\.[0-9]+([.-][A-Za-z0-9._-]+)?")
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
    syntax = [m["image"] for m in SYNTAX.finditer(text)]
    return syntax + froms + copies


def image_pin_problems(images: list[str]) -> list[str]:
    problems = []
    for image in images:
        match = PINNED.fullmatch(image)
        if match is None or not VERSION_TAG.fullmatch(match["tag"]):
            problems.append(f"not pinned by version tag and digest: {image}")
    return problems


def pin_problems(text: str) -> list[str]:
    return image_pin_problems(external_images(text))


def _tags(text: str, name: str) -> set[str]:
    return {PINNED.fullmatch(i)["tag"] for i in external_images(text) if i.startswith(name + ":")}


def _python_pin() -> str:
    return Path(".python-version").read_text(encoding="utf-8").strip()


def _node_pin() -> str:
    return Path("web/.nvmrc").read_text(encoding="utf-8").strip()


def version_problems(text: str, python: str | None = None, node: str | None = None) -> list[str]:
    """Every python and node tag must equal the pin files (packet 054: in every stage)."""
    expected = {
        "python": f"{python or _python_pin()}-slim-trixie",
        "node": f"{node or _node_pin()}-trixie-slim",
    }
    problems = []
    for name, tag in expected.items():
        if _tags(text, name) != {tag}:
            problems.append(f"{name} tags {sorted(_tags(text, name))} do not match {tag}")
    return problems


def _final_stage(text: str) -> str:
    return text[text.rindex("\nFROM ") :]


def _stage_text(text: str, stage: str) -> str:
    start = text.index(f" AS {stage}\n")
    end = text.find("\nFROM ", start)
    return text[start : None if end == -1 else end]


# Packet 015 AC2: the development proxy renders its configuration from the template, and the
# entry point fills in only PM_DEV_HTTPS_PORT, with the default 8443
def test_proxy_dev_template() -> None:
    stage = _stage_text(_text(), "proxy-dev")
    assert "ENV NGINX_ENVSUBST_FILTER=^PM_DEV_HTTPS_PORT$ \\\n    PM_DEV_HTTPS_PORT=8443" in stage
    copy = "COPY deploy/nginx/dev.conf.template /etc/nginx/templates/pm-dev.conf.template"
    assert copy in stage
    # Review round 2: the port check runs before the template step (05 sorts before 20).
    assert "COPY --chmod=0755 deploy/nginx/05-pm-check-dev-port.sh /docker-entrypoint.d/" in stage
    assert "conf.d" not in stage


# AC1, AC6: the stages, in order. `app` is last, so `docker build .` builds it.
def test_stage_order() -> None:
    assert [stage for _, stage in _stages(_text())] == STAGES


# AC6 (DEC-11): every external image is pinned by version tag and digest
def test_external_images_pinned() -> None:
    images = external_images(_text())
    assert {image.split(":")[0] for image in images} == {
        "docker/dockerfile",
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


def _shift(version: str, step: int) -> str:
    """Another release than `version`: `step` patches away, or one minor older at patch 0."""
    major, minor, patch = (int(part) for part in version.split("."))
    if patch + step >= 0:
        return f"{major}.{minor}.{patch + step}"
    return f"{major}.{minor - 1}.0"


def _next_major(version: str) -> str:
    return f"{int(version.split('.')[0]) + 2}.0.0"


def _retag(text: str, name: str, version: str, stage: str | None = None) -> str:
    """Give every `name` FROM line, or only the FROM line `AS <stage>`, the release `version`."""

    def swap(match: re.Match[str]) -> str:
        pinned = PINNED.fullmatch(match["image"])
        if pinned is None or pinned["name"] != name or stage not in (None, match["stage"]):
            return match[0]
        variant = pinned["tag"].split("-", 1)[1]
        return match[0].replace(f":{pinned['tag']}@", f":{version}-{variant}@")

    return FROM.sub(swap, text)


# AC6, packet 054 AC3 adversarial: a Python or Node tag that drifts from the repository pins is
# detected, also an older or newer patch release and a change of one Python stage only. The
# drift tags derive from the pin files, so a future pin cannot turn a case into a no-op.
@pytest.mark.parametrize(
    ("name", "drift", "stage"),
    [
        ("python", lambda v: _shift(v, -2), None),
        ("python", lambda v: _shift(v, -1), None),
        ("python", lambda v: _shift(v, 1), None),
        ("python", lambda v: _shift(v, 1), "app-build"),
        ("python", lambda v: _shift(v, -1), "app"),
        ("node", lambda v: _shift(v, -1), None),
        ("node", _next_major, None),
    ],
    ids=[
        "python-two-patches-older",
        "python-older-patch",
        "python-newer-patch",
        "python-app-build-only",
        "python-app-only",
        "node-older",
        "node-next-major",
    ],
)
def test_adversarial_version_drift_detected(
    name: str, drift: Callable[[str], str], stage: str | None
) -> None:
    pin = _python_pin() if name == "python" else _node_pin()
    original = _text()
    changed = _retag(original, name, drift(pin), stage)
    assert drift(pin) != pin
    assert changed != original
    if stage is not None:
        pairs = zip(original.splitlines(), changed.splitlines(), strict=True)
        diff = [old for old, new in pairs if old != new]
        assert len(diff) == 1 and diff[0].endswith(f" AS {stage}")
    assert version_problems(changed) != []


# Packet 054 AC3 adversarial: the Dockerfile has the new image, but a pin file keeps the old
# release. These are the states of Dependabot PRs #94 and #95, which change the Dockerfile only.
@pytest.mark.parametrize(
    ("python", "node", "problem"),
    [("3.14.10", None, "python tags"), (None, "22.23.5", "node tags"), ("3.14", None, "python")],
    ids=["pr-94", "pr-95", "python-minor-only"],
)
def test_adversarial_pin_file_drift_detected(
    python: str | None, node: str | None, problem: str
) -> None:
    assert python != _python_pin() and node != _node_pin()
    problems = version_problems(_text(), python=python, node=node)
    assert len(problems) == 1
    assert problems[0].startswith(problem)


# AC6 (DEC-11): the `# syntax=` frontend is the first line, pinned to a release and a digest
def test_syntax_directive_pinned() -> None:
    first = _text().splitlines()[0]
    (image,) = [m["image"] for m in SYNTAX.finditer(_text())]
    assert first == f"# syntax={image}"
    assert image.startswith("docker/dockerfile:1.")
    assert image_pin_problems([image]) == []


# AC6 adversarial: a syntax directive without a digest, with a bare major tag, or with a digest
# but no version tag is detected
@pytest.mark.parametrize(
    "directive",
    [
        "# syntax=docker/dockerfile:1.29.0",
        "# syntax=docker/dockerfile:1",
        "# syntax=docker/dockerfile:1@sha256:" + "a" * 64,
        "# syntax=docker/dockerfile@sha256:" + "a" * 64,
        "# syntax=docker/dockerfile:latest@sha256:" + "a" * 64,
    ],
    ids=["no-digest", "bare-major", "major-with-digest", "digest-no-tag", "latest"],
)
def test_adversarial_unpinned_syntax_detected(directive: str) -> None:
    lines = _text().splitlines()
    changed = "\n".join([directive, *lines[1:]])
    assert changed != _text()
    assert pin_problems(changed) != []


TEST_IMAGE_CONSTANT = re.compile(
    r'^(?P<name>[A-Z_]+_IMAGE) = \(?\s*(?P<value>(?:"[^"]*"\s*)+)\)?', re.M
)


def test_image_constants(path: Path) -> dict[str, str]:
    """The image constants of a test helper, with adjacent string literals joined."""
    text = path.read_text(encoding="utf-8")
    return {
        m["name"]: "".join(re.findall(r'"([^"]*)"', m["value"]))
        for m in TEST_IMAGE_CONSTANT.finditer(text)
    }


test_image_constants.__test__ = False  # a helper, not a test


# AC6 (DEC-11): the images that the tests pull are pinned by version tag and digest. The other
# test containers use the images that the tests build from this Dockerfile.
def test_test_images_pinned() -> None:
    constants = test_image_constants(Path("api/tests/conftest.py"))
    assert set(constants) == {"POSTGRES_IMAGE", "RYUK_IMAGE"}
    assert image_pin_problems(list(constants.values())) == []
    assert constants["POSTGRES_IMAGE"].startswith("postgres:17.")
    text = Path("api/tests/conftest.py").read_text(encoding="utf-8")
    assert "testcontainers_config.ryuk_image = RYUK_IMAGE" in text
    assert "PostgresContainer(POSTGRES_IMAGE" in text
    # The pull sites take the pinned constants or the Compose Dex pin, never a literal name.
    sources = [*Path("tests").glob("*.py"), *Path("api/tests").glob("*.py")]
    literal_pull = re.compile(r'(PostgresContainer|DockerContainer)\(\s*"')
    assert [str(s) for s in sources if literal_pull.search(s.read_text(encoding="utf-8"))] == []
    assert "_dex_image()" in Path("tests/test_dex_config.py").read_text(encoding="utf-8")


# AC6 adversarial: a moving PostgreSQL tag or a Ryuk image without a digest is detected
@pytest.mark.parametrize(
    "image",
    ["postgres:17", "postgres:17.12", "testcontainers/ryuk:0.8.1", "postgres@sha256:" + "a" * 64],
)
def test_adversarial_unpinned_test_image_detected(image: str) -> None:
    assert image not in test_image_constants(Path("api/tests/conftest.py")).values()
    assert image_pin_problems([image]) != []
