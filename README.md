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
| `e2e/` | The browser smoke test with Playwright (packet 015). Not part of the application |
| `api/tests/measure/`, `e2e/run_measure.py` | The live acceptance measurement tools (packet 033). Test-only |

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

- uv. It installs Python 3.14.11 from `.python-version` only with uv 0.13.15 or later, because older uv versions cannot download it.
- Node 22.22.2 or later within Node 22, with npm. `web/.nvmrc` names the version that CI uses.
- Docker with Compose v2, for the PostgreSQL 17 tests, the container tests and the local stack. Without Docker, these tests skip on your machine. In CI they must run.

The make targets are:

| Target | What it does |
|---|---|
| `make sync` | Installs the locked dependencies (`uv sync --locked` and `npm ci` in `web/`) |
| `make lint` | Runs `ruff check`, `ruff format --check`, mypy (strict, `api/`), `tsc --noEmit` and ESLint (`web/`) |
| `make test` | Runs pytest and Vitest, builds the web bundle, and fails if the bundle uses `eval` |
| `make test-shard` | Runs one pytest shard of the `CI` workflow, for example `make test-shard SHARD=1 SHARDS=4`. Refer to "CI test shards" |
| `make security` | Runs Bandit on `.github/scripts` and `api/src`, and pip-audit on the locked dependencies of every dependency group. Runs `npm audit` on the web runtime dependencies and the `e2e/` lock file |
| `make precommit` | Runs the pre-commit hooks on every file |
| `make dev-certs` | Writes the local HTTPS certificate into `.dev-certs/` with mkcert. Refer to "Local stack" |
| `make spike-0008` | Runs the ADR-0008 validation spike. Refer to "ADR-0008 validation spike" |
| `make e2e-dev` | Runs the browser smoke test against a throwaway stack. Refer to "Browser smoke test" |
| `make e2e-clean` | Removes what an interrupted browser smoke test left. Refer to "Browser smoke test" |

A new clone needs these commands:

```bash
make sync
make lint
make test
make security
```

## CI test shards

The `CI` workflow runs these jobs in parallel (packet 169):

| Job | What it does |
|---|---|
| `checks` | Runs the PR validator on pull requests, `make lint` and `make security` |
| `pytest (1)` to `pytest (4)` | Each job runs one shard with `make test-shard`, against its own PostgreSQL 17 test container |
| `web` | Runs Vitest, builds the web bundle and runs the `eval` check |
| `test` | Waits for the other jobs. It fails unless every other job passed. It is the required check |

The full suite runs on every pull request and on every push to `main`. The shards only divide the work.

- `.github/scripts/test_shards.py` splits the test files of the pytest `testpaths` by file. The split is deterministic.
- The timing table `.github/scripts/shard_timings.json` holds the seconds of each file. The script uses it to balance the shards. A new file gets the median time of the table.
- The files that use the `images` fixture stay in one shard. Only that shard builds the application image.
- `tests/test_shard_split.py` checks that every collected test file is in exactly one shard.

To refresh the timing table after large test changes, run the full suite with a JUnit report, then rewrite the table:

```bash
uv run pytest --junitxml=/tmp/junit.xml
uv run python .github/scripts/test_shards.py --timings-from /tmp/junit.xml
```

## ADR-0008 validation spike

Packet 010 holds the validation spike of `docs/adr/0008-job-queue.md` in `spikes/adr-0008/`. The results are in `docs/reviews/adr-0008-spike.md`.

- `make spike-0008` runs the spike tests. It needs Docker. The default run takes about 5 minutes.
- Procrastinate is a runtime dependency since packet 104 (DEC-52.2), so the target needs no extra dependency group. `make test` and CI do not run the spike tests.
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
| `PM_DEV_PUBLIC_ORIGIN` | Development only, optional: the one public origin of a demo behind an access gate (DEC-51). Production and test refuse it. Refer to "Publish the demo behind an access gate" |
| `PM_SESSION_IDLE_SECONDS`, `PM_SESSION_ABSOLUTE_SECONDS` | Session limits. The defaults are 1800 and 28800 (DEC-09) |
| `PM_COMMENTS_ENABLED` | The comments deploy step of spec 065, section b. `false` (default) is step 1: the comment routes are off, and the server checks the project-link preview token only when the client sends it. `true` is step 2: the comment routes are on, and every project-link save must send the token. Set `true` only after the client of step 1 is out. Once a comment exists, every project-link save needs the token, also after a return to `false` |
| `PM_OPERATOR_ACCOUNT` | Operator commands only, optional. The host account in the audit entry. Compose sets it from `USER` |
| `PM_RUNTIME_DATABASE_ROLE` | Alembic only, optional. The runtime role that gets the table privileges of the API (OI-12) |

The URLs use the form `postgresql+psycopg://<user>:<password>@<host>:5432/<database>?sslmode=verify-full`. The API refuses a URL without `sslmode=require`, `verify-ca` or `verify-full`.

The development PostgreSQL instance has a self-signed certificate. Add `&sslrootcert=<absolute path of the root certificate>` to both URLs. The Compose stack reads the same path from `PM_DATABASE_CA_FILE` (refer to "Database root certificate" in "Local stack").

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
GRANT SELECT, INSERT, UPDATE ON team TO <runtime-user>;
GRANT SELECT, INSERT, DELETE ON team_membership TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON project TO <runtime-user>;
GRANT SELECT, INSERT, DELETE ON project_access_grant TO <runtime-user>;
GRANT SELECT, UPDATE ON disclosure_revision TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON task TO <runtime-user>;
GRANT USAGE ON project_display_number_seq TO <runtime-user>;
GRANT USAGE ON task_display_number_seq TO <runtime-user>;
GRANT SELECT, INSERT ON activity TO <runtime-user>;
GRANT SELECT, INSERT ON admin_audit TO <runtime-user>;
GRANT SELECT, INSERT, DELETE ON task_assignment TO <runtime-user>;
GRANT SELECT, INSERT, DELETE, UPDATE (read_at) ON notification TO <runtime-user>;
GRANT SELECT, INSERT, DELETE ON outbox TO <runtime-user>;
GRANT USAGE ON outbox_pos TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON task_comment TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON field_definition TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE, DELETE ON procrastinate_workers TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE, DELETE ON procrastinate_jobs TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE, DELETE ON procrastinate_periodic_defers TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE, DELETE ON procrastinate_events TO <runtime-user>;
GRANT USAGE ON procrastinate_workers_id_seq TO <runtime-user>;
GRANT USAGE ON procrastinate_jobs_id_seq TO <runtime-user>;
GRANT USAGE ON procrastinate_periodic_defers_id_seq TO <runtime-user>;
GRANT USAGE ON procrastinate_events_id_seq TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON outbox_relay_progress TO <runtime-user>;
GRANT SELECT, INSERT ON outbox_job_effect TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON progress_update TO <runtime-user>;
GRANT SELECT, INSERT ON progress_update_revision TO <runtime-user>;
GRANT SELECT, INSERT, UPDATE ON risk_issue TO <runtime-user>;
GRANT SELECT, INSERT ON risk_issue_revision TO <runtime-user>;
GRANT USAGE ON risk_issue_display_number_seq TO <runtime-user>;
```

The `UPDATE` privilege on `project` and `disclosure_revision` is for row locks. PostgreSQL needs it for `SELECT ... FOR SHARE`. The `USAGE` privilege on the two sequences gives the display numbers of new projects and tasks. The runtime role never gets `DELETE` on a business table. The `activity` table is append-only, so the runtime role gets no `UPDATE` on it either. Packet 018 adds the administration writes. Removing a team membership deletes its row, so the runtime role gets `DELETE` on `team_membership`. The `admin_audit` table is append-only, so the runtime role gets no `UPDATE` or `DELETE` on it. Packet 019 adds task assignees and notification records. Removing an assignee deletes its row, so the runtime role gets `DELETE` on `task_assignment`. Packet 031 adds the inbox. Mark read changes `read_at` only, so the runtime role gets `UPDATE` on that one column. The 90-day notification purge deletes old rows, so the runtime role gets `DELETE` on `notification`. Packet 077 adds task comments. Comments are hidden, not deleted, so the runtime role gets no `DELETE` on `task_comment`. Packet 084 adds field definitions. Definitions are retired, not deleted, so the runtime role gets no `DELETE` on `field_definition`. The administrator audit route reads `admin_audit`, so the runtime role gets `SELECT` on it. Packet 104 adds the job worker, which runs as the runtime role. Procrastinate deletes finished jobs and stopped workers, so the runtime role gets `DELETE` on its four tables. The relay never deletes its cursor or a guard row. The migration also grants `EXECUTE` on each `procrastinate_` function. PostgreSQL gives `EXECUTE` on a new function to every role by default, so a manual setup needs no extra line. Packet 155 adds written progress updates. A withdrawal keeps the row, so the runtime role gets no `DELETE` on `progress_update`. The revisions are append-only, so the runtime role gets only `SELECT` and `INSERT` on `progress_update_revision`. Packet 159 adds risks and issues. A withdrawal keeps the row, so the runtime role gets no `DELETE` on `risk_issue`. The revisions are append-only, so the runtime role gets only `SELECT` and `INSERT` on `risk_issue_revision`. The `USAGE` privilege on `risk_issue_display_number_seq` gives the `RI-` display numbers.

## Local stack

The Compose stack starts the application and the development identity provider from a clean checkout (DEV-02, LOCAL-01). It has no database container. The API connects to the development PostgreSQL 17 instance with your credentials.

### Prerequisites

- Docker Engine with Compose v2.
- `make`. On Debian and Ubuntu, the package is `make`.
- [mkcert](https://github.com/FiloSottile/mkcert), for a locally trusted certificate.
- On Linux, `certutil`. On Debian and Ubuntu, the package is `libnss3-tools`. `mkcert -install` needs it to add the mkcert root to the Firefox and Chrome trust stores. Without it, these browsers show a certificate warning.
- Your credentials file `~/.config/pm-app/dev.env` with mode 600. It must set `PM_DATABASE_URL`, `PM_MIGRATION_DATABASE_URL` and `PM_DATABASE_CA_FILE`. Put a value that contains `$` in single quotes.
- The root certificate of the database CA, in a file with mode 644. Refer to "Database root certificate".

On Debian and Ubuntu, this command installs `make` and `certutil`:

```bash
sudo apt install make libnss3-tools
```

Compose stops with "required variable ... is missing a value" when a URL or `PM_DATABASE_CA_FILE` is not set. There is no default credential.

### Database root certificate

The development PostgreSQL instance has a self-signed certificate. The URLs use `sslmode=verify-full`, so every client needs the root certificate that signed it. For a self-signed certificate, the root certificate is the server certificate. Do these steps once:

1. Put the root certificate in a file on the host, for example `/home/<user>/.config/pm-app/db-ca.crt`. It is a public certificate. Never put a private key in this file.
2. Give the file mode 644. The containers run as UID 10001, so they must be able to read it. The folder can keep mode 700.
3. In `dev.env`, set `PM_DATABASE_CA_FILE` to the absolute path of the file. Do not use `~` or a relative path.
4. Add `&sslrootcert=` with the same absolute path to both URLs.

```text
PM_DATABASE_CA_FILE=/home/<user>/.config/pm-app/db-ca.crt
PM_DATABASE_URL='postgresql+psycopg://<runtime-user>:<password>@<host>:5432/<database>?sslmode=verify-full&sslrootcert=/home/<user>/.config/pm-app/db-ca.crt'
```

Compose mounts the file read-only at the same path into `api`, `api-dev`, `migrate` and `operator`. The same `dev.env` therefore works for `uv run` on the host and for Compose. A wrong path stops the container start. Compose does not create the missing path.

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

### Browser on another computer

The steps above assume that the browser runs on the stack host. `mkcert -install` adds the mkcert root to the trust stores of the stack host only. For a browser on another computer (the client), do these steps on the client:

1. Forward the port. The development proxy listens on `127.0.0.1:8443` of the stack host only. Run `ssh -L 8443:127.0.0.1:8443 <user>@<stack-host>` and keep the session open.
2. Copy only `.dev-certs/rootCA.pem` from the stack host. Never copy `rootCA-key.pem` from the `mkcert -CAROOT` folder.
3. Add `rootCA.pem` to the trust store of the client with one of these commands:

| Client | Add the root | Remove the root |
|---|---|---|
| Windows | `certutil -user -addstore Root rootCA.pem` | `certutil -user -delstore Root <serial number>`. `certutil -dump rootCA.pem` shows the serial number |
| macOS | `sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain rootCA.pem` | `sudo security delete-certificate -c "<common name>" /Library/Keychains/System.keychain` |
| Linux (Debian, Ubuntu) | `sudo cp rootCA.pem /usr/local/share/ca-certificates/pm-app-mkcert.crt && sudo update-ca-certificates` | `sudo rm /usr/local/share/ca-certificates/pm-app-mkcert.crt && sudo update-ca-certificates --fresh` |

Firefox uses its own trust store. Import `rootCA.pem` under Settings, Privacy & Security, Certificates, View Certificates, Authorities. Chrome on Linux also uses its own store (NSS). On macOS and Linux, a client with mkcert and `certutil` can use `CAROOT=<folder with rootCA.pem> mkcert -install` instead. It adds the root to the system store and to the Firefox and Chrome stores. It does not need the key. `mkcert -uninstall` with the same `CAROOT` removes the root again.

Then open `https://pm.localhost:8443` on the client. The client now trusts every certificate that the mkcert root signs, for every web site. Remove the root when you no longer need it.

### Sign in as each synthetic role

The roles of the synthetic users come from a development-only seed command. It maps each Dex user to its role by the issuer and subject pair, never by email (LOCAL-01). Run it once after the migration:

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm \
  -e PM_ENVIRONMENT=development -e PM_OIDC_ISSUER=https://pm.localhost:8443/dex operator dev-seed
```

Then open `https://pm.localhost:8443` and select "Sign in". Dex shows its login form. Sign in with an email and a password from the table that follows. The page shows your name and your role. "Sign out" ends the session and shows the signed-out page.

A user who signs in without the seed is a Portfolio viewer (AC-01). The seed command refuses to run outside development or with another issuer. It accepts only the Dex issuer `https://pm.localhost:<port>/dex`, where `<port>` is the port of the local origin (`PM_DEV_HTTPS_PORT`). With `PM_DEV_PUBLIC_ORIGIN`, it also accepts `<origin>/dex` (refer to "Publish the demo behind an access gate").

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

### Demo slice

Packet 012 adds the API of the first usable slice (06-delivery-and-acceptance, section 2.4) without live updates. Packet 013 adds the screens. Every request under `/api/v1`, reads included, needs the CSRF token of `GET /api/v1/me` in `X-PM-CSRF-Token` (packet 051, DEC-48). Only `GET /api/v1/me` needs no token. A read without the token gets `401 session_changed`. So an API address that you open in the browser address bar gives this answer.

| Route | What it does | Who can use it |
|---|---|---|
| `POST /api/v1/projects` | Creates a project. The caller is the owner. The status is Planned | Contributors and administrators |
| `POST /api/v1/tasks` | Creates a task in To Do with one responsible team, in a project or as operational work | Contributors and administrators who can see the project. Operational work needs membership of the team |
| `GET /api/v1/projects/{project_id}/board` | The four columns To Do, In Progress, Blocked and Done, at most 50 cards each, with totals. Done shows the last 30 days. `?done=all` shows every Done task | Contributors and administrators who can see the project |
| `POST /api/v1/tasks/{task_id}/move` | Moves a task to another status with `expected_workflow_revision` and `expected_scope_revision` | Contributors and administrators who can see the task |
| `POST /api/v1/tasks/{task_id}/reorder` | Packet 017: puts a card in a new place in its column. The body names the board (`project` or `team`), the column that you saw and the new neighbours (`before_id`, `after_id`), or `to` (`top` or `bottom`) | Contributors and administrators who can see the task |
| `GET /api/v1/projects/{project_id}/board/columns/{status}` | Packet 017: Load more. The next page of one column with `cursor`, or the first `limit` cards without it | Contributors and administrators who can see the project |

- A stale revision gives `409` with the current card. Reload the board and try again.
- A Portfolio viewer gets `403` on a board and `404` on a move. The project list shows the viewer the four task counts of each project.
- The project list and the project detail show the task counts for To Do, In Progress, Blocked and Done.
- Each create and each move writes one task activity event in the same transaction (ACT-01). Packet 019 adds the route that reads activity ("Task detail").
- Packet 017: the board and the column route take `sort` (`manual`, `task_id`, `title`, `state_entered_at` or `updated_at`) and `dir` (`asc` or `desc`). Each column has a `next_cursor` for Load more. The server stores no sort.
- A reorder changes only the order of the named board. It changes no revision and writes no activity event. A task that is no longer in the named column gives `409` with the current card. A cursor of another column, sort or user gives `400`. A changed column gives `409`. Reload the column in both cases.

`dev-seed` also writes demo data, so the demo starts with cards in every column. A rerun changes nothing.

| Demo project | Visibility | Owner | Tasks |
|---|---|---|---|
| Website relaunch | organisation | `owner` | 2 To Do, 1 In Progress, 1 Blocked, 2 Done (one older than 30 days) |
| Data warehouse | restricted, team Platform | `owner` | 1 in each column |
| Kiosk rollout | organisation, Completed | `owner` | 2 To Do, 1 In Progress |

Every synthetic user sees Website relaunch and Kiosk rollout. Only `admin`, `owner` and `contributor` see Data warehouse.

Packet 072: Kiosk rollout is Completed, so its board opens but a task edit, move, reorder or create in it gets `403` (LIF-01). LIF-03 still allows some other writes there, for example an authorised archive or restore. The browser test of the denied writes uses it. On a database that already holds the demo data, a rerun of `dev-seed` adds only Kiosk rollout and its 3 tasks, with the next display numbers.

### Demo walk-through

Packet 013 adds the screens of the demo slice. You can do the whole slice in a browser. There are no live updates yet.

Prepare the stack once:

1. Start the `dev` profile and run the migration ("Start, migrate and stop").
2. Run `dev-seed` with the `operator` command in "Sign in as each synthetic role". It gives the synthetic users their roles and loads the access fixture and the demo projects.

Do the slice:

1. Open `https://pm.localhost:8443` and select "Sign in". Sign in as `contributor`.
2. The page shows My tasks at `/` (packet 024). Select "Projects" in the user bar. The page shows the projects at `/projects`, with the status and the task counts for To Do, In Progress, Blocked and Done.
3. Select "Create project". Type a name and select "Create". The new project appears in the list.
4. Select the name of the project. Its board opens at `/projects/<project_id>`.
5. Select "Create task". Type a title, choose a responsible team and select "Create". The task appears at the bottom of To Do.
6. On the card, select a state under "Move to", for example "Blocked". The card moves to the bottom of that column.
7. Reload the page. The board shows the same state.

To see the conflict message, open one board in two tabs. Move a card in the first tab, then move the same card in the second tab. The second tab shows "This task changed. The board is reloaded." and the current board.

A task of a retired team stays in Done. "Move to" on its card shows "The team of this task is retired, so the task stays in Done. The board is reloaded." A reorder inside Done still works (packet 023).

| User | What the user can do on the screens |
|---|---|
| `admin` | Sees every project. Creates projects and tasks, and moves tasks on every board |
| `owner` | Sees the organisation projects and every project that the owner owns. Creates projects and tasks, and moves tasks |
| `contributor` | Sees the organisation projects, and Research pipeline and Data warehouse through team Platform. Creates projects and tasks, and moves tasks |
| `viewer` | Sees the project list with the status and the task counts. Gets no Create project, no board and no Move to. A board address shows "You do not have access to this board." |

The screens hide the controls that a role cannot use. The server still checks every request.

### Task detail

Packet 019 adds the task detail page, task edit, assignees and the task activity display. Every `PATCH`, `POST` and `DELETE` needs the CSRF token in `X-PM-CSRF-Token`.

| Route | What it does | Who can use it |
|---|---|---|
| `GET /api/v1/tasks/{task_id}` | The task detail. The `ETag` header holds the detail revision | Contributors and administrators who can see the task |
| `PATCH /api/v1/tasks/{task_id}` | Changes the title, the description or the responsible team. Send the detail revision in `If-Match`, for example `If-Match: "3"` | Contributors and administrators who can see the task. An operational team change needs membership of the new team |
| `GET /api/v1/tasks/{task_id}/assignee-candidates` | The people who can become a new assignee, names only | Contributors and administrators who can change the assignees |
| `POST /api/v1/tasks/{task_id}/assignees` | Adds a person with `{"user_id": "..."}`. `201` for a new assignee, `200` when the person is an assignee already | Contributors and administrators who can see the task |
| `DELETE /api/v1/tasks/{task_id}/assignees/{user_id}` | Removes a person | Contributors and administrators who can see the task |
| `GET /api/v1/tasks/{task_id}/activity` | The task activity, newest first, with `limit` and `cursor` | Contributors and administrators who can see the task |

- A missing `If-Match` gives `428` with `if_match_required`. A stale `If-Match` gives `409` with `revision_conflict` and the current task.
- The general update has no project field. A project-link change is not built yet.
- A new assignee must be an enabled Contributor or administrator who can see the task. An operational task also needs membership of its team.
- Each new assignee gets one notification record, except the person who made the change. No screen shows notifications yet.
- A Portfolio viewer gets `404` on every task route.

Do the task detail steps after the demo walk-through:

1. On the board, select the title of a card. The task page opens at `/tasks/<task_id>`.
2. Select "Edit", change the title and select "Save". The page shows "Saved." and the activity shows the edit.
3. Under "Assignees", choose a person and select "Add". The card on the board then shows the person.
4. Select "Back to board". The board opens with the sort that it had.

To see the conflict message, open one task in two tabs. Save a change in the first tab, then save another change in the second tab. The second tab keeps your text and shows the current values.

### My tasks and board filters

Packet 024 adds My tasks (MY-01) and the project board filters (KX-03). My tasks is the landing page `/` of Contributors and administrators. A Portfolio viewer still lands on the project list.

| Route | What it does | Who can use it |
|---|---|---|
| `GET /api/v1/my-tasks` | The tasks where you are an assignee and that you can see, newest first, with `limit` and `cursor`. Filters: `state` (repeated, default `todo`, `in_progress` and `blocked`), `team`, `project` and `origin` (`project` or `operational`) | Contributors and administrators |
| `GET /api/v1/my-tasks/filter-options` | The teams and projects of your My tasks rows | Contributors and administrators |
| `GET /api/v1/projects/{project_id}/board/people` | The eligible people that the assignment filter offers, names only | Contributors and administrators who can see the project |

- The board and its column route take these filters:
  - `q`: title or ID text, at most 200 characters
  - `assignment`: `anyone`, `me`, `unassigned` or `people`
  - `assignee`: repeated, with `assignment=people` only
  - `team`: repeated.
- Different filters combine with AND. Values of one filter combine with OR. The column totals and the Done counts count only the matching cards.
- A team or a person that you cannot see, or that does not exist, gives `422` with `invalid_reference`.
- A Load more cursor belongs to its filter. Another filter gives `400`.
- Done and archived work stay out of My tasks by default. Add `state=done` to see Done tasks.
- A Portfolio viewer gets `403` on the My tasks routes.

Do the steps after the task detail steps:

1. On the board, select "Show filters". Choose "Me" under "Assigned to". The board shows only your cards, and the address shows `?assignment=me`.
2. Type a word of a title under "Title or ID" and select "Apply". The address does not show the text.
3. Open a card and go back. The board shows the same filters, also the text.
4. Select "Clear filters". The board shows every card again.
5. Select "My tasks" in the user bar. The page lists your open tasks. Check "Done" to add your Done tasks.

### Team board API

Packet 075 adds the read API of the team boards (KB-02, KX-03). Packet 076 adds the screen. Refer to "Team board screen".

| Route | What it does | Who can use it |
|---|---|---|
| `GET /api/v1/team-boards` | The teams whose board you can open, in name order | Everybody signed in. A Portfolio viewer gets an empty list |
| `GET /api/v1/teams/{team_id}/board` | The first page of each column and the column totals, with `done`, `limit`, `sort` and `dir` as on the project board | Contributor members of the team and administrators |
| `GET /api/v1/teams/{team_id}/board/columns/{status}` | Load more and the column reload, with `cursor` | Contributor members of the team and administrators |
| `GET /api/v1/teams/{team_id}/board/people` | The people that the assignment filter offers: the enabled Contributor and administrator members of the team, names only | Contributor members of the team and administrators |
| `GET /api/v1/teams/{team_id}/board/projects` | The projects that the project filter offers | Contributor members of the team and administrators |

- A team board holds every task of the team that you can read, from projects and operational work together. Archived tasks and tasks of archived projects stay off it.
- A card names its project. The `project` of an operational card is `null`.
- A task of a restricted project that you cannot read is not on the board. It is not in the totals, the project choices or the pages.
- The board and its column route take these filters:
  - `q`, `assignment` and `assignee`, as on the project board
  - `project`: repeated, at most 50. A project filter excludes operational work.
  - `origin`: `project` or `operational`, repeated.
- A project that you cannot see, or that does not exist, gives `422` with `invalid_reference`.
- A Portfolio viewer, a Contributor who is not a member and a member of a retired team get `404`. An administrator can open the board of a retired team.

### Team board screen

Packet 076 adds the team board screen (KB-02, KX-06). A team board shows the project work and the operational work of one team together.

- Contributors and administrators get "Team boards" in the user bar. It opens `/teams`, the list of the team boards that you can open. A Portfolio viewer gets no link.
- `/teams/{team_id}` shows one team board. A team board that you cannot open shows "This team board was not found.", as for a missing team.
- A card names its project, or shows "Operational".
- The filters are "Title or ID", "Assigned to", "Origin" and "Project". A chosen project hides the operational work, and the board says so. The address keeps the filters and the sort, never the text.
- Move to, Sort by, the Done window and the phone layout work as on the project board. Live updates come in a later packet.
- Packet 079: drag and the reorder controls (Up, Down, Top and Bottom) work as on the project board. A reorder changes only the team board. A drag to another column places the card at the drop position on the team board. On the project board, the card goes to the bottom of that column. While a sort is active, the reorder controls are off and a drag places the card at the bottom.
- "Create task" on a team board preselects the team. You must choose a project or "Operational (no project)". The project list holds the open projects that you can see. "Operational" is a choice only for a team whose board you can open.

Do the steps as `contributor`:

1. Select "Team boards" in the user bar, then "Platform".
2. Select "Create task". Type a title, choose "Operational (no project)" and select "Create". The card shows "Operational".
3. Select "Show filters". Check a project under "Project". The board shows the tasks of that project only, with the note on operational work.
4. Choose "Title" under "Sort by". The address shows `?sort=title&dir=asc`.
5. Open a card and select "Back to board". The team board shows the same sort and filters.

Packet 079 adds the usable position of KX-07 to both boards. "Back to board" and the browser Back button bring back the loaded pages ("Load more") and the scroll position. The position lives in page memory for the current session only. A reload, sign-out, an account switch and a session end drop it. The history state holds only a random key.

### Search

Packet 037 adds global search (FND-01). Every signed-in role can search. A Portfolio viewer finds projects only.

| Route | What it does | Who can use it |
|---|---|---|
| `GET /api/v1/search` | The projects and tasks that you can see and that match `q`, with `limit` and `cursor` | Every signed-in user |

- `q` is required, at most 200 characters after the server removes the outer spaces.
- `T-104` finds task display IDs only, and `P-104` project display IDs only. The exact ID comes first, then the IDs that start with the term.
- `T-` alone lists every task that you can see, and `P-` alone every project. `T-12a` finds nothing. A `T-` or `P-` term never finds names or titles.
- A number alone, for example `104`, finds task and project display IDs and names or titles that contain the number.
- Every other term finds names and titles that contain it. `RI-` is ordinary text.
- The order is exact display IDs, then display-ID prefixes, then names and titles. In each group, projects come before tasks, then the display ID ascending.
- Archived projects, archived tasks and the tasks of archived projects stay out.
- A display ID that you cannot see gives the same answer as a display ID that does not exist.

Do the steps after the My tasks steps:

1. Type the display ID of a card, for example `T-1`, in the search box of the user bar. Select "Search". The results page shows the task first.
2. Select the task title. The task page opens. Go back. The results page shows the same results.
3. Search for a word of a project name. Select the project name. The project board opens.
4. Reload the results page. The address holds no term, so the page asks for a term.

### Administration

Packet 018 adds the administration routes and screens for user roles, suspension, teams and memberships (06-delivery-and-acceptance, section 2.3, Increment 2 row). Only service administrators can use them (AC-16). Every other caller gets `403`, or `404` for a team that the caller cannot see. Every unsafe method needs the CSRF token of `GET /api/v1/me` in `X-PM-CSRF-Token`.

| Route | What it does |
|---|---|
| `GET /api/v1/users` | Every user with name, email, role and suspension, ordered by name |
| `PATCH /api/v1/users/{user_id}` | Changes the role with `{"role": "..."}`. At least one enabled administrator must remain |
| `POST /api/v1/users/{user_id}/suspend` | Suspends the user and ends every open session. Nothing blocks a suspension |
| `POST /api/v1/users/{user_id}/reactivate` | Lifts the suspension. The user signs in again |
| `POST /api/v1/teams` | Creates a team with a name and an optional description |
| `PATCH /api/v1/teams/{team_id}` | Changes the name, the description or both |
| `POST /api/v1/teams/{team_id}/retire` | Retires the team. Access through the team ends at the next request |
| `GET /api/v1/teams/{team_id}/memberships` | The members of the team, ordered by name |
| `POST /api/v1/teams/{team_id}/memberships` | Adds an enabled user with `{"user_id": "..."}` |
| `DELETE /api/v1/teams/{team_id}/memberships/{user_id}` | Removes the user from the team |

- Every role change, suspension, reactivation, retirement and membership change increments the disclosure revision. It also writes one row in `admin_audit` and one entry in the `pm.audit` log.
- Team create and team update write an audit row too. They do not change the disclosure revision.
- The answer `409` names the conflict in its `type`:
  - `last_administrator`: the change leaves no enabled service administrator.
  - `team_name_taken`: another team has the name. The comparison ignores letter case and leading or trailing spaces.
  - `team_retired`: the team is retired. A retired team gets no new member and cannot retire again. A task of a retired team cannot leave Done: `POST /api/v1/tasks/{task_id}/move` gives this answer too (packet 023).
  - `team_has_outstanding_work`: the team has a task that is not Done and not archived. Finish the work first.
  - `membership_exists`: the user is already a member.
- A missing or suspended user in a membership add gives `422` with `invalid_reference`.
- There is no route to restore a retired team. If no enabled administrator remains, run `admin-bootstrap` ("Operator commands").

Do the administration walk-through on the stack of "Demo walk-through":

1. Sign in as `admin`. The user bar shows the link "Administration". Other users do not see it.
2. Select "Administration". The user screen opens at `/admin/users`.
3. For `viewer`, choose "Contributor" in the role list and select "Save role". The list reloads with the new role.
4. Select "Suspend" for `viewer`. The status changes to Suspended, and every open session of `viewer` ends. Select "Reactivate" to lift the suspension.
5. Select "Teams". The team screen opens at `/admin/teams`. Select "Create team", type a name and select "Create".
6. Select "Edit" for the new team, change the name and select "Save".
7. Select the name of the team. Its member screen opens at `/admin/teams/<team_id>`. Choose a person under "Add member" and select "Add member". Select "Remove" to remove the person again.
8. On the team screen, select "Retire" for the new team, then "Retire team". The team shows Retired.

A Contributor or a Portfolio viewer who opens an `/admin` address sees "Page not found.".

### Profiles and optional variables

| Profile | Services |
|---|---|
| `dev` | `dex`, `api-dev`, `web-dev`, `proxy-dev` |
| `prod` | `proxy`, `api`. The production-like stack, with the built web bundle |
| `migrate` | `migrate`. `docker compose run --rm migrate` selects it |
| `operator` | `operator`. `docker compose run --rm operator <command>` selects it |

| Variable | Default | Use |
|---|---|---|
| `PM_DATABASE_CA_FILE` | none. Required in every profile | Absolute host path of the database root certificate, mode 644. `api`, `api-dev`, `migrate` and `operator` get it read-only at the same path. Use the same path in `sslrootcert` |
| `PM_SERVICE_HOST` | none | Service host name. The `prod` proxy refuses to start without it |
| `PM_TLS_CERT_DIR` | `/etc/pm-app/tls` | Folder with `cert.pem` and `key.pem` for the `prod` proxy |
| `PM_IMAGE_TAG` | `local` | Tag of the images that Compose builds |
| `PM_COMPOSE_NETWORK_PREFIX` | `172.30.103` | First three octets of the Compose network. Change it if the network overlaps a local network |
| `PM_DEV_HTTPS_PORT` | `8443` | Port of the local origin in the `dev` profile, one port from 1 to 65535 without a leading zero. Compose or the proxy refuse other values. The development proxy listens on it and publishes it on `PM_DEV_BIND_ADDRESS`, by default `127.0.0.1`. The Dex issuer, the redirect URI and the `dev-seed` issuer use it. With another port, run `dev-seed` with `PM_OIDC_ISSUER=https://pm.localhost:<port>/dex` |
| `PM_DEV_PUBLIC_ORIGIN`, `PM_DEV_PUBLIC_HOST` | not set | Development only (DEC-51). The one public origin of a published demo and its host name. Refer to "Publish the demo behind an access gate" |
| `PM_DEV_BIND_ADDRESS` | `127.0.0.1` | Host address of the published port of the development proxy. Compose refuses a value that is not an IP address. A value other than `127.0.0.1` opens the stack to that network |

A port change of the `dev` profile needs a fresh database:

- The port is part of the Dex issuer. A new port gives the synthetic users new identities, because the service finds users by the issuer and subject pair.
- On a database that already holds the sample data, `dev-seed` then makes new profiles. The access fixture and the demo data keep the old profiles.
- The new `owner` and `viewer` therefore lose their grants, for example on Private budget and Finance review.

`make e2e-dev` is not affected. It always uses a fresh throwaway database.

### Publish the demo behind an access gate

DEC-51 (packet 066) lets the `dev` profile serve one public HTTPS origin instead of `https://pm.localhost:<port>`. Use it only to show the demo through a tunnel, for example Cloudflare Tunnel. This section is the operator runbook for it.

**The access gate is the real protection.** The synthetic users and their passwords are public in this repository. Anyone who reaches the demo can sign in as `admin`. Publish the demo only behind an access gate that you run, for example Cloudflare Access with a list of named people. Never route the tunnel before the gate works.

The examples use `demo.example.org`. Put your real host name only in your `dev.env`, never in the repository.

| Variable | Default | Use |
|---|---|---|
| `PM_DEV_PUBLIC_ORIGIN` | not set | The public origin, exactly `https://<host name>`. No path, no port, no query. Only `PM_ENVIRONMENT=development` accepts it. The browser origin, the Dex issuer `<origin>/dex` and the callback `<origin>/auth/callback` use it |
| `PM_DEV_PUBLIC_HOST` | not set | The host name of `PM_DEV_PUBLIC_ORIGIN`, for example `demo.example.org`. Set both or neither. Compose needs the bare name for the network alias of the proxy |
| `PM_DEV_BIND_ADDRESS` | `127.0.0.1` | The host address of the published port. Keep `127.0.0.1` when the tunnel runs on the stack host. Use the LAN address of the stack host when the tunnel runs on another computer, and only after the `DOCKER-USER` rule of step 2 |

The rules:

- The API refuses to start when the issuer or the callback does not use `PM_DEV_PUBLIC_ORIGIN`, or when the value has another form.
- Production and test refuse `PM_DEV_PUBLIC_ORIGIN` at start-up. Production also refuses the `pm.localhost` issuers.
- The development proxy refuses to start when only one of the two variables is set, or when they do not match.
- The API container reaches the public issuer through the proxy on the Compose network, not through the internet. Inside the container, the proxy listens on port 443 for this. Compose does not publish port 443.
- With the public origin, `https://pm.localhost:<port>` is not a sign-in origin. One issuer and one callback apply at a time.

Publish the demo in this order. Do not start the stack with a LAN bind address before step 2 is done:

**Tunnel on the stack host.** Keep `PM_DEV_BIND_ADDRESS` unset, so the proxy listens on `127.0.0.1` only. Skip step 2. In steps 6 and 8, use `https://127.0.0.1:8443` on the stack host. Then no LAN listener opens.

This variant needs Docker Engine 28.0.0 or later. Before 28.0.0, other hosts on the same network segment can reach a port that Docker publishes on `127.0.0.1`. Check the version on the stack host:

```bash
docker version --format '{{.Server.Version}}'
```

On an older engine, do not use this variant. Use the procedure for a tunnel on another computer, with step 2, and use the LAN address of the stack host as the tunnel host.

1. Set up the access gate for `demo.example.org`. Allow only the people who must see the demo.
2. Close the published port to the LAN with a permanent rule, before the stack listens on a LAN address. This step applies only when the tunnel runs on another computer.
   - The firewall steps are best effort. Cloudflare Access in front of the tunnel is the real control.
   - Check which firewall backend Docker uses. Continue with the `DOCKER-USER` steps below only when the command prints `iptables`. An engine that does not show this field uses `iptables`:

   ```bash
   docker info --format '{{.FirewallBackend.Driver}}'
   ```

   - When it prints `nftables`, Docker does not use the `DOCKER-USER` chain. Then the rule and its check can both succeed while the LAN still reaches the demo. Skip the rest of this step. Add an equivalent rule for the nftables backend instead (Docker documentation, "Docker with nftables"). Go on after step 6 only when another LAN host cannot reach the port.
   - Docker publishes a port through its own iptables rules. These rules come before the rules of a host firewall such as ufw. So a ufw rule does not block a published port.
   - Put the rule in the `DOCKER-USER` chain, or use an equivalent Docker-aware rule. Docker keeps this chain for your own rules.
   - The rule matches the bind address and the port of the demo, on every interface. It lets only the tunnel host `192.0.2.20` reach `192.0.2.10:8443`.
   - `PM_DEV_BIND_ADDRESS` must be an IPv4 address. With an IPv4 address, Docker publishes no IPv6 listener for the port, so the IPv4 rule covers it.
   - The proxy has `restart: unless-stopped`. After a reboot, Docker opens the LAN listener again at once. So the rule must be permanent and load before Docker starts.
   - This systemd unit loads the rule before `docker.service` and removes it when you stop the unit. Use your own bind address, port and tunnel host:

   ```ini
   # /etc/systemd/system/pm-demo-firewall.service
   [Unit]
   Description=pm-app demo: allow only the tunnel host to reach the published port
   Before=docker.service

   [Service]
   Type=oneshot
   RemainAfterExit=yes
   ExecStart=/bin/sh -c 'iptables -N DOCKER-USER 2>/dev/null; iptables -I DOCKER-USER -p tcp -m conntrack --ctdir ORIGINAL --ctorigdst 192.0.2.10 --ctorigdstport 8443 ! -s 192.0.2.20 -j DROP'
   ExecStop=/bin/sh -c 'iptables -D DOCKER-USER -p tcp -m conntrack --ctdir ORIGINAL --ctorigdst 192.0.2.10 --ctorigdstport 8443 ! -s 192.0.2.20 -j DROP'

   [Install]
   RequiredBy=docker.service
   ```

   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now pm-demo-firewall.service
   sudo iptables -S DOCKER-USER   # shows the DROP rule
   ```

3. Add these lines to `~/.config/pm-app/dev.env`. Use your own host name and the IPv4 LAN address of the stack host. With the tunnel on the stack host, leave out the third line:

   ```text
   PM_DEV_PUBLIC_ORIGIN=https://demo.example.org
   PM_DEV_PUBLIC_HOST=demo.example.org
   PM_DEV_BIND_ADDRESS=192.0.2.10
   ```

4. Make a certificate that also names the public host. The API checks the issuer certificate with the mkcert root:

   ```bash
   make dev-certs PM_DEV_PUBLIC_HOST=demo.example.org
   ```

5. Start the stack again:

   ```bash
   docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev down
   docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env --profile dev up --build
   ```

6. Check the firewall rule. From another computer on the LAN, the published port must not answer. From the tunnel host, it must answer:

   ```bash
   curl --insecure --max-time 5 --output /dev/null https://192.0.2.10:8443/   # another LAN computer: fails
   curl --insecure --max-time 5 --output /dev/null https://192.0.2.10:8443/   # tunnel host: succeeds
   ```

   If another LAN computer gets an answer, stop the stack at once and correct the rule of step 2. Run this check again after each reboot of the stack host.
7. Run `dev-seed` for the public issuer:

   ```bash
   docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm \
     -e PM_ENVIRONMENT=development -e PM_DEV_PUBLIC_ORIGIN=https://demo.example.org \
     -e PM_OIDC_ISSUER=https://demo.example.org/dex operator dev-seed
   ```

8. Route the tunnel for `demo.example.org` to `https://192.0.2.10:8443`, that is the bind address and `PM_DEV_HTTPS_PORT`. The tunnel must not check the certificate, because the mkcert root is local. Keep the `Host` header of the browser request.
9. Open `https://demo.example.org`. The access gate asks for your identity first. Then select "Sign in". Dex shows its login form.

The `operator` service does not read `PM_DEV_PUBLIC_ORIGIN` from `dev.env`. Pass it with `-e` to `dev-seed` only, as in step 7. The other operator commands run with the default `PM_ENVIRONMENT=production`, and production refuses the variable.

The public issuer gives the synthetic users new identities, as a port change does (refer to "Profiles and optional variables"). On a database that already holds the sample data, `dev-seed` makes new profiles. The access fixture and the demo data keep the old profiles. So the new `owner` and `viewer` do not get their grants. Use a fresh database for the published demo when you need the full fixture.

Go back to `https://pm.localhost:<port>` in this order:

1. Remove the tunnel route.
2. Remove the three lines from `dev.env`.
3. Start the stack again with the commands of step 5. The proxy then listens on `127.0.0.1` only.
4. Remove the `DOCKER-USER` rule of step 2: `sudo systemctl disable --now pm-demo-firewall.service`. Then delete the unit file and run `sudo systemctl daemon-reload`.
5. Open `https://pm.localhost:8443`. The old profiles of the `pm.localhost` issuer still exist, so the old fixture works again.

The certificate of step 4 still works for `pm.localhost`. Run `make dev-certs` without the variable to make a certificate without the public host.

## Browser smoke test

`make e2e-dev` runs the browser smoke test (packet 015). Playwright drives Chromium through these checks:

- The clean-checkout sign-in of `docs/reviews/gate-i2-evidence.md`, section 6.1, steps 5-9. The test signs in as `admin`, `owner`, `contributor` and `viewer` through Dex. It reads the name and the role on the page and compares the lists with "Access fixture" and "Demo slice". Then it signs out.
- The "Demo walk-through" as `contributor`, and the limits of `viewer`.
- Back after sign-out (N-017). The browser Back button shows no signed-in content and no user data. The back-forward cache of the browser is on for this test, as in a normal browser.
- The live board (packet 029). User A moves and reorders cards on a new project. The board of user B shows each change with no reload, and shows Live.
- The team board (packet 076). `contributor` opens the Platform team board, creates an operational task and a project task, filters, sorts and moves a card. A team change moves a card to the Data team board, which `admin` opens. A member of a retired team and `viewer` get the not-found message.
- The team board order and the board position (packet 079, Playwright project `team-board-order`). `contributor` drags cards and uses the keyboard reorder controls on the Platform team board, with and without Sort by. Then "Back to board" and the browser Back button bring back 60 loaded cards and the scroll position.
- The live team board (packet 081, Playwright project `live-team-board`). `owner` creates, edits and moves a task of a new project. The Platform team board of `contributor` shows each change with no reload. Changes of a restricted project leave no sign, and a link to that project removes the card.
- The browser state cases of AT-108 (packet 034). Each case checks every tab, the browser storage, the history state and the addresses for the data of the old session. Since packet 029, the live channel clears a background tab at once, with no focus:
  - two tabs, with a sign-out in one tab
  - Back and Forward after sign-out, and for the next user in the same tab
  - a tab that the browser restores from the back-forward cache
  - an account switch to a second Dex user in the same browser, with a search term and filters of the first user
  - session expiry. The run sets the idle limit of its stack to 60 seconds, the minimum of the API. The case waits up to 150 seconds for the server to end the session.
  - a tab that the server evicted with 4003. A sign-out in another tab clears it with no focus, through the session signal between tabs (packet 029)
  - a screen 401 and the `/me` 401 in both orders, with the same purge of the history state and the browser storage. This case routes the live connection to a silent mock, so the tab learns of the session end at its focus
- The manual sessions M1 to M5 and M7 of `docs/reviews/increment-2-manual-sessions.md` (packet 063, Playwright project `manual-sessions`). Each test builds its own project. The section "Automated coverage (packet 063)" of that document maps each session to its test file.
- axe-core scans of the Increment 2 screens against WCAG 2.2 A and AA (packet 063, Playwright project `axe`). A violation fails the test.

`make test` and the `CI` workflow do not run it. The `E2E` workflow runs `make e2e-dev` on every push to `main`, and on a manual start in the Actions tab. It does not run on pull requests, and it is not a required check. After a failure, the workflow run has the artifact `e2e-failure-<run id>-<attempt>` for 7 days. It holds `run.log`, `stack.log` and the screenshots. The Playwright traces stay out of the artifact, because they hold cookies. To read a trace, run `make e2e-dev` locally.

### Prerequisites of the smoke test

- Docker Engine with Compose v2, `make`, uv and `openssl`.
- Network access for the first run. The first run downloads the runner image layers, the npm packages and the full Chromium. The runner image is about 1.5 GB. Later runs use the Docker build cache.

The smoke test does not need mkcert, `make dev-certs`, Node on the host or your `dev.env` file.

### Run it

```bash
make e2e-dev
PM_E2E_HTTPS_PORT=18443 make e2e-dev   # optional: a fixed port instead of a free port
```

`make e2e-clean` is a recovery step only, never a routine last step after `make e2e-dev`. It removes every `pm-app-e2e-*` project on the host, also a live run of another job. Before you run it:

1. Run a separate check of the running e2e stacks, for example `docker ps -a --format '{{.Names}}' | grep pm-app-e2e`.
2. Read the result. Run `make e2e-clean` only when the check lists no stack of another run.
   - The check can miss a run that still builds its images and has no container yet. So run the global clean only on a host where no other job runs.
3. Another run is active, and your run left a stack? Then remove only the containers, networks and image tags with the unique name of your run.

To run a part of the tests, give arguments for `playwright test` after `--` (packet 063). The run starts the same throwaway stack. A project with dependencies also runs them.

```bash
uv run python e2e/run_e2e.py -- --project manual-sessions --repeat-each 5
```

The run does these steps:

1. It makes a temporary folder with a throwaway CA, the certificates and random database passwords.
2. It builds the images with the tag `e2e-<id>`, and the runner image `pm-app-e2e-playwright:e2e-<id>` from `e2e/Dockerfile`. Then it pulls the images that it does not build (PostgreSQL 17 and Dex), by tag and digest. It refuses an image without a digest. The stack start never pulls. The pulled images stay on the host after the run.
3. It starts a throwaway PostgreSQL 17 test container with TLS in its own Compose project, `pm-app-e2e-<id>`.
4. It runs `migrate` and `dev-seed` with `sslmode=verify-full`, then starts the `dev` profile on a free port of `127.0.0.1`.
5. It runs the Playwright tests in the runner image, on the network of its own Compose project. The browser trusts only the throwaway CA. The certificate check stays on.
6. It removes every container, network, volume and image tag of the run, and the temporary folder. A failed step does not stop the later steps. Ctrl-C during this step waits until the step ends. The run fails when something remains or a step failed.

The smoke test never touches the development database or a running development stack:

- It never reads `~/.config/pm-app/dev.env`, so it has no URL of the development database.
- It uses its own Compose project, network, image tag and port. It never uses port 8443, the project `pm-app` or the image tag `local`.
- It does not change a trust store of the host.

Two runs at the same time do not share anything, also no result folder. `make e2e-clean` removes every smoke test project, also one that still runs. Then it lists them again, and it fails with the list when something remains. When Docker does not answer, it still removes the temporary folders with the credentials, and it fails with each failed listing.

### Results

The output has one line for each test with its result and its time. Each run has its own result folder, `e2e/test-results/<run id>/`. The run prints this path at the start, and the FAILED message names it again. Git ignores `e2e/test-results/`. After a failure, the folder of the run holds:

- the Playwright trace of each failed test (`trace.zip`). Open it with `npx playwright show-trace <file>` in `e2e/`, after `npm ci` there.
- a screenshot of each failed test
- `stack.log`, the logs of the stack containers.

The result folders stay after the run, so you can examine an old failure. `make e2e-clean` does not remove them, because they are not Docker objects and hold synthetic data only. To remove them, delete the folders in `e2e/test-results/`.

## Live acceptance measurement

Packet 033 measures the live path of Increment 2. The record is `docs/reviews/live-acceptance-measurement.md`. It also holds the manual items for the AT-31 journeys and the UX-01 checklist.

```bash
make measure-at130   # AT-130 in two browsers on a throwaway e2e stack with the FIX-02 data
make measure-live    # the live workload test, the outbox lock wait and the access-change wait
make measure-live MEASURE_ARGS="--database-url <runtime role URL>"   # a prepared throwaway database
```

- Both targets need Docker. `make test`, `make e2e-dev` and the workflows do not run them.
- `make measure-at130` uses the isolation rules of `make e2e-dev`. It loads FIX-02 with `fixture-scale` instead of `dev-seed`, and gives the 30 workload accounts sessions in the database. Its result stays in `e2e/test-results/<run id>/at130-result.json`. Run `make e2e-clean` after an interrupted run.
- Packet 081: browser B also subscribes to the team board of the reserved cards. Its frames do not reach the page. The run therefore measures the project board with the team board screen of the hub. The run log has the lines `pm-measure-team-board subscribed` and `pm-measure-team-board frames <n>`.
- Both tools exit with status 1 when a check fails or the sample is incomplete. The result names each problem.
- `make measure-live` starts a PostgreSQL 17.12 test container with TLS and loads FIX-02. With `--database-url`, it uses a throwaway database at the Alembic head that `fixture-scale` loaded. It refuses `pm_app_dev`. It prints the numbers and the path of its JSON result.

Packet 112 measures the Increment 3 reads and the CF-10 job. The record is `docs/test-plans/112-fix-data-measurement.md`.

```bash
make measure-fields   # board reads with custom field sorts and filters, the CF-10 job, the EXISTS check
```

- It uses the same database rules as `make measure-live`. It needs Docker. `make test`, `make e2e-dev` and the workflows do not run it.
- It measures and reports only. A miss of a target is a result, so the tool exits with status 0. It prints the numbers and the path of its JSON result.
- The CF-10 part converts the Priority field of the loaded data, so it runs last. Load a new database for another run.
- The tool refuses a database without the field data of `fixture-scale` generator version 5.
- It exits with status 1 when the CF-10 job does not end `done`.

## Operator commands

The image entry point runs these one-off commands. They use the migration (owner) role in `PM_MIGRATION_DATABASE_URL`, like `migrate`. The API never receives that URL. Run them on the host through the `operator` service:

| Command | What it does |
|---|---|
| `admin-bootstrap --issuer <issuer> --subject <subject>` | Makes the person with this issuer and subject a Service administrator (AC-16). It creates the profile if necessary |
| `sessions-purge` | Deletes every session and sign-in request. Every user must sign in again. Use it after a database restore (SES-01) |
| `notifications-purge` | Deletes the notifications that are older than 90 days (NT-03). The API runs the same purge at start-up and every hour. Task activity stays |
| `dev-seed` | Development only. Gives the synthetic Dex users their roles, then writes the access fixture. For a published demo, pass `PM_DEV_PUBLIC_ORIGIN` with `-e` (DEC-51) |
| `fixture-scale [--seed N] [--reference-time ISO] [--divisor N]` | Loads the FIX-02 scale profile into an empty database (packet 046). Refer to "Scale fixture" |

For example, for the first administrator:

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/prod.env run --rm \
  operator admin-bootstrap --issuer https://<okta-domain> --subject <okta-user-id>
```

- `prod.env` must also set `PM_DATABASE_CA_FILE`, as `dev.env` does.
- Confirm the subject in the Okta administration console first.
- The issuer must be exactly `PM_OIDC_ISSUER`. Otherwise the command stops with exit status 2 and writes nothing.
- The command refuses a suspended profile with exit status 1. It does not lift a suspension. An administrator lifts it with "Reactivate" (packet 018, "Administration").
- A rerun for an administrator changes nothing. Each run writes one entry in the `admin_audit` table and in the `pm.audit` log.
- When no enabled administrator remains, run the command for another named person.
- The first person who signs in never becomes an administrator.

### Scale fixture

`fixture-scale` loads the FIX-02 scale profile (packet 046) for performance measurements, for example packet 033:

- 350 accounts, 20 teams, 500 projects, 50,000 tasks and a largest board of 5,000 tasks
- synthetic identities at the issuer `PM_OIDC_ISSUER`, with the subjects `fix02-user-0001` to `fix02-user-0350`
- the 30 AT-32 workload accounts: `fix02-user-0006` to `fix02-user-0025` (20 Contributors) and `fix02-user-0056` to `fix02-user-0065` (10 Portfolio viewers). The list does not depend on the seed or the divisor.
- packet 112: 50 active organisation task fields and 30 project custom fields on the largest board. One select field has 100 options. The values are dense and skewed, as spec 112 lists.

Rules:

- Use a separate, empty database at the Alembic head. The command refuses a database with rows and a schema at another revision.
- The command also refuses a schema without a table or a sequence of the load, or without the one `disclosure_revision` row.
- The load runs at the `READ COMMITTED` isolation level, whatever the server default is.
- Never use the shared development database. The command refuses the name `pm_app_dev` before it connects, and it refuses production.
- The defaults are seed `46`, divisor `1` (the full profile) and the start of the current UTC day as the reference time. Load the data on the day of the measurement, because the KX-05 Done window counts from the real time of a board read.
- The command prints the counts and a digest of the rows and the workload list. It prints one line for each workload account, with the expected visible projects and readable tasks. The same seed, reference time, issuer and divisor give the same digest.
- A full-size load takes about 11 seconds on a local PostgreSQL 17 container.

For example:

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/scale.env run --rm \
  operator fixture-scale --reference-time 2026-12-12T00:00:00+00:00
```

`scale.env` holds these lines, with mode 600. The `operator` service uses `PM_ENVIRONMENT=production` when the file does not set it, and the command refuses production:

```bash
PM_DATABASE_URL=postgresql+psycopg://<runtime user>:<password>@<host>:5432/<scale database>?sslmode=verify-full&sslrootcert=<root certificate path>
PM_MIGRATION_DATABASE_URL=postgresql+psycopg://<owner>:<password>@<host>:5432/<scale database>?sslmode=verify-full&sslrootcert=<root certificate path>
PM_DATABASE_CA_FILE=<root certificate path>
PM_ENVIRONMENT=development
PM_OIDC_ISSUER=https://pm.localhost:8443/dex
```

- The database is a dedicated, empty scale database. It is never `pm_app_dev`.
- Compose needs `PM_DATABASE_URL` for every service, so the file sets it too. It is the runtime-role URL of the same scale database. `fixture-scale` does not use it.
- `PM_OIDC_ISSUER` is the issuer of the API stack that the measurement uses. The identity key of each account is the pair of this issuer and its subject.
- Run `migrate` with the same file first.
- While the load runs, the command locks every table of the database until the commit. Other writes wait until then.
- When another transaction already writes to a table, the command does not wait. It refuses with "the database is busy" and exit status 1. Run it again later.

## Conventions

- The documents use CRLF line endings. `.gitattributes` keeps them unchanged.
- The documents use STE-based (advisory) wording. They are not STE-compliant.
- Commit messages follow Conventional Commits 1.0.0.
