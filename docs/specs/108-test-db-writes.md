# Cut the disk writes of the test database

**Spec file:** `docs/specs/108-test-db-writes.md`  
**Spec slug:** test-db-writes  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- A disk review of the dev server pvectaidev measured about 713 GB of writes in 22 hours.
- A large share comes from short-lived test containers. Each API test session starts one PostgreSQL 17 testcontainer (`api/tests/conftest.py`, fixture `postgres`). The disk review estimated 3-4 GB for one such container. This packet measured 2.27 GB for one `make test` session on `ba7d231`.
- The test data is throwaway. The tests do not need durability.
- Three idle test PostgreSQL containers (label `org.testcontainers=true`) also stayed behind after earlier runs, although the Ryuk image is set.
- Goal: the test PostgreSQL writes as little as possible to disk. What the tests check does not change.
- Expected outcome: the API test session writes almost nothing to the block device of the test database. The leftover cause is known.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-11 | C | docs/requirements/07-decision-register.md | No change. The pinned image keeps its tag and digest |
| DEC-31.5 | C | docs/requirements/07-decision-register.md | No change. The test server keeps TLS, and the tests keep `sslmode=require` |

The packet implements no product requirement. It changes the test setup only. The approver decided the scope on 2026-12-24 in chat. There is no decision reference.

## Scope
In scope:
- `api/tests/conftest.py`, fixture `postgres`: a tmpfs mount on PGDATA and non-durable server options.
- `e2e/compose.e2e.yaml`: the same non-durable options on the E2E database. This file is test-only. Its PGDATA is on tmpfs already.
- One new test file, `api/tests/test_test_database.py`, and one added check in `tests/test_e2e_runner.py`.
- An analysis of the leftover containers.
- The test plan, the PR draft, the changelog fragment and the log file of this packet.

Out of scope / non-goals:
- `deploy/compose/compose.yaml`, the Dockerfiles and every runtime setting.
- The packet 033 measurement container (`api/tests/measure/database.py`). It measures database work, so it keeps a durable server. It reuses `TLS_COMMAND`, so `TLS_COMMAND` does not change.
- The ADR-0008 spike (`spikes/adr-0008/`).
- Docker and host configuration.
- Dependencies, migrations, screens and runtime behaviour.

## Assumptions
- No test uses replication or logical decoding. A search of `api/` and `tests/` finds no replication slot, no WAL function and no `wal_level` check. So `wal_level=minimal` with `max_wal_senders=0` is safe.
- The pinned image `postgres:17.12` sets `PGDATA=/var/lib/postgresql/data` (`docker image inspect`).
- A test never restarts the server. So `fsync=off` cannot lose data that a test reads.

## Proposed behavior / API
### Public interface
- No API change. No runtime change.
- `api/tests/conftest.py` adds the constants `NON_DURABLE_OPTIONS`, `PGDATA` and `PGDATA_TMPFS_OPTIONS`. `TLS_COMMAND` stays the same.

### Inputs / outputs
- The fixture starts the container with `TLS_COMMAND + NON_DURABLE_OPTIONS`.
- The fixture mounts a tmpfs on PGDATA with `size=2g`.
- Error handling: a full tmpfs makes PostgreSQL fail the write with "No space left on device". The test then fails. It does not pass in silence.

### Examples
- `SHOW fsync` gives `off`. `SHOW ssl` gives `on`.

## Acceptance criteria
- AC1: the `postgres` fixture mounts a tmpfs with a size limit on the PGDATA of the pinned image. The data directory of the server is that path.
- AC2: the test server runs with `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`, `wal_level=minimal` and `max_wal_senders=0`.
- AC3: the pinned image (tag and digest), the TLS options and `sslmode=require` do not change. The test connection uses TLS.
- AC4: what the tests check does not change. No existing assertion changes. The PR draft records the result of the full `make test` on this branch, with every failure. The CI `test` job of the PR confirms the result. At least three adversarial cases cover a commit seen by a new connection, the unchanged `TLS_COMMAND` and the running image of the pinned digest.
- AC5: the E2E database in `e2e/compose.e2e.yaml` runs with the same five non-durable options. A test fails when any one of them is missing. Its tmpfs and TLS do not change. The development and production Compose files do not change.
- AC6: the PR draft reports the bytes that the test PostgreSQL container wrote before and after. It also reports the wall time of `UV_NO_SYNC=1 make test` and the method.
- AC7: the PR draft states the cause of the leftover containers and the fix or a follow-up.

## Security considerations
- Auth/authz impact: none. The test roles and grants do not change.
- Input handling or injection risk: none.
- Secrets or credential handling: none. No new secret.
- Data exposure or privacy impact: none. The test data is synthetic. It stays in memory and goes away with the container.
- File system access impact: less. The test database writes less to the host disk.
- Network or external service impact: none. TLS and `sslmode=require` stay.
- Dependency or supply-chain impact: none. The image pin does not change.
- Security notes for reviewers/testers: check that only test files change and that TLS stays on.

## Edge cases
- The tmpfs is full: PostgreSQL refuses the write and the test fails. The size limit of 2 GB is 2.4 times the measured peak of 0.83 GB.
- The measurement tool of packet 033 reuses `TLS_COMMAND`. The non-durable options are a separate constant, so that tool stays durable.
- `with_kwargs(tmpfs=...)` clashes with the `tmpfs` argument that testcontainers 4.15 passes itself. The fixture uses `with_tmpfs_mount`.

## Test guidance
- AC1 -> `api/tests/test_test_database.py::test_pgdata_is_bounded_tmpfs`.
- AC2 -> `api/tests/test_test_database.py::test_server_runs_without_durability`.
- AC3 -> `api/tests/test_test_database.py::test_tls_unchanged`, `tests/test_dockerfile.py::test_test_images_pinned`.
- AC4 -> the full `make test`, the CI `test` job, and the three adversarial tests in `api/tests/test_test_database.py`.
  - Known flake: After the rebase onto `e7d1d22`, the full `make test` had 5217 passed and 1 failed. `test_at89_2_idle_deadline_closes_while_event_frames_flow` returned `(4002, 'unavailable')` instead of `(4001, 'session_ended')`. It also failed in the full run of round 1 on the old base `ba7d231`, before this packet changed anything. Run alone, it passed 5 of 5 on the branch and 5 of 5 on `origin/main`. The cause is not known. It is a full-suite flake from before this packet, not caused by this packet.
- AC5 -> `tests/test_e2e_runner.py::test_e2e_database_service`, `make e2e-dev`.
- AC6 -> the measurement in the PR draft.
- AC7 -> the PR draft, "Not in this PR (Follow-ups)".

## Follow-ups
- The leftover containers. Refer to the PR draft.

## Decision log
- 2026-12-24: the approver decided this scope in chat after the disk review of pvectaidev.
- 2026-12-24: the non-durable options are a separate constant, so the packet 033 measurement keeps a durable server.
