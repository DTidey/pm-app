# Test plan: cut the disk writes of the test database

**Spec:** `docs/specs/108-test-db-writes.md`  
**Date:** 2026-12-24

## What changed

The test PostgreSQL of the API tests keeps PGDATA on a tmpfs with a size limit. It runs with `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`, `wal_level=minimal` and `max_wal_senders=0`. The E2E database gets the same server options. The image pin, TLS and `sslmode=require` do not change.

## Acceptance tests (06)

This packet maps to no acceptance test in `docs/requirements/06-delivery-and-acceptance.md`. It changes the test setup only. All existing tests that map to AT-nn tests keep their checks.

## Acceptance criteria coverage

| AC | Check | Kind |
|---|---|---|
| AC1 | `api/tests/test_test_database.py::test_pgdata_is_bounded_tmpfs` | pytest |
| AC2 | `api/tests/test_test_database.py::test_server_runs_without_durability` | pytest |
| AC3 | `api/tests/test_test_database.py::test_tls_unchanged` and `tests/test_dockerfile.py::test_test_images_pinned` | pytest |
| AC4 | The full `UV_NO_SYNC=1 make test` (result and failures in the PR draft), the CI `test` job, and the three adversarial tests below | pytest, Script, CI |
| AC5 | `tests/test_e2e_runner.py::test_e2e_database_service` checks all five options, and `make e2e-dev` | pytest, E2E |
| AC5 | Negative check: remove each of the five options from `e2e/compose.e2e.yaml` in turn. The test fails each time. Revert | Script |
| AC5 | `git diff origin/main --stat` shows no change in `deploy/`, `Dockerfile` or `e2e/Dockerfile` | Script |
| AC6 | The measurement method below, on `origin/main` and on this branch | Script |
| AC7 | The PR draft, "Not in this PR (Follow-ups)" | Manual |
| All | `make lint`, `make test`, `make security`, `make changelog-check` and `validate_pr.py` with a fake event (`base.sha` = `origin/main`, `head.sha` = `HEAD`) | Script |

## Measurement method (AC6)

1. A pytest plugin outside the repository wraps `DockerContainer.stop` of testcontainers. Just before the PostgreSQL container stops, it records these values:
   - the cgroup v2 `io.stat` and the `docker stats --no-stream` BlockIO value of that container ID
   - `du -sb` and `df -B1` of PGDATA inside the container
   - the mounts, the tmpfs options and the server settings.
2. The same command runs on `ba7d231` and on this branch: `UV_NO_SYNC=1 PYTHONPATH=api/src:<plugin folder> PYTEST_ADDOPTS="-p p108_measure -p no:cacheprovider --basetemp=/dev/shm/p108/bt" make test`.
   - A shell loop records `du` of PGDATA, `base` and `pg_wal` every 10 seconds, for the peak.
   - `io.stat` lists the same writes on several stacked devices. The report uses the `wbytes` of one device.
3. `/usr/bin/time` gives the wall time of the same `make test` runs.

## Edge cases

- The tmpfs is full: PostgreSQL refuses the write, so a test fails. It does not pass in silence. The size limit of 2 GB is 2.4 times the measured peak of PGDATA (0.83 GB).
- The packet 033 measurement reuses `TLS_COMMAND`. That constant does not change, so the measurement keeps a durable server.

Known flake (AC4): After the rebase onto `e7d1d22`, the full `make test` had 5217 passed and 1 failed. `test_at89_2_idle_deadline_closes_while_event_frames_flow` returned `(4002, 'unavailable')` instead of `(4001, 'session_ended')`. It also failed in the full run of round 1 on the old base `ba7d231`, before this packet changed anything. Run alone, it passed 5 of 5 on the branch and 5 of 5 on `origin/main`. The cause is not known. It is a full-suite flake from before this packet, not caused by this packet.

Adversarial cases (AC4):
1. `test_adversarial_commit_visible_to_next_connection`: a commit with `synchronous_commit=off` is visible to a new connection at once.
2. `test_adversarial_tls_command_has_no_durability_option`: `TLS_COMMAND` holds no non-durable option, and `NON_DURABLE_OPTIONS` holds each one.
3. `test_adversarial_image_pin_unchanged`: Docker reports the image ID of the running container. The repository digests of that image hold the pinned digest. A negative check with a changed expected digest fails.
