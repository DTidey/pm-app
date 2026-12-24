## Summary

Spec: `docs/specs/108-test-db-writes.md`

This packet cuts the disk writes of the test PostgreSQL. The API test fixture keeps PGDATA on a tmpfs with a size limit and runs the server without durability. The E2E database gets the same server options. The image pin, TLS and `sslmode=require` do not change. Only test files change.

- [x] AC1: the `postgres` fixture mounts a tmpfs with a size limit on the PGDATA of the pinned image. The data directory of the server is that path.
- [x] AC2: the test server runs with `fsync=off`, `synchronous_commit=off`, `full_page_writes=off`, `wal_level=minimal` and `max_wal_senders=0`.
- [x] AC3: the pinned image (tag and digest), the TLS options and `sslmode=require` do not change. The test connection uses TLS.
- [x] AC4: what the tests check does not change. No existing assertion changes. Three adversarial cases cover a commit seen by a new connection, the unchanged `TLS_COMMAND` and the running image of the pinned digest.
  - Status: After the rebase onto `e7d1d22`, the full `make test` had 5217 passed and 1 failed. `test_at89_2_idle_deadline_closes_while_event_frames_flow` returned `(4002, 'unavailable')` instead of `(4001, 'session_ended')`. It also failed in the full run of round 1 on the old base `ba7d231`, before this packet changed anything. Run alone, it passed 5 of 5 on the branch and 5 of 5 on `origin/main`. The cause is not known. It is a full-suite flake from before this packet, not caused by this packet.
  - The next full `make test` (round 4, docs-only changes since round 3) passed with no failure: pytest 5218 passed. The CI `test` job of this PR is the confirmation.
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
   - This is one run each, on a shared host. Other packets ran test sessions at the same time. So this packet cannot claim the time gain.
   - The write figures in item 3 stay as measured.
   - Both measured runs stopped after one live timing failure, before Vitest and the web build. Before: `test_at89_2_idle_deadline_closes_while_event_frames_flow`. After: `test_deadline_passed_during_hello`. It passed when run again alone.
   - The complete `make test` of the final commit is in "Checks".
5. Memory: the test database now holds up to about 0.85 GB of host memory for each test session. Three sessions at the same time use about 2.5 GB. pvectaidev has 8 GB. A smaller `max_wal_size`, for example 256 MB, can cut this. The scope did not list it, so this packet does not set it.
   - If the host swaps, the kernel can write tmpfs pages to the swap disk, so some disk writes can come back.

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
- `UV_NO_SYNC=1 make test` (round 4, 2026-12-24): pass, exit 0, wall time 1573 s.
  - pytest 5218 passed in 1507 s. Vitest 70 files, 1473 passed and 4 expected failures. The web build and `check:no-eval` pass.
- `UV_NO_SYNC=1 make test` (round 3, after the rebase onto `e7d1d22`): 1 failure. pytest 5217 passed and 1 failed in 1416 s (wall time 1420 s). `make` then stopped before the web steps.
  - The failure is `api/tests/test_live_i2_gap_deadlines.py::test_at89_2_idle_deadline_closes_while_event_frames_flow`: `assert (4002, 'unavailable') == (4001, 'session_ended')`.
  - The same test failed in the full base run of round 1 on `ba7d231`, before this packet changed anything.
  - Run alone 5 times on this branch: 5 passed. Run alone 5 times on a copy of `origin/main` (`git archive`, without this packet): 5 passed.
  - What is known: the test fails only in the full suite, on the base and on the branch. It passes alone on both. Other test sessions and E2E stacks ran on the host at the same time. The cause is not known.
  - The earlier branch runs failed on `test_deadline_passed_during_hello`. Packet 101 fixed that test, and it passed in this run.
  - The web steps, run on their own:
    - Vitest: 69 files passed and 1 failed. 1472 passed, 1 failed and 4 expected failures. The failure was `scripts/eslint-config.test.mjs`, "the normal lint run ignores the fixture and finds no error".
    - That suite, run again alone: 6 passed. The load average was 9.5.
    - The web build and `check:no-eval` pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue. pip-audit and both npm audits find no vulnerability.
- `UV_NO_SYNC=1 make changelog-check`: pass (41 fragments).
- `pytest tests/test_e2e_runner.py`: 157 passed.
- Negative checks (round 2): the image test fails with a changed expected digest. The E2E runner test fails when any one of the five options is removed. Both files are back to the committed state (`git status` clean).
- `validate_pr.py` with a fake event (`base.sha` = `origin/main` `e7d1d22`, `head.sha` = `HEAD`, body = this draft): "PR validation passed."
- `UV_NO_SYNC=1 make e2e-dev`, after the rebase: 2 runs, 1 failure in each, a different test each time. Packet 104 adds the worker to the `dev` profile, so the E2E stack changed.
  - Run 1: 124 passed, 1 failed and 11 skipped. `manual-m4-live.spec.ts:34` (M4) failed: a moved card did not show in "To Do" within 20 seconds.
  - Run 2: 124 passed, 1 failed and 11 skipped. M4 passed. `manual-m5-denied.spec.ts:87` (M5) failed: the alert "You cannot move this task. The board is reloaded." did not show within 20 seconds.
  - `log/101-flaky-tests.md` on `origin/main` records M4 as a flake: "`make e2e-dev`, runs 1 and 2: `manual-m4-live.spec.ts:34` failed, at two different steps."
  - M5 stubs the `403` in the browser, so its denied write does not reach the API or the database. The repository records no earlier M5 failure.
  - The E2E database ran with the five options and `ssl=on` (`pg_settings`). The new worker of packet 104 ran against it.
  - Before the rebase, round 1 passed: 123 passed and 11 skipped.
  - The cleanup of each run left no container, network, volume or image tag.
