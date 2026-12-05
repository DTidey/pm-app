# Test Plan: compose-db-ca

Path: `docs/test-plans/011-compose-db-ca.md`

## What changed
- `deploy/compose/compose.yaml`: the required variable `PM_DATABASE_CA_FILE`, and one read-only bind mount of that file at the same path into `api`, `api-dev`, `migrate` and `operator`.
- `README.md`: the database root certificate step, the full prerequisites (`make`, mkcert, `libnss3-tools`) and "Browser on another computer".
- Tests: `tests/test_compose_config.py`, `tests/test_workflow_docs.py`, the new `tests/test_database_ca.py`, and a helper in `tests/container_support.py`.

## Acceptance tests (06)
- AT-40 (P), in part. `tests/test_workflow_docs.py::test_readme_database_ca_and_remote_browser` checks that the README gives the full prerequisites and the database certificate step.
- GATE-I2.P item 3 is a manual sign-in. `tests/test_database_ca.py` repeats its failed step 6 (`run --rm migrate`) against a test container. The next manual sign-in records the result.
- No other acceptance test in 06 applies.

## Acceptance criteria coverage
- AC1: `tests/test_compose_config.py`:
  - `test_database_ca_mount` (each profile, and no profile): one mount on each database service, with source and target equal to the absolute path, `read_only: true` and `create_host_path: false`. No mount on another service.
  - `test_database_ca_services_are_exact`: the services with the mount are exactly `api`, `api-dev`, `migrate` and `operator`.
  - `test_adversarial_ca_mount_change_detected` and `test_adversarial_changed_model_detected` (refer to "Additional adversarial cases").
- AC2: `tests/test_compose_config.py::test_missing_ca_file_fails`: unset and empty, for each profile and for no profile (10 cases). The message names the variable and `~/.config/pm-app/dev.env`.
- AC3: `tests/test_compose_config.py`:
  - `test_compose_file_keeps_tls_settings_in_the_urls`: no `sslmode`, `sslrootcert` or `PG*` name outside the comments. The two references to `PM_DATABASE_CA_FILE` use `:?`, so no default. Every service gets the URLs unchanged.
  - `test_adversarial_url_passes_unchanged`.
- AC4: `tests/test_database_ca.py` (Docker, the packet 003 gate):
  - `test_migrate_connects_with_verify_full`: the real `docker compose run --rm migrate` applies the migrations. The CA file has mode 644 in a folder with mode 700. `alembic_version` has a row afterwards.
  - `test_migrate_fails_without_the_mount`: the same URL in the image without the mount fails with "root certificate file". This is the failure of the 2026-12-05 sign-in.
  - The adversarial cases below.
  - Every case checks that the output does not show the password.
- AC5: `tests/test_workflow_docs.py::test_readme_database_ca_and_remote_browser`. The earlier README tests still pass (`test_readme_local_stack`, `test_readme_sign_in_and_operator_commands`).
- AC6: review of the spec, this test plan, the PR draft, `CHANGELOG.md` and the log. `.github/scripts/validate_pr.py` on the PR draft.

## Edge cases
- From spec:
  - Unset and empty variable: `test_missing_ca_file_fails`.
  - Relative path and `~` path: `test_adversarial_relative_ca_file_detected`.
  - Missing path, directory, mode 600 and another CA: `tests/test_database_ca.py`.
  - A future database service without the mount: the mutation `database_service_without_ca`.
- Additional adversarial cases:
  - `tests/test_compose_config.py::test_adversarial_ca_mount_change_detected` changes the model in 11 ways. Each change fails the CA check itself:
    - the mount dropped from `migrate` or from `api-dev`
    - the mount added to `dex`, `proxy-dev` or `web-dev`
    - a new service with a database URL and no mount
    - `read_only` removed, `read_only: false`, `create_host_path: true`
    - another target, for example `/etc/pm-app/db-ca.crt`
    - the mount twice on one service.
  - `test_adversarial_changed_model_detected` runs the same 11 changes against all checks.
  - `tests/test_database_ca.py::test_adversarial_other_ca_refused`: a CA that did not sign the server certificate gives "certificate verify failed". `verify-full` verifies the chain.
  - `tests/test_database_ca.py::test_adversarial_missing_path_not_created`: a missing path stops the run with "bind source path does not exist". The folder does not exist afterwards.
  - `tests/test_database_ca.py::test_adversarial_directory_refused`: a directory as the CA file fails.
  - `tests/test_database_ca.py::test_adversarial_unreadable_file_refused`: a file with mode 600 gives "could not read root certificate file". This is why the README asks for mode 644. The test skips when the test user is root or UID 10001.
  - `tests/test_compose_config.py::test_adversarial_url_passes_unchanged`: a URL with `sslmode=disable` in the env file reaches `api` unchanged. Compose adds nothing. The API settings refuse it (packet 002).
  - `tests/test_compose_config.py::test_adversarial_shell_variables_ignored`: an exported `PM_DATABASE_CA_FILE` in the shell does not change any profile.

## Notes
- Flaky risks:
  - `tests/test_database_ca.py` uses the `images` fixture. The first run builds the images.
  - The Compose network takes a random `/24` in `172.28.0.0/16`. On an overlap, the fixture tries the next one, up to 20 times.
  - The fixture waits at most 90 seconds for PostgreSQL.
  - The tests need `openssl` 3.0 or later for `openssl req -x509 -CA`.
- Determinism considerations:
  - The Compose project, the PostgreSQL container, the image tag and the env files have unique names. The fixture removes the container, runs `docker compose down --volumes --remove-orphans`, and removes the network and the image tag, also after a failure.
  - The `docker compose` child processes get a clean environment (`compose_environment`).
  - The PostgreSQL container is a throwaway test container. No test connects to a shared database.
  - The throwaway CA and the server key live in the pytest temporary folder, and are valid for one day.
