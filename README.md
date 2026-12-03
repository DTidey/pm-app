# pm-app

The requirements, architecture and decision records for the internal project and portfolio management service: Kanban boards plus portfolio reporting, with configurable fields and live updates.

The service is not built yet. This repository holds the document set that the build starts from. It also holds the application skeleton in `api/` and `web/` (packet 002), and the container image and Compose stack (packet 003).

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
| `api/` | The backend skeleton: FastAPI, SQLAlchemy 2.1 async, psycopg 3, Alembic |
| `web/` | The frontend skeleton: React 19, TypeScript and Vite |
| `Dockerfile`, `deploy/` | The container images, the Compose stack, the Nginx and Dex configuration |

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
- Node 22.22.2 or later within Node 22, with npm. `web/.nvmrc` names the version that CI uses.
- Docker with Compose v2, for the PostgreSQL 17 tests, the container tests and the local stack. Without Docker, these tests skip on your machine. In CI they must run.

The make targets are:

| Target | What it does |
|---|---|
| `make sync` | Installs the locked dependencies (`uv sync --locked` and `npm ci` in `web/`) |
| `make lint` | Runs `ruff check`, `ruff format --check`, mypy (strict, `api/`), `tsc --noEmit` and ESLint (`web/`) |
| `make test` | Runs pytest and Vitest, builds the web bundle, and fails if the bundle uses `eval` |
| `make security` | Runs Bandit on `.github/scripts` and `api/src`, pip-audit on the locked dependencies, and `npm audit` on the web runtime dependencies |
| `make precommit` | Runs the pre-commit hooks on every file |
| `make dev-certs` | Writes the local HTTPS certificate into `.dev-certs/` with mkcert. Refer to "Local stack" |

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

## Local stack

The Compose stack starts the application and the development identity provider from a clean checkout (DEV-02, LOCAL-01). It has no database container. The API connects to the development PostgreSQL 17 instance with your credentials.

### Prerequisites

- Docker Engine with Compose v2.
- [mkcert](https://github.com/FiloSottile/mkcert), for a locally trusted certificate.
- Your credentials file `~/.config/pm-app/dev.env` with mode 600. It must set `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL`. Put a value that contains `$` in single quotes.

Compose stops with "required variable ... is missing a value" when a URL is not set. There is no default credential.

### One-time certificate step

```bash
mkcert -install    # adds the mkcert root to your trust stores
make dev-certs     # writes .dev-certs/cert.pem and .dev-certs/key.pem for pm.localhost
```

Git ignores `.dev-certs/`. Never commit a key or a certificate.

### Start, migrate and stop

Run these commands from the repository root:

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm migrate
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev down
```

The first command starts Dex, the API with hot reload, the Vite development server and the development proxy. The second command applies the migrations with the migration role, as a one-off step. The third command stops the stack.

| Item | Value |
|---|---|
| Local origin | `https://pm.localhost:8443` |
| Dex issuer | `https://pm.localhost:8443/dex` |
| Dex client ID | `pm-app-dev` |
| Dex client secret | `dev-only-client-secret` |
| Redirect URI | `https://pm.localhost:8443/auth/callback` |

The proxy sends `/` to Vite, `/api/v1`, `/api/v1/live` and `/auth` to the API, and `/dex/` to Dex. Browsers resolve `pm.localhost` to your own computer. If a command-line tool does not, add `127.0.0.1 pm.localhost` to `/etc/hosts`.

The sign-in flow arrives with a later packet. Until then, the API answers 404 on `/auth`.

### Synthetic users

These users exist in Dex only. The passwords and the client secret are development-only values. They are public, so never use them outside local development.

| User | Email | Intended role (03-access-control) | Password |
|---|---|---|---|
| `admin` | `admin@example.invalid` | Service administrator | `dev-only-admin-password` |
| `owner` | `owner@example.invalid` | Contributor who owns a project | `dev-only-owner-password` |
| `contributor` | `contributor@example.invalid` | Contributor | `dev-only-contributor-password` |
| `viewer` | `viewer@example.invalid` | Portfolio viewer | `dev-only-viewer-password` |

### Profiles and optional variables

| Profile | Services |
|---|---|
| `dev` | `dex`, `api-dev`, `web-dev`, `proxy-dev` |
| `prod` | `proxy`, `api`. The production-like stack, with the built web bundle |
| `migrate` | `migrate`. `docker compose run --rm migrate` selects it |

| Variable | Default | Use |
|---|---|---|
| `PM_SERVICE_HOST` | none | Service host name. The `prod` proxy refuses to start without it |
| `PM_TLS_CERT_DIR` | `/etc/pm-app/tls` | Folder with `cert.pem` and `key.pem` for the `prod` proxy |
| `PM_IMAGE_TAG` | `local` | Tag of the images that Compose builds |
| `PM_COMPOSE_NETWORK_PREFIX` | `172.30.103` | First three octets of the Compose network. Change it if the network overlaps a local network |

## Conventions

- The documents use CRLF line endings. `.gitattributes` keeps them unchanged.
- The documents use STE-based (advisory) wording. They are not STE-compliant.
- Commit messages follow Conventional Commits 1.0.0.
