# pm-app

The requirements, architecture and decision records for the internal project and portfolio management service: Kanban boards plus portfolio reporting, with configurable fields and live updates.

The service is not built yet. This repository holds the document set that the build starts from. It also holds the application skeleton in `api/` and `web/` (packet 002), and the container image and Compose stack (packet 003). Packet 007 adds sign-in, the user profile and server-side sessions. Packet 008 adds teams, projects, project access grants and the central permission layer. Packet 009 lets Portfolio viewers list and read teams.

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
| `spikes/adr-0008/` | The ADR-0008 job queue validation spike (packet 010). Not part of the application |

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
| `make security` | Runs Bandit on `.github/scripts` and `api/src`, pip-audit on the locked dependencies of every dependency group, and `npm audit` on the web runtime dependencies |
| `make precommit` | Runs the pre-commit hooks on every file |
| `make dev-certs` | Writes the local HTTPS certificate into `.dev-certs/` with mkcert. Refer to "Local stack" |
| `make spike-0008` | Runs the ADR-0008 validation spike. Refer to "ADR-0008 validation spike" |

A new clone needs these commands:

```bash
make sync
make lint
make test
make security
```

## ADR-0008 validation spike

Packet 010 holds the validation spike of `docs/adr/0008-job-queue.md` in `spikes/adr-0008/`. The results are in `docs/reviews/adr-0008-spike.md`.

- `make spike-0008` runs the spike tests. It needs Docker. The default run takes about 5 minutes.
- The target uses the `spike` dependency group. This group adds Procrastinate, pinned exactly. `make sync`, `make test`, CI and the production image do not install or run it.
- `spikes/adr-0008/README.md` lists the environment variables for the repetition counts and the intervals.

## Run the application

Development connects to the existing development PostgreSQL 17 instance (DEC-31.5). There is no local database container. Each developer uses personal, development-only credentials for that instance (OI-14).

The API reads its settings from environment variables only. `.env.example` names them:

| Variable | Use |
|---|---|
| `PM_DATABASE_URL` | Runtime role. The API reads only this database URL |
| `PM_MIGRATION_DATABASE_URL` | Migration (owner) role. Only Alembic reads it |
| `PM_ENVIRONMENT` | `production` (default), `development` or `test` |
| `PM_DATABASE_TLS_DISABLED_FOR_TESTS` | Test-only. Only `PM_ENVIRONMENT=test` accepts `true` |
| `PM_OIDC_ISSUER` | The exact issuer of the identity provider. `https` only |
| `PM_OIDC_CLIENT_ID`, `PM_OIDC_CLIENT_SECRET` | The OIDC client. Keep the secret in the secret store |
| `PM_OIDC_REDIRECT_URI` | `https://<service-host>/auth/callback`. Its origin is the only allowed `Origin` |
| `PM_IDENTITY_MODE` | `okta` (default) or `development`. Production refuses `development` |
| `PM_OIDC_CA_FILE` | Development only: an extra trusted root certificate |
| `PM_SESSION_IDLE_SECONDS`, `PM_SESSION_ABSOLUTE_SECONDS` | Session limits. The defaults are 1800 and 28800 (DEC-09) |
| `PM_OPERATOR_ACCOUNT` | Operator commands only, optional. The host account in the audit entry. Compose sets it from `USER` |
| `PM_RUNTIME_DATABASE_ROLE` | Alembic only, optional. The runtime role that gets the table privileges of the API (OI-12) |

The URLs use the form `postgresql+psycopg://<user>:<password>@<host>:5432/<database>?sslmode=verify-full`. The API refuses a URL without `sslmode=require`, `verify-ca` or `verify-full`.

Keep your credentials file outside the repository, for example `~/.config/pm-app/dev.env` with mode 600. Never commit a `.env` file. Load the file into your shell, then start the parts:

```bash
set -a; source ~/.config/pm-app/dev.env; set +a
uv run alembic -c api/alembic.ini upgrade head   # applies the migrations
uv run python -m pm                              # API on http://127.0.0.1:8000
npm --prefix web run dev                         # web development server
```

The API answers `GET /healthz` (the process is alive) and `GET /readyz` (PostgreSQL answers).

The API refuses to start without the identity variables. In production it also refuses development identity mode, the Dex issuer and the Dex client secret (LOCAL-01). Sign-in needs HTTPS and the `__Host-` cookie, so use the local stack to sign in.

Without `PM_RUNTIME_DATABASE_ROLE`, the migration grants nothing. Then give the runtime role these privileges by hand:

```sql
GRANT SELECT, INSERT, UPDATE ON "user" TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE, DELETE ON session TO <runtime-user>;
GRANT SELECT, INSERT, DELETE ON login_request TO <runtime-user>;
GRANT SELECT ON team TO <runtime-user>;
GRANT SELECT ON team_membership TO <runtime-user>;
GRANT SELECT, UPDATE ON project TO <runtime-user>;
GRANT SELECT ON project_access_grant TO <runtime-user>;
GRANT SELECT, UPDATE ON disclosure_revision TO <runtime-user>;
```

The `UPDATE` privilege on `project` and `disclosure_revision` is for row locks. PostgreSQL needs it for `SELECT ... FOR SHARE`.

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
make dev-certs     # writes .dev-certs/cert.pem, .dev-certs/key.pem and .dev-certs/rootCA.pem
```

`make dev-certs` also copies the mkcert root certificate, not its key, to `.dev-certs/rootCA.pem`. The API in `api-dev` trusts it, so it can reach the Dex issuer over HTTPS. If your `.dev-certs/` folder is from packet 003, run `make dev-certs` again.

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

### Sign in as each synthetic role

The roles of the synthetic users come from a development-only seed command. It maps each Dex user to its role by the issuer and subject pair, never by email (LOCAL-01). Run it once after the migration:

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm \
  -e PM_ENVIRONMENT=development -e PM_OIDC_ISSUER=https://pm.localhost:8443/dex operator dev-seed
```

Then open `https://pm.localhost:8443` and select "Sign in". Dex shows its login form. Sign in with an email and a password from the table that follows. The page shows your name and your role. "Sign out" ends the session and shows the signed-out page.

A user who signs in without the seed is a Portfolio viewer (AC-01). The seed command refuses to run outside development or with another issuer.

### Synthetic users

These users exist in Dex only. The passwords and the client secret are development-only values. They are public, so never use them outside local development.

| User | Email | Role after `dev-seed` (03-access-control) | Password |
|---|---|---|---|
| `admin` | `admin@example.invalid` | Service administrator | `dev-only-admin-password` |
| `owner` | `owner@example.invalid` | Contributor who owns a project | `dev-only-owner-password` |
| `contributor` | `contributor@example.invalid` | Contributor | `dev-only-contributor-password` |
| `viewer` | `viewer@example.invalid` | Portfolio viewer | `dev-only-viewer-password` |

### Access fixture

`dev-seed` also writes a small access fixture (packet 008). It uses the four synthetic users, found by the issuer and subject pair. A rerun changes nothing.

| Team | Retired | Members |
|---|---|---|
| Platform | no | `owner`, `contributor` |
| Data | no | `viewer` |
| Legacy | yes | `contributor` |

| Project | Visibility | Owner | Status | Archived | Grants |
|---|---|---|---|---|---|
| Intranet refresh | organisation | `owner` | active | no | none |
| Research pipeline | restricted | `owner` | active | no | team Platform |
| Finance review | restricted | `admin` | planned | no | user `viewer`, team Legacy |
| Board pack | restricted | `admin` | on hold | no | team Data |
| Old pilot | organisation | `contributor` | completed | yes | none |
| Private budget | restricted | `owner` | planned | no | none |

`GET /api/v1/projects` shows each user these projects. The default list leaves out archived projects. `?archive_scope=include_archived` adds Old pilot for every user.

| User | Projects in the default list | Teams in `GET /api/v1/teams` |
|---|---|---|
| `admin` | Intranet refresh, Research pipeline, Finance review, Board pack, Private budget | Data, Legacy, Platform |
| `owner` | Intranet refresh, Research pipeline, Private budget | Data, Platform |
| `contributor` | Intranet refresh, Research pipeline | Data, Platform |
| `viewer` | Intranet refresh, Finance review, Board pack | Data, Platform |

- A retired team gives no access. The Legacy grant on Finance review therefore opens nothing for `contributor`. Only `admin` sees Legacy in the team list.
- A Portfolio viewer sees only `id`, `name` and `retired` for each team (packet 009). The viewer sees no description, member or grant. Team boards stay denied.
- A project that you cannot see gives the same 404 as a project that does not exist.
- Only the owner and administrators see the grant list of a project in `GET /api/v1/projects/{project_id}`.

### Profiles and optional variables

| Profile | Services |
|---|---|
| `dev` | `dex`, `api-dev`, `web-dev`, `proxy-dev` |
| `prod` | `proxy`, `api`. The production-like stack, with the built web bundle |
| `migrate` | `migrate`. `docker compose run --rm migrate` selects it |
| `operator` | `operator`. `docker compose run --rm operator <command>` selects it |

| Variable | Default | Use |
|---|---|---|
| `PM_SERVICE_HOST` | none | Service host name. The `prod` proxy refuses to start without it |
| `PM_TLS_CERT_DIR` | `/etc/pm-app/tls` | Folder with `cert.pem` and `key.pem` for the `prod` proxy |
| `PM_IMAGE_TAG` | `local` | Tag of the images that Compose builds |
| `PM_COMPOSE_NETWORK_PREFIX` | `172.30.103` | First three octets of the Compose network. Change it if the network overlaps a local network |

## Operator commands

The image entry point runs these one-off commands. They use the migration (owner) role in `PM_MIGRATION_DATABASE_URL`, like `migrate`. The API never receives that URL. Run them on the host through the `operator` service:

| Command | What it does |
|---|---|
| `admin-bootstrap --issuer <issuer> --subject <subject>` | Makes the person with this issuer and subject a Service administrator (AC-16). It creates the profile if necessary |
| `sessions-purge` | Deletes every session and sign-in request. Every user must sign in again. Use it after a database restore (SES-01) |
| `dev-seed` | Development only. Gives the synthetic Dex users their roles, then writes the access fixture |

For example, for the first administrator:

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/prod.env run --rm \
  operator admin-bootstrap --issuer https://<okta-domain> --subject <okta-user-id>
```

- Confirm the subject in the Okta administration console first.
- The issuer must be exactly `PM_OIDC_ISSUER`. Otherwise the command stops with exit status 2 and writes nothing.
- The command refuses a suspended profile with exit status 1. It does not lift a suspension.
- A rerun for an administrator changes nothing. Each run writes one entry in the `admin_audit` table and in the `pm.audit` log.
- When no enabled administrator remains, run the command for another named person.
- The first person who signs in never becomes an administrator.

## Conventions

- The documents use CRLF line endings. `.gitattributes` keeps them unchanged.
- The documents use STE-based (advisory) wording. They are not STE-compliant.
- Commit messages follow Conventional Commits 1.0.0.
