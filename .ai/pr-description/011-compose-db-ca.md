## Summary
- Fixes the three gaps of the 2026-12-05 clean-checkout sign-in at `63c0353` (`docs/reviews/gate-i2-evidence.md`, section 6).
- Compose requires `PM_DATABASE_CA_FILE`, the absolute host path of the database root certificate. `api`, `api-dev`, `migrate` and `operator` get the file read-only at the same path, with `create_host_path: false`. One `dev.env` with `sslmode=verify-full&sslrootcert=<path>` then works for `uv run` and for Compose.
- README "Prerequisites" names `make`, mkcert and `libnss3-tools` (`certutil`), with the Debian and Ubuntu package names.
- README "Browser on another computer" gives these items:
  - the SSH port forward
  - the copy of `rootCA.pem` only
  - one trust store command for each client system, and Firefox
  - the risk and the removal.
- Breaking for the local stack: a `dev.env` without `PM_DATABASE_CA_FILE` now stops every Compose command with a message that names the variable.

## Spec
- Spec: `docs/specs/011-compose-db-ca.md`
- Test plan: `docs/test-plans/011-compose-db-ca.md`
- PR draft path: `.ai/pr-description/011-compose-db-ca.md`
- Requirements covered (part): GATE-I2.P item 3 (C / P), DEC-31.5 (C), DEV-02 (P), LOCAL-02 (P), AT-40 (P), ARCHITECTURE.md 12.1 (P).

## Acceptance Criteria
- [x] AC1: Exactly `api`, `api-dev`, `migrate` and `operator` have one bind mount of `PM_DATABASE_CA_FILE`, with the same absolute source and target, `read_only: true` and `create_host_path: false`. No other service mounts the file. A database service outside the set fails the check.
- [x] AC2: An unset or empty `PM_DATABASE_CA_FILE` stops `docker compose config` for every profile and for no profile, with a message that names the variable and `~/.config/pm-app/dev.env`. No default.
- [x] AC3: The Compose file sets no `sslmode`, no `sslrootcert` and no `PG*` variable. The URLs reach the services unchanged.
- [x] AC4: The real `docker compose run --rm migrate` applies the migrations to a PostgreSQL 17 test container with a certificate from a throwaway CA, with `sslmode=verify-full`. No mount, another CA, a missing path, a directory and an unreadable file each fail. Compose does not create the missing path. No output shows the password.
- [x] AC5: The README names the variable, the URL rule, mode 644, the full prerequisites and "Browser on another computer".
- [x] AC6: The test plan, this PR draft, `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet. The spec lists the follow-ups for the evidence record and ARCHITECTURE.md.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [x] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `deploy/compose/compose.yaml`: the `x-database-ca` extension, and its use on the four database services only.
  - `sslmode=verify-full` stays. The packet adds no `sslmode`, no `PGSSL*` value and no default for the CA file.
  - The CA file is a public certificate. The README never asks to copy `rootCA-key.pem` or a private key.
  - A client that trusts the mkcert root trusts every certificate that this root signs. The README states the risk and the removal for each system.
  - The development proxy still publishes `127.0.0.1:8443` only. Another computer uses an SSH port forward.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- Results:
  - `make test`: 1330 pytest tests passed, 0 skipped. 54 Vitest tests passed. The web build and the no-eval check passed.
  - `tests/test_database_ca.py` RAN (6 tests, Docker present). It did not skip.
  - `tests/test_compose_config.py`: 111 tests passed, with 11 CA mutations.
  - The Docker tests leave no container, network or image tag with the test prefix.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - The tests ran in a private virtual environment. The worktree has its own `web/node_modules`. The shared `.venv` was not changed.
  - No test connected to the shared development database.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Every developer must add `PM_DATABASE_CA_FILE` to `dev.env` and `prod.env`. Compose stops until they do, with a clear message.
- The README "Browser on another computer" commands for macOS, Windows and Firefox come from the vendor documentation. Nobody ran them for this packet.
- The next manual sign-in confirms the README steps on a clean computer. `docs/reviews/gate-i2-evidence.md` section 6.1 needs the follow-up changes in the spec.
