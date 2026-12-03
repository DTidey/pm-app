# Add the api/ and web/ skeleton

**Spec file:** `docs/specs/002-api-web-skeleton.md`  
**Spec slug:** api-web-skeleton  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-03

## Problem statement
- Problem: the repository has the requirement set and the workflow (packet 001). It has no executable application code. Later packets have no base to build features on.
- Goal: add a working, tested and CI-checked skeleton for the backend (`api/`) and the frontend (`web/`).
- Affected area:
  - new `api/` and `web/` folders
  - `pyproject.toml`, `uv.lock` and the `Makefile`
  - the workflows `CI` and `CodeQL`, Dependabot and the Dependabot auto-merge filter
  - `README.md`, `CLAUDE.md`, `AGENTS.md`, `.gitignore` and a new `.env.example`.
- Expected outcome:
  - The API starts, answers `/healthz` and `/readyz`, and runs Alembic against PostgreSQL 17.
  - The web application builds and shows one placeholder page.
  - `make sync`, `make lint`, `make test` and `make security` cover both parts, locally and in CI.
  - Packet 001 promised this packet. Refer to its "Out of scope" section and to the old comment in `.github/workflows/codeql.yml`.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-15 | C | docs/requirements/07-decision-register.md, ARCHITECTURE.md section 3.1 | FastAPI backend and React frontend |
| DEC-31.5 | C | docs/requirements/07-decision-register.md | Part: no database container in the service. The application requires TLS to PostgreSQL. Tests and CI use PostgreSQL 17 in testcontainers |
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: pins the versions of the backend and frontend components that this packet introduces. Python 3.14 is pinned now, because this packet builds the backend |
| OI-12 | O | docs/requirements/07-decision-register.md | Part: two separate connection settings, one for the migration (owner) role and one for the runtime role. The role grants stay open |
| OI-14 | O | docs/requirements/07-decision-register.md | Part: the README names the variables for the personal development-only credentials. The credentials stay open |
| DEV-02 | P | docs/requirements/06-delivery-and-acceptance.md | Part: migrations, documented app and check commands, tests on PostgreSQL 17 in testcontainers. No Compose, no Dex and no fixtures |
| AT-40 | P | docs/requirements/06-delivery-and-acceptance.md | Part: the README tells a newcomer how to install, check and start the API and the web application |
| LOCAL-02 | P | ARCHITECTURE.md section 12.8 | Part: development connects to the existing development PostgreSQL 17 instance with personal credentials. No local database container |
| CSP-01 | P | ARCHITECTURE.md section 9.4 | Part: `make test` fails when the production build calls `eval` or the `Function` constructor. The page has no inline script |
| ARCHITECTURE.md 3.2, 3.3, 10.1, 12.3, 13 | P | docs/ARCHITECTURE.md | The named libraries, the `api/src/pm/` layout, settings from environment variables only, `/healthz` and `/readyz` (PostgreSQL only) |

## Scope
In scope:
- `api/`: the `pm` package (application factory, settings, database engine, health routes, Uvicorn entry point), Alembic with one empty baseline revision, and the backend tests.
- `web/`: Vite, React 19 and TypeScript strict, one placeholder page, one Vitest smoke test, the `eval` check script and `package-lock.json`.
- `pyproject.toml`, `uv.lock`, `.python-version`, `Makefile`.
- `.github/workflows/ci.yml`, `.github/workflows/codeql.yml`, `.github/workflows/auto-manage-dependabot-prs.yml`, `.github/dependabot.yml`, `.github/scripts/validate_pr.py` (the Dependabot allowlist only).
- `.gitignore`, `.env.example`, `README.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGELOG.md`, `log/changelog-2026-12-03.md`.
- The packet 001 tests that describe the state before this packet.

Out of scope / non-goals:
- Docker Compose, Dockerfiles, Dex, OIDC, sessions, a data model, Procrastinate, Tailwind CSS and other UI libraries. Later packets add them.
- The Dependabot `docker` ecosystem. It has nothing to watch until a later packet adds the first Dockerfile.
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. The "Follow-ups" section lists the document changes that this packet makes necessary.
- GitHub ruleset and repository settings.
- Connections to a real database. The tests use testcontainers only.

## Assumptions
- ARCHITECTURE.md marks technical design as P unless it says C. Section 15.1 names pnpm (P). The packet brief selects npm with `package-lock.json`. This is not a conflict with a C requirement. The Follow-ups list the document change.
- ARCHITECTURE.md section 3.2 names SQLAlchemy 2.0. SQLAlchemy 2.1 exists. The packet pins the newest 2.0 release and does not move to 2.1 without a decision.
- One root `pyproject.toml` and one `uv.lock` hold the backend and the tooling. The `pm` package lives in `api/src/pm/`. The log explains this choice.
- GitHub-hosted Ubuntu runners have Docker. GitHub sets the `CI` environment variable on every runner.
- The `postgres:17` image includes the Debian "snakeoil" certificate. The test container uses it to turn on TLS, so the tests connect with `sslmode=require`.

## Proposed behavior / API
### Public interface
- Modules:
  - `pm.config`: `RuntimeSettings`, `MigrationSettings`, `Environment`, `check_database_url()`.
  - `pm.db.engine`: `create_runtime_engine(settings)`.
  - `pm.health`: the `/healthz` and `/readyz` routes.
  - `pm.main`: `create_app(settings=None)`.
  - `pm.__main__`: `python -m pm` starts Uvicorn with the factory. When TLS is required, the runtime engine and the Alembic engine set `gssencmode=disable`. Then libpq cannot use GSSAPI encryption instead of TLS.
  - `pm/db/migrations/`: the Alembic environment and revision `0001` (empty baseline).
- Environment variables (prefix `PM_`):
  - `PM_DATABASE_URL`: runtime role. Required by the API. The API never reads any other database URL.
  - `PM_MIGRATION_DATABASE_URL`: migration (owner) role. Required by Alembic only.
  - `PM_ENVIRONMENT`: `production` (default), `development` or `test`.
  - `PM_DATABASE_TLS_DISABLED_FOR_TESTS`: `false` (default). Only `PM_ENVIRONMENT=test` accepts `true`.
- CLI entry points:
  - `uv run python -m pm`, or `uv run uvicorn --factory pm.main:create_app`
  - `uv run alembic -c api/alembic.ini upgrade head`
  - `npm --prefix web run dev`, `build`, `typecheck`, `test`, `check:no-eval`
  - `make sync`, `make lint`, `make test`, `make security`, `make precommit`.

### Inputs / outputs
- Inputs: the environment variables above. The settings read no `.env` file and have no default URL or credentials.
- Database URL rules (both URLs):
  - The scheme must be `postgresql+psycopg`.
  - The URL must have exactly one `sslmode` value: `require`, `verify-ca` or `verify-full`.
  - The URL query accepts only these keys: `sslmode`, `sslrootcert`, `sslcert`, `sslkey` and `application_name`. Other libpq keys can lower TLS, for example `requiressl`, `service`, `host` and `hostaddr`.
  - The URL must name a network host: letters, digits, dots, hyphens and colons only. An empty host or a socket path makes libpq use a Unix socket, which has no TLS.
  - With `PM_DATABASE_TLS_DISABLED_FOR_TESTS=true` and `PM_ENVIRONMENT=test`, the TLS rules do not apply. Any `sslmode` value, no value, any query key and any host are accepted.
- `GET /healthz`: status 200 and `{"status": "ok"}`. No database call.
- `GET /readyz`: runs `SELECT 1` through the runtime engine.
  - Success: status 200 and `{"status": "ready"}`.
  - Failure (driver error, connection error or 5-second time-out): status 503 and `{"status": "unavailable"}`.
- Error handling:
  - A missing or invalid URL stops start-up with a pydantic `ValidationError`. The error hides the input value, so it shows no password.
  - The 503 body is fixed. It never contains the host, the user, the password, the database name or driver text. The log gets the exception class name only.
  - During the readiness check, a log-record hook replaces the text of every `psycopg` and `sqlalchemy` record with a fixed text. Records outside the check do not change.
  - In event-loop debug mode, asyncio logs each resolved host and its addresses from an executor thread. The readiness context does not reach that thread.
  - The hook therefore replaces the text of the two asyncio resolver templates ("Get address info" and "Getting address info") at any time. These records hold only resolver details.
  - We chose the template match, not a process-wide flag. It works across threads and needs no shared state between concurrent requests. Other asyncio records keep their text.
  - Production and development refuse the test-only TLS setting.

### Examples
```text
PM_DATABASE_URL=postgresql+psycopg://pm_app:<password>@db.example.internal:5432/pm?sslmode=verify-full
GET /healthz  -> 200 {"status": "ok"}
GET /readyz   -> 200 {"status": "ready"}       (database answers)
GET /readyz   -> 503 {"status": "unavailable"} (database does not answer)
```

### Pinned versions (DEC-11)

| Component | Pin | Reason |
|---|---|---|
| Python | 3.14.10 (`.python-version`), `requires-python = ">=3.14,<3.15"` | DEC-11 pins Python when the backend is built. 3.14 is the requester's choice. 3.14.10 is the newest 3.14 release that uv provides |
| FastAPI | 0.165.1 | Newest release. 0.x has no long-term-support line (ARCHITECTURE.md 3.5) |
| Uvicorn | 0.55.0 | Newest release. No extras, so no unnamed libraries |
| SQLAlchemy | 2.0.58 with the `asyncio` extra | Newest 2.0 release. ARCHITECTURE.md names 2.0. The extra installs greenlet, which the async engine needs |
| Alembic | 1.20.1 | Newest release |
| psycopg | 3.3.9 with the `binary` extra | Newest release. The binary wheels need no local libpq build |
| Pydantic | 2.14.4 | Newest v2 release |
| pydantic-settings | 2.16.4 | Newest release. ARCHITECTURE.md 10.1 and 12.3 name it |
| PostgreSQL test image | `postgres:17` | DEC-31.5: the production version |
| Node | 22 LTS: `web/.nvmrc` is `22.23.5`, `engines.node` is `^22.13.0` | Node 22 is the LTS line in the packet brief. 22.23.5 is the newest 22 release. The engines range allows the local 22.22 runtime |
| React, React DOM | 19.3.1 | Newest React 19 release |
| Vite | 8.4.1, with `@vitejs/plugin-react` 6.3.1 | Newest releases |
| TypeScript | 7.0.2 | Newest release |
| Vitest | 5.1.2 | Newest release |
| Testing Library | `@testing-library/react` 16.3.3, `@testing-library/dom` 10.4.2 | Newest releases. `@testing-library/dom` is a required peer |
| jsdom | 29.1.1 | Newest release that supports Node 22.13. jsdom 30 and later need Node 22.22.2 or later |
| ESLint | 10.16.0 | Newest release. ARCHITECTURE.md 15.2 names ESLint for CI step 1 (decision D2) |
| `@babel/eslint-parser`, `@babel/core` | 8.1.5 | Newest releases. They parse TS and TSX for ESLint without the `typescript` package |

The npm packages use exact versions in `package.json`. `package-lock.json` and `uv.lock` lock every dependency. Dev tools for Python (mypy, pytest-asyncio, testcontainers) are locked in `uv.lock`, like the packet 001 tools.

Libraries that ARCHITECTURE.md sections 3.2 and 3.3 do not name:
- `pydantic-settings`: the packet brief requires it. ARCHITECTURE.md 10.1 and 12.3 name it.
- `@vitejs/plugin-react`: the official React plugin of the Vite project. It gives the automatic JSX runtime and Fast Refresh in development.
- `jsdom`: the DOM environment that Testing Library needs in Vitest. The other options are not named either (happy-dom), or need a browser download in CI (Vitest browser mode with Playwright).
- `@types/react`, `@types/react-dom`: type declarations for React. TypeScript strict needs them.
- `@babel/eslint-parser` and `@babel/core`: the ESLint parser for TS and TSX. typescript-eslint cannot run with TypeScript 7.0.2, for these reasons:
  - TypeScript 7 has no JavaScript compiler API, and typescript-eslint needs it.
  - typescript-eslint 8.74.0 accepts only `typescript` below 6.1.0 as a peer.
  - npm refuses a second `typescript` version for typescript-eslint only.
- The packet adds no `httpx`. The tests call the ASGI application directly through a small helper.

## Acceptance criteria
- AC1: `RuntimeSettings` reads `PM_DATABASE_URL`, `PM_ENVIRONMENT` and `PM_DATABASE_TLS_DISABLED_FOR_TESTS` from environment variables only. It has no default URL. It fails when the URL is missing or uses another scheme. It also fails when the TLS rules in "Inputs / outputs" are not met. Only `PM_ENVIRONMENT=test` accepts the test-only TLS setting. The validation error does not show the password.
- AC2: `RuntimeSettings` has no migration URL field, and no runtime module imports `MigrationSettings` or reads `PM_MIGRATION_DATABASE_URL`. `MigrationSettings` reads `PM_MIGRATION_DATABASE_URL` with the same URL rules. Only the Alembic environment uses it.
- AC3: `create_app()` builds a FastAPI application with a SQLAlchemy 2.0 async engine on psycopg 3. `python -m pm` starts Uvicorn with the factory.
- AC4: `GET /healthz` returns 200 and `{"status": "ok"}` without a database call, also when the database is unreachable.
- AC5: `GET /readyz` returns 200 and `{"status": "ready"}` against PostgreSQL 17 over TLS. It returns 503 and exactly `{"status": "unavailable"}` when the database is unreachable. The body never contains the host, the user, the password or the database name. The log records of the check do not contain them either.
- AC6: Alembic reads only `PM_MIGRATION_DATABASE_URL`. It has one empty baseline revision `0001` and keeps its version table in the `public` schema. `alembic upgrade head` and `alembic downgrade base` pass on PostgreSQL 17.
- AC7: The database tests use testcontainers with `postgres:17`. Without Docker, they skip with a clear reason when `CI` is not set, and they fail when `CI` is set. A test covers this rule.
- AC8: `make lint` runs mypy in strict mode on `api/` and `tsc --noEmit` on `web/`, in addition to Ruff. It also runs ESLint on `web/src` and `web/scripts`. ESLint sets the core rules `no-eval`, `no-implied-eval` and `no-new-func` to `error`. ESLint is the check for our own source code.
- AC9: `web/` has Vite, React 19 and TypeScript strict, with one placeholder page and one Vitest and Testing Library smoke test. `web/.nvmrc` names Node 22. `package-lock.json` is committed. There is no routing, state or UI library.
- AC10: `make test` builds the production bundle and fails when the bundle calls `eval` or `Function`. This includes calls with `new`, indirect calls such as `(0, eval)(` and `((0, eval))(`, and optional calls (`?.(`). It also includes calls with whitespace, block comments or line comments before the parenthesis. The check also fails for an empty or missing bundle. Tests cover the check script. This bundle check is an interim best-effort check. The Playwright CSP test (CSP-01, a later packet) replaces it.
- AC11: `make sync` installs both parts. `make test` runs pytest and Vitest. `make security` runs Bandit on `.github/scripts` and `api/src`, pip-audit, and `npm audit --omit=dev --audit-level=high`. The old targets keep their behaviour.
- AC12: CI sets up Node 22 from `web/.nvmrc` and runs the same make targets. The job name stays `test`. The `pull_request` types stay `[opened, edited, synchronize, reopened]`.
- AC13: CodeQL analyses `actions`, `python` and `javascript-typescript`, all with `build-mode: none`. The check names keep the form `analyze (<language>)`. The packet 001 comment about later languages is gone.
- AC14: Dependabot watches `npm` in `/web`. The Dependabot filter in the workflow and in `validate_pr.py` allows exactly `pyproject.toml`, `uv.lock`, `web/package.json` and `web/package-lock.json`, plus workflow YAML files. Mutation tests catch an extra allowed path and a wider web pattern.
- AC15: `.gitignore` ignores `.env`, `.env.*`, `node_modules/` and `web/dist/`, and keeps `.env.example`. `.env.example` holds variable names and placeholders only.
- AC16: `README.md` tells how to run `make sync`, `make lint`, `make test` and `make security`, and how to start the API and the web development server. It names the database variables and says that the credentials file stays outside the repository. `CLAUDE.md` and `AGENTS.md` no longer describe packet 002 as future work. `CHANGELOG.md` and `log/changelog-2026-12-03.md` record the packet.

## Security considerations
- Auth/authz impact: none. The two routes are unauthenticated health probes. They return fixed bodies and no data. Sign-in arrives with a later packet.
- Input handling or injection risk: the routes take no input. `/readyz` runs a constant `SELECT 1`. The `eval` check helps CSP-01 for the frontend bundle.
- Secrets or credential handling:
  - Database URLs come from environment variables only. There are no default credentials. `.env.example` holds placeholders. `.gitignore` ignores `.env` and `.env.*`.
  - The settings keep the URLs in `SecretStr` and hide input values in validation errors.
  - The runtime role and the migration role use separate settings. The API never loads the migration URL (OI-12).
- Data exposure or privacy impact: the 503 body is fixed. The log gets the exception class name only, never the URL or the driver message. Driver records during the check get a fixed text.
- File system access impact: none at runtime. The `eval` check reads `web/dist/`.
- Network or external service impact:
  - The API connects to PostgreSQL with TLS (`require`, `verify-ca` or `verify-full`). A plain connection needs the test-only setting, and production refuses it.
  - We recommend `verify-full` for the central instance. The open TLS rules are OI-14.
  - The tests start Docker containers on the local Docker host.
- Dependency or supply-chain impact: new Python and npm dependencies, locked in `uv.lock` and `package-lock.json`. pip-audit, `npm audit` and Dependabot cover them. CodeQL now analyses Python and TypeScript.
- Security notes for reviewers/testers:
  - Check that no module under `api/src/pm/` except `db/migrations/env.py` uses the migration URL.
  - Check that the readiness failure path returns the fixed body.
  - Check the Dependabot allowlist for exactly the two new web files.

## Edge cases
- The runtime URL is missing, empty or uses `postgresql://` (psycopg2) or `sqlite`.
- The URL has no `sslmode`, or has `sslmode=disable`, `allow` or `prefer`.
- The URL has two `sslmode` values.
- The URL adds `requiressl`, `service`, `host`, `hostaddr`, `sslnegotiation` or `gssencmode` to a valid `sslmode`.
- The URL has no host, or a socket path as the host.
- The test-only TLS setting together with `production` or `development`.
- Only the migration URL is set and the runtime URL is not.
- The database host does not resolve, or the port refuses the connection.
- Docker is missing with `CI` set to `true`, to an empty string or to `false`.
- A production bundle with `eval(`, `new Function(`, `Function(`, `(0,eval)(`, `eval?.(` or `Function?.(`, and an empty or missing `dist/` folder.
- Names that only contain the text, for example `evaluate(`, `myFunction(` and `isFunction(`.
- A Dependabot PR that changes `web/package.json` together with a source file, or another file in `web/`.

## Test guidance
- AC1 -> `api/tests/test_settings.py`
- AC2 -> `api/tests/test_settings.py` (`test_runtime_settings_has_no_migration_field`, `test_runtime_ignores_migration_url`, `test_only_alembic_env_uses_migration_settings`, `test_migration_settings_*`)
- AC3 -> `api/tests/test_app.py` (`test_create_app_uses_async_psycopg_engine`, `test_main_module_runs_uvicorn_factory`)
- AC4 -> `api/tests/test_app.py::test_healthz_without_database`, `api/tests/test_database.py::test_healthz_with_database`
- AC5 -> `api/tests/test_database.py::test_readyz_ready_over_tls`, `api/tests/test_app.py::test_readyz_unavailable_*`
- AC6 -> `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`, `api/tests/test_settings.py::test_alembic_ini_has_no_url`
- AC7 -> `api/tests/test_docker_gate.py`
- AC8 -> `tests/test_repo_config.py::test_makefile_targets`, `test_pyproject_tooling`, `tests/test_web_config.py` (ESLint rule tests), `web/scripts/eslint-config.test.mjs`, and the `make lint` run
- AC9 -> `web/src/App.test.tsx`, `tests/test_web_config.py`
- AC10 -> `web/scripts/check-no-eval.test.mjs`, `tests/test_repo_config.py::test_makefile_targets`, and the `make test` run
- AC11 -> `tests/test_repo_config.py::test_makefile_targets`, and the make runs in the PR draft
- AC12 -> `tests/test_repo_config.py::test_ci_workflow_shape`, `test_ci_pull_request_types_include_edited`
- AC13 -> `tests/test_repo_config.py::test_codeql_workflow_shape`, `test_codeql_job_name_is_language_only`
- AC14 -> `tests/test_dependabot_filter.py`, `tests/test_repo_config.py::test_dependabot_config`, `tests/test_validate_pr.py::test_dependabot_allowed_root_files_are_exact`
- AC15 -> `tests/test_web_config.py::test_gitignore_entries`, `test_env_example_has_placeholders_only`
- AC16 -> `tests/test_workflow_docs.py` (`test_claude_md`, `test_readme_development_workflow`, `test_readme_names_database_variables`, `test_agents_github_enforcement`)

## Follow-ups
- Move ESLint to typescript-eslint when it supports TypeScript 7, or when the project moves TypeScript back to 6.x. Then typed rules become possible.
These document changes need a separate packet, because this packet must not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`:
- ARCHITECTURE.md section 15.1 says `web/` uses pnpm. Change it to npm with `package-lock.json`, or record why pnpm stays.
- ARCHITECTURE.md section 3.2 marks Python 3.14 as P. DEC-11 says it stays P until the backend is built. This packet builds the backend, so the marker can change to C with the pin 3.14.
- ARCHITECTURE.md sections 3.2 and 3.3: record `pydantic-settings`, `@vitejs/plugin-react` and `jsdom`, or name replacements.
- ARCHITECTURE.md section 3.2: decide when to move from SQLAlchemy 2.0 to 2.1.
- ARCHITECTURE.md section 12.3: record the variable names `PM_DATABASE_URL`, `PM_MIGRATION_DATABASE_URL`, `PM_ENVIRONMENT` and `PM_DATABASE_TLS_DISABLED_FOR_TESTS`.
- The `protect-main` ruleset: add `analyze (python)` and `analyze (javascript-typescript)` after this packet merges (Hermes).
- A later packet adds Dependabot `docker` together with the first Dockerfile.

## Decision log
- 2026-12-03: one root `pyproject.toml` and `uv.lock`, with the `pm` package in `api/src/pm/`. The Dependabot allowlist stays at the two root uv files, and `make sync` stays one command.
- 2026-12-03: `PM_ENVIRONMENT` defaults to `production`, so a missing value fails closed.
- 2026-12-03: the test container runs with TLS on, so the tests use the same `sslmode=require` path as production.
- 2026-12-03: the tests call the ASGI application directly, so the packet adds no `httpx`.
- 2026-12-03 (review round 3): an allowlist of URL query keys, not a denylist. libpq has many keys that can change the transport. An allowlist cannot miss one.
- 2026-12-03 (review round 4): both engines set `gssencmode=disable` when TLS is required. A log-record hook removes connection details from driver records during the readiness check.
- 2026-12-03 (review round 5): the log hook also replaces asyncio resolver records, selected by template, at any time. A context variable does not reach executor threads.
- 2026-12-03 (review round 5, decision D2): ESLint with `@babel/eslint-parser`, because typescript-eslint cannot run with TypeScript 7.0.2. The TypeScript pin stays.
