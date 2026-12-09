## Summary
- Packet 026 is the first build packet of the live updates design (spec 025, "Build plan" 026). DEC-45 ("all A", David Tidey, 2026-12-08) and ADR-0009 (Accepted) approve the design.
- API only. No route, answer, web or dependency change. No client transport: a test interface of the hub receives the events.
- Migration `0007`:
  - the table `outbox` (`id`, `pos`, `created_at`, `event_type`, `payload`) with `uq_outbox_pos`, `ck_outbox_event_type` and `ck_outbox_payload`
  - the sequence `outbox_pos`, owned by `outbox.pos`
  - runtime grants: `SELECT`, `INSERT` and `DELETE` on `outbox`, `USAGE` on `outbox_pos`. No `SELECT` or `UPDATE` on the sequence.
- The publishing path (ARCHITECTURE.md 6.2, DEC-37.10):
  1. The work function of `run_protected_write()` adds events to `WriteAuthority.events`. Each attempt has its own collector.
  2. After the work function, `publish()` runs `SET CONSTRAINTS ALL IMMEDIATE` and `SET LOCAL lock_timeout = '2s'`.
  3. It takes `pg_advisory_xact_lock(<outbox order key>)`.
  4. It inserts each event with `pos = nextval('outbox_pos')`, in the order raised.
  5. It runs `pg_notify('outbox', '')`, and the transaction commits.
  - A write with no events takes no lock. A rejected write rolls back with its events. A lock timeout uses the existing retry path, then `503`.
- The events (spec 025, section c):
  - task create, move, edit and the assignee writes: `column.changed` and `task.changed`, and `notifications.changed` for a notified assignee. Create publishes `column.changed` only
  - task reorder: only `column.changed {order}` for the reordered board, and only when the non-archived column order changes
  - every disclosure revision increment: the internal `access.changed` event and `NOTIFY disclosure_changed`. This covers role, suspension, reactivation, membership add and remove, team retirement and the team change of packet 036
  - sign-out and a sign-in that replaces a session: `NOTIFY session_ended` with the session row ID, from `delete_session()`.
- The hub loop (`pm.live.hub.LiveHub`):
  1. It opens one psycopg connection in autocommit mode, outside the pool, with the engine's URL and TLS arguments. It runs `LISTEN` on `outbox`, `disclosure_changed` and `session_ended`.
  2. At the first start, it sets the cursor to the highest committed `pos`. There is no replay.
  3. It waits for a notification for at most one second. It gives `disclosure_changed` and `session_ended` to the receivers as signals.
  4. It reads `pos > cursor ORDER BY pos` in batches of 500 through the runtime engine, gives each event to the receivers and moves the cursor. The hub skips a gap.
  5. After a database or network failure, it waits 1 second, doubling up to 30 seconds. It reconnects, keeps the cursor and reads the missed range first.
  - `HubEvent` holds `event_id`, `event_type` and `payload` only. No `pos` leaves the hub.
- The outbox purge deletes rows older than 24 hours, at start-up and every hour, in the API lifespan (DEC-45.10, DEC-45.17). It logs one line with the count.
- `README.md` lists the two new manual runtime grants.
- `bump_disclosure_revision()` now takes the collector and the change payload, so no caller can increment the revision without `access.changed`.

## Spec
- Spec: `docs/specs/026-outbox-hub.md`
- Test plan: `docs/test-plans/026-outbox-hub.md`
- PR draft path: `.ai/pr-description/026-outbox-hub.md`
- Requirements covered:
  - DEC-45.3, DEC-45.4, DEC-45.6, DEC-45.8, DEC-45.10 and DEC-45.17 (C)
  - DEC-37.10, DEC-29.1, DEC-30.2 and DEC-31.5 (C)
  - AC-25 rule 20, AC-27 rules 6 and 14, AC-28 (C)
  - AT-133, the outbox part (C / P)
  - OI-12 and OI-13 (O).

## Acceptance Criteria
- [x] AC1: Migration `0007` creates `outbox` and `outbox_pos`. The runtime role has exactly `INSERT`, `SELECT`, `DELETE` on the table and `USAGE` on the sequence. Downgrade and upgrade work. Autogenerate finds no difference.
- [x] AC2: `run_protected_write()` collects the events and writes them before the commit under the outbox lock with a 2-second `lock_timeout`, in the order raised, then sends `NOTIFY outbox`. No events: no lock, no notification. A rejected write writes nothing. A lock timeout gives the retry path and `503`.
- [x] AC3: Each Increment 2 write writes exactly the listed events in the listed order, as the runtime role. A write that changes nothing writes no event. A reorder compares the non-archived column order.
- [x] AC4: Every increment writes `access.changed` and sends `NOTIFY disclosure_changed`. An operational-task team change writes `access.changed` with the old and new team. An old-team write that waits on the team change gets `404` and writes no outbox row.
- [x] AC5: Sign-out and a replacing sign-in send `NOTIFY session_ended` with the session row ID only. A sign-out without a session row sends nothing.
- [x] AC6: Payloads hold only the listed keys, no text and no `pos`. No hub message holds `pos`. The hub drops and logs a bad event or a malformed signal.
- [x] AC7: The hub starts at the highest `pos` and gives every later event once, in `pos` order. It skips a gap and reads every second. Two concurrent publishers commit in lock order. After a lost or silent `LISTEN` connection, the hub reconnects and gives the missed events. It gives the two signals.
- [x] AC8: `purge_outbox()` deletes rows older than 24 hours and keeps newer rows, as the runtime role. It runs at start-up and every hour and logs the count. A failed run does not stop the timer.
- [x] AC9: The API lifespan starts and stops the hub and the purge timer. `CHANGELOG.md`, the log entry, the test plan and this PR draft describe the change.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - No route or answer changes. The policy checks do not change. The outbox step runs after every check, so a denied write writes no event.
  - Data exposure: payloads hold identifiers, workflow states, change kinds, field keys and role names only (DEC-29.1). `access.changed` and `pos` stay inside the server (AC-27 rule 14). No client transport exists yet.
  - Secrets: the `session_ended` payload is the session row ID, never the token or its hash. The hub logs the error class only, never a connection string.
  - Database privileges (OI-12): new grants on `outbox` and `outbox_pos` only, asserted exactly. `LISTEN`, `NOTIFY` and advisory locks need no grant.
  - Network: one more long-lived database connection for `LISTEN`, with the same TLS rules as the pool (DEC-31.5, OI-13).
  - Input: the channel names are constants, and the statements use bound values.

## Round 5 (Hermes, David's PM-21 A)
- Finding 1: `PM_RUNTIME_DATABASE_ROLE` now refuses the reserved role names `public`, `none`, `current_role`, `current_user` and `session_user`, and the `pg_` prefix (`api/src/pm/config.py`, `runtime_role_allowed()`). Migrations 0002 to 0007 grant to this role, so a `GRANT ... TO public` is no longer possible.
- Finding 2: `test_logout_without_session_sends_nothing` now sends the CSRF token of the unknown cookie. That sign-out reaches the route and answers `204`. The sign-out without a cookie answers `403` from the CSRF check.
- Test first: the reserved-name cases of `test_adversarial_runtime_role_name_refused` failed at `5c74706` and pass now.
- Findings 3, 4 and 5 are open risks (David, PM-21 A). Finding 6 needs no change (PM-20 A).

## Round 4
- David answered PM-20 A on 2026-12-09. Findings 1, 2 and 6 do not change code. "Open Risks" records findings 1 and 2.
- Finding 3: a stopped hub ends its liveness probe and clears `listening`. Refer to `api/src/pm/live/hub.py:121` (`run()`) and `api/src/pm/live/hub.py:211` (`_check_alive()`).
- Finding 4: the purge cutoff is the exact `interval '24 hours'`. Refer to `api/src/pm/live/purge.py:23` and `api/src/pm/live/purge.py:29`.
- Finding 5: the exact-privilege test of `outbox` also checks `MAINTAIN` (`api/tests/test_outbox_migration.py:46`).
- Finding 7: the summary line above now says that a reorder publishes only `column.changed {order}`.
- Test first: `test_stop_during_probe` and `test_purge_exact_hours_across_dst` failed at `f6a18a0` and pass now. The `MAINTAIN` checks passed at `f6a18a0` too.

## Codex round 3
- Finding 1 (blocking, AC3): the reorder comparison leaves out archived cards. A reorder past an archived card, to the same visible place, publishes nothing. Rank calculations still count archived cards.
- Finding 2 (blocking, AC7): the hub runs `SELECT 1` on the `LISTEN` connection every 10 seconds. No answer within 5 seconds takes the reconnect path. libpq keepalives apply to that connection only.
- Finding 3 (blocking, AC6): `PAYLOAD_KEYS` in `pm.live.outbox` is the one key list. The collector refuses a payload outside it. The hub drops and logs such an event, and a malformed signal.
- Finding 4: the rollback test also checks that no `access.changed` row and no notification remain.
- Finding 5: the test plan now records a run of the new tests against `main`. No new test passes there. The round 2 claim about two session tests was wrong.
- Test first: the 10 new failing cases failed at `c926308` and pass after the fixes. The test plan lists them.
- Generalising check for finding 1: the other no-op checks compare the written row itself. None of them counts archived or hidden rows.

## Codex round 2
- Finding 1 (blocking, AC3): a reorder to the place where the card already is no longer publishes. The reorder compares the column order before and after its write. Tests cover both boards: 10 no-op cases and 2 real-change cases.
- Generalising check: every write of the spec table has a test for its no-op form. The new tests are the same-team and empty edit bodies, a reactivation of an enabled user, a removal of a non-member and a second retirement. None of them publishes.
- Finding 2: `test_concurrent_publishers` shows that a second publisher waits on the outbox lock and commits after the first. It also shows the gap skip when the first rolls back.
- Finding 3: the long sentences of the spec, this draft and `CHANGELOG.md` are split. The README grant line stays: it is inside the fenced SQL block, which `test_readme_grants_match_migrations` parses.

## Validation
- Final runs (round 4), on the final code, in a private virtual environment (`UV_PROJECT_ENVIRONMENT` under `/dev/shm`) with the worktree `api/src`:
  - `make lint` passed: Ruff, `ruff format --check`, mypy strict (205 files), import-linter with 4 contracts kept, `tsc` and ESLint.
  - `make test` passed: pytest 2648 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers. Vitest 24 files and 477 tests passed. The web build and `check:no-eval` passed.
  - `make security` passed: Bandit clean, pip-audit found no known vulnerabilities, npm audit found 0 vulnerabilities in `web/` and `e2e/`.
  - `make precommit` passed (ruff and ruff-format).
- The first full run, with the shared `.venv`, found 3 failures:
  - the README grant list and the head revision in `test_database.py`. A later commit fixes both.
  - `test_contracts_kept`. That test removes `PYTHONPATH`, so its `lint-imports` loaded `pm` from another checkout through the shared `.venv`. It passes in the private environment.
- The packet adds 90 API cases in 8 new test files and the helper module `outbox_support.py`. It changes 4 existing test files: `test_protected_write.py`, `test_task_team_access.py`, `test_migration_metadata.py` and `test_database.py`.
- `make e2e-dev` did not run. The brief excluded it.
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `3896e0b` as the base.
- The shared `.venv` did not change. The tests never connected to `pm_app_dev`.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Migration order with packet 037
- Packet 026 and packet 037 run in parallel from main `3896e0b`. The newest migration on `main` is `0006_task_detail`.
- This packet adds revision `0007` with `down_revision` `0006`.
- If packet 037 needs a migration, it adds revision `0008` with `down_revision` `0006` for now.
- Hermes re-points the `down_revision` of the packet that merges second to the head of the first, before its PR merges. Alembic then keeps one head.

## Open Risks
- Hub payload values (David, PM-20 A, 2026-12-09). The hub checks payload key names but not their values. This check is best effort.
  - The controls: only the server's own event builders write the outbox, and the collector checks the keys.
  - Nothing reaches a client before packet 027.
- Hub stall detection (David, PM-20 A, 2026-12-09). Stall detection is best effort in this packet.
  - The hub can still stall while it sets up `LISTEN`, or while it reads the outbox through the pool.
  - The liveness probe can delay the 1-second outbox read for up to 5 seconds.
- A test database URL with `connect_timeout` stops the hub with a duplicate-keyword error (`hub.py:128`). Production URLs are not affected unless they set it (David, PM-21 A, 2026-12-09).
- The daylight-saving purge test picks a wrong time zone change only when it runs on 29 February (David, PM-21 A, 2026-12-09).
- The move example in the spec has no expected revisions, so the request as written gets a `422`. The example is wrong, not the route (David, PM-21 A, 2026-12-09).
- OI-13 stays open. Production needs one direct or session-pooled `LISTEN` connection to the central instance. The API now needs the pool plus one connection.
- The outbox lock serialises the last step of every write with events. DEC-37.10 requires a measurement on the central instance before the Increment 2 live acceptance (packet 033).
- The development stack (`api-dev`) now opens the `LISTEN` connection at start-up and runs the hourly purge on its database. A database without migration `0007` gives a logged hub error and a retry loop until the migration runs.
- The hub gives events to receivers only. Nothing consumes them until packet 028. The cursor work is small, but it runs every second.
- `bump_disclosure_revision()` changed its signature. A later access-change write must pass the collector and a payload.

## Follow-ups
- ARCHITECTURE.md 6.2: the outbox order key, the payload keys of spec 026 and the `boards` key.
- ARCHITECTURE.md 7.5: `policy.bump_disclosure(tx)` is `bump_disclosure_revision(connection, events, change)`.
- ARCHITECTURE.md 6.4: `delete_session()` sends `session_ended` for sign-out and sign-in.
- Packets 027, 028, 031 and 035 use the parts of this packet as the spec lists.

## Questions for David
- None. Spec 025 and DEC-45 decide every point of this packet.
