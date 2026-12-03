# CLAUDE.md

This file gives guidance to Claude Code (claude.ai/code) when it works with this repository.

## Project rules

The rules for all agents in this repository are imported below, so they load in every session. They take precedence over general defaults, including attribution formatting. Never use emojis.

@AGENTS.md

## Commands

```bash
# One-time setup (uv creates .venv/ from uv.lock)
make sync       # uv sync --locked

# Daily workflow
make lint       # ruff check and ruff format --check
make test       # pytest (tests/ directory)
make security   # bandit on .github/scripts, pip-audit on the locked dependencies
make precommit  # run all pre-commit hooks against every file
```

Run a single test:
```bash
uv run pytest tests/test_validate_pr.py::test_spec_link_accepts_three_digit_prefix -q
```

Run the application (refer to README.md for the environment variables):
```bash
uv run python -m pm                              # API on 127.0.0.1:8000
uv run alembic -c api/alembic.ini upgrade head   # migrations, migration role
npm --prefix web run dev                         # web development server
```

Run the local stack in Docker Compose (refer to README.md, "Local stack"):
```bash
make dev-certs   # once: mkcert certificate for https://pm.localhost:8443
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm migrate
```

## Architecture

### What the repository holds now

This repository holds the documents for an internal project and portfolio management service. It also holds the application skeleton from packet 002 and the container stack from packet 003.

- `docs/requirements/` (00-07): the requirement set. Start with `00-overview.md`. There is no `05` document.
- `docs/ARCHITECTURE.md` (document number 05) and `docs/adr/`: the architecture and the ADRs.
- `docs/reviews/`, `docs/STE-CHECKLIST.md` and `history/`: review records, wording points and the original sources.
- `.ai/`, `docs/specs/`, `docs/test-plans/`, `.github/` and `tests/`: the spec-first workflow and its checks (packet 001).
- `api/`: the backend skeleton (packet 002). The `pm` package is in `api/src/pm/`, the Alembic files in `api/alembic.ini` and `api/src/pm/db/migrations/`, the tests in `api/tests/`.
- `web/`: the frontend skeleton (packet 002). One placeholder page and a Vitest smoke test.
- `Dockerfile` and `deploy/`: the container images, the Compose stack (`prod`, `dev` and `migrate` profiles), Nginx and Dex (packet 003).

These documents are the product source of truth. A packet must not contradict them. Refer to "Product requirements and decisions" in AGENTS.md.

### Stack (ARCHITECTURE.md sections 3 and 15)

- Backend: Python 3.14 (`.python-version` pins 3.14.10), uv, FastAPI, SQLAlchemy 2.0 async, psycopg 3, Alembic and pydantic-settings, in `api/`. One root `pyproject.toml` and `uv.lock` hold the backend and the tooling.
- Frontend: React 19, TypeScript strict and Vite, with npm and `web/package-lock.json`, in `web/`. Node 22 (`web/.nvmrc`).
- Database: the central PostgreSQL 17 instance, with TLS (DEC-31.5). There is no database container. Tests use PostgreSQL 17 in testcontainers.
- Settings come from `PM_` environment variables only. The API reads `PM_DATABASE_URL` (runtime role). Only Alembic reads `PM_MIGRATION_DATABASE_URL` (migration role, OI-12).
- Spec 002 lists the pinned versions (DEC-11).

### Numbered packet system

Every change is a numbered packet with a shared three-digit prefix, for example `007`:

| Artifact | Path |
|---|---|
| Spec | `docs/specs/007-my-change.md` |
| Test plan | `docs/test-plans/007-my-change.md` |
| PR draft | `.ai/pr-description/007-my-change.md` |

Assign the next available prefix. Never renumber a packet. The three artifacts of a packet use the same `<nnn>-<slug>` file name. To find the current highest prefix, look in `docs/specs/`.

### Five-role workflow

The roles are in `.ai/roles/`. Run them in this order:

1. **Spec Writer** (`00_spec_writer.md`): writes `docs/specs/<nnn>-<slug>.md` from `.ai/templates/spec_template.md`. The spec lists the requirement IDs that it implements.
2. **Orchestrator** (`01_orchestrator.md`): breaks the spec into a task checklist and a commit plan.
3. **Implementer** (`02_implementer.md`): writes the minimum code for the acceptance criteria.
4. **Tester** (`03_tester.md`): writes `docs/test-plans/<nnn>-<slug>.md` and the pytest tests. The test plan maps tests to the `AT-nn` acceptance tests in 06.
5. **Reviewer** (`04_reviewer.md`): sorts findings into Blockers, Important and Suggestions.

### CI enforcement

`.github/scripts/validate_pr.py` runs on every PR. For a PR that changes code, it checks that:
- the PR body links a spec that matches `docs/specs/\d{3}-[a-z0-9][a-z0-9-]*.md`
- the PR changes the linked spec, its test plan and its PR draft
- the PR body and the PR draft check every AC of the linked spec.

A PR that changes only Markdown under `docs/`, `.ai/` or `.github/`, or `README.md` or `CHANGELOG.md`, needs no spec. A Dependabot PR that changes only `pyproject.toml`, `uv.lock`, `web/package.json`, `web/package-lock.json`, `Dockerfile`, `deploy/compose/compose.yaml` or workflow YAML files needs no spec.

The other workflows are `PR Title Check`, `CodeQL`, `Auto-approve maintenance PRs` and `Auto-manage Dependabot PRs`. Refer to "GitHub Enforcement" in AGENTS.md for the required checks.

### Tooling

- uv manages Python and the dependencies. Edit `pyproject.toml`, then run `uv lock` and `make sync`. Commit `uv.lock`.
- Ruff: line length 100, rule sets `E F I B UP`. mypy runs in strict mode on `api/`.
- npm manages the frontend. Edit `web/package.json` with exact versions, then run `npm --prefix web install` and commit `web/package-lock.json`.
- The pre-commit hooks run `ruff check --fix` and `ruff format` through `uv run`.
- `CHANGELOG.md` uses `MAJOR.MINOR.PATCH`. Keep changes under `## Unreleased` until a release is requested.
- Record the reasoning for non-obvious decisions in `log/changelog-YYYY-MM-DD.md`.
- Never use emojis.
