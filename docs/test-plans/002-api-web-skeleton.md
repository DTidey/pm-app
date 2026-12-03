# Test Plan: api-web-skeleton

Path: `docs/test-plans/002-api-web-skeleton.md`

## What changed
- `api/`: the `pm` package with settings, the async engine, `/healthz`, `/readyz`, the Uvicorn entry point and an empty Alembic baseline.
- `web/`: Vite, React 19 and TypeScript strict, one placeholder page and the `eval` check script.
- The make targets, CI, CodeQL, Dependabot and the Dependabot allowlist cover both parts.
- `.gitignore`, `.env.example`, `README.md`, `CLAUDE.md`, `AGENTS.md`, `CHANGELOG.md` and the log.

## Acceptance tests (06)
- Acceptance tests: AT-40 (P), in part. `tests/test_workflow_docs.py::test_readme_development_workflow` and `test_readme_names_database_variables` check that the README names the check commands and the start commands. The `make` runs in the PR draft show that the commands work. Dex, Compose and the fixtures of AT-40 arrive with later packets. No other acceptance test in 06 applies.

## Acceptance criteria coverage
- AC1: `api/tests/test_settings.py`:
  - `test_runtime_settings_reads_environment` (three TLS modes)
  - `test_runtime_settings_requires_url`, `test_runtime_settings_rejects_empty_url`
  - `test_runtime_settings_rejects_other_schemes` (five schemes)
  - `test_runtime_settings_requires_tls_by_default` (no `sslmode`, `disable`, `allow`, `prefer`)
  - `test_environment_defaults_to_production`, `test_unknown_environment_rejected`
  - `test_tls_disabled_setting_works_in_test_environment`, `test_tls_disabled_setting_refused_outside_tests`
  - `test_adversarial_ambiguous_sslmode_rejected`, `test_adversarial_errors_hide_password`, `test_adversarial_dotenv_file_ignored`
  - `test_adversarial_malformed_url_hides_credentials` and `test_adversarial_any_parser_error_is_replaced`, for `RuntimeSettings` and `MigrationSettings`
  - `test_adversarial_tls_lowering_query_keys_refused`, `test_adversarial_socket_host_refused` and `test_allowed_query_keys_and_hosts_pass`, for both classes
  - `test_adversarial_sslmode_only_check_misses_case`, `test_tls_disabled_setting_lifts_query_and_host_rules`
  - `api/tests/test_app.py::test_create_app_without_url_fails`.
- AC2: `api/tests/test_settings.py`:
  - `test_runtime_settings_has_no_migration_field`, `test_runtime_ignores_migration_url`
  - `test_migration_settings_reads_migration_url`, `test_migration_settings_ignore_runtime_url`
  - `test_only_alembic_env_uses_migration_settings`, `test_adversarial_scan_finds_new_reader`.
  - `test_only_config_names_migration_url_in_app_source`, `test_adversarial_text_search_finds_direct_reader`.
- AC3: `api/tests/test_app.py`: `test_create_app_uses_async_psycopg_engine`, `test_create_app_reads_settings_from_environment`, `test_main_module_runs_uvicorn_factory`. `tests/test_repo_config.py`: `test_pyproject_tooling`, `test_adversarial_python_pin_drift_detected`, `test_adversarial_python_lock_mismatch_detected`, `test_consistent_python_patch_bump_passes`, `test_adversarial_no_httpx_locked`. The start-up smoke run in the PR draft.
  - `api/tests/test_engines.py`: `test_runtime_engine_disables_gssapi_encryption`, `test_migration_engine_disables_gssapi_encryption`, `test_adversarial_engine_without_key_gets_environment_value`, `test_runtime_engine_leaves_gssencmode_when_tls_disabled_for_tests`, `test_migration_engine_leaves_gssencmode_when_tls_disabled_for_tests`.
- AC4: `api/tests/test_app.py::test_healthz_without_database` (an engine stand-in fails on any database call). `api/tests/test_database.py::test_healthz_with_database`.
- AC5:
  - `api/tests/test_database.py::test_readyz_ready_over_tls`: status 200, the `pm_runtime` role, `pg_stat_ssl.ssl` is true.
  - `api/tests/test_app.py`: `test_readyz_unavailable_connection_refused`, `test_readyz_unavailable_unknown_host`, `test_readyz_unavailable_on_timeout`, `test_readyz_log_has_no_connection_details`, `test_readyz_does_not_hide_programming_errors`.
  - `api/tests/test_log_redaction.py`: `test_failed_readiness_check_logs_no_connection_details`, `test_driver_records_redacted_during_check`, `test_records_outside_scope_unchanged`, `test_scope_ends_after_error`, `test_loop_debug_mode_logs_no_connection_details`, `test_asyncio_resolver_records_redacted`, `test_other_asyncio_records_unchanged`.
- AC6: `api/tests/test_database.py`: `test_alembic_upgrade_and_downgrade`, `test_alembic_ignores_runtime_url`, `test_runtime_role_cannot_create_tables`. `api/tests/test_settings.py::test_alembic_ini_has_no_url`.
- AC7: `api/tests/test_docker_gate.py`: `test_docker_decision`, `test_require_docker_skips_outside_ci`, `test_require_docker_fails_in_ci`, `test_adversarial_any_ci_value_fails`, `test_adversarial_lowercase_ci_is_not_ci`, `test_adversarial_unreachable_docker_host`. The two manual runs with a missing Docker socket in the PR draft.
- AC8: `tests/test_repo_config.py`: `test_makefile_targets`, `test_pyproject_tooling` (mypy strict on `api/src` and `api/tests`). The `make lint` run.
  - ESLint is the check for our own source code. `tests/test_web_config.py`: `test_eslint_rules_are_errors`, `test_adversarial_eslint_rule_mutation_detected`.
  - `web/scripts/eslint-config.test.mjs` (Vitest, 6 tests): the fixture with `eval` fails lint, the normal run ignores the fixture, and four source snippets fail.
- AC9: `web/src/App.test.tsx` (Vitest). `tests/test_web_config.py`: `test_web_dependencies_are_exact_and_agreed`, `test_adversarial_dependency_drift_detected`, `test_package_lock_matches_package_json`, `test_adversarial_lock_mismatch_detected`, `test_consistent_patch_bump_passes`, `test_node_version_and_scripts`, `test_tsconfig_is_strict`, `test_index_html_has_no_inline_script`.
- AC10: `web/scripts/check-no-eval.test.mjs` (Vitest, 29 tests). The bundle check is an interim best-effort check of the built bundle, until the Playwright CSP test (CSP-01, a later packet). `tests/test_repo_config.py`: `test_makefile_targets`, `test_adversarial_eval_check_follows_build`. The `make test` run.
- AC11: `tests/test_repo_config.py::test_makefile_targets` (exact recipe of every target). The runs of `make sync`, `make lint`, `make test`, `make security` and `make precommit`.
- AC12: `tests/test_repo_config.py`: `test_ci_workflow_shape`, `test_ci_pull_request_types_include_edited`, `test_adversarial_ci_default_pull_request_types_miss_edited`.
- AC13: `tests/test_repo_config.py`: `test_codeql_workflow_shape`, `test_codeql_job_name_is_language_only`.
- AC14:
  - `tests/test_dependabot_filter.py`: `test_allowlist_is_exact`, `test_filter_eligible`, `test_filter_not_eligible`, `test_filter_matches_validate_pr`, `test_adversarial_widened_filter_detected`, `test_adversarial_extra_allowed_path_breaks_exact_set`
  - `tests/test_validate_pr.py::test_dependabot_allowed_root_files_are_exact`
  - `tests/test_repo_config.py::test_dependabot_config`.
- AC15: `tests/test_web_config.py`: `test_gitignore_entries`, `test_env_example_has_placeholders_only`, `test_adversarial_no_env_file_tracked`.
- AC16: `tests/test_workflow_docs.py`: `test_claude_md`, `test_agents_github_enforcement`, `test_readme_development_workflow`, `test_readme_names_database_variables`. Review of `CHANGELOG.md` and `log/changelog-2026-12-03.md`.

## Edge cases
- From spec:
  - Missing, empty and wrong-scheme URLs fail at start-up.
  - A URL without TLS fails. A repeated `sslmode` fails.
  - The test-only TLS setting fails in production and development.
  - Only the migration URL set: the API does not start.
  - An unknown host and a refused port give 503 with the fixed body.
  - Docker missing with `CI` set to `true`, an empty string or `false`: the tests fail.
  - An `eval(`, `new Function(` or `Function(` call, an empty `dist/` and a missing `dist/` fail the check.
  - The check also fails for `(0,eval)(`, `eval?.(`, `Function?.(`, `eval.call(`, `Function.apply(` and a comment or newline before the parenthesis.
  - Names that only contain the text pass, for example `evaluate(`, `myFunction(`, `isFunction(` and `Functional(`.
  - A Dependabot PR with `web/package.json` and a source file, or another `web/` file, is not eligible.
- Additional adversarial cases:
  - `sslmode=REQUIRE` (upper case) is not accepted as TLS.
  - A `.env` file in the working directory has no effect.
  - The validation error and the settings repr never show the password or the host.
  - A new module that reads `PM_MIGRATION_DATABASE_URL` is found by the source scan.
  - Alembic with only the runtime URL fails. It never falls back.
  - The runtime role cannot create a table in `public`.
  - A hanging connection gives 503 after the time-out. A programming error is not reported as "unavailable".
  - The readiness log line holds the exception class only.
  - A lowercase `ci` variable is not `CI`. An unreachable Docker socket counts as "not available".
  - The version checks read the pins from `package.json`, `package-lock.json`, `pyproject.toml` and `uv.lock`. They hold no fixed patch versions.
  - The tests detect each of these npm changes:
    - a range, a tag or a URL instead of an exact version
    - a routing library, a state library or Tailwind CSS
    - a missing library and a major jump.
  - The tests detect each of these Python changes: a range, `httpx`, a missing library, wrong extras, SQLAlchemy 2.1 and a major jump.
  - The tests detect a lock file that disagrees with its manifest, for npm and for Python.
  - A patch bump applied to the manifest and the lock file together passes, for npm and for Python.
  - The settings refuse `requiressl` (any value, before or after `sslmode`), `service`, `host`, `hostaddr`, `sslnegotiation`, `gssencmode` and `options`.
  - The settings refuse an empty host and a socket path as the host. libpq uses no TLS on a Unix socket.
  - A mutation test shows that a check of `sslmode` only accepts each of these URLs.
  - Both engines pass `gssencmode=disable` to libpq when TLS is required. libpq reports `disable` also with `PGGSSENCMODE=prefer` in the environment.
  - A mutation test shows that an engine without the key gets `prefer` from the environment.
  - No log record of a failed check holds the host, the user, the database, the password or the URL. This includes psycopg DEBUG records.
  - Without the log-record hook, the main log test fails on a real psycopg record with the host. We ran this check by hand.
  - The hook leaves driver records outside the check and other loggers inside the check unchanged.
  - The text search finds a direct read of `PM_MIGRATION_DATABASE_URL` in any case, in an f-string or in a comment.
  - The `eval` check finds a line comment before the call and extra parentheses around the indirect form, for example `((0,eval))(`.
  - A text pattern check cannot find every form of dynamic evaluation. The CSP header (CSP-01) is the real control.
  - With event-loop debug mode on, no log record of a failed check holds the host, the user, the database, the password or the URL.
  - Without the fix, that test failed on the asyncio record "Get address info <host>:'5432' ...".
  - Both asyncio resolver templates lose their text. Other asyncio records keep their text, inside and outside the check.
  - ESLint detects a removed rule, and a rule set to `warn`, `off` or `1`.
  - `no-implied-eval` found nothing until the config declared `setTimeout` and the other globals. A Vitest case now covers it.
  - A password with an unencoded `@` and `:`, a non-numeric port and an empty port give the fixed message. The error holds no password fragment and no host.
  - Any exception from the URL parser gives the fixed message, not only `ArgumentError`. The error has no `__cause__` and no `__context__`.
  - An inline `eval` in `index.html` fails the check. The check runs directly after the build.
  - Dependabot filter mutations: an extra web source path and a `web/` prefix rule each fail a file-list case.
  - No `.env` file is tracked by git.

## Notes
- Flaky risks:
  - The database tests pull `postgres:17` and start a container. The first run needs the network and takes longer.
  - `test_readyz_unavailable_unknown_host` depends on the resolver. It fails fast or after the 5-second time-out. Both give 503.
- Determinism considerations:
  - The database tests use one session-scoped container. Each test creates and disposes its own engine.
  - An autouse fixture removes all `PM_` variables before each API test, so the shell of the developer has no effect.
  - pip-audit and `npm audit` use the network and changing vulnerability databases.
