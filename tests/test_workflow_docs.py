"""Workflow documents and templates -- packet 001, extended by packets 002 and 003."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

from pm.operator.access_fixture import EXPECTED_TEAMS, EXPECTED_VISIBLE, PROJECTS, TEAMS
from pm.operator.demo_fixture import DEMO_PROJECTS

ROLES = sorted(Path(".ai/roles").glob("*.md"))
TEMPLATES = sorted(Path(".ai/templates").glob("*.md"))
WORKFLOW_DOCS = [
    Path("AGENTS.md"),
    Path("CLAUDE.md"),
    Path("README.md"),
    Path(".github/PULL_REQUEST_TEMPLATE.md"),
    Path("docs/specs/README.md"),
    Path("docs/test-plans/README.md"),
    *ROLES,
    *TEMPLATES,
]
# Two-digit packet names in the old aidev form, for example `<nn>-` or `03-my-change.md`.
TWO_DIGIT_PACKET = re.compile(
    r"<nn>|two-digit|(?:specs|test-plans|pr-description)/\d{2}-|(?<!\d)\d{2}-my-change"
)
REQUIRED_CHECKS = [
    "`test`",
    "`analyze (python)`",
    "`analyze (javascript-typescript)`",
    "`analyze (actions)`",
    "`Validate PR title`",
]


def _read(path: Path | str) -> str:
    return Path(path).read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, f"section not found: {heading}"
    return match.group(1)


# AC1, AC3: no workflow document still uses two-digit packet names
@pytest.mark.parametrize("path", WORKFLOW_DOCS, ids=str)
def test_no_two_digit_packet_names(path: Path) -> None:
    assert TWO_DIGIT_PACKET.findall(_read(path)) == []


# AC1, AC3 adversarial: the pattern finds each old form
@pytest.mark.parametrize(
    "text",
    [
        "`docs/specs/<nn>-<slug>.md`",
        "two-digit",
        "`03-my-change.md`",
        "docs/test-plans/07-my-change.md",
        ".ai/pr-description/15-x.md",
    ],
)
def test_adversarial_two_digit_forms_detected(text: str) -> None:
    assert TWO_DIGIT_PACKET.search(text)


# AC1: AGENTS.md has the new sections and keeps the required commands
def test_agents_sections() -> None:
    text = _read("AGENTS.md")
    for heading in [
        "Product requirements and decisions",
        "Documentation style",
        "Non-Negotiable Rules",
        "Commit and PR Title Convention",
        "Role Handoff Format",
        "Definition of Done",
        "Release Notes",
    ]:
        _section(text, heading)
    commands = _section(text, "Required Commands")
    assert commands.strip().splitlines() == ["- `make lint`", "- `make test`", "- `make security`"]
    assert "`003-my-change.md`" in text


# AC1: the product section names the source of truth, the C rule and the AC naming split
def test_agents_product_section() -> None:
    section = _section(_read("AGENTS.md"), "Product requirements and decisions")
    for phrase in [
        "docs/requirements/",
        "docs/ARCHITECTURE.md",
        "docs/adr/",
        "Requirements covered",
        "AT-nn",
        "confirmed (C) requirement",
        "Blocked on:",
        "`AC-01`",
        "07-decision-register.md",
        "log/changelog-YYYY-MM-DD.md",
        "CRLF",
        "British spelling",
        "To record",
        "Superseded by DEC-nn",
    ]:
        assert phrase in section, phrase


# AC1: the GitHub section lists the exact required checks and the merge rule
def test_agents_github_enforcement() -> None:
    section = _section(_read("AGENTS.md"), "GitHub Enforcement")
    assert "public" in section and "`protect-main`" in section
    assert "one approval" in section
    for check in REQUIRED_CHECKS:
        assert check in section, check
    assert "Agents never merge." in section
    assert "hermes/" in section and "codex/" in section
    # Packet 145 AC4: release branches of the owner are approved too.
    assert "`hermes/`, `codex/` or `release/`" in section
    # Packet 002 AC16: CodeQL now reports all three checks, and npm joins Dependabot.
    assert "until packet 002" not in section
    assert "Add these two checks to the ruleset after packet 002 merges." in section
    assert "`npm` (`/web`)" in section
    assert "`web/package.json`, `web/package-lock.json`" in section
    # Packet 003 AC12, AC15: Docker joins Dependabot. The section no longer calls it later work.
    assert "`docker` (`/`), `docker-compose` (`/deploy/compose`)" in section
    assert "`Dockerfile`, `deploy/compose/compose.yaml`" in section
    # Packet 016 AC7, AC9: Dependabot covers e2e/, and the E2E workflow is not required.
    assert "`npm` (`/e2e`) and `docker` (`/e2e`)" in section
    assert "`e2e/package.json`, `e2e/package-lock.json`, `e2e/Dockerfile`" in section
    assert (
        "The workflow `E2E` (job `e2e`) runs the browser smoke test on push to `main` and on "
        "manual start. It does not run on pull requests. It is not a required status check."
    ) in section
    required = section.split("before merge:", 1)[1].split("\n- ", 1)[0]
    assert "E2E" not in required and "`e2e`" not in required
    assert "A later packet adds `docker`" not in section


# AC2 (packet 001), packet 002 AC16: CLAUDE.md imports AGENTS.md, describes the skeleton
# that exists and no longer describes packet 002 as future work
def test_claude_md() -> None:
    text = _read("CLAUDE.md")
    assert "\n@AGENTS.md\n" in text
    assert "make venv" not in text and "make compile" not in text
    assert "Packet 002 adds" not in text and "There is no application code yet." not in text
    assert "pnpm" not in text and "3.13 or later" not in text
    assert Path("api/src/pm").is_dir() and Path("web/src").is_dir()
    for phrase in ["`api/src/pm/`", "`web/.nvmrc`", "`PM_DATABASE_URL`", "uv run python -m pm"]:
        assert phrase in text, phrase


# AC3: all five roles and all aidev templates are present
def test_roles_and_templates_present() -> None:
    assert [p.name for p in ROLES] == [
        "00_spec_writer.md",
        "01_orchestrator.md",
        "02_implementer.md",
        "03_tester.md",
        "04_reviewer.md",
    ]
    assert len(TEMPLATES) == 8
    assert Path(".ai/pr-description/.gitkeep").is_file()


# AC3: the spec template has a requirements table and the test plan template an AT line
def test_templates_link_requirements() -> None:
    spec = _section(_read(".ai/templates/spec_template.md"), "Requirements covered")
    assert "| ID | Status (C/P/O) | Document | What this packet does |" in spec
    plan = _section(_read(".ai/templates/test_plan_template.md"), "Acceptance tests (06)")
    assert "AT-nn" in plan


# AC3: the PR templates list the same required checks as AGENTS.md
@pytest.mark.parametrize(
    "path",
    [".ai/templates/pr_description_template.md", ".ai/templates/pr_draft_template.md"],
)
def test_pr_templates_list_required_checks(path: str) -> None:
    text = _read(path)
    for check in REQUIRED_CHECKS:
        assert check in text, check
    assert "CodeQL / analyze" not in text


# AC4: the repository PR template keeps the three make commands
def test_github_pr_template_testing_commands() -> None:
    section = _section(_read(".github/PULL_REQUEST_TEMPLATE.md"), "Testing")
    for command in ["`make lint`", "`make test`", "`make security`"]:
        assert command in section


# AC9 (packet 001), packet 002 AC16: README points to AGENTS.md and lists the make targets
def test_readme_development_workflow() -> None:
    section = _section(_read("README.md"), "Development workflow")
    assert "AGENTS.md" in section
    for target in ["make sync", "make lint", "make test", "make security", "make precommit"]:
        assert target in section, target
    assert "```bash\nmake sync\nmake lint\nmake test\nmake security\n```" in section


# Packet 002 AC16: README tells how to start both parts with the database variables, and keeps
# the credentials outside the repository (OI-14, LOCAL-02)
def test_readme_names_database_variables() -> None:
    section = _section(_read("README.md"), "Run the application")
    for phrase in [
        "`PM_DATABASE_URL`",
        "`PM_MIGRATION_DATABASE_URL`",
        "`PM_ENVIRONMENT`",
        "`PM_DATABASE_TLS_DISABLED_FOR_TESTS`",
        "PostgreSQL 17",
        "outside the repository",
        "`~/.config/pm-app/dev.env` with mode 600",
        "uv run python -m pm",
        "uv run alembic -c api/alembic.ini upgrade head",
        "npm --prefix web run dev",
    ]:
        assert phrase in section, phrase


LOCAL_STACK_COMMAND = (
    "docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env"
)


# Packet 003 AC15 (AT-40 part, LOCAL-02 part): the README tells a newcomer how to start, migrate
# and stop the local stack, and names the origin, the issuer and the prerequisites
def test_readme_local_stack() -> None:
    section = _section(_read("README.md"), "Local stack")
    for phrase in [
        "Docker Engine with Compose v2",
        "mkcert",
        "`~/.config/pm-app/dev.env` with mode 600",
        "`PM_DATABASE_URL`",
        "`PM_MIGRATION_DATABASE_URL`",
        "mkcert -install",
        "make dev-certs",
        f"{LOCAL_STACK_COMMAND} --profile dev up --build",
        f"{LOCAL_STACK_COMMAND} run --rm migrate",
        f"{LOCAL_STACK_COMMAND} --profile dev down",
        "`https://pm.localhost:8443`",
        "`https://pm.localhost:8443/dex`",
        "`https://pm.localhost:8443/auth/callback`",
        "development-only values",
        "There is no default credential.",
        "Never commit a key or a certificate.",
        "`PM_SERVICE_HOST`",
        "`PM_COMPOSE_NETWORK_PREFIX`",
    ]:
        assert phrase in section, phrase


# Packet 003 AC15: CLAUDE.md lists the local stack commands and the deploy/ folder
def test_claude_md_local_stack() -> None:
    text = _read("CLAUDE.md")
    assert "the container stack from packet 003" in text
    assert "`Dockerfile` and `deploy/`" in text
    assert f"{LOCAL_STACK_COMMAND} --profile dev up --build" in text
    # Packet 021 AC6: the e2e files of packet 016 now follow compose.yaml in the same sentence.
    assert "`Dockerfile`, `deploy/compose/compose.yaml`, `e2e/package.json`" in text
    assert "`e2e/Dockerfile` or workflow YAML files" in text


def _subsection(text: str, heading: str) -> str:
    match = re.search(rf"^### {re.escape(heading)}\n(.*?)(?=^##+ |\Z)", text, re.M | re.S)
    assert match, f"subsection not found: {heading}"
    return match.group(1)


DEPENDABOT_FILES = re.compile(r"Dependabot[^\n]*?changes? only ([^\n]*?) or workflow YAML files")


def _dependabot_files(text: str) -> list[str]:
    match = DEPENDABOT_FILES.search(text)
    assert match, "no Dependabot file list"
    return re.findall(r"`([^`]+)`", match.group(1))


def _validator_dependabot_files() -> set[str]:
    script = Path(".github/scripts/validate_pr.py")
    spec = importlib.util.spec_from_file_location("validate_pr_for_docs", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return set(module.DEPENDABOT_ALLOWED_ROOT_FILES)


def _claude_ci_section() -> str:
    return _subsection(_read("CLAUDE.md"), "CI enforcement")


# Packet 021 AC1: CLAUDE.md lists the Dependabot files of AGENTS.md in the same order, and the
# set is the set that validate_pr.py accepts
def test_claude_md_dependabot_files_match_agents_and_validator() -> None:
    claude = _dependabot_files(_claude_ci_section())
    agents = _dependabot_files(_section(_read("AGENTS.md"), "GitHub Enforcement"))
    assert claude == agents
    assert set(claude) == _validator_dependabot_files()
    assert claude[-4:] == [
        "deploy/compose/compose.yaml",
        "e2e/package.json",
        "e2e/package-lock.json",
        "e2e/Dockerfile",
    ]


# Packet 021 AC1 adversarial: a swapped order or a missing file differs from the sources
@pytest.mark.parametrize(
    ("old", "new"),
    [
        (
            "`e2e/package.json`, `e2e/package-lock.json`",
            "`e2e/package-lock.json`, `e2e/package.json`",
        ),
        (", `e2e/Dockerfile` or workflow", " or workflow"),
        ("`uv.lock`, ", ""),
    ],
)
def test_adversarial_dependabot_list_drift_detected(old: str, new: str) -> None:
    section = _claude_ci_section()
    drifted = section.replace(old, new)
    assert drifted != section
    agents = _dependabot_files(_section(_read("AGENTS.md"), "GitHub Enforcement"))
    assert _dependabot_files(drifted) != agents


def _workflow_names() -> list[str]:
    paths = sorted(Path(".github/workflows").glob("*.yml"))
    assert paths
    return [yaml.safe_load(_read(path))["name"] for path in paths]


def _missing(section: str, items: list[str]) -> list[str]:
    return [item for item in items if item not in section]


# Packet 021 AC2: CLAUDE.md names every workflow and the E2E sentence of AGENTS.md
def test_claude_md_names_every_workflow() -> None:
    section = _claude_ci_section()
    names = _workflow_names()
    assert "E2E" in names
    assert _missing(section, [f"`{name}`" for name in names]) == []
    agents = _section(_read("AGENTS.md"), "GitHub Enforcement")
    (e2e,) = re.findall(r"^- (The workflow `E2E` .*)$", agents, re.M)
    assert e2e in section


# Packet 021 AC2 adversarial: a section without one workflow name is caught
@pytest.mark.parametrize("name", ["E2E", "CodeQL", "CI"])
def test_adversarial_missing_workflow_detected(name: str) -> None:
    section = _claude_ci_section().replace(f"`{name}`", name)
    assert _missing(section, [f"`{n}`" for n in _workflow_names()]) == [f"`{name}`"]


def _top_level_folders() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"])
    paths = [p for p in out.decode().split("\0") if "/" in p]
    return sorted({p.split("/", 1)[0] for p in paths})


def _holds_now() -> str:
    return _subsection(_read("CLAUDE.md"), "What the repository holds now")


# Packet 021 AC3: CLAUDE.md names every top-level folder in git, and the web line is current
def test_claude_md_names_every_top_level_folder() -> None:
    folders = _top_level_folders()
    assert {"api", "web", "deploy", "e2e", "spikes", "log"} <= set(folders)
    section = _holds_now()
    assert _missing(section, [f"`{folder}/" for folder in folders]) == []
    assert "`spikes/adr-0008/`" in section
    assert "placeholder page" not in section


# Packet 021 AC3 adversarial: a section without the e2e/ or spikes/ line is caught
@pytest.mark.parametrize("folder", ["e2e", "spikes", "log"])
def test_adversarial_missing_folder_detected(folder: str) -> None:
    lines = _holds_now().splitlines(keepends=True)
    drifted = "".join(line for line in lines if f"`{folder}/" not in line)
    assert _missing(drifted, [f"`{f}/" for f in _top_level_folders()]) == [f"`{folder}/"]


def _make_targets() -> list[str]:
    (phony,) = re.findall(r"^\.PHONY:(.*)$", _read("Makefile"), re.M)
    return phony.split()


def _make_recipe(target: str) -> str:
    match = re.search(rf"^{re.escape(target)}:\n((?:\t.*\n)+)", _read("Makefile"), re.M)
    assert match, target
    return match.group(1)


# Packet 021 AC4: CLAUDE.md names every make target of the Makefile
def test_claude_md_names_every_make_target() -> None:
    targets = _make_targets()
    assert {"e2e-dev", "e2e-clean", "spike-0008", "spike-0008-v11"} <= set(targets)
    assert _missing_make_targets(_section(_read("CLAUDE.md"), "Commands"), targets) == []


def _missing_make_targets(commands: str, targets: list[str]) -> list[str]:
    return [t for t in targets if not re.search(rf"make {re.escape(t)}(?![\w-])", commands)]


# Packet 021 AC4 adversarial: `make spike-0008-v11` alone does not count as `make spike-0008`
def test_adversarial_make_target_prefix_detected() -> None:
    commands = _section(_read("CLAUDE.md"), "Commands")
    drifted = re.sub(r"^make spike-0008 .*\n", "", commands, flags=re.M)
    assert drifted != commands and "make spike-0008-v11" in drifted
    assert _missing_make_targets(drifted, _make_targets()) == ["spike-0008"]


# Packet 021 AC4: CLAUDE.md names the web scripts, the stop command and the README pointers
def test_claude_md_commands() -> None:
    commands = _section(_read("CLAUDE.md"), "Commands")
    scripts = json.loads(_read("web/package.json"))["scripts"]
    for script in ("test", "typecheck", "lint", "build"):
        assert script in scripts, script
    for phrase in [
        "npm --prefix web test",
        "npm --prefix web run typecheck",
        "npm --prefix web run lint",
        "npm --prefix web run build",
        f"{LOCAL_STACK_COMMAND} --profile dev down",
        '"Operator commands"',
        '"Browser smoke test"',
        '"Sign in as each synthetic role"',
    ]:
        assert phrase in commands, phrase


# Packet 021 AC5: the Stack section names the SQLAlchemy line that pyproject.toml pins
def test_claude_md_sqlalchemy_line_matches_pyproject() -> None:
    dependencies = tomllib.loads(_read("pyproject.toml"))["project"]["dependencies"]
    (pin,) = [d for d in dependencies if d.startswith("sqlalchemy[asyncio]==")]
    line = ".".join(pin.split("==", 1)[1].split(".")[:2])
    text = _read("CLAUDE.md")
    stack = _subsection(text, "Stack (ARCHITECTURE.md sections 3 and 15)")
    assert f"SQLAlchemy {line} async" in stack
    assert set(re.findall(r"SQLAlchemy (\d+\.\d+)", text)) == {line}


# Packet 021 AC5: each make comment in CLAUDE.md names the steps that the Makefile runs
@pytest.mark.parametrize(
    ("target", "recipe_token", "comment_word"),
    [
        ("sync", "npm --prefix web ci", "npm ci"),
        ("lint", "mypy", "mypy"),
        ("lint", "lint-imports", "import-linter"),
        ("lint", "run typecheck", "tsc"),
        ("lint", "run lint", "ESLint"),
        ("test", "web test", "Vitest"),
        ("test", "run build", "web build"),
        ("test", "check:no-eval", "no-eval"),
        ("security", "bandit", "Bandit"),
        ("security", "pip-audit", "pip-audit"),
        ("security", "--prefix web audit", "npm audit"),
        ("security", "--prefix e2e audit", "e2e/"),
    ],
)
def test_claude_md_make_comments(target: str, recipe_token: str, comment_word: str) -> None:
    assert recipe_token in _make_recipe(target)
    commands = _section(_read("CLAUDE.md"), "Commands")
    (comment,) = re.findall(rf"^make {re.escape(target)} +# (.*)$", commands, re.M)
    assert comment_word in comment, (target, comment)


# Packet 007 AC22 (LOCAL-02 part): the README tells how to sign in as each synthetic role and
# how to run the operator commands
# Packet 008 AC15: the README describes the access fixture and what each synthetic user sees
def test_readme_access_fixture() -> None:
    fixture = _section(_read("README.md"), "Local stack")
    for team in TEAMS:
        assert f"| {team.name} | {'yes' if team.retired else 'no'} |" in fixture, team.name
    for project in PROJECTS:
        assert f"| {project.name} | {project.visibility.value} | `{project.owner}` |" in fixture
    for user, visible in EXPECTED_VISIBLE.items():
        ordered = [p.name for p in PROJECTS if p.name in visible]
        teams = ", ".join(EXPECTED_TEAMS[user])
        assert f"| `{user}` | {', '.join(ordered)} | {teams} |" in fixture, user
    phrases = [
        "issuer and subject pair",
        "A retired team gives no access",
        "same 404",
        "only `id`, `name` and `retired`",
    ]
    for phrase in phrases:
        assert phrase in fixture, phrase


# Packet 012 AC16: the README lists the demo slice routes and the demo data of dev-seed
def test_readme_demo_slice() -> None:
    section = _section(_read("README.md"), "Local stack")
    for route in (
        "`POST /api/v1/projects`",
        "`POST /api/v1/tasks`",
        "`GET /api/v1/projects/{project_id}/board`",
        "`POST /api/v1/tasks/{task_id}/move`",
        # Packet 017 AC17: the reorder and the column page of Load more.
        "`POST /api/v1/tasks/{task_id}/reorder`",
        "`GET /api/v1/projects/{project_id}/board/columns/{status}`",
    ):
        assert f"| {route} |" in section, route
    for project in DEMO_PROJECTS:
        assert f"| {project.name} | {project.visibility.value}" in section, project.name
    for phrase in ("`409` with the current card", "`X-PM-CSRF-Token`", "`?done=all`"):
        assert phrase in section, phrase


# Packet 013 AC16: the README walks through the demo slice in the browser, names what each
# synthetic user can do, and points at dev-seed
def test_readme_demo_walk_through() -> None:
    section = _section(_read("README.md"), "Local stack")
    match = re.search(r"^### Demo walk-through\n(.*?)(?=^### |\Z)", section, re.M | re.S)
    assert match, "no Demo walk-through section"
    walk = match.group(1)
    for phrase in (
        "`dev-seed`",
        '"Sign in"',
        "`/projects`",
        '"Create project"',
        "`/projects/<project_id>`",
        '"Create task"',
        '"Move to"',
        "Reload the page",
        "This task changed. The board is reloaded.",
    ):
        assert phrase in walk, phrase
    for user in ("admin", "owner", "contributor", "viewer"):
        assert f"| `{user}` |" in walk, user


MIGRATIONS = Path("api/src/pm/db/migrations/versions")
# Packet 031: a column grant, for example `UPDATE (read_at)`, is one privilege.
README_GRANT = re.compile(r"^GRANT ([A-Za-z_(), ]+) ON (\S+) TO <runtime-user>;$", re.M)


def _migration_grants() -> dict[str, set[str]]:
    """The union of RUNTIME_GRANTS of every revision: table -> privileges."""
    grants: dict[str, set[str]] = {}
    for path in sorted(MIGRATIONS.glob("[0-9]*.py")):
        spec = importlib.util.spec_from_file_location(f"revision_{path.stem}", path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for table, privileges in getattr(module, "RUNTIME_GRANTS", {}).items():
            grants.setdefault(table, set()).update(p.strip() for p in privileges.split(","))
    return grants


def _readme_grants(text: str) -> dict[str, set[str]]:
    (block,) = re.findall(r"```sql\n(.*?)```", text, re.S)
    grants: dict[str, set[str]] = {}
    for privileges, table in README_GRANT.findall(block):
        grants.setdefault(table, set()).update(p.strip() for p in privileges.split(","))
    assert len(README_GRANT.findall(block)) == len(block.strip().splitlines()), block
    return grants


# Packet 008 review round 2: the manual grants in the README are exactly the runtime grants of
# every migration revision, so a later revision cannot add grants that the README misses
def test_readme_grants_match_migrations() -> None:
    readme = _readme_grants(_section(_read("README.md"), "Run the application"))
    migrations = _migration_grants()
    assert {"project", "disclosure_revision", '"user"'} <= set(migrations)
    assert readme == migrations


# Packet 008 review round 2 adversarial: a README without one revision's grant line differs
def test_adversarial_readme_grant_drift_detected() -> None:
    section = _section(_read("README.md"), "Run the application")
    line = "GRANT SELECT, UPDATE ON disclosure_revision TO <runtime-user>;\n"
    drifted = section.replace(line, "")
    assert drifted != section
    assert _readme_grants(drifted) != _migration_grants()


def test_readme_sign_in_and_operator_commands() -> None:
    readme = _read("README.md")
    local = _section(readme, "Local stack")
    for phrase in [
        "operator dev-seed",
        "-e PM_ENVIRONMENT=development -e PM_OIDC_ISSUER=https://pm.localhost:8443/dex",
        ".dev-certs/rootCA.pem",
        "never by email",
        "Sign out",
    ]:
        assert phrase in local, phrase
    operator = _section(readme, "Operator commands")
    for phrase in [
        "`admin-bootstrap --issuer <issuer> --subject <subject>`",
        "`sessions-purge`",
        "`dev-seed`",
        "run --rm \\\n  operator admin-bootstrap",
        "`PM_MIGRATION_DATABASE_URL`",
        "exactly `PM_OIDC_ISSUER`",
        "refuses a suspended profile",
        "never becomes an administrator",
    ]:
        assert phrase in operator, phrase
    variables = _section(readme, "Run the application")
    for name in ("PM_OIDC_ISSUER", "PM_IDENTITY_MODE", "PM_RUNTIME_DATABASE_ROLE"):
        assert f"`{name}`" in variables, name


# Packet 011 AC5: the README names the database CA setting, the full prerequisites and the
# steps for a browser on another computer
def test_readme_database_ca_and_remote_browser() -> None:
    readme = _read("README.md")
    local = _section(readme, "Local stack")
    for phrase in [
        "`make`",
        "`libnss3-tools`",
        "sudo apt install make libnss3-tools",
        "`PM_DATABASE_CA_FILE`",
        "mode 644",
        "absolute path",
        "&sslrootcert=",
        "`api`, `api-dev`, `migrate` and `operator`",
        "### Browser on another computer",
        "ssh -L 8443:127.0.0.1:8443",
        "Copy only `.dev-certs/rootCA.pem`",
        "Never copy `rootCA-key.pem`",
        "`certutil -user -addstore Root rootCA.pem`",
        "security add-trusted-cert",
        "update-ca-certificates",
        "Firefox uses its own trust store",
        "Remove the root when you no longer need it.",
    ]:
        assert phrase in local, phrase
    for command in ["mkcert -install", "make dev-certs", "operator dev-seed"]:
        assert command in local, command
    assert "sslrootcert" in _section(readme, "Run the application")
    assert "`PM_DATABASE_CA_FILE`" in _section(readme, "Operator commands")
    assert "sslmode=require" not in readme.replace(
        "The API refuses a URL without `sslmode=require`", ""
    )


# Packet 015 AC12: the README tells how to run the browser smoke test, what it checks, that it
# never touches the development database or a running stack, and where the failure files are
# Packet 016 AC9: CI runs it on push to main and on manual start, with a failure artifact
def test_readme_browser_smoke_test() -> None:
    readme = _read("README.md")
    section = _section(readme, "Browser smoke test")
    for phrase in [
        "### Prerequisites of the smoke test",
        "Docker Engine with Compose v2",
        "make e2e-dev",
        "make e2e-clean",
        "PM_E2E_HTTPS_PORT=18443 make e2e-dev",
        "section 6.1, steps 5-9",
        "`admin`, `owner`, `contributor` and `viewer`",
        '"Demo walk-through"',
        "Back after sign-out (N-017)",
        # Packet 034 AC8: the AT-108 cases and the short idle limit of the e2e stack
        "The browser state cases of AT-108 (packet 034).",
        "an account switch to a second Dex user in the same browser",
        "the idle limit of its stack to 60 seconds, the minimum of the API",
        "`make test` and the `CI` workflow do not run it.",
        # Packet 016 AC9: the E2E workflow, its triggers and the failure artifact
        "The `E2E` workflow runs `make e2e-dev` on every push to `main`",
        "on a manual start in the Actions tab",
        "It does not run on pull requests, and it is not a required check.",
        "the artifact `e2e-failure-<run id>-<attempt>` for 7 days",
        "`run.log`",
        "never touches the development database or a running development stack",
        "never reads `~/.config/pm-app/dev.env`",
        "It never uses port 8443, the project `pm-app` or the image tag `local`.",
        "The certificate check stays on.",
        "`e2e/test-results/`",
        "`stack.log`",
        "one line for each test with its result and its time",
    ]:
        assert phrase in section, phrase
    targets = _section(readme, "Development workflow")
    assert "| `make e2e-dev` |" in targets and "| `make e2e-clean` |" in targets
    variables = _section(readme, "Local stack")
    assert "| `PM_DEV_HTTPS_PORT` | `8443` |" in variables
    assert "`https://pm.localhost:<port>/dex`" in variables


def _subsection(text: str, heading: str) -> str:
    match = re.search(rf"^### {re.escape(heading)}\n(.*?)(?=^##+ |\Z)", text, re.M | re.S)
    assert match, f"subsection not found: {heading}"
    return match.group(1)


# Packet 066 AC11 (DEC-51): the runbook of the published demo names the access gate as the real
# protection, the three variables, the steps in order and the way back. Example names only.
def test_readme_publish_demo() -> None:
    section = _subsection(_read("README.md"), "Publish the demo behind an access gate")
    for phrase in [
        "**The access gate is the real protection.**",
        "The synthetic users and their passwords are public in this repository.",
        "Never route the tunnel before the gate works.",
        "| `PM_DEV_PUBLIC_ORIGIN` | not set |",
        "| `PM_DEV_PUBLIC_HOST` | not set |",
        "| `PM_DEV_BIND_ADDRESS` | `127.0.0.1` |",
        "Production and test refuse `PM_DEV_PUBLIC_ORIGIN` at start-up.",
        "make dev-certs PM_DEV_PUBLIC_HOST=demo.example.org",
        "-e PM_ENVIRONMENT=development -e PM_DEV_PUBLIC_ORIGIN=https://demo.example.org",
        "-e PM_OIDC_ISSUER=https://demo.example.org/dex operator dev-seed",
        "a ufw rule does not block a published port",
        "Go back to `https://pm.localhost:<port>` in this order:",
        "Remove the three lines from `dev.env`.",
    ]:
        assert phrase in section, phrase
    steps = re.findall(r"^(\d+)\. ", section, re.M)
    assert steps == [str(n) for n in range(1, 10)] + [str(n) for n in range(1, 6)]
    assert section.index("Set up the access gate") < section.index("Route the tunnel")
    hosts = set(re.findall(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:org|com|net|io|dev)\b", section))
    assert hosts == {"demo.example.org"}, hosts
    addresses = set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", section))
    assert addresses <= {"127.0.0.1", "192.0.2.10", "192.0.2.20"}, addresses


# Packet 018 AC18: the README lists every administration route and every new problem type, and
# the walk-through names the three screens
def test_readme_task_detail() -> None:
    """Packet 019 AC20: the README lists the task detail routes and the task page steps."""
    section = _section(_read("README.md"), "Local stack")
    match = re.search(r"^### Task detail\n(.*?)(?=^### |\Z)", section, re.M | re.S)
    assert match, "no Task detail section"
    detail = match.group(1)
    for route in (
        "`GET /api/v1/tasks/{task_id}`",
        "`PATCH /api/v1/tasks/{task_id}`",
        "`GET /api/v1/tasks/{task_id}/assignee-candidates`",
        "`POST /api/v1/tasks/{task_id}/assignees`",
        "`DELETE /api/v1/tasks/{task_id}/assignees/{user_id}`",
        "`GET /api/v1/tasks/{task_id}/activity`",
    ):
        assert f"| {route} |" in detail, route
    for phrase in (
        "`If-Match`",
        "`if_match_required`",
        "`revision_conflict`",
        "`/tasks/<task_id>`",
    ):
        assert phrase in detail, phrase


def test_readme_my_tasks_and_filters() -> None:
    """Packet 024 AC16: the README lists the My tasks routes, the board filters and the steps."""
    section = _section(_read("README.md"), "Local stack")
    match = re.search(r"^### My tasks and board filters\n(.*?)(?=^### |\Z)", section, re.M | re.S)
    assert match, "no My tasks and board filters section"
    text = match.group(1)
    for route in (
        "`GET /api/v1/my-tasks`",
        "`GET /api/v1/my-tasks/filter-options`",
        "`GET /api/v1/projects/{project_id}/board/people`",
    ):
        assert f"| {route} |" in text, route
    for phrase in (
        "`q`",
        "`assignment`",
        "`assignee`",
        "`team`",
        "`invalid_reference`",
        '"Show filters"',
    ):
        assert phrase in text, phrase


def test_readme_team_board_api() -> None:
    """Packet 075 AC11: the README lists the team board routes and the team board filters."""
    section = _section(_read("README.md"), "Local stack")
    match = re.search(r"^### Team board API\n(.*?)(?=^### |\Z)", section, re.M | re.S)
    assert match, "no Team board API section"
    text = match.group(1)
    for route in (
        "`GET /api/v1/team-boards`",
        "`GET /api/v1/teams/{team_id}/board`",
        "`GET /api/v1/teams/{team_id}/board/columns/{status}`",
        "`GET /api/v1/teams/{team_id}/board/people`",
        "`GET /api/v1/teams/{team_id}/board/projects`",
    ):
        assert f"| {route} |" in text, route
    for phrase in ("`project`", "`origin`", "`invalid_reference`", "`404`", "excludes operational"):
        assert phrase in text, phrase


def test_readme_search() -> None:
    """Packet 037 AC10: the README lists the search route, its rules and the steps."""
    section = _section(_read("README.md"), "Local stack")
    match = re.search(r"^### Search\n(.*?)(?=^### |\Z)", section, re.M | re.S)
    assert match, "no Search section"
    text = match.group(1)
    assert "| `GET /api/v1/search` |" in text
    for phrase in ("`q`", "`T-104`", "`P-104`", "`RI-`", "200 characters", '"Search"'):
        assert phrase in text, phrase


def test_readme_admin_routes() -> None:
    section = _section(_read("README.md"), "Local stack")
    match = re.search(r"^### Administration\n(.*?)(?=^### |\Z)", section, re.M | re.S)
    assert match, "no Administration section"
    admin = match.group(1)
    for route in (
        "`GET /api/v1/users`",
        "`PATCH /api/v1/users/{user_id}`",
        "`POST /api/v1/users/{user_id}/suspend`",
        "`POST /api/v1/users/{user_id}/reactivate`",
        "`POST /api/v1/teams`",
        "`PATCH /api/v1/teams/{team_id}`",
        "`POST /api/v1/teams/{team_id}/retire`",
        "`GET /api/v1/teams/{team_id}/memberships`",
        "`POST /api/v1/teams/{team_id}/memberships`",
        "`DELETE /api/v1/teams/{team_id}/memberships/{user_id}`",
    ):
        assert f"| {route} |" in admin, route
    for problem in (
        "last_administrator",
        "team_name_taken",
        "team_retired",
        "team_has_outstanding_work",
        "membership_exists",
    ):
        assert f"`{problem}`" in admin, problem
    for path in ("`/admin/users`", "`/admin/teams`", "`/admin/teams/<team_id>`"):
        assert path in admin, path


FRAGMENT_PATH = "docs/changelog/unreleased/<packet file stem>.md"
PACKET_LOG_PATH = "log/<packet file stem>.md"
PR_TEMPLATES = [
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".ai/templates/pr_draft_template.md",
    ".ai/templates/pr_description_template.md",
]


def _new_entry_rules(text: str) -> list[str]:
    """Rule lines that still send new entries to CHANGELOG.md or to a daily log file."""
    return [
        line
        for line in text.splitlines()
        if re.search(r"(Record|reasoning)[^\n]*`log/changelog-YYYY-MM-DD\.md`\.$", line)
        or re.search(r"(Add to|Keep [^\n]*under)[^\n]*(CHANGELOG\.md|## Unreleased)", line)
    ]


# Packet 067 AC6: the agent rules name the fragment, the packet log file and decision 3
def test_changelog_fragment_rules() -> None:
    agents = _section(_read("AGENTS.md"), "Release Notes")
    tooling = _subsection(_read("CLAUDE.md"), "Tooling")
    for text in (agents, tooling):
        for phrase in [
            FRAGMENT_PATH,
            PACKET_LOG_PATH,
            "without `hermes/`",
            "edit",
            "in place",
            "review round N",
            "`log/changelog-YYYY-MM-DD.md`",
            "make changelog-release VERSION=x.y.z",
        ]:
            assert phrase in text, phrase
    assert "dated heading" in agents and "dated heading" in tooling
    # Round 3: also the generic adoption template and the PR templates.
    for path in (
        "AGENTS.md",
        "CLAUDE.md",
        ".ai/templates/adoption_agents_template.md",
        *PR_TEMPLATES,
    ):
        assert _new_entry_rules(_read(path)) == [], path
    holds = _holds_now()
    assert "`docs/changelog/unreleased/`" in holds
    assert "one `<packet file stem>.md` file for each packet" in holds
    for path in PR_TEMPLATES:
        lines = _read(path).splitlines()
        (box,) = [line for line in lines if line.startswith("- [ ]") and "changelog" in line]
        assert FRAGMENT_PATH in box and "Do not edit `CHANGELOG.md`" in box, path
    policy = _read("CHANGELOG.md").split("\n## Unreleased\n", 1)[0]
    assert "New entries go only in fragments" in policy
    assert FRAGMENT_PATH in policy and "make changelog-release VERSION=x.y.z" in policy


# Packet 067 AC6 adversarial: the old rule lines fail the check
@pytest.mark.parametrize(
    "line",
    [
        "- Record the reasoning behind non-obvious decisions in `log/changelog-YYYY-MM-DD.md`.",
        "  - Implementation reasoning: `log/changelog-YYYY-MM-DD.md`.",
        "- [ ] Add to `CHANGELOG.md` `Unreleased` if the change needs a note.",
        "- `CHANGELOG.md` uses `MAJOR.MINOR.PATCH`. Keep changes under `## Unreleased` until.",
        "- Keep unreleased work under `## Unreleased` in `CHANGELOG.md` if the repo uses notes.",
    ],
)
def test_adversarial_old_entry_rules_detected(line: str) -> None:
    assert _new_entry_rules(f"# Doc\n{line}\n") == [line]
