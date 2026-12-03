## Summary
- Adds the backend skeleton in `api/`. It has FastAPI on Python 3.14 and a SQLAlchemy 2.0 async engine on psycopg 3. Settings come from `PM_` environment variables only. It adds `/healthz`, `/readyz` (PostgreSQL only) and an empty Alembic baseline.
- Keeps the runtime role and the migration role apart (OI-12). The API reads only `PM_DATABASE_URL`. Only Alembic reads `PM_MIGRATION_DATABASE_URL`. Both URLs need TLS, unless a test-only setting is on in the test environment.
- Adds the frontend skeleton in `web/`: Vite, React 19 and TypeScript strict, with one placeholder page and a Vitest smoke test. A check makes sure that the bundle has no `eval` (CSP-01).
- Extends `make`, CI, CodeQL (`python`, `javascript-typescript`) and Dependabot (`npm` in `/web`) to both parts. The Dependabot allowlist adds exactly `web/package.json` and `web/package-lock.json`.

## Spec
- Spec: `docs/specs/002-api-web-skeleton.md`
- Test plan: `docs/test-plans/002-api-web-skeleton.md`
- PR draft path: `.ai/pr-description/002-api-web-skeleton.md`
- Requirements covered:
  - DEC-15 (C), DEC-31.5 (C, part), DEC-11 (C, version pins)
  - OI-12 (O, part), OI-14 (O, part)
  - DEV-02 (P, part), LOCAL-02 (P, part), CSP-01 (P, part)
  - supports AT-40 (P) in part.

## Acceptance Criteria
- [x] AC1: `RuntimeSettings` reads the environment only and has no default URL. It requires the psycopg scheme, a TLS `sslmode`, allowed query keys only and a network host. Only `test` accepts the test-only TLS setting. Errors hide the password.
- [x] AC2: `RuntimeSettings` has no migration field. Only `db/migrations/env.py` uses `MigrationSettings`, which applies the same URL rules.
- [x] AC3: `create_app()` builds a FastAPI application with an async psycopg 3 engine. `python -m pm` starts Uvicorn with the factory. Both engines set `gssencmode=disable` when TLS is required.
- [x] AC4: `/healthz` returns 200 `{"status": "ok"}` with no database call.
- [x] AC5: `/readyz` returns 200 against PostgreSQL 17 over TLS, and 503 with exactly `{"status": "unavailable"}` when the database is unreachable. The body and the log records never show connection details.
- [x] AC6: Alembic reads only the migration URL, has the empty baseline `0001` in `public`, and upgrades and downgrades on PostgreSQL 17.
- [x] AC7: The database tests use `postgres:17` in testcontainers. Without Docker they skip outside CI and fail in CI. A test covers the rule.
- [x] AC8: `make lint` runs mypy strict on `api/`, and `tsc --noEmit` and ESLint on `web/`. ESLint is the check for our own source code. It sets `no-eval`, `no-implied-eval` and `no-new-func` to `error`.
- [x] AC9: `web/` has Vite, React 19, TypeScript strict, one placeholder page, a Vitest smoke test, `.nvmrc` with Node 22 and `package-lock.json`. It has no routing, state or UI library.
- [x] AC10: `make test` builds the bundle and fails on a call to `eval` or `Function`, also indirect or optional. It also fails on an empty or missing bundle. This is an interim best-effort check of the built bundle, until the Playwright CSP test (CSP-01, a later packet).
- [x] AC11: `make sync`, `make test` and `make security` cover both parts. The old commands still run.
- [x] AC12: CI sets up Node 22 from `web/.nvmrc`, keeps the job name `test` and keeps the `pull_request` types.
- [x] AC13: CodeQL analyses `actions`, `python` and `javascript-typescript` with `build-mode: none`. The old comment is gone.
- [x] AC14: Dependabot watches `npm` in `/web`. The allowlist is exact in the workflow and in `validate_pr.py`. Mutation tests catch an extra path and a wider web pattern.
- [x] AC15: `.gitignore` ignores `.env`, `.env.*`, `node_modules/` and `web/dist/` and keeps `.env.example`. `.env.example` holds placeholders only.
- [x] AC16: `README.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGELOG.md` and `log/changelog-2026-12-03.md` are updated.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [x] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `api/src/pm/config.py`: the TLS rule, the production default and `hide_input_in_errors`.
  - `api/src/pm/health.py`: the fixed 503 body and the class-name-only log line.
  - `api/src/pm/db/migrations/env.py`: the only reader of the migration URL.
  - The Dependabot allowlist in the workflow and in `validate_pr.py`.
  - The new dependencies in `uv.lock` and `web/package-lock.json`.

## Validation
- [x] `make sync`: `uv sync --locked` on Python 3.14.10, and `npm ci` with 0 vulnerabilities.
- [x] `make lint`:
  - ruff check "All checks passed!", ruff format "71 files already formatted".
  - mypy "Success: no issues found in 19 source files".
  - `tsc --noEmit` and ESLint pass.
- [x] `make test`:
  - pytest: 429 passed, 0 skipped. That is 284 in `tests/` and 145 in `api/tests/`.
  - The 5 PostgreSQL 17 testcontainers tests ran on local Docker 29.10. They did not skip.
  - Vitest: 3 files, 36 tests passed. The build passed. The check printed "No eval or Function constructor in dist."
- [x] `make security`: Bandit reports no issues on `.github/scripts` and `api/src`. pip-audit reports "No known vulnerabilities found". `npm audit --omit=dev --audit-level=high` reports 0 vulnerabilities.
- [x] `make precommit`: the `ruff` and `ruff-format` hooks pass.
- [x] Docker rule with a missing Docker socket (`DOCKER_HOST=unix:///nonexistent/d.sock`):
  - Without `CI`: the database tests skip with the reason "Docker is not available, so the PostgreSQL 17 testcontainers tests are skipped."
  - With `CI=true`: the database tests fail with "Docker is not available, but CI is set."
- [x] Start-up smoke run of `python -m pm` with an unreachable database:
  - `/healthz` returned 200 `{"status":"ok"}`.
  - `/readyz` returned 503 `{"status":"unavailable"}`.
  - The log did not contain the password.
  - Without `PM_DATABASE_URL`, the process stopped with exit status 1.
- [x] Follow-up round 2 (Codex review):
  - A database URL that the parser rejects gives the fixed message. The error holds no password fragment and no host.
  - The version tests read the pins from the manifests and the lock files. A Dependabot patch bump passes.
- [x] Follow-up round 3 (Codex review):
  - The URL query accepts only `sslmode`, `sslrootcert`, `sslcert`, `sslkey` and `application_name`. `sslmode=require&requiressl=0` now fails.
  - The URL must name a network host. An empty host or a socket path fails.
  - The `eval` check also finds indirect calls, optional calls, `.call` and `.apply`, and comments before the call.
- [x] Follow-up round 4 (Codex review):
  - The runtime engine and the Alembic engine set `gssencmode=disable` when TLS is required. libpq then cannot use GSSAPI encryption instead of TLS.
  - During the readiness check, a log-record hook gives every `psycopg` and `sqlalchemy` record a fixed text without the exception.
  - The `eval` check also finds line comments before the call and extra parentheses around the indirect form.
  - A text search makes sure that only `config.py` names the migration URL variable outside the Alembic folder.
- [x] Follow-up round 5 (Codex review and decision D2):
  - The log hook also replaces the two asyncio resolver templates, at any time. In loop debug mode they held the database host.
  - ESLint 10.16.0 runs in `make lint` with `@babel/eslint-parser` 8.1.5 and `@babel/core` 8.1.5. typescript-eslint cannot run with TypeScript 7.0.2.
  - `npm audit` reports 0 vulnerabilities, also for the dev dependencies.
- [x] `validate_pr.py` with this draft as the PR body: "PR validation passed.", exit status 0.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
- This packet adds Python and TypeScript source. `analyze (python)` and `analyze (javascript-typescript)` report from now on. Add them to the `protect-main` ruleset after this PR merges.

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.

## Open Risks
- A text pattern check cannot find every form of dynamic evaluation. The CSP header (CSP-01) is the real control.
- ESLint uses the Babel parser, so typed lint rules are not available. A follow-up moves to typescript-eslint when it supports TypeScript 7.
- The CodeQL `python` and `javascript-typescript` jobs and the CI Node setup ran only locally as configuration tests. Their first real run is on this PR.
- `postgres:17` is a moving tag. A new 17.x image can change the test results. We recommend a digest pin in a later packet.
- TypeScript 7.0.2 is the new native compiler. A later library possibly needs TypeScript 6.
- The local Node is 22.22.1. CI uses 22.23.5 from `web/.nvmrc`.
- ARCHITECTURE.md still names pnpm (section 15.1) and marks Python 3.14 as P. The spec lists these follow-ups.
