# Mount the database root certificate in the Compose stack

**Spec file:** `docs/specs/011-compose-db-ca.md`  
**Spec slug:** compose-db-ca  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-05

## Problem statement
- Problem: on 2026-12-05 David ran the clean-checkout sign-in of `docs/reviews/gate-i2-evidence.md`, section 6, at commit `63c0353`. The sign-in passed, but it found three gaps:
  1. The containers cannot read the database root certificate. The development PostgreSQL 17 instance has a self-signed certificate. The `dev.env` URLs therefore use `sslmode=verify-full&sslrootcert=<host path>`. `deploy/compose/compose.yaml` mounts no such file into `migrate`, `operator` or `api-dev`. Step 6 failed with the psycopg message "root certificate file ... does not exist". David used an override file outside the repository as a workaround.
  2. README "Prerequisites" names mkcert only. A clean Ubuntu computer also needs `make` and `libnss3-tools` (`certutil`).
  3. The browser ran on another computer. It showed a certificate warning, because `mkcert -install` trusts the mkcert root on the stack host only. The README assumes that the browser runs on the stack host.
- Goal: the README steps work as written from a clean checkout, with `sslmode=verify-full`.
- Affected area:
  - `deploy/compose/compose.yaml`
  - `README.md`
  - `tests/test_compose_config.py`, `tests/test_workflow_docs.py`, `tests/container_support.py` and the new `tests/test_database_ca.py`
  - `CHANGELOG.md` and `log/changelog-2026-12-05.md`.
- Expected outcome:
  - One `dev.env` works for `uv run` on the host and for Compose.
  - `docker compose ... run --rm migrate` connects with `sslmode=verify-full`.
  - A newcomer installs every prerequisite from the README, and can use a browser on another computer.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| GATE-I2.P | C / P | docs/requirements/06-delivery-and-acceptance.md | Part: item 3, the clean-checkout sign-in. The README steps work without a file outside the repository, other than the credentials file and the database root certificate |
| DEC-31.5 | C | docs/requirements/07-decision-register.md | Part: TLS to the central PostgreSQL 17 instance, with no database container. The Compose stack keeps `sslmode=verify-full` and gets the root certificate |
| DEV-02 | P | docs/requirements/06-delivery-and-acceptance.md | Part: a clean checkout starts the application through documented Compose configuration |
| LOCAL-02 | P | ARCHITECTURE.md section 12.8 | Part: the sign-in as each synthetic role, also from a browser on another computer |
| AT-40 | P | docs/requirements/06-delivery-and-acceptance.md | Part: the README tells a newcomer the full prerequisites and the database certificate step |
| ARCHITECTURE.md 12.1 | P | docs/ARCHITECTURE.md | Part: the Compose services that connect to the database get the root certificate read-only |

## Scope
In scope:
- One required Compose variable, `PM_DATABASE_CA_FILE`. It is the absolute host path of the database root certificate.
- A read-only bind mount of this file into each service that connects to the database: `api`, `api-dev`, `migrate` and `operator`.
- README: the new variable, the database certificate step, the full prerequisites and "Browser on another computer".
- Tests of the Compose model, the README and a real `docker compose run --rm migrate` against a PostgreSQL 17 test container.

Out of scope / non-goals:
- Changes under `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/` and `docs/reviews/`. The parallel packet DEC-35 records the sign-in result. "Follow-ups" lists the document changes.
- A database container. DEC-31.5 forbids it in every profile.
- Playwright or other browser automation.
- Production deployment values.
- Changes to sign-in, sessions, CSRF, the access model or the migrations.
- Python, Node or TypeScript version changes, and new dependencies.

## Assumptions
- The development PostgreSQL instance has a self-signed certificate. For a self-signed certificate, the root certificate is the server certificate.
- Compose resolves every `${VAR:?}` in the file for every command, also for services of other profiles (spec 003). A required variable therefore stops every Compose command.
- The Docker daemon resolves a bind source on the host as root. The containers see only the mounted file. The folder of the file can therefore keep mode 700. The file needs mode 644, because the containers run as UID 10001.
- libpq does not expand `~` in `sslrootcert`. Compose does not expand `~` in a mount target. The path must be absolute.
- The browser on another computer reaches the stack through an SSH port forward, because the development proxy publishes `127.0.0.1:8443` only. This packet does not change that binding.

## Proposed behavior / API
### Public interface
- New Compose variable:

| Variable | Required | Use |
|---|---|---|
| `PM_DATABASE_CA_FILE` | Yes, in every profile | Absolute host path of the database root certificate, mode 644 |

- `deploy/compose/compose.yaml` has one extension `x-database-ca`. `api`, `api-dev`, `migrate` and `operator` use it:

```yaml
type: bind
source: ${PM_DATABASE_CA_FILE:?...}
target: ${PM_DATABASE_CA_FILE:?...}
read_only: true
bind:
  create_host_path: false
```

- The mount target is the host path. The URL rule is therefore one rule for the host and for Compose: `sslrootcert` names the same absolute path as `PM_DATABASE_CA_FILE`.
- `proxy`, `proxy-dev`, `web-dev` and `dex` do not connect to the database. They get no mount.
- The prod `api` gets the mount too. It connects to the central instance with the same URL rule, so the profiles stay consistent.

### Inputs / outputs
- Inputs: `PM_DATABASE_CA_FILE`, `PM_DATABASE_URL` and `PM_MIGRATION_DATABASE_URL` from the file that `--env-file` names.
- Outputs: the services see the file read-only at the same path. Compose does not change the URLs.
- Error handling:
  - Unset or empty variable: every Compose command stops with "required variable PM_DATABASE_CA_FILE is missing a value: PM_DATABASE_CA_FILE is not set. Put the absolute path of the database root certificate in the file that --env-file names, normally ~/.config/pm-app/dev.env".
  - A path that does not exist: the container start stops with "bind source path does not exist". Compose does not create a file or a folder.
  - A directory, a file that UID 10001 cannot read, or a wrong CA: the connection fails. psycopg names the root certificate file or "certificate verify failed".
  - A relative or `~` path: the mount target differs from the host path. Docker refuses a relative target. The README asks for an absolute path.

### Examples
```text
# ~/.config/pm-app/dev.env (mode 600)
PM_DATABASE_CA_FILE=/home/<user>/.config/pm-app/db-ca.crt
PM_DATABASE_URL='postgresql+psycopg://<runtime-user>:<password>@<host>:5432/<database>?sslmode=verify-full&sslrootcert=/home/<user>/.config/pm-app/db-ca.crt'
PM_MIGRATION_DATABASE_URL='postgresql+psycopg://<owner-user>:<password>@<host>:5432/<database>?sslmode=verify-full&sslrootcert=/home/<user>/.config/pm-app/db-ca.crt'
```

```bash
docker compose -f deploy/compose/compose.yaml --env-file ~/.config/pm-app/dev.env run --rm migrate
```

## Acceptance criteria
- AC1: In the resolved Compose model, exactly `api`, `api-dev`, `migrate` and `operator` have one bind mount of `PM_DATABASE_CA_FILE`. Its source and its target are the absolute host path. It has `read_only: true` and `create_host_path: false`. No other service mounts the file. A service with a database URL outside this set fails the check.
- AC2: An unset or empty `PM_DATABASE_CA_FILE` stops `docker compose config` for every profile and for no profile. The message names the variable and `~/.config/pm-app/dev.env`. The Compose file has no default for the variable.
- AC3: The Compose file sets no `sslmode`, no `sslrootcert` and no libpq `PG*` variable. The database URLs reach the services unchanged from the env file.
- AC4: `docker compose run --rm migrate` applies the migrations to a PostgreSQL 17 test container. The server certificate comes from a throwaway private CA. The URL uses `sslmode=verify-full` and the mounted CA file. The run fails in each of these cases: no mount, another CA, a missing path, a directory and a file that UID 10001 cannot read. Compose does not create the missing path. No output shows the password.
- AC5: The README names `PM_DATABASE_CA_FILE` in the Compose variable table and in the local stack steps, with the URL rule and mode 644. "Prerequisites" names `make`, mkcert and `libnss3-tools` with the Debian and Ubuntu package names, and says when `certutil` matters. "Browser on another computer" gives these items:
  - the SSH port forward
  - the copy of `rootCA.pem` only
  - one trust store command for each client system, and Firefox
  - the risk and the removal.
- AC6: The test plan, the PR draft, `CHANGELOG.md` and `log/changelog-2026-12-05.md` record the packet. "Follow-ups" lists the changes for `docs/reviews/gate-i2-evidence.md` section 6.1 and for ARCHITECTURE.md.

## Security considerations
- Auth/authz impact: none. Sign-in, sessions and the access model do not change.
- Input handling or injection risk: Compose uses `PM_DATABASE_CA_FILE` as a mount path only. The developer controls the value in a personal file. A path over a file of the image can hide that file. The mount is read-only, so the container cannot change the host file.
- Secrets or credential handling:
  - The CA file is a public certificate. The README says never to put a private key in it. The image holds no certificate and no secret.
  - The README says to copy only `rootCA.pem` to a client, never `rootCA-key.pem`.
  - `sslmode=verify-full` stays. The packet adds no option that weakens it and no default `sslmode`. The API still refuses a URL without TLS.
- Data exposure or privacy impact: none. The failure output shows no password (AC4).
- File system access impact: four services read one host file, read-only. `create_host_path: false` stops a wrong path from creating a folder on the host.
- Network or external service impact: none in the stack. The development proxy still publishes `127.0.0.1:8443` only. The README uses an SSH port forward for another computer, and does not open the port to the network.
- Dependency or supply-chain impact: none. The Docker test uses the pinned PostgreSQL 17 test image.
- Trust store impact: a client that trusts the mkcert root trusts every certificate that this root signs. The README states the risk and the removal command for each system.
- Security notes for reviewers/testers:
  - Check that only the four database services get the mount.
  - Check that no `sslmode` or `PGSSL*` value enters the Compose file.
  - Check that the README never asks to copy `rootCA-key.pem`.

## Edge cases
- `PM_DATABASE_CA_FILE` unset, empty, relative, with `~`, a missing path, a directory, mode 600, or another CA.
- `sslrootcert` with another path than `PM_DATABASE_CA_FILE`: the container does not find the file, and psycopg names it.
- A database certificate from a public CA: set `PM_DATABASE_CA_FILE` to the root certificate of that CA. A URL with `sslrootcert=system` also works, because the mount does not change the URL.
- A future service that connects to the database without the mount fails the AC1 check.

## Test guidance
- AC1 -> `tests/test_compose_config.py`: `test_database_ca_mount`, `test_database_ca_services_are_exact`, `test_adversarial_ca_mount_change_detected`, `test_adversarial_relative_ca_file_detected`, `test_adversarial_changed_model_detected`
- AC2 -> `tests/test_compose_config.py::test_missing_ca_file_fails`
- AC3 -> `tests/test_compose_config.py`: `test_compose_file_keeps_tls_settings_in_the_urls`, `test_adversarial_url_passes_unchanged`
- AC4 -> `tests/test_database_ca.py`
- AC5 -> `tests/test_workflow_docs.py::test_readme_database_ca_and_remote_browser`
- AC6 -> review of the documents, and `.github/scripts/validate_pr.py` on the PR draft

## Follow-ups
- The future `worker` and `export-worker` services connect to the database. They must use `x-database-ca`, and `DATABASE_SERVICES` in `tests/test_compose_config.py` must name them. The render container must not get it (DEC-34.2: no secrets, no network).
- Possibly, the entry point checks that the `sslrootcert` file exists and is readable before it starts. Then the error names the variable instead of the psycopg text.
- Playwright tests of the sign-in in a browser (CSP-01).
These document changes need a separate packet, because this packet must not edit `docs/reviews/`, `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`:
- `docs/reviews/gate-i2-evidence.md` section 6.1:
  - Step 2: add `make` and, on Linux, `certutil` (`sudo apt install make libnss3-tools` on Debian and Ubuntu).
  - Step 3: the file also sets `PM_DATABASE_CA_FILE`. Both URLs add `sslrootcert` with the same absolute path. The CA file has mode 644.
  - A new optional step after step 4 for a browser on another computer. It names the SSH port forward and the client trust store. The source is README "Browser on another computer".
  - The commands of steps 1 and 4-9 do not change.
- ARCHITECTURE.md 12.1: record that `api`, `api-dev`, `migrate` and `operator` mount the database root certificate read-only from `PM_DATABASE_CA_FILE`, at the same path as on the host.
- ARCHITECTURE.md 12.3: record the Compose variable `PM_DATABASE_CA_FILE`.
- ARCHITECTURE.md 12.8: record that the local stack needs the database root certificate, and how a browser on another computer reaches the stack.

## Decision log
- 2026-12-05: the CA file is mounted at the same path as on the host. Then one `dev.env` works for `uv run` and for Compose, with one URL rule. Rejected options:
  - A fixed container path, for example `/etc/pm-app/db-ca.pem`, with the URL rule `sslrootcert=/etc/pm-app/db-ca.pem`. `uv run` on the host does not find this path, so the developer needs two files or two URLs.
  - `PGSSLROOTCERT` in the containers and no `sslrootcert` in the URL. The host then needs its own `PGSSLROOTCERT` or `~/.postgresql/root.crt`. That is a second mechanism next to the URL, and the settings do not see it.
  - A Compose override file that the developer adds with a second `-f`. Every README command changes, and a missing `-f` gives the original failure.
  - An optional variable with a placeholder file. A missing setting then fails later, inside psycopg, with a less clear message.
  - `sslmode=require` or `sslrootcert=system` as a default. The first weakens `verify-full`. The second does not trust a self-signed certificate.
- 2026-12-05: the variable is required in every profile, not skipped when unset. Compose resolves required variables for every command, so the message comes first and names the variable. A database certificate from a public CA uses the root certificate of that CA as the file.
- 2026-12-05: the prod `api` gets the mount too. It connects to the central instance like the other services, and one rule for all profiles is simpler.
