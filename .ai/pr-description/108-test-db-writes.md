## Summary

Spec: `docs/specs/108-test-db-writes.md`

This packet cuts the disk writes of the test PostgreSQL. The API test fixture keeps PGDATA on a tmpfs with a size limit and runs the server without durability. The E2E database gets the same server options. The image pin, TLS and `sslmode=require` do not change. Only test files change.

- [x] AC1: the `postgres` fixture mounts a tmpfs with a size limit on the PGDATA of the pinned image. The data directory of the server is that path.
- [x] AC2: the test server runs with `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`, `wal_level=minimal` and `max_wal_senders=0`.
- [x] AC3: the pinned image (tag and digest), the TLS options and `sslmode=require` do not change. The test connection uses TLS.
- [x] AC4: what the tests check does not change. No existing assertion changes. Three adversarial cases cover a commit seen by a new connection, the unchanged `TLS_COMMAND` and the running image of the pinned digest.
  - Status: not all tests passed locally. The full `make test` on this branch had 1 failure (5155 passed, 1 failed). "Checks" names it. The CI `test` job of this PR is the confirmation.
- [x] AC5: the E2E database in `e2e/compose.e2e.yaml` runs with the same five non-durable options. A test fails when any one of them is missing. Its tmpfs and TLS do not change. The development and production Compose files do not change.
- [x] AC6: this draft reports the bytes that the test PostgreSQL container wrote before and after. It also reports the wall time of `UV_NO_SYNC=1 make test` and the method.
- [x] AC7: this draft states the cause of the leftover containers and a follow-up.

## Changes

- `api/tests/conftest.py`, fixture `postgres`:
  - New constant `NON_DURABLE_OPTIONS`: `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`, `wal_level=minimal` and `max_wal_senders=0`. The fixture starts the server with `TLS_COMMAND + NON_DURABLE_OPTIONS`.
  - `with_tmpfs_mount(PGDATA, "size=2g")` on `/var/lib/postgresql/data`, the PGDATA of the pinned image. This also removes the anonymous Docker volume that the image `VOLUME` made for each session.
  - `TLS_COMMAND`, `POSTGRES_IMAGE` and `sslmode=require` do not change. The packet 033 measurement reuses `TLS_COMMAND`, so it keeps a durable server.
  - A comment states why: test-only, throwaway data, and the disk-write numbers.
- `e2e/compose.e2e.yaml` (test-only override of `make e2e-dev`): the same five server options. Its PGDATA was on tmpfs already. `deploy/compose/compose.yaml` and the Dockerfiles do not change.
- New: `api/tests/test_test_database.py`, the spec, the test plan, this PR draft, `docs/changelog/unreleased/108-test-db-writes.md` and `log/108-test-db-writes.md`.
- `tests/test_e2e_runner.py::test_e2e_database_service`: checks all five options in the E2E database command.

tmpfs size: the full suite peaked at 0.83 GB in PGDATA. Of this, the WAL held up to 624 MB and the data files 135 MB. `max_wal_size` keeps its default of 1 GB, so the worst case is about 1.2 GB. 2 GB covers that and is 2.4 times the measured peak. A full tmpfs makes a test fail. It never passes in silence.

## Tests

- `api/tests/test_test_database.py`: 3 checks (AC1-AC3) and 3 adversarial cases (AC4). These cover the tmpfs, the settings, TLS in use, a commit seen by a new connection, the unchanged `TLS_COMMAND` and the running image.
  - The image test reads the image ID of the running container from Docker. It checks that the `RepoDigests` of that image hold the pinned digest. With a changed expected digest, it fails.
- `tests/test_e2e_runner.py::test_e2e_database_service`: all five E2E options (AC5). Each option was removed in turn as a negative check. The test failed five times.
- No test check changed. `make test` runs the full suite on the in-memory database.

## Items for the approver

1. Scope: the approver decided this scope on 2026-12-24 in chat, after the disk review of pvectaidev. There is no decision reference.
2. The change affects tests only. No migration, no dependency change, no screen, no runtime behaviour change.
3. Measured writes of the test PostgreSQL container in one `UV_NO_SYNC=1 make test` session:

   | Run | Bytes written (cgroup `io.stat`) | `docker stats` BlockIO | PGDATA peak |
   |---|---|---|---|
   | Before (`ba7d231`) | 2,274,271,232 (2.27 GB) | 9.1 GB | 514 MB on disk |
   | After (this branch) | 6,942,720 (6.9 MB) | 13.9 MB | 826 MB in tmpfs |

   - Method: a pytest plugin outside the repository wraps `DockerContainer.stop` of testcontainers. Just before the container stops, it reads the cgroup v2 `io.stat` and `docker stats --no-stream` of that container ID.
   - `io.stat` lists the same writes on four stacked devices. The table uses one device. `docker stats` adds them together, so its value is too high.
   - Other test sessions ran on the same host at the same time. The write figures carry noise from them, as the times do.
   - The disk review estimated 3-4 GB for one session. This run measured 2.27 GB on the base. The spec, the conftest comment and the log use the same numbers.
4. Measured time of the pytest stage of `UV_NO_SYNC=1 make test`: before 1967 s, after 1316 s.
   - Other packets ran test sessions on the same host at the same time, so the values carry noise.
   - Both measured runs stopped after one live timing failure, before Vitest and the web build. Before: `test_at89_2_idle_deadline_closes_while_event_frames_flow`. After: `test_deadline_passed_during_hello`. It passed when run again alone.
   - The complete `make test` of the final commit is in "Checks".
5. Memory: the test database now holds up to about 0.85 GB of host memory for each test session. Three sessions at the same time use about 2.5 GB. pvectaidev has 8 GB. A smaller `max_wal_size`, for example 256 MB, can cut this. The scope did not list it, so this packet does not set it.

## Not in this PR (Follow-ups)

- Leftover test containers. Findings (details in `log/108-test-db-writes.md`):
  - The repository does not disable Ryuk. The fixture starts Ryuk before the PostgreSQL container. A session killed with SIGKILL is cleaned up by Ryuk in about 15 seconds.
  - In both base runs, the Ryuk container of the session disappeared 60 to 90 seconds after its start, while pytest kept running. Ryuk did not prune on the way out. The pytest end of the Ryuk connection was reset, not closed. Docker events show that Ryuk containers end by SIGKILL.
  - A session that ends normally then removes its container itself. A session that is killed after it lost Ryuk leaves its container behind. One base run was killed by a 10-minute shell limit and left its container. That reproduces the leftover.
  - In both branch runs, Ryuk stayed up for the whole session. A probe found no fork and no early Ryuk stop from the session.
  - Not found: what kills Ryuk early. Nothing in the repository removes Ryuk. Ryuk runs with `auto_remove=True`, so its logs are lost.
- Proposed fix (outside this packet, needs host access):
  1. Run `docker events --filter type=container --filter event=kill` on pvectaidev to name the process that kills `testcontainers-ryuk-*` containers mid-session.
  2. Until then, a host job can remove running containers with the label `org.testcontainers=true` that are older than 6 hours and have no Ryuk. A session-start sweep in `conftest.py` is not safe, because parallel sessions of other packets share the Docker host.
- A smaller `max_wal_size` for the test server (item 5).

## Checks

- `UV_NO_SYNC=1 make lint`: pass.
- `UV_NO_SYNC=1 make test` (round 2 commit): 1 failure. pytest 5155 passed and 1 failed in 1318 s (wall time 1322 s). `make` then stopped before the web steps. The CI `test` job of this PR is the confirmation.
  - The round 1 commit `0a86908` gave the same result: 5155 passed, 1 failed, the same test.
  - The failure is `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello`: the handshake got `403`, because the 0.3-second session deadline passed before the admission read.
  - `origin/main` records the same failure of this 0.3-second test before this branch:
    - `.ai/pr-description/095-at101-validation.md`: "The failure: `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello`, an HTTP 403 at the handshake. It is the same timing failure as in round 3."
    - `log/095-at101-validation.md`: "Two full `make test` runs: pytest 4915 passed, 1 failed, each time. The failure was `test_live_deadlines.py::test_deadline_passed_during_hello`, an HTTP 403 at the handshake."
  - It failed in all four full branch runs, and it passed in the one full base run. Other test sessions ran on the host at the same time.
  - It passed when run again in narrower runs:
    - 4 times as a single file
    - once with all `api/tests/test_live_*.py`
    - once after all of `tests/`
    - in the `api/tests` run of the measurement.
  - The web steps, run on their own: Vitest 65 files, 1409 passed and 4 expected failures. The web build and `check:no-eval` pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue. pip-audit and both npm audits find no vulnerability.
- `UV_NO_SYNC=1 make changelog-check`: pass (37 fragments).
- `pytest tests/test_e2e_runner.py`: 157 passed.
- Negative checks (round 2): the image test fails with a changed expected digest. The E2E runner test fails when any one of the five options is removed. Both files are back to the committed state (`git status` clean).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main` `ba7d231`, `head.sha` = `HEAD`, body = this draft): "PR validation passed."
- `UV_NO_SYNC=1 make e2e-dev` (round 1, `e2e/compose.e2e.yaml` did not change in round 2): passed, 123 passed and 11 skipped in 11.6 minutes. The E2E database ran with the five options and `ssl=on` (`pg_settings`). The cleanup left no container, network, volume, image tag or folder of the run.
