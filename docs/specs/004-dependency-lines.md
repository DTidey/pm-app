# Move SQLAlchemy to the 2.1 line and jsdom to the 31 line

**Spec file:** `docs/specs/004-dependency-lines.md`  
**Spec slug:** dependency-lines  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-03

## Problem statement
- Problem: Dependabot opened two PRs that move an agreed library to a new version line:
  - PR #8: `sqlalchemy[asyncio]` 2.0.58 to 2.1.9
  - PR #7: `jsdom` 29.1.1 to 31.0.1 (development only).
- Both PRs fail CI on purpose. The version-line tests refuse a new line without a spec change (DEC-11, packet 002).
- David decided on 2026-12-03 to adopt both lines.
- Goal: move both libraries to the new line on purpose, with a review of the changes, and keep the line tests.
- Affected area:
  - `pyproject.toml` and `uv.lock`
  - `web/package.json` and `web/package-lock.json` (the jsdom pin and `engines.node`)
  - `tests/test_repo_config.py`, `tests/test_web_config.py` and a new `api/tests/test_sqlalchemy_line.py`
  - the pytest settings in `pyproject.toml`
  - `api/src/pm/config.py` (`check_database_url`, review round 2) and `api/tests/test_settings.py`, `api/tests/test_engines.py`
  - the module docstring of `api/src/pm/db/engine.py`, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-03.md`.
- Expected outcome:
  - The runtime uses SQLAlchemy 2.1.9. The application behaviour does not change, with one exception.
  - Exception: the settings refuse a database URL with `%` in the database name. SQLAlchemy 2.1 decodes such a name, and 2.0 did not (refer to "SQLAlchemy 2.1 review").
  - Vitest uses jsdom 31.0.1. The lowest supported Node release is 22.22.2.
  - After the merge, Dependabot closes PR #7 and PR #8 as superseded.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C (by DEC-31.1) | docs/requirements/07-decision-register.md | Part: selects the new supported version lines for SQLAlchemy and jsdom. "Pinned versions" lists each pin with its reason |
| ARCHITECTURE.md 3.2 | P | docs/ARCHITECTURE.md | SQLAlchemy stays the ORM. The line moves from 2.0 to 2.1. "Follow-ups" lists the text change |

No acceptance test in 06 applies. This packet changes no confirmed (C) requirement. Section 3 of ARCHITECTURE.md names the library set as proposed (P), and section 18 row 3 names "SQLAlchemy 2".

## Scope
In scope:
- Pin `sqlalchemy[asyncio]` to 2.1.9, the newest 2.1 release. `uv lock --upgrade-package sqlalchemy` updates `uv.lock`.
- Change the SQLAlchemy line in `RUNTIME_LIBRARIES` from "2.0" to "2.1". Add tests: a 2.0.x pin fails and a 2.1.x patch bump passes.
- Review every SQLAlchemy API that the code uses against "What's New in SQLAlchemy 2.1" and the 2.1 changelog. "SQLAlchemy 2.1 review" records the result.
- Turn SQLAlchemy deprecation warnings into errors in the pytest settings.
- Confirm that Alembic 1.20.1 supports SQLAlchemy 2.1.
- Pin `jsdom` to 31.0.1, the newest 31 release. `npm install --save-exact jsdom@31.0.1` updates `web/package-lock.json`.
- Raise `engines.node` to `^22.22.2`, the lowest Node 22 release that jsdom 31 accepts.
- Check that `web/.nvmrc`, the CI Node and the Node stage of the `Dockerfile` satisfy the new minimum.
- Change the jsdom line from 29 to 31. Add tests: 29.x, 30.x and 32.x pins fail.
- A settings check that refuses `%` in the database name of `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL` (review round 2).
- `README.md` names Node 22.22.2 as the lowest Node 22 release (review round 2).
- `README.md`, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- Other version changes. TypeScript stays at 6.0.3 (David's decision, packet 003). Alembic stays at 1.20.1.
- Changes to application behaviour, other than the database name check.
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. "Follow-ups" lists the document changes that this packet makes necessary.
- PR #7 and PR #8. Dependabot closes them after the merge.

## Assumptions
- `web/.nvmrc` and the `Dockerfile` already use Node 22.23.5. This release satisfies `^22.22.2`, so neither pin changes.
- The local development machine has Node 22.22.1. This release is below the new minimum. npm prints an `EBADENGINE` warning, but it does not refuse to install. "Open risks" in the PR draft records this.

## Proposed behavior / API
### Public interface
- The API, the probes and the web page behave as before.
- `pm.config.check_database_url`: it refuses a URL with `%` in the database name. The rule applies to `RuntimeSettings` and `MigrationSettings`. It also applies with the test-only TLS setting.
- The check reads the database name as written in the URL. SQLAlchemy 2.1 decodes the escapes before the parsed URL shows the name, so the parsed name cannot show them.
- `api/src/pm/db/engine.py`: only the module docstring changes ("SQLAlchemy 2.1").
- Pytest settings in `pyproject.toml`: `filterwarnings` turns `sqlalchemy.exc.SADeprecationWarning` and `sqlalchemy.exc.SAPendingDeprecationWarning` into errors. The settings apply to `tests/` and `api/tests/`, because the repository has one pytest configuration.

### Inputs / outputs
- Inputs: none new.
- Outputs: none new.
- Error handling:
  - A SQLAlchemy deprecation warning in a test now fails that test.
  - A `%` in the database name stops start-up with "<variable> must not contain % in the database name". The message names the variable. It never repeats the URL, the password or the database name.

### Pinned versions (DEC-11)

| Component | Pin | Reason |
|---|---|---|
| `sqlalchemy[asyncio]` | 2.1.9 (was 2.0.58) | David's decision 2026-12-03: adopt the SQLAlchemy 2.1 line. 2.1.9 is the newest 2.1 release |
| `greenlet` (lock only) | 3.5.6 (no change) | SQLAlchemy 2.1 installs greenlet only through the `asyncio` extra. The lock now has it under that extra, with no platform marker |
| `alembic` | 1.20.1 (no change) | It requires `SQLAlchemy>=2.0` with no upper limit. Its changelog has SQLAlchemy 2.1 fixes since 1.18.0 |
| `jsdom` (development only) | 31.0.1 (was 29.1.1) | David's decision 2026-12-03: adopt the jsdom 31 line (requires Node 22.22.2 or later). 31.0.1 is the newest 31 release |
| `engines.node` | `^22.22.2` (was `^22.18.0`) | jsdom 31 requires Node `^22.22.2 \|\| ^24.15.0 \|\| >=26.0.0` |
| Node in `web/.nvmrc`, CI and the `Dockerfile` | 22.23.5 (no change) | It satisfies `^22.22.2` |

The jsdom lock changes are all in the jsdom dependency tree:
- Updated:
  - `data-urls` 7.0.0 to 8.0.0
  - `html-encoding-sniffer` 6.0.0 to 7.0.0
  - `tr46` 6.0.0 to 7.0.0
  - `undici` 7.30.3 to 8.14.0
  - `w3c-xmlserializer` 5.0.0 to 6.0.0
  - `whatwg-url` 16.0.1 to 17.3.0.
- Added: `bcp-47` 2.1.2, `bcp-47-match` 2.0.3, `is-alphabetical` 2.0.1, `is-alphanumerical` 2.0.1, `is-decimal` 2.0.1, `parse5-parser-stream` 8.1.1.
- Removed: `@asamuzakjp/css-color`, `@asamuzakjp/dom-selector`, `@asamuzakjp/generational-cache`, `@asamuzakjp/nwsapi`, `@bramus/specificity`, the six `@csstools/*` packages, `bidi-js`, `css-tree`, `mdn-data`, `require-from-string` and `symbol-tree`.

The only `uv.lock` change is `sqlalchemy` 2.0.58 to 2.1.9, with its dependency on `greenlet` moved under the `asyncio` extra.

### SQLAlchemy 2.1 review
Sources: "What's New in SQLAlchemy 2.1" (`doc/build/changelog/migration_21.rst`) and the 2.1 changelog (`changelog_21.rst`) in the 2.1.9 source distribution. The SHA-256 of the source distribution matches `uv.lock`.

| API that the code uses | Change in 2.1 | Result |
|---|---|---|
| `[asyncio]` extra and greenlet | greenlet installs only through the `[asyncio]` extra (ticket 10197). `sqlalchemy.ext.asyncio` imports greenlet when it is first imported (ticket 10296) | No change. The pin keeps the extra. A new test checks that greenlet is installed |
| Python version | Python 3.11 or later | No change. The project uses Python 3.14 |
| `create_async_engine(url, pool_pre_ping=True, connect_args=...)` | No change found | No change |
| `create_async_engine(..., poolclass=pool.NullPool, ...)` in the Alembic environment | No change found. The only `poolclass` deprecation is for SQLite | No change |
| `AsyncEngine.connect`, `AsyncConnection.execute`, `run_sync`, `commit`, `AsyncEngine.dispose` | Cancellation fixes only (2.1.2, 2.1.6, 2.1.7) | No change |
| `text()`, `Connection.exec_driver_sql`, `create_engine`, `Engine.begin` | New optional execution option `driver_column_names` only | No change |
| `make_url` and `URL` | The database part is now URL-escaped and URL-unescaped (ticket 11234). A URL that ends in `/pm%2Dapp` selected the database `pm%2Dapp` on 2.0. On 2.1 it selects `pm-app`. New optional `keep_blank_values`. A repeated query key still gives a tuple | Behaviour change. The runtime engine and the Alembic engine get the URL as a string, so both see the change. `check_database_url` now refuses `%` in the database name (review round 2). New tests capture the database name that psycopg gets from each engine |
| `postgresql+psycopg` dialect | psycopg 3 is now the default PostgreSQL driver for `postgresql://` | No change. The settings require `postgresql+psycopg` |
| `sqlalchemy.exc.SQLAlchemyError` | No change found | No change |
| Logger names `sqlalchemy` and `sqlalchemy.pool.impl.AsyncAdaptedQueuePool` | No change. The async engine still uses `sqlalchemy.pool.impl.AsyncAdaptedQueuePool` | No change. The redaction tests pass |
| Alembic environment (`context.configure`, `run_sync`) | Alembic 1.20.1 has SQLAlchemy 2.1 fixes. No change in the API that the environment uses | No change. The upgrade and downgrade test passes |

Result: one code change is necessary, the database name check (review round 2). No other API that the code uses changed. The API test suite passes on SQLAlchemy 2.1.9 with `SADeprecationWarning`, `SAPendingDeprecationWarning` and `SAWarning` as errors.

## Acceptance criteria
- AC1: `pyproject.toml` pins `sqlalchemy[asyncio]` to an exact 2.1.x release (2.1.9), and `uv.lock` agrees. The supported SQLAlchemy line in `RUNTIME_LIBRARIES` is "2.1". A 2.0.x or 2.2.0 pin fails with exactly the line error, also when `uv.lock` agrees. A 2.1.x patch bump in both files passes. A pin without the `asyncio` extra fails. `sqlalchemy` is the only package that changes in `uv.lock`.
- AC2: The spec records the SQLAlchemy 2.1 review of every API that the code uses. greenlet is installed through the `asyncio` extra. The API tests pass on SQLAlchemy 2.1.9, including the PostgreSQL 17 testcontainers tests and the Alembic upgrade and downgrade test.
- AC3: The pytest settings turn `sqlalchemy.exc.SADeprecationWarning` and `sqlalchemy.exc.SAPendingDeprecationWarning` into errors. A test shows that each warning class fails a test. The full test suite passes with these settings.
- AC4: Alembic stays at 1.20.1, because it supports SQLAlchemy 2.1. The Alembic line test does not change.
- AC5: `web/package.json` pins `jsdom` to an exact 31.x release (31.0.1), and `web/package-lock.json` agrees. The agreed jsdom line is 31. The tests refuse a 29.x, 30.x or 32.x pin and a range. All other lock changes are in the jsdom dependency tree.
- AC6: `engines.node` is `^22.22.2` in `web/package.json` and in `web/package-lock.json`. `web/.nvmrc`, the CI Node (from `web/.nvmrc`) and the `Dockerfile` Node tag satisfy it. Node 22.22.2 and the `web/.nvmrc` release satisfy every locked `engines.node` range. The check refuses Node 22.18.0 and 22.22.1.
- AC7: Vitest, `tsc --noEmit`, ESLint and `vite build` pass with jsdom 31.0.1. The image builds, and the packet 003 container tests pass.
- AC8: `README.md` names SQLAlchemy 2.1, and Node 22.22.2 or later within Node 22. A test ties the README Node release to the `engines.node` floor. `CHANGELOG.md` and `log/changelog-2026-12-03.md` record the packet.
- AC9: `check_database_url` refuses a `PM_DATABASE_URL` or `PM_MIGRATION_DATABASE_URL` with `%` in the database name, also with the test-only TLS setting. The error names the variable and holds no URL, password or database name. A plain name such as `pm_app_dev` passes, and a `%` escape in the password still passes. Offline tests show that the runtime engine and the Alembic engine give psycopg the database name from the URL unchanged.

## Security considerations
- Auth/authz impact: none.
- Input handling or injection risk:
  - SQLAlchemy 2.1 decodes `%` escapes in the database name. Without a check, an unchanged URL selects another database after the upgrade.
  - The check fails closed. It refuses `%` in the database name of both URLs, so no URL selects a database that differs between the 2.0 and 2.1 lines.
  - The check reads the name as written. The check does not read escapes in the user name and the password.
- Secrets or credential handling: none. No settings change.
- Data exposure or privacy impact: none. The redaction filter still matches the SQLAlchemy logger names. Its tests pass.
- File system access impact: none.
- Network or external service impact: none. The tests use testcontainers only.
- Dependency or supply-chain impact:
  - SQLAlchemy 2.1.9 replaces 2.0.58 in the runtime image.
  - jsdom 31.0.1 and its new dependencies replace jsdom 29.1.1 in the development dependencies only. They are not in the web bundle or in the image.
  - `make security` (Bandit, pip-audit and `npm audit --omit=dev`) passes.
- Security notes for reviewers/testers:
  - Check that the lock changes are only the packages that "Pinned versions" lists.
  - Check that the database name error holds no URL text.
  - Check that `_raw_database` escapes `%` before it calls `make_url`. The escape `%25` holds no URL delimiter, so the URL splits at the same places.

## Edge cases
- A Dependabot 2.1.x patch PR for SQLAlchemy passes. A 2.2.0 PR fails, also when `uv.lock` agrees.
- A database name with `%`, for example `pm%2Dapp`, `pm%25app`, `pm%` or `%70m`, is refused for both settings classes.
- A password with `%` escapes, for example `s3cret%40pass%25`, passes. A password with `/` and `?` passes.
- A Dependabot 31.x minor or patch PR for jsdom passes. A 32.0.0 PR fails.
- A pin back to SQLAlchemy 2.0, with an agreeing `uv.lock`, fails.
- A developer machine with Node below 22.22.2 gets an npm `EBADENGINE` warning. The engines test does not use the local Node release.
- A SQLAlchemy deprecation warning in a future release fails the test that triggers it.

## Test guidance
- AC1 -> `tests/test_repo_config.py`: `test_pyproject_tooling`, `test_adversarial_python_pin_drift_detected`, `test_adversarial_sqlalchemy_off_line_pin_rejected`, `test_sqlalchemy_2_1_patch_bump_passes`
- AC2 -> `api/tests/test_sqlalchemy_line.py::test_greenlet_installed_for_asyncio_extension`, `api/tests/test_database.py`, `api/tests/test_engines.py`, `api/tests/test_log_redaction.py`, `api/tests/test_settings.py`
- AC3 -> `api/tests/test_sqlalchemy_line.py::test_sqlalchemy_deprecation_warnings_are_errors`, `tests/test_repo_config.py::test_pyproject_tooling`, the `make test` run
- AC4 -> `tests/test_repo_config.py::test_pyproject_tooling`, `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`
- AC5 -> `tests/test_web_config.py`: `test_web_dependencies_are_exact_and_agreed`, `test_adversarial_dependency_drift_detected`, `test_package_lock_matches_package_json`
- AC6 -> `tests/test_web_config.py`: `test_web_dependencies_are_exact_and_agreed`, `test_engines_node_agrees_with_lock`, `test_adversarial_node_below_jsdom_floor_rejected`. `tests/test_dockerfile.py::test_versions_agree_with_pins`. `tests/test_repo_config.py::test_ci_workflow_shape`
- AC7 -> the `make lint` and `make test` runs, `tests/test_container_image.py`, `tests/test_proxy_image.py`
- AC8 -> `tests/test_web_config.py::test_readme_names_node_floor`, review of the documents
- AC9 -> `api/tests/test_settings.py`: `test_escaped_database_name_rejected`, `test_escaped_database_name_rejected_when_tls_disabled_for_tests`, `test_plain_database_name_passes`, `test_adversarial_parsed_database_name_hides_escape`. `api/tests/test_engines.py`: `test_runtime_engine_passes_database_name_unchanged`, `test_migration_engine_passes_database_name_unchanged`, `test_adversarial_sqlalchemy_decodes_escaped_database_name`

## Follow-ups
These document changes need a separate packet, because this packet must not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`:
- ARCHITECTURE.md 3.2: the ORM row names "SQLAlchemy 2.0". Change it to "SQLAlchemy 2.1".
- 00-overview.md reference [40] links the SQLAlchemy 2.0 documentation (`https://docs.sqlalchemy.org/en/20/`). Change it to the 2.1 documentation.
- ARCHITECTURE.md 3.3 names no jsdom or Node version. No change is necessary there.
Other follow-ups:
- Upgrade the local development Node to 22.22.2 or later. The local machine has 22.22.1.

## Decision log
- 2026-12-03 (David's decision): adopt the SQLAlchemy 2.1 line. This completes the packet 002 follow-up "decide when to move from SQLAlchemy 2.0 to 2.1".
- 2026-12-03 (David's decision): adopt the jsdom 31 line. It requires Node 22.22.2 or later, so `engines.node` is `^22.22.2`.
- 2026-12-03: the deprecation filter is in the one pytest configuration, so it also applies to `tests/`. These tests do not use SQLAlchemy, so the filter has no effect there.
- 2026-12-03: the filter does not include `SAWarning`. `SAWarning` is not a deprecation warning. The one-time run with `SAWarning` as an error passed.
- 2026-12-03 (review round 2): refuse `%` in the database name instead of keeping the 2.0 meaning. Refer to "Review round 2" in the log for the options.
- 2026-12-03 (review round 2): the 2.2.0 mutation case now sets the pin and `uv.lock` to 2.2.0. Only the line check can then fail.
