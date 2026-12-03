# pm-app

The requirements, architecture and decision records for the internal project and portfolio management service: Kanban boards plus portfolio reporting, with configurable fields and live updates.

The service is not built yet. This repository holds the document set that the build starts from, and the application skeleton in `api/` and `web/` (packet 002).

## Contents

| Path | Contents |
|---|---|
| `docs/requirements/00-overview.md` | Scope, document map, status legend, glossary and references. Start here |
| `docs/requirements/01-work-management.md` | Projects, tasks, boards, custom fields, live updates |
| `docs/requirements/02-reporting.md` | Dashboards, metrics, reports, PDF and CSV exports |
| `docs/requirements/03-access-control.md` | The permission catalogue and the access tests |
| `docs/requirements/04-non-functional-and-operations.md` | Okta, sessions, targets, recovery, accessibility |
| `docs/ARCHITECTURE.md` | Architecture (FastAPI, React, PostgreSQL) |
| `docs/adr/` | Architecture decision records |
| `docs/requirements/06-delivery-and-acceptance.md` | Increments, gates, acceptance tests, fixtures |
| `docs/requirements/07-decision-register.md` | Decisions, open items, accepted risks, review record |
| `docs/reviews/` | The independent review, the re-check, and their triage |
| `docs/STE-CHECKLIST.md` | Wording points from the language pass that need a decision |
| `history/source/` | The original architecture (v0.1) and specification (v1.11) |
| `api/` | The backend skeleton: FastAPI, SQLAlchemy 2.0 async, psycopg 3, Alembic |
| `web/` | The frontend skeleton: React 19, TypeScript and Vite |

There is no `05` document. The architecture fills that place.

## Status markers

Each requirement has a status:

- **C**: confirmed by the service product owner.
- **P**: a proposal for review.
- **O**: open.

The decision register (07) records every decision and the rule that it replaces.

## Development workflow

Every change follows the spec-first workflow in `AGENTS.md`. Each change is a numbered packet with a spec, a test plan and a PR draft. A packet implements part of the requirement set and must not contradict it.

The tooling uses uv for Python and npm for the frontend. You need:

- uv. It installs Python 3.14.10 from `.python-version`.
- Node 22 LTS with npm. `web/.nvmrc` names the version that CI uses.
- Docker, for the PostgreSQL 17 tests. Without Docker, these tests skip on your machine. In CI they must run.

The make targets are:

| Target | What it does |
|---|---|
| `make sync` | Installs the locked dependencies (`uv sync --locked` and `npm ci` in `web/`) |
| `make lint` | Runs `ruff check`, `ruff format --check`, mypy (strict, `api/`), `tsc --noEmit` and ESLint (`web/`) |
| `make test` | Runs pytest and Vitest, builds the web bundle, and fails if the bundle uses `eval` |
| `make security` | Runs Bandit on `.github/scripts` and `api/src`, pip-audit on the locked dependencies, and `npm audit` on the web runtime dependencies |
| `make precommit` | Runs the pre-commit hooks on every file |

A new clone needs these commands:

```bash
make sync
make lint
make test
make security
```

## Run the application

Development connects to the existing development PostgreSQL 17 instance (DEC-31.5). There is no local database container. Each developer uses personal, development-only credentials for that instance (OI-14).

The API reads its settings from environment variables only. `.env.example` names them:

| Variable | Use |
|---|---|
| `PM_DATABASE_URL` | Runtime role. The API reads only this database URL |
| `PM_MIGRATION_DATABASE_URL` | Migration (owner) role. Only Alembic reads it |
| `PM_ENVIRONMENT` | `production` (default), `development` or `test` |
| `PM_DATABASE_TLS_DISABLED_FOR_TESTS` | Test-only. Only `PM_ENVIRONMENT=test` accepts `true` |

The URLs use the form `postgresql+psycopg://<user>:<password>@<host>:5432/<database>?sslmode=verify-full`. The API refuses a URL without `sslmode=require`, `verify-ca` or `verify-full`.

Keep your credentials file outside the repository, for example `~/.config/pm-app/dev.env` with mode 600. Never commit a `.env` file. Load the file into your shell, then start the parts:

```bash
set -a; source ~/.config/pm-app/dev.env; set +a
uv run alembic -c api/alembic.ini upgrade head   # applies the migrations
uv run python -m pm                              # API on http://127.0.0.1:8000
npm --prefix web run dev                         # web development server
```

The API answers `GET /healthz` (the process is alive) and `GET /readyz` (PostgreSQL answers).

## Conventions

- The documents use CRLF line endings. `.gitattributes` keeps them unchanged.
- The documents use STE-based (advisory) wording. They are not STE-compliant.
- Commit messages follow Conventional Commits 1.0.0.
