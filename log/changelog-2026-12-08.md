# Packet 036: a responsible-team change is an access change

## Why the update restarts once (round 2)
- Round 1 selected the lock mode from the body alone. A body with `team_id` took `disclosure_revision` `FOR UPDATE`, also for the current team.
- The review (finding 1) applied the brief: a same-team body keeps the `FOR SHARE` path. The brief wins over the broader packet 025 wording.
- The update knows the current team only after its first read, and that read runs after the `disclosure_revision` lock. DEC-29.4 forbids a later switch to `FOR UPDATE`.
- So the update runs a shared attempt first. When the first read shows another team, the attempt raises `_AccessChangeNeeded`. `run_protected_write()` does not retry this error, so the transaction rolls back and the error reaches `update_task()`.
- `update_task()` then runs the whole update once more with `access_change=True`. A second restart cannot happen, because the restart runs in the access-change mode.

## Why the shared attempt decides before any other lock
- The brief said "when the locked task row shows" another team. The unlocked first read gives the same answer here.
- Every team change now holds `disclosure_revision` `FOR UPDATE`. So no team change can commit while the shared attempt holds the row `FOR SHARE`. The first read therefore shows the committed team.
- The attempt then needs no project, column or task lock that it gives back. A deadlock between the attempt and other writes is not possible.

## Why the restart repeats every check
- A write can commit between the two transactions. The restart reads the task again and checks the team, the authority and `If-Match` again.
- A racing team change also raises the detail revision. So an old `If-Match` gives `409`. A current `If-Match` takes the same-team path with no increment.
- The brief mentions `412`. The update on `main` has no `412`: a stale `If-Match` gives `409` with the current detail (packet 019). The packet keeps `409`.

## Why the audit changed (round 2)
- The review (finding 2) found operator writes that the round 1 audit missed. They are the `dev-seed` grant inserts in both fixtures and the membership restore in `_seed_teams`.
- The new table comes from a grep of `api/src/pm`. It found every write on `project_access_grant`, `team_membership`, `team`, the `user` role and state columns, `task.team_id` and `task.project_id`.
- All operator writes run outside `run_protected_write()`. The packet lists them and does not change them.

## Why the increment comes last
- The increment runs after every check and after the task write and its events. A refused update raises before it. The whole transaction rolls back, so a refusal never increments the revision.
- The transaction already holds the row `FOR UPDATE`, so the `UPDATE disclosure_revision` takes no new lock.

## Why the tests hold after the increment
- The concurrency tests patch `bump_disclosure_revision` in `edit.py` to wait after it runs. At that point the team change holds every lock that it takes. This makes the order of the two writes certain.
- A move of an unrelated task must also wait. This shows the order through `disclosure_revision`. On the same task, the task row lock alone already orders the two writes.
- The tests cannot use the packet 019 barrier helper (`_overlap`) for team changes. The second request now waits for the `disclosure_revision` lock and never reaches the barrier.

## Audit of the AC-25 rule 20 writes
- The API writes for membership, retirement, role and suspension already run with `access_change=True` and increment the revision.
- The operator commands `admin-bootstrap` and `dev-seed` write roles, grants and memberships with no increment. The spec audit lists each write with its file and function.
- `users/service.py` `_write` takes the exclusive lock also for a request that changes nothing. It bumps nothing. The packet reports it and does not change it.

# Packet 026: the outbox and the live hub core

## Why the collector lives on `WriteAuthority`
- Every work function of `run_protected_write()` already receives the authority. A field there reaches every write without a new argument in the routes.
- `run_protected_write()` creates a new authority for each attempt. A retried attempt therefore never keeps the events of a failed attempt.

## Why `bump_disclosure_revision()` writes `access.changed`
- ARCHITECTURE.md 6.4 says that every disclosure revision increment publishes `access.changed`. When the helper writes the event, no caller can increment without it.
- The caller passes the payload, because only the caller knows the change. The hub of packet 028 reads the state before and after the change from it (spec 025, section d, affected views).
- Packet 036 named a helper with no change in `edit.py`. That form cannot carry the old and new team, so `edit.py` passes them.

## Why `delete_session()` sends `session_ended`
- `logout()` and `callback()` both call it. One place covers sign-out and a sign-in that replaces a session.
- The function deletes with `RETURNING id`. It notifies only when a row went, so an unknown token sends nothing.
- `purge_sessions()` and `suspend_user()` send no `session_ended`, as spec 025, section d2, states.

## Why one INSERT for each event
- The SQLAlchemy "insertmanyvalues" path can join rows in one multi-row statement. PostgreSQL does not document the order of `nextval()` across the rows of one statement.
- Separate statements run `nextval()` in the order raised. A write has at most a few events.

## Why the hub reads through the engine
- psycopg holds the connection lock while `notifies()` waits. A read on the `LISTEN` connection then waits until the generator ends.
- The hub uses `notifies(timeout=1, stop_after=1)`. It returns at the first notification or after one second, and then the hub reads. This gives the read on each notification and the 1-second read of spec 025, section c.

## Why the `LISTEN` connection uses the engine's connect arguments
- `engine.dialect.create_connect_args(engine.url)` gives the same host, database, user and `sslmode` as the pool. The hub adds `driver_connect_args()`, so TLS and `gssencmode` follow the same rules (DEC-31.5).
- The log shows the error class only. A psycopg error text can hold the host or the user.

## Why column events carry `boards`
- A reorder changes the order of one board only. Without the key, the hub of packet 028 can send `column.changed {order}` to the other board, which did not change.
- Create, move, edit and assignee writes name every board that shows the task: the team board, and the project board for a project task.

## Why the tests start no hub by default
- The `app` fixture calls the ASGI application without the lifespan. The hub starts only in `test_live_runtime.py` and in the tests that start it themselves.
- The outbox has no foreign key, so `clean_identity` does not empty it. Each test reads the rows after the highest `pos` that it saw first.

## Migration order with packet 037
- Packet 026 adds revision `0007` with `down_revision` `0006`. Packet 037 runs in parallel and uses `0008` with `down_revision` `0006` if it needs a migration.
- Hermes re-points the `down_revision` of the packet that merges second, before its PR merges.

## Codex round 2 (packet 026)
- Finding 1: a reorder to the place where the card already is published `column.changed {order}`. Spec 026 says that a write that changes nothing publishes nothing.
- The fix compares the task IDs of the whole column in `(rank, id)` order before and after the write. This is the order that every reader sees.
- A comparison of the new key with the old key does not work. A respace or a repair can change keys and keep the order. A drop between the current neighbours also gets a new key.
- The reorder already locks every task row of the column (`lock_task_rows()`), so the two extra reads see a stable column.
- Finding 2: the concurrent publisher test holds publisher A inside the commit step, after its insert. Then B must wait on the outbox advisory lock. The test finds this wait in `pg_stat_activity`, so it needs no sleep.
- Finding 3: the STE check flagged 6 long sentences. A local check of every added Markdown line found one more, in `CHANGELOG.md`. The README grant line is inside the fenced SQL block, and `test_readme_grants_match_migrations` parses that block. So the line did not change.

## Codex round 3 (packet 026, 2026-12-09)
- Finding 1: `column_order()` counted archived tasks. A reorder past an archived card then changed the compared order, but no board showed a change.
- The comparison now leaves out archived tasks only. Every rank calculation still counts them, so the keys stay correct.
- Tasks that some actors cannot read stay in the comparison. A reader with access sees their order.
- The other no-op checks of this packet compare the written row itself: the task, the assignment, the user, the membership or the team. None of them counts other rows.
- Finding 2: a half-open TCP connection raises no error, so `notifies()` waits forever without a sign. The hub now runs `SELECT 1` on the `LISTEN` connection every 10 seconds.
- The liveness query runs as its own task. When 5 seconds pass with no answer, the hub closes the connection first. The cancel path of psycopg itself can wait up to 10 seconds on a dead socket.
- The hub no longer uses the connection as a context manager. On an error, `__aexit__` tries a rollback over the network, which can hang on a dead peer.
- libpq keepalives go on the `LISTEN` connection only. The pooled engine keeps its settings.
- Finding 3: `PAYLOAD_KEYS` in `pm.live.outbox` is the one key list. The collector raises on a payload outside it, and the hub drops such an event.
- The hub logs the event ID and type, or the channel, but never a payload value. A payload can hold a field value only through a defect, and the log must not copy it.
- The database check allows only the five event types. The unknown-type test therefore removes one type from `PAYLOAD_KEYS` for its run.
- Finding 5: a run of the new tests against a `git archive` copy of `main` showed that no new test passes on `main`. The round 2 test plan said that two tests pass there. That was wrong.

## Round 4 (packet 026, 2026-12-09)
- Finding 3: a hub that stopped during a liveness probe left the probe task running. The probe now ends in a `finally` block of `_check_alive()`.
- The block closes the socket first, then cancels and awaits the task. So psycopg does not send its own cancel request.
- `run()` clears `listening` in a `finally` block, so a stopped hub never reports that it listens.
- Finding 4: psycopg sends `timedelta(hours=24)` as "1 day". Across a daylight-saving change in the session time zone, "1 day" is 23 or 25 hours.
- The cutoff is now the SQL literal `interval '24 hours'`, which is always 24 hours.
- The test cannot move `now()`. So it builds a POSIX time zone whose summer time began 12 to 13 hours ago.
- Finding 5: PostgreSQL 17 adds the `MAINTAIN` table privilege. The outbox privilege test checks that the runtime role does not have it.
- David answered PM-20 A. The hub payload value check and the stall detection stay best effort. The spec and the PR draft record both risks.

