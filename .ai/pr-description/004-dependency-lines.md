## Summary
- Moves `sqlalchemy[asyncio]` from 2.0.58 to 2.1.9 (David's decision 2026-12-03: adopt the SQLAlchemy 2.1 line).
- Moves `jsdom` from 29.1.1 to 31.0.1, a development dependency (David's decision 2026-12-03: adopt the jsdom 31 line, which requires Node 22.22.2 or later).
- Raises `engines.node` from `^22.18.0` to `^22.22.2`. `web/.nvmrc`, CI and the `Dockerfile` already use Node 22.23.5, so they do not change.
- Changes the version-line tests: SQLAlchemy line "2.1", jsdom line 31. New tests refuse a 2.0.x SQLAlchemy pin, a 29.x, 30.x or 32.x jsdom pin, and Node 22.18.0 and 22.22.1.
- Turns SQLAlchemy deprecation warnings (`SADeprecationWarning`, `SAPendingDeprecationWarning`) into errors in the pytest settings.
- The SQLAlchemy 2.1 review found one behaviour change. SQLAlchemy 2.1 decodes `%` escapes in the database name, and 2.0 did not. A URL that ends in `/pm%2Dapp` selected `pm%2Dapp` on 2.0 and selects `pm-app` on 2.1.
- Review round 2: `check_database_url` now refuses `%` in the database name of `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL`. The error names the variable and never repeats the URL.
- No other API that the code uses changed. greenlet now comes only through the `asyncio` extra, and the pin keeps that extra. The spec has the review table.
- Alembic stays at 1.20.1. It supports SQLAlchemy 2.1.
- The application behaviour does not change, other than the database name check.
- Review round 2: `README.md` names Node 22.22.2 or later within Node 22. The 2.2.0 mutation case now sets the pin and the lock to 2.2.0.
- After the merge, Dependabot closes PR #7 and PR #8 as superseded.

## Spec
- Spec: `docs/specs/004-dependency-lines.md`
- Test plan: `docs/test-plans/004-dependency-lines.md`
- PR draft path: `.ai/pr-description/004-dependency-lines.md`
- Requirements covered:
  - DEC-11 (C, version pins)
  - ARCHITECTURE.md 3.2 (P): SQLAlchemy line 2.1. The text change is a follow-up.

## Acceptance Criteria
- [x] AC1: `sqlalchemy[asyncio]` is an exact 2.1.x pin (2.1.9), and `uv.lock` agrees. The line is "2.1". A 2.0.x or 2.2.0 pin fails with the line error, also with an agreeing lock. A 2.1.x patch bump passes. A pin without the extra fails. Only `sqlalchemy` changes in `uv.lock`.
- [x] AC2: The spec records the SQLAlchemy 2.1 review. greenlet is installed through the `asyncio` extra. The API tests, with PostgreSQL 17 and Alembic, pass on 2.1.9.
- [x] AC3: The pytest settings turn `SADeprecationWarning` and `SAPendingDeprecationWarning` into errors. A test shows each class fails a test. The full suite passes.
- [x] AC4: Alembic stays at 1.20.1, because it supports SQLAlchemy 2.1. Its line test does not change.
- [x] AC5: `jsdom` is an exact 31.x pin (31.0.1), and the lock agrees. The tests refuse 29.x, 30.x, 32.x and a range. All other lock changes are in the jsdom dependency tree.
- [x] AC6: `engines.node` is `^22.22.2` in `package.json` and the lock. `web/.nvmrc`, CI and the `Dockerfile` satisfy it. Node 22.22.2 and 22.23.5 satisfy every locked package. Node 22.18.0 and 22.22.1 fail.
- [x] AC7: Vitest, `tsc --noEmit`, ESLint and `vite build` pass with jsdom 31.0.1. The image builds, and the packet 003 container tests pass.
- [x] AC8: `README.md` names SQLAlchemy 2.1, and Node 22.22.2 or later within Node 22. A test ties the README to the `engines.node` floor. `CHANGELOG.md` and the log record the packet.
- [x] AC9: The settings refuse `%` in the database name of both URLs, also with the test-only TLS setting. The error holds no URL text. Plain names pass. Offline tests show that both engines give psycopg the database name unchanged.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `uv.lock`: only `sqlalchemy` changes. greenlet 3.5.6 moves under the `asyncio` extra.
  - `web/package-lock.json`: only the jsdom dependency tree changes. The spec lists every package.
  - jsdom and its dependencies are development dependencies. They are not in the web bundle or in the image.
  - `api/src/pm/config.py`: `_raw_database` escapes `%` as `%25` before it calls `make_url`, so the parser gives back the name as written. `%25` holds no URL delimiter.
  - The new error message names the variable only. The tests check that it holds no URL, password, host or database name.
  - The rule fails closed. No URL can select a database that differs between the 2.0 and 2.1 lines.

## Validation
- [x] `make sync`: `uv sync --locked` and `npm --prefix web ci` pass.
- [x] `make lint`:
  - ruff check "All checks passed!", ruff format "88 files already formatted".
  - mypy "Success: no issues found in 20 source files".
  - `tsc --noEmit` and ESLint pass.
- [x] `make test`:
  - pytest: 678 passed, 0 skipped. That is 506 in `tests/` and 172 in `api/tests/` (review round 2, was 653).
  - The 95 Compose, image, proxy and Dex tests and the 5 PostgreSQL 17 testcontainers tests ran on local Docker. They did not skip. The container tests built the images with SQLAlchemy 2.1.9.
  - Vitest: 3 files, 36 tests passed (local Node 22.22.1). The build passed. The check printed "No eval or Function constructor in dist."
- [x] One-time run of `api/tests` with `SADeprecationWarning`, `SAPendingDeprecationWarning` and `SAWarning` as errors: 145 passed, 0 skipped, with PostgreSQL 17.
- [x] Without the `filterwarnings` setting (`-o filterwarnings=`), both cases of `test_sqlalchemy_deprecation_warnings_are_errors` fail.
- [x] Vitest and `vite build` in the pinned `node:22.23.5` image, on a copy of `web/`: 3 files, 36 tests passed. The build passed.
- [x] `make security`: Bandit reports no issues. pip-audit reports "No known vulnerabilities found". `npm audit --omit=dev --audit-level=high` reports 0 vulnerabilities.
- [x] `npm --prefix web audit` with the dev dependencies: 0 vulnerabilities.
- [x] `make precommit`: the `ruff` and `ruff-format` hooks pass.
- [x] `validate_pr.py` with this draft as the PR body: "PR validation passed.", exit status 0.
- Not checked: the live check against the development database. Hermes runs it after the job.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Added to `CHANGELOG.md` under `## Unreleased`.

## Open Risks
- The local development machine has Node 22.22.1, which is below the new floor. npm prints `EBADENGINE`, but installs, and Vitest passes. Upgrade the local Node to 22.22.2 or later.
- The shared `.venv` and `web/node_modules` of David's checkout need `make sync` after the merge, because SQLAlchemy and jsdom changed.
- A future SQLAlchemy patch release that deprecates an API in use fails the tests. This is intentional. The fix is a code change or a reviewed filter.
- No real database was used. The tests use PostgreSQL 17 in testcontainers.
- ARCHITECTURE.md 3.2 still names "SQLAlchemy 2.0", and 00-overview.md reference [40] links the 2.0 documentation. The spec lists these follow-ups.
