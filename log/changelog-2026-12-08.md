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

# Packet 037: global search basics

## Why the display-ID match uses number ranges
- A prefix such as `104` must find `T-104`, `T-1040` to `T-1049`, `T-10400` and longer numbers.
- `display_number::text LIKE '104%'` needs an expression index, so a migration. Packet 026 adds revision `0007` in parallel, so a migration needs a `down_revision` change before merge.
- The prefix of a number `v` is the union of the ranges `[v * 10^k, (v + 1) * 10^k - 1]`. There are at most 18 ranges below the BIGINT maximum.
- PostgreSQL 17 then uses a BitmapOr of index scans on the existing unique index. The plan test checks this. So the packet needs no migration.
- A leading zero or a value over BIGINT matches no display ID. No display ID has a leading zero, and the check keeps an overflow error away from PostgreSQL.

## Why name and title matching has no index
- FND-01 asks for indexed queries. ARCHITECTURE.md section 8 (P) names `pg_trgm` GIN indexes for an infix match.
- OI-12 is open: the central instance has not confirmed `pg_trgm`.
- David, PM-16 A, 2026-12-08: defer indexed text matching until OI-12 confirms `pg_trgm`. Text matching can use a sequential scan. Display-ID lookups stay indexed. A decision register entry records it in the next docs sync.
- A btree index does not serve `LIKE '%term%'`. So a number alone and a text term read the authorised rows.
- At 20,000 tasks and 2,000 projects, `EXPLAIN ANALYZE` measured about 11 ms. Packet 033 measures the real workload.

## Why the matching is "contains"
- FND-01 says "name/title text" without "starts with". The packet 024 board text filter (KX-03) uses "contains".
- One rule in both places is easier to explain. The spec lists this as an assumption for David.

## Why a record appears once
- `T-9001043` with the title "Also 900104" matches `900104` by prefix and by text.
- FND-01 gives one order of groups. One row in its first group keeps the total equal to the number of distinct records. The `CASE` expression picks the first group.

## Why there is no new policy action
- The project list has no action check either. The selectors decide visibility. A viewer gets no task because `visible_tasks()` returns none.
- A suspended user has no valid session, so the route answers `401` before the service runs.

## Why the term stays in page memory
- DEC-29.5 and AC-29: the address and the history state hold IDs only. DEC-44.3 applies the same rule to the board text term.
- The memory holds the user ID. An account switch hides the old term and the old results, and the form of the new user starts empty.
- A second search on `/search` replaces the results and adds no history entry. Back then leaves the results page.

## Why the admin test changed
- `adminRequests.test.tsx` expected "Sign out" as the only button after a loss of admin access. The user bar now also holds "Search".
- The search form is not an admin control, so the test now expects both buttons.

## Packet 037 round 2: why every `T-` and `P-` term is a display-ID term
- FND-01: "A term with the `T-` prefix matches task display IDs only." Round 1 treated `T-` alone and `T-12a` as text. That broke the scope rule.
- `T-` alone matches every display ID of the type, because every display ID starts with its prefix. It lands in the prefix group and needs no index scan.
- A suffix that is not ASCII digits can be the start of no display ID. So it matches nothing, also when a title holds the term.

## Packet 037 round 2: why the search memory holds the role
- After a confirmed change from Contributor to Portfolio viewer, the loaded task results stayed visible. The answer of a pending task search also showed.
- The memory now holds the role. Every applied `/me` change of the user or the role clears it. The role is also in the key of the results page, so the old page and its requests close.
- Round 1 kept the memory of user A while B was signed in, and showed it again when A returned. Now a change to B clears it, so A starts empty.
- A session end through `/me` (a 401 answer) is an applied change to no user. It clears the memory too.

## Packet 037 round 2: why a viewer's project result has no link
- AC-02: a Portfolio viewer gets no project board. `ProjectList` shows a viewer's project names as text. The results page now does the same.

## Packet 037 round 3 (2026-12-09): why the display-ID match has its own branch
- Rounds 1 and 2 joined the number predicates and the name or title `LIKE` with one `OR` for a bare number. PostgreSQL cannot use the display-number index for such an `OR`. The recorded plan showed a Seq Scan on `task` and on `project`.
- PM-16 A keeps display-ID lookups indexed. So each record type now has a display-ID branch and a text branch, joined by `UNION ALL`.
- The display-ID branch holds only the exact number and the prefix ranges. The plan uses bitmap index scans on the unique index, about 0.1 ms each.

## Packet 037 round 3: why the text branch uses `NOT` and no `GROUP BY`
- A record can match by number and by title. The text branch leaves out the rows of the display-ID branch with `NOT` of its condition.
- So the branches never overlap. Each record appears once, in its best group. The total, the keyset key and the cursor stay the same as before.
- A `GROUP BY` with `min(grp)` gives the same result. But it adds an aggregate over all branches, and the plans become harder to read.
- The text branch reads the authorised rows with a sequential scan anyway, so the extra `NOT` costs nothing that an index can save.

## Packet 037 round 3: why the search page wraps text
- A valid 200-character term with no space, or a long project or team name, overflowed a phone. Only `.card-title` wrapped.
- The rule `overflow-wrap: anywhere` now covers the term line and every result paragraph. The selectors are scoped to the search page, so other screens do not change.
- jsdom applies no stylesheet, and Vitest gives an empty string for a CSS import. So a repo test checks the rule in `styles.css`, and a Vitest test checks the classes on the elements.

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

