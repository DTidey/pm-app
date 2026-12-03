# Test Plan: dependency-lines

Path: `docs/test-plans/004-dependency-lines.md`

## What changed
- `sqlalchemy[asyncio]` is pinned to 2.1.9 (was 2.0.58). The supported SQLAlchemy line in the runtime pin test is "2.1".
- The pytest settings turn `SADeprecationWarning` and `SAPendingDeprecationWarning` into errors.
- `jsdom` is pinned to 31.0.1 (was 29.1.1). The agreed jsdom line is 31.
- `engines.node` is `^22.22.2` (was `^22.18.0`).
- Review round 2: `check_database_url` refuses `%` in the database name. SQLAlchemy 2.1 decodes such a name, and 2.0 did not.
- Review round 2: `README.md` names Node 22.22.2 or later within Node 22.
- The module docstring of `api/src/pm/db/engine.py`, `README.md`, `CHANGELOG.md` and the log.

## Acceptance tests (06)
- No acceptance test in 06 applies. This packet changes version pins only. The application behaviour does not change.

## Acceptance criteria coverage
- AC1:
  - `tests/test_repo_config.py::test_pyproject_tooling`: the pins are exact, agree with `uv.lock` and are on the agreed lines. SQLAlchemy is on line 2.1.
  - `tests/test_repo_config.py::test_adversarial_python_pin_drift_detected`: `sqlalchemy==2.1.9` (no `asyncio` extra) fails, together with the range, unknown, missing and major-jump cases.
  - `tests/test_repo_config.py::test_adversarial_sqlalchemy_off_line_pin_rejected`: 2.0.58, 2.0.99, 2.0.0 and 2.2.0 each fail with exactly "sqlalchemy: <version> is not on line 2.1". `uv.lock` agrees with the pin in each case, so only the line check fails.
  - `tests/test_repo_config.py::test_sqlalchemy_2_1_patch_bump_passes`: the next 2.1.x patch release in `pyproject.toml` and `uv.lock` passes.
  - `tests/test_repo_config.py::test_consistent_python_patch_bump_passes` still passes.
  - Manual check: a comparison of `uv.lock` before and after shows that only `sqlalchemy` changed.
- AC2:
  - `api/tests/test_sqlalchemy_line.py::test_greenlet_installed_for_asyncio_extension`: the installed SQLAlchemy is 2.1.x. Its metadata asks for greenlet only through the `asyncio` extra, and greenlet is installed.
  - `api/tests/test_database.py`: the PostgreSQL 17 testcontainers tests, including `test_alembic_upgrade_and_downgrade`.
  - `api/tests/test_engines.py`, `api/tests/test_log_redaction.py` and `api/tests/test_settings.py` pass without change.
  - Manual check: the review table in the spec.
- AC3:
  - `api/tests/test_sqlalchemy_line.py::test_sqlalchemy_deprecation_warnings_are_errors`: a `SADeprecationWarning` and a `SAPendingDeprecationWarning` each raise in a test.
  - `tests/test_repo_config.py::test_pyproject_tooling`: the `filterwarnings` setting has exactly the two entries.
  - The `make test` run passes with the setting.
- AC4:
  - `tests/test_repo_config.py::test_pyproject_tooling`: Alembic is 1.20.1 on line 1.
  - `api/tests/test_database.py::test_alembic_upgrade_and_downgrade` passes on SQLAlchemy 2.1.9.
- AC5:
  - `tests/test_web_config.py::test_web_dependencies_are_exact_and_agreed`: jsdom is an exact 31.x pin.
  - `tests/test_web_config.py::test_adversarial_dependency_drift_detected`: jsdom `29.1.1`, `30.0.0`, `32.0.0` and `^31.0.1` each fail.
  - `tests/test_web_config.py::test_package_lock_matches_package_json`: the lock agrees.
  - Manual check: a comparison of the lock packages before and after shows changes in the jsdom dependency tree only. The spec lists them.
- AC6:
  - `tests/test_web_config.py::test_web_dependencies_are_exact_and_agreed`: `engines.node` is `^22.22.2` in `package.json` and in the lock root.
  - `tests/test_web_config.py::test_engines_node_agrees_with_lock`: Node 22.22.2 and the `web/.nvmrc` release (22.23.5) satisfy the root range and every locked `engines.node` range.
  - `tests/test_dockerfile.py::test_versions_agree_with_pins`: the `Dockerfile` Node tag equals `web/.nvmrc`.
  - `tests/test_repo_config.py::test_ci_workflow_shape`: CI reads the Node release from `web/.nvmrc`.
- AC7:
  - `npm --prefix web test` (Vitest with jsdom 31.0.1), `npm --prefix web run build`, `tsc --noEmit` and ESLint in `make lint` and `make test`.
  - The same Vitest run inside the pinned `node:22.23.5` image, because the local Node (22.22.1) is below the jsdom 31 floor.
  - `tests/test_container_image.py` and `tests/test_proxy_image.py` build the images and run the packet 003 container checks.
- AC8:
  - `tests/test_web_config.py::test_readme_names_node_floor`: the README names the `engines.node` floor as "Node 22.22.2 or later within Node 22" and keeps the `web/.nvmrc` sentence.
  - Review of `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-03.md`.
- AC9:
  - `api/tests/test_settings.py::test_escaped_database_name_rejected`: `pm%2Dapp`, `pm%25app`, `pm%`, `%70m` and `pm%2Fother` are each refused, for `RuntimeSettings` and for `MigrationSettings`. The error names the variable. It holds no URL, password, host or database name.
  - `api/tests/test_settings.py::test_escaped_database_name_rejected_when_tls_disabled_for_tests`: the rule also applies with the test-only TLS setting.
  - `api/tests/test_settings.py::test_plain_database_name_passes`: `pm_app_dev` and `pm-app` pass. A password with `%40` and `%25`, and a password with `/` and `?`, pass.
  - `api/tests/test_engines.py`: `test_runtime_engine_passes_database_name_unchanged` and `test_migration_engine_passes_database_name_unchanged` capture the `dbname` that psycopg gets, offline. Both are `pm_app_dev`.

## Edge cases
- From spec:
  - A 2.1.x patch bump passes. A 2.2.0 pin fails, also with an agreeing lock.
  - A `%` in the database name is refused. A `%` escape in the password passes.
  - A 31.x pin passes. A 32.0.0 pin fails.
  - A pin back to SQLAlchemy 2.0 with an agreeing `uv.lock` fails.
  - A SQLAlchemy deprecation warning fails the test that triggers it.
- Additional adversarial cases:
  - `tests/test_web_config.py::test_adversarial_node_below_jsdom_floor_rejected`: Node 22.18.0 (the old floor) and 22.22.1 (the local Node) each get two problems. The root range `^22.22.2` rejects them, and the jsdom entry rejects them.
  - `tests/test_repo_config.py::test_adversarial_python_pin_drift_detected`: `sqlalchemy==2.1.9` without the `asyncio` extra fails. Without the extra, SQLAlchemy 2.1 does not install greenlet.
  - `tests/test_repo_config.py::test_adversarial_sqlalchemy_off_line_pin_rejected`: three 2.0.x versions and 2.2.0, with an agreeing lock, give only the line problem.
  - `api/tests/test_settings.py::test_adversarial_parsed_database_name_hides_escape`: the parsed name of `pm%2Dapp` is `pm-app`. A check on the parsed name therefore misses every escape.
  - `api/tests/test_engines.py::test_adversarial_sqlalchemy_decodes_escaped_database_name`: the dialect gives psycopg `pm-app` for `pm%2Dapp`. If SQLAlchemy changes the decoding rule again, this test fails.
  - Before the fix, `test_escaped_database_name_rejected` failed for all 10 cases, and the test-only TLS case failed for both classes.
  - `tests/test_web_config.py::test_adversarial_dependency_drift_detected`: a jsdom range `^31.0.1` fails, also on the agreed line.

## Notes
- Flaky risks: the container tests build four images. The first run after the lock change rebuilds the Python dependency layer.
- Determinism considerations:
  - The engines test uses the Node versions from the lock root and `web/.nvmrc`, not the local Node release.
  - The tests use testcontainers only. They never connect to a real database.
