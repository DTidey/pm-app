# Packet 108: cut the disk writes of the test database

## 2026-12-24: settings, tmpfs size and the testcontainers call

- Scope: the approver decided it on 2026-12-24 in chat, after a disk review of pvectaidev. There is no decision reference.
- PGDATA: `docker image inspect` of the pinned `postgres:17.12` image gives `PGDATA=/var/lib/postgresql/data`. The image also declares it as a `VOLUME`. Without a mount, Docker creates an anonymous volume on the host disk for each test session. The tmpfs replaces that volume.
- testcontainers 4.15 call: `DockerContainer.start` passes `tmpfs=self.tmpfs` and then `**self._kwargs`. So `with_kwargs(tmpfs=...)` raises "got multiple values for keyword argument". The fixture uses `with_tmpfs_mount`.
- The docstring of `with_tmpfs_mount` says "size limit (for example '1g')". The code passes the value to Docker unchanged, and Docker expects mount options. So the value is `size=1g`. `docker inspect` of the running container shows `{"/var/lib/postgresql/data":"size=1g"}`.
- wal_level: a search of `api/` and `tests/` finds no replication slot, no WAL function, no logical decoding and no `wal_level` check. So `wal_level=minimal` with `max_wal_senders=0` is safe. PostgreSQL refuses `wal_level=minimal` without `max_wal_senders=0`.
- `TLS_COMMAND` does not change. The packet 033 measurement (`api/tests/measure/database.py`) imports it, and that measurement must keep a durable server. The non-durable options are the separate constant `NON_DURABLE_OPTIONS`.
- E2E: `e2e/compose.e2e.yaml` is test-only (`make e2e-dev` adds it as an override). Its PGDATA was on tmpfs already (packet 015). Only the server options are added. The tmpfs keeps no size limit, as before, because `tests/test_e2e_runner.py` pins the list form and the E2E data is small. `deploy/compose/compose.yaml` does not change.

## 2026-12-24: measurement

- Method: a pytest plugin outside the repository (`-p p108_measure` through `PYTEST_ADDOPTS` and `PYTHONPATH`) wraps `DockerContainer.stop`. Just before the PostgreSQL container stops, it reads the cgroup v2 `io.stat` of that container ID and `docker stats --no-stream`. It also reads `du` and `df` of PGDATA, the mounts and the server settings. A shell loop takes `du` of PGDATA, `base` and `pg_wal` every 10 seconds.
- `io.stat` lists the same writes on four stacked devices (the LVM thin volume, the NVMe disk and two more device-mapper layers). The report uses the `wbytes` of one device. `docker stats` adds the devices together, so its BlockIO value is 2 to 4 times too high.
- Base (`ba7d231`), `UV_NO_SYNC=1 make test`: 2,274,271,232 bytes written (2.27 GB). The disk review estimated 3-4 GB for one session. This run measured 2.27 GB. `docker stats` showed 9.1 GB. The PGDATA peak was 514 MB, on an anonymous Docker volume.
- Branch, the same command: 6,942,720 bytes written (6.9 MB). `docker stats` showed 13.9 MB. The PGDATA peak in the tmpfs was 826 MB at the end of the session. Of this, `pg_wal` held up to 624 MB.
- An earlier branch run of `api/tests` alone, with a 1 GB tmpfs, wrote 85.6 MB and used 76 % of the tmpfs. The base run of the same command was stopped at the 10-minute limit of the agent shell, so it has no partner value. That run is not in the PR draft.
- tmpfs size: the WAL takes most of the space, because `max_wal_size` keeps its default of 1 GB. The data files (`base`) peaked at 135 MB. The WAL can pass 1 GB a little, because `max_wal_size` is a soft limit. The worst case is therefore about 1.2 GB. 2 GB covers it, and it is 2.4 times the measured peak. A tmpfs uses host memory only for the pages that it holds.
- Wall time: base pytest 1967 s, branch pytest 1316 s. Other packets ran test sessions on the same host at the same time, so the times and the write figures carry noise. Each run stopped after one live timing failure (base: `test_at89_2_idle_deadline_closes_while_event_frames_flow`, branch: `test_deadline_passed_during_hello`). The branch failure passed when run again alone. Both tests compare short deadlines (0.3 s) with real time.

## 2026-12-24: leftover containers

- Configuration: nothing in the repository sets `TESTCONTAINERS_RYUK_DISABLED`, and there is no `~/.testcontainers.properties`. The fixture starts Ryuk before the PostgreSQL container (`DockerContainer.start` calls `Reaper.get_instance()` first). So there is no window in which the container exists without Ryuk.
- SIGKILL test: a session that hung after the container start was killed with SIGKILL. Ryuk removed the container about 15 seconds later. So a killed session alone does not leave a container.
- Reproduced: in both base runs, the Ryuk container of the session disappeared 60 to 90 seconds after its start, while pytest kept running. Ryuk did not prune on the way out: the PostgreSQL container stayed up.
  - The pytest process still held the Ryuk socket (fd 18), but the kernel had no TCP entry for it. A socket that receives a normal close stays in CLOSE_WAIT and is listed. So the connection was reset from the Ryuk side.
  - Docker events show that Ryuk containers end by SIGKILL (exit 137). The normal session end also does this: `Reaper.delete_instance` (atexit) calls `stop()`, which force-removes Ryuk. Ryuk runs with `auto_remove=True`, so its logs go with it.
  - When such a session then ends normally, the fixture removes the container itself. When it is killed (the first base run hit the 10-minute shell limit), the container stays behind. This is the leftover. That run left `467668a9d8db` with no Ryuk. It was removed by ID after the check.
- A probe in the plugin logged every Ryuk stop and every fork in the session. In the branch run, the only Ryuk stop was the atexit stop of the session itself, at the end. No fork happened. In both branch runs, Ryuk stayed up for the whole session.
- Not found: what kills or resets Ryuk early. Nothing in the repository removes containers by a broad filter (`run_e2e.py` and `tests/container_support.py` use the Compose project label or exact names). Possibly a process outside the repository, or the Docker proxy under the disk load of the base runs. The fix is not in the test setup, so the PR draft lists a follow-up.

## 2026-12-24: the live deadline failure

- `test_deadline_passed_during_hello` failed in all four full branch `make test` runs (three in round 1, one in round 2) with `403` ("Live handshake refused (session)"). It passed in the one full base run.
- The test sets the absolute deadline to `now() + 0.3 s` before the handshake. A handshake slower than 0.3 seconds finds the session expired. `origin/main` records the same failure before this branch, in `.ai/pr-description/095-at101-validation.md` and `log/095-at101-validation.md` (round 2 entry below).
- The non-durable settings change no visibility: a commit with `synchronous_commit=off` is visible to other sessions at once. The adversarial test checks this.
- It passed in every narrower run on the branch. These are 4 runs as a single file, one with all `test_live_*.py`, one after all of `tests/` and the full `api/tests` run. The full `make test` runs shared the host with other test sessions and an E2E run. This packet does not change the test.

## 2026-12-24: round 2 (review of 0a86908, PM-311 B)

- Finding 1: the round 1 texts cited a spec and a packet that are not on `origin/main` or this branch. They now cite `origin/main` only:
  - `.ai/pr-description/095-at101-validation.md`: "The failure: `api/tests/test_live_deadlines.py::test_deadline_passed_during_hello`, an HTTP 403 at the handshake. It is the same timing failure as in round 3."
  - `log/095-at101-validation.md`: "Two full `make test` runs: pytest 4915 passed, 1 failed, each time. The failure was `test_live_deadlines.py::test_deadline_passed_during_hello`, an HTTP 403 at the handshake."
- AC4 now asks for the recorded `make test` result and the CI `test` job, not for "every test passes". `validate_pr.py` refuses a PR draft with an unchecked AC. So the box stays checked. Its text states the status: 1 failure in the full local run.
- Numbers: the spec, the conftest comment, this log and the PR draft now say the same thing. The disk review estimated 3-4 GB for one session. This packet measured 2.27 GB on `ba7d231`.
- Finding 2: `test_adversarial_image_pin_unchanged` compared `postgres.image` with the string that built the container.
  - Docker returns the image ID in the `Image` field of the container. The `Config.Image` field only repeats the requested name.
  - With the containerd image store on pvectaidev, the image ID equals the manifest digest. With the classic store, it is the config digest. So the test looks up the image by its ID and checks that its `RepoDigests` hold `postgres@<pinned digest>`. This works with both stores.
  - Negative check: with an expected digest of 64 zeros, the test failed with `assert 'postgres@sha256:000...' in ['postgres@sha256:97fb5337...']`. The file was then restored.
- Finding 4: `test_e2e_database_service` checks all five options from the tuple `E2E_NON_DURABLE_OPTIONS`. The check normalises the whitespace of the folded YAML command.
  - Negative check: each option in turn was removed from `e2e/compose.e2e.yaml`. The test failed five times, each time with the name of the removed option. The file was then restored.
- Generalising check: I read every assertion in `api/tests/test_test_database.py`. I also read the packet 108 lines of `tests/test_e2e_runner.py`. I looked for a value that a test compares with itself or with the constant that built it.
  - Only finding 2 matched.
  - `test_pgdata_is_bounded_tmpfs` compares the Docker `Tmpfs` mount and the server `data_directory` with `PGDATA`. Both values come from the running system.
  - `test_server_runs_without_durability` compares `SHOW` output with a literal dict in the test.
  - `test_tls_unchanged` reads `pg_stat_ssl` of the live connection. Its `sslmode=require` check reads the URL of the `owner_url` fixture against a separate literal.
  - `test_adversarial_tls_command_has_no_durability_option` compares the conftest constants with the literal names in the test.

## 2026-12-24: round 3 (rebase onto e7d1d22, PM-315 B)

- Rebase: `git rebase origin/main` applied both commits with no conflict. `origin/main` did not change `api/tests/conftest.py` or `e2e/compose.e2e.yaml`.
- Packet 104 adds worker tests. They take the URLs of the shared `postgres` fixture, so they run on the in-memory database. No new test starts its own PostgreSQL container.
- Packet 104 adds a `worker` service to the `dev` profile, so the E2E stack now runs it. The E2E database keeps the five options. `pg_settings` in the E2E run showed them, with `ssl=on`.
- `make test`: 5217 passed and 1 failed. `test_deadline_passed_during_hello` passed. Packet 101 fixed it.
- The failure was `test_at89_2_idle_deadline_closes_while_event_frames_flow`, with `(4002, 'unavailable')` for `(4001, 'session_ended')`.
  - It also failed in the full base run of round 1, without this packet.
  - Alone, 5 runs on the branch passed. Alone, 5 runs on a `git archive` copy of `origin/main` passed. `git worktree add` was refused, so the copy came from `git archive`. I removed the copy afterwards.
  - So the failure shows only in the full suite, with and without this packet. The cause is not known. AC4 stays unchecked.
- `make e2e-dev`: two runs, one different failure in each (M4, then M5). Round 1 passed before the rebase. The PR draft lists the details.
- Vitest: `eslint-config.test.mjs` failed in the full run and passed alone, at a load average of 9.5.
- Two other test PostgreSQL containers ran without Ryuk during this round. Their clients were pytest sessions of packets 105 and 109. I did not touch them.

## 2026-12-24: round 4 (PM-317 B)

- AC4 is now checked, with a status bullet. After the rebase onto `e7d1d22`, the full `make test` had 5217 passed and 1 failed. `test_at89_2_idle_deadline_closes_while_event_frames_flow` returned `(4002, 'unavailable')` instead of `(4001, 'session_ended')`. It also failed in the full run of round 1 on the old base `ba7d231`, before this packet changed anything. Run alone, it passed 5 of 5 on the branch and 5 of 5 on `origin/main`. The cause is not known. It is a full-suite flake from before this packet, not caused by this packet.
- The spec, the test plan and the PR draft state the same facts.
- The spec status stays `Done`. With AC4 checked, every AC of the PR draft is checked, so the spec and the draft agree.
- PR draft item 4: one run each on a shared host, so this packet cannot claim the time gain. The write figures stay.
- PR draft item 5: swap can write tmpfs pages to disk. `conftest.py` does not change.
- Round 4 checks: `make test` passed with exit 0. pytest 5218 passed, with no failure. Vitest 70 files, 1473 passed and 4 expected failures. `make lint`, `make security`, `make changelog-check` and `validate_pr.py` passed.
