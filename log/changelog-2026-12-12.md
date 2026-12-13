# Packet 028, review round 3

## Why three rules instead of one more guard
- Rounds 1 and 2 found new cases of one class: a race between the access watcher, the hub, the fan-out, the queue and the writer.
- Each case was one of three faults:
  - a value read before an `await` and used after it
  - two reads in different snapshots
  - a frame that is not tied to a completed check.
- Spec 028 now states three rules, R1 to R3, and maps every path to them. Each round 3 finding is a case of one rule.

## Why a merge stays in place and only ready items count
- A merge that moved the frame to the tail let a hidden duplicate delay a readable frame. A closure at a ceiling of all items let hidden traffic close the connection.
- Rule R2: a pending item never changes the order or the closure count. So a merge keeps the position, and the slow-client closure counts only ready items.
- The P limit of 500 frames or 1 MiB still decides the closure for ready items. A queue of control frames alone still closes at once. No documented rule changes.
- A merge in place still keeps the position of the first item. When that item was hidden and the merged one is readable, the readable frame leaves earlier than its own position. It never leaves before its own event reached the queue. This is a known limit.

## Why pending items over the ceiling fold into a refetch
- `push()` runs in the synchronous fan-out, so it cannot wait for a screen. Without a bound, distinct pending items (for example `task.left_board` with task IDs) can possibly fill the memory.
- Over the ceiling, a pending item folds into one `view.refetch {sub}` of its subscription with all the folded checks. The refetch leaves only when one check passes, so it shows nothing that the folded frames do not show. One refetch for each subscription bounds the memory.

## Why the hub wait target comes from the decision snapshots
- The target was read before the user snapshots. A team move that committed between the two reads was in the decision but not in the target, so the closure went first.
- A change commits its revision and its events together. A target read in the same snapshot as the decision therefore covers the events of every change that the decision saw.

## Why each change keeps its outbox position
- An inbox that subscribed after a change already reads the state after it. A refetch for that change shows the client nothing new and repeats a past event.
- The hub names each event by its cursor while the receivers run. The watcher stores that position with the payload, and an inbox counts only the changes after its own cutoff.

## Why a subscribe waits for the first hub cursor
- The hub starts at the highest position at its start. A subscribe snapshot before that start can have a lower cutoff, and the events between the two never reach it.
- A wait of at most 5 seconds is simpler for the client than a new error code. After the wait, the connection closes with `unavailable`, and the client reconnects.

## Why the screen copies its checks
- `push()` can merge new checks into an item while the screen waits for PostgreSQL. The old code read the check counts again after the query, so one item used the results of the next one.
- The screen now copies the checks of each item before the query. A result applies only to an item whose checks did not change. A changed item stays pending, and the next screen decides.

# Packet 028, review round 4 (David, PM-85 A)

## Why the examination reads the access changes in its snapshot
- The watcher copied the changes that the hub gave before it opened the user snapshot. A change that committed between the two was in the snapshot but not in the copy, so the state before was wrong.
- Each user snapshot now reads the `access.changed` rows of the outbox after the position up to which each inbox was examined. The hub events only wake the watcher.

## Why a subscribe checks the hub cursor in the step that registers it
- The hub gave events after the subscribe snapshot while the subscription was not in the topic index. Those events reached no one.
- One synchronous step now compares the hub cursor with the cutoff and registers. A cursor past the cutoff means a missed event, so the snapshot runs again. A slow snapshot gets at least one retry. After that, a fixed bound applies, and the connection fails closed.

## Why an item merges only into an item that holds all its checks
- A merge in place kept the position of the first item. When that item was hidden, the readable frame moved ahead of another readable frame.
- When the queued item holds every check of the new item, it leaves whenever the new item leaves, and not later. So that merge changes nothing that the client sees. Any other identical item queues on its own, and the hand-off sends the first one that passes.

## Why the retained checks have a bound
- A folded refetch collected one check for each folded event, with no limit.
- A frame now retains at most 64 checks, and the pending ceiling counts each one. At the bound, the refetch keeps the check of its topic. This is an Open Risk: under load, the refetch can leave for a readable topic whose events were all hidden.

## Why the scope events queue before a late closure
- AC11 needs the scope frame before the closure. A hub later than the 2-second wait let the closure go first.
- The user snapshot reads the frame events of each closing topic after the hub cursor. At apply, the watcher queues those that the hub has not given. The subscription leaves the index in the same step, so each event reaches it once.

## Why a closure has a delivery deadline
- A hand-off can wait on the session row lock with no bound (DEC-37.15). A queued closure then waited too.
- A timer fires 2 seconds after the closure queues. If the closure is still in the queue, the connection closes with `unavailable`. The close request cancels the waiting hand-off.

## Why further cases are Open Risks
- David decided PM-85 A: this is the last round, and further race cases of this class are non-blocking.
- The real control is the check before send under both locks, with the fail-closed deadline. A race case can give an extra frame, an extra refetch or a late closure. It cannot give a frame that the check before send denies.

# Packet 045, KX-06 in the task create form

## Why the form reuses the board people route
- The brief allowed a new candidate read by team and project. For a project task, the candidates do not depend on the team (TK-03.P: "Project-task assignment does not require membership of the responsible team").
- `GET /api/v1/projects/{project_id}/board/people` (packet 024) returns `eligible_project_people(project_id)`. That is the exact candidate set of a project task. It reads its actor in its snapshot (packet 039).
- The form exists only on the project board. A new route duplicates the read, its cursor and its inventory entries for no gain. The team board form (Increment 3) needs the operational candidates, so that route waits for it.

## Why the assignee check comes after the create authority
- A viewer or an actor who cannot create in the project must learn nothing about people. So the order is: role, project, team, `authorize()`, then the people.
- An ineligible and an unknown ID get the same body as the assignee add. So the create tells the actor nothing beyond the eligible list, which the actor reads already.

## Why the `user` rows are locked before the task insert
- The task insert checks the foreign key `created_by` and takes `FOR KEY SHARE` on the actor row. With assignees, a later lock of a lower assignee ID breaks the ID order of DEC-29.4 step 5.
- So `lock_users()` runs after the column locks and before the insert, with the actor and all assignees in one statement. Every later foreign key check finds its row held. The recorder test shows the exact records in both ID orders.
- A create without assignees skips the lock, so its packet 035 records do not change.

## Why the create emits no detail events for its assignees
- The assignee add emits `column.changed {detail}` and `task.changed {detail}` so that open boards and task pages reload.
- No client can hold the page or the card of a task that did not exist before the commit. `column.changed {created}` already reloads the To Do column with the assignees.
- `notifications.changed` stays, because an assignee's inbox and unread count exist already.

## Why 100 assignees at most
- KX-06 sets no limit. A bound keeps one request and one transaction small. BK-01 uses 100 for one bulk selection, so the same number is easy to explain.

## Why Create waits for the notes
- KX-06 says "Show owner/team/visibility implications before the user saves". A form that saves while the notes are missing breaks that rule.
- A failed project read shows a message and "Try again". A window focus reloads it too.

## Why the notes name no grantee
- Every project reader reads the owner and the visibility (`ProjectView`). The grant list is for the owner and administrators only (AC-12). So a restricted project note says "the people and teams with access" without names.

## Packet 045 review round 2: why the form keeps only confirmed people
- The first version hid a person that a reload removed, but kept the person in the state. A later failed reload showed the person again and sent the ID.
- The rule now: the form shows and sends only people that the last successful list confirmed. A `404` or `403` means access loss, so the choice clears.
- A plain failure keeps the last successful list. The server still checks every ID, and the form sends nothing that the server never confirmed.
- The state update runs during render when the people answer changes. This is the React pattern for state that follows an input, and it needs no effect.

## Packet 045 review round 2: why the notes now state each full condition
- A note that shortens a rule tells the user something false. For example, an owner of one project alone cannot move the task to another project.
- So each note states the full AC-15, AC-17, AC-02, AC-03 and AC-04 condition. The owner note also states LIF-03, because the server checks it on every move.

## Packet 045 review round 3: why the project read also clears the people
- The people list belongs to the project. When the project read answers `404` or `403`, the user lost access to the project and so to its people (AC-29).
- A people reload can fail with `500` or still wait. So the form cannot wait for the people read to clear the names.
- After an access loss, a late successful people answer does not show the list again. A people read must follow a successful project read. The form asks for it at once.

## Packet 045 review round 3: why a queued create checks the notes again
- A create can wait in the board queue behind a Refresh. A reload can change the people or the notes in that time.
- The create builds its body when it starts, from refs, as it reads the CSRF token. So it never sends a person that the form removed.
- The user confirmed the notes that the form showed at Create. When they changed, the create sends nothing and asks the user to read them again.
- No new loading state in `useApiData`: the check compares the last successful answers only. The server checks eligibility in the write transaction for the race after the send.

# Packet 044: drag to another column with a drop position

## Why the drop position is part of the move
- KX-08 says that dragging and Move to invoke one narrow workflow operation. A second route for a drag breaks that rule.
- So `POST /api/v1/tasks/{task_id}/move` takes an optional `drop` object. Without it, the move is the packet 012 move.

## Why the drop reuses the reorder neighbour model
- KX-10 decides the answers when a named neighbour left. One model keeps one behaviour for the drag within a column and the drag to another column.
- The helpers moved from `reorder.py` to `placement.py`. `reorder.py` imports `service.py`, so the move service cannot import `reorder.py` without an import cycle.

## Why cards stay draggable while sorted
- KX-11 turns off "drag to reorder within a column" while sorted. It also says that a move to another column still works.
- AT-139 bullet 2 tests a drag to another column while sorted. ARCHITECTURE.md 5.3 says "Moves to another column stay available".
- The brief said "No drag while a sort is active ... as today". The brief also closes the AT-139 drag. So the packet reads that sentence as the drag within a column.

## Why the client sends no drop position while sorted
- The sort lives in the page address only (KX-11). The server does not know it.
- Without a position, the move puts the card at the bottom on both boards, which is the KX-04 rule for a sorted drag.

## Why the drop locks the whole destination column
- The respace and the repair can write any card of the destination column on the drop board, also cards that the actor cannot read.
- `lock_task_rows()` locks the moved task and every card of that column in one statement, in ID order. The move then takes its own row lock again in the same mode, so nothing is upgraded.

## Why the repair writes the moved row once
- The first version wrote the moved row in the move UPDATE and again in the repair. The lock recorder showed `KEY SHARE` locks on the team and user rows after the task rows.
- PostgreSQL runs the foreign key checks of an UPDATE again when the old row version was written by the same transaction (`RI_FKey_fk_upd_check_required`).
- `repair_column(..., write_moved=False)` now returns the moved key, and the move UPDATE writes it. The exact lock list of `test_move_drop_repair` checks this.

## Why a drop below the cards goes after the last loaded card
- KX-10 and DEC-44.5 place a card relative to its visible neighbours. Cards that are not loaded keep their place.

# Packet 044, review round 2 (Codex round 1)

## Why the placement plans its keys in memory
- Round 1 wrote the moved row once. The respace and the repair still wrote some neighbour rows twice.
- In a team column, such a neighbour can belong to another project. Its second UPDATE runs the foreign key checks again and locks that project after the task rows (DEC-29.4).
- `rank_plan.py` computes the respace and the repair from one read of the column. `write_ranks()` then writes each changed row once.
- The generalising check found the same double write in the reorder. The reorder now uses the same plan. The new lock tests fail on the round 1 code for both writes.

## Why the drag keeps the card of its start
- The drop read the card again from the current board. A focus reload during the drag gave it newer revisions, so a stale action passed the CON-01 check.
- The drag now keeps the card, its column and its revisions. A changed card cancels the drop with a notice, and the user drags again.

## Why a card drag carries its own data type
- While the board was busy, the cards had no drag-end handler. A cancelled drag left its state behind, and a later file drop on a column moved the card.
- The drag-end handler now stays attached. A drop also needs the data type `application/x-pm-card`, so a foreign drop never moves a card, even with a stale drag state.

## Why the saved message checks the reloaded board
- KX-08 asks for a saved message and a task link when a moved card falls outside the filter or the page. The server pages and filters the board, so only the reloaded answer can tell.
- The link uses the same `Link` form as the card titles, with the board return state.

## Why the concurrency test holds the first writer
- The barrier checked the arrival order before the shared column lock. So both runs possibly took the locks in the same order.
- The first writer now holds after its column lock and its task rows. The test checks with `pg_blocking_pids()` that the second writer waits for it.

# Packet 044, review round 3 (Codex round 2)

## Why a background load waits for the drag end
- RT-02 says that a dragged card does not move until the drop ends. A focus reload during a drag moved or removed the card under the pointer.
- The window focus reload and the reload after a create now wait while a drag runs. They run once after the drop, the drag end or the end of the columns.
- The drag-start revision check stays as the second guard, for a read that is not deferred.

## Why a denial does not wait
- AC-29 removes data that the user can no longer read at once. So a board read that answers `401`, `403` or `404` applies at once, also during a drag.
- The columns go with the denial, so the drag ends with them. The deferred load and the pending saved message are dropped.

## Why a denial clears the saved link
- The link names a task. After a denial, the user possibly cannot read that task, so the page must not show its ID or its link.

## Why a saved move waits for the current view
- A filter change drops the follow-up read of a move. Round 2 then lost the saved message, although the new view hid the card.
- The move now stays pending in the queue state. The first load of the current view decides the saved message and the link.

## Why a reorder counts the old key of its card
- The column read left out the moved card. When it held the only overlong key, the reorder skipped the full-column repair of packet 017 AC6.
- The read now includes the moved card, so its old key counts. A drop has no old key in the destination column, so it does not change.

## Why the move route documents two 422 formats
- A missing reference answers a problem body. A malformed field answers the FastAPI `detail` list as `application/json`.
- The move route names both. The shared `INVALID_REFERENCE_RESPONSE` lives outside the tasks module, so its change is a follow-up.

# Packet 044, review round 4 (Codex round 3)

## Why the saved link needs a task read
- KX-08 asks for a "permitted task link". A board answer without the card does not prove that the user can still read the task.
- An owner can link the task to a restricted project after the move. The board still answers `200`, but the task answers `404` for this user.
- So the board reads the task before it shows the ID and the link. The read runs in the queue unit of the deciding load, so the one-request rule holds.

## Why every view change starts a new generation
- Only a filter change dropped an old board read. A sort or Done scope change let an old answer decide the saved notice of the new view.
- One rule now covers the three view changes. The filter generation of packet 024 becomes the view generation.

## Why the route names the validation schema
- FastAPI does not merge a route-level `422` with the entry that it generates. The route entry therefore names `HTTPValidationError` by reference.

# Packet 044, review round 5 (Codex round 4, final round)

## Why the move notice waits for the access decision
- The notice named the task as soon as the move succeeded. The task read can still answer `403` or `404` afterwards.
- So the notice says "The move is saved." until the board shows the card or the task read answers `200`.

## Why the task read uses the view abort signal
- A view change left the task read in the queue, and other reads waited for it.
- The task read now runs through `read()` with the view abort signal. A view change aborts it, and a late `401` still ends the session.

# Packet 046, FIX-02 scale profile generator (DEC-47.9)

## Why the divisor scales only the task volumes
- Board sizes depend on the ratio of tasks to projects and teams. When accounts, teams and projects keep their full size, the ratio of the largest board to the team boards stays the same at every divisor.
- Every access path is structural: roles, memberships, grants, the retired team and suspended accounts. They stay complete in the tests, and the 30 workload accounts are the same accounts.
- The brief named 1/100 as an example. At 1/100 most projects have no task, so the tests use 1/10. Divisor 100 still works, and a test checks it.

## Why each class is a quota and not a random draw
- A random draw gives shares near the target. A quota with the largest remainder method gives exact shares at divisors 1 and 10, so the tests can assert them exactly.
- A seeded shuffle places each quota, so the classes are not correlated with each other.

## Why each part has its own random stream
- `random.Random("fix02:<seed>:<part>")` hashes a string seed with SHA-512. The stream is the same in every process and every Python version that keeps seed version 2.
- A later packet adds comments, risks/issues or updates as a new part with a new stream. The rows of the existing tables then stay the same, and only the digest of the new table is new.

## Why the IDs are deterministic UUIDv7 values
- The time part is the time of the row, so ID order follows creation order, as for `uuid.uuid7()` in the API.
- The random part comes from the stream of the table, so a rerun gives the same IDs and the digest can cover them.

## Why the project board order can differ by a swap
- The project board is a seeded shuffle, and the team board follows the display numbers. A small group (4 Blocked tasks of one team on the largest board) kept the same order by chance in the first test run.
- The generator now swaps the first and the last task of such a group. The order on the project board then always differs from the team board, for every seed.

## Why the load bumps the disclosure revision
- The load writes memberships and grants, which are access state (AC-25 rule 20). It follows the `dev-seed` transaction: `disclosure_revision` `FOR UPDATE` first, one increment, one `access.changed` event and the outbox lock last (DEC-29.4).
- The empty-database check runs after the first lock, in the same transaction as the writes.

## Why the schema check compares with the code head
- FIX-03 asks to version the generator and the schema. With a constant revision, the generator fails after every unrelated migration, for example the migrations of packets 044 and 045.
- The head of the migrations in the package is the schema that the code expects. A later migration that adds a column with a default keeps the generator working. A migration that breaks it fails the scale tests.

## Why `outbox` counts as empty
- The load itself writes one `outbox` row. After a test truncates the data tables, the old event stays. Outbox rows are internal events and no business data.

## Why the full-size run is in `make test`
- The run takes about 13 seconds in the tests: about 3 seconds to generate, the rest for `COPY`, the index updates and `ANALYZE`. The brief allows a default run below 60 seconds.

## Why `operator/database.py` gives the database names
- `test_only_alembic_env_uses_migration_settings` (OI-12) allows only `operator/database.py` to read the migration URL among the operator modules. The first `fixture-scale` code read it for the `pm_app_dev` check.
- `target_database_names()` in `operator/database.py` now returns the names of the URL. The command never holds the URL.

# Packet 046, review round 2 (Codex, tip d1882df)

## Why the empty check locks the tables
- A check without a lock lets a sign-in add a row after the check and before the commit. The fixture then mixes with that row.
- `LOCK TABLE ... IN EXCLUSIVE MODE` before the check blocks every insert and row lock of another transaction until the commit. Reads go on. PostgreSQL 17 says that EXCLUSIVE "allows only concurrent ACCESS SHARE locks".
- SHARE mode also blocks inserts, but two transactions can hold it together. EXCLUSIVE gives one holder only.
- The lock comes after `disclosure_revision` (DEC-29.4 step 1). A protected write takes that row first, so it waits there and holds no table lock. A sign-in takes no revision lock, so the load waits for it or it waits for the load. No cycle exists.
- The check covers every schema that is not a system schema, because a table in another schema is also data.

## Why the sequences restart with ALTER SEQUENCE
- PostgreSQL 17: changes by `setval` "are not undone if the calling transaction rolls back". A failed load then left the sequences moved.
- PostgreSQL 17: "a RESTART operation on a sequence is transactional". `RESTART WITH n` makes the next `nextval()` return `n`, so the load uses the last display number plus one.

## Why ANALYZE runs before the commit
- An ANALYZE in a second transaction can fail after the data committed. The command then reported a failure for a database that held the fixture.
- ANALYZE can run in a transaction block, and it counts the rows that the transaction inserted.

## Why the placement has a cap
- Seed 8 at divisor 100 gave a team board of 52 cards and a largest board of 50. The weighted choice has no upper bound.
- Every other project and every team now takes at most the largest board size minus one tasks. A full project is drawn again by the seed. A full team gives way to another team of the project, then to any active team. The largest board takes its 4 teams first.
- The cap counts archived and older Done tasks too. So it holds for every board view.

## Why two workload Contributors get the largest board
- AT-32 asks for "large/restricted boards". Packet 033 needs a write on that board from a workload account. Seed 48 gave no workload Contributor access to it.
- The generator adds user grants for workload Contributors until two read it. The 30-account list and the 10/20 split do not change, because the split is an open question for David.

## Why the generator version is 2
- The cap and the grants change the generated rows, so the pinned digest changed. FIX-03 asks for a versioned generator.

# Packet 046, review round 3 (Codex, tip 4e48082)

## Why the table lock uses NOWAIT
- `LOCK TABLE a, b` takes the tables one by one, in the order of the statement. The order is the name order, so `session` comes before `"user"`.
- A sign-in that wrote `"user"` and then writes `session` waits for the load, while the load waits for `"user"`. PostgreSQL then ends one of them with a deadlock error.
- With `NOWAIT`, the load stops at once with SQLSTATE `55P03`. The command reports "the database is busy" and writes nothing. The operator runs it again later.

## Why the checks come before the first lock
- `lock_disclosure_revision()` fails with a raw driver error when the table does not exist, for example at revision `0002`.
- The checks of the name, `alembic_version` and the relations read only the catalogue and the version table. They take no application lock, so `disclosure_revision` stays the first lock of the load (DEC-29.4).
- `to_regclass()` returns null for a missing relation, so the command can name it in the refusal.

## Why the largest board takes its home teams first
- A random draw for each task can miss a team. A stub draw that always takes the first team showed it: only 2 of the 4 teams had tasks.
- The first 4 tasks now go to the 4 teams, one each.

## Why the inversion comes from the smallest view
- The board read hides archived tasks, and the default view also hides Done tasks outside the KX-05 window. An inversion among hidden tasks does not show.
- The views are nested: default, expanded Done, all tasks. An inverted pair in the smallest view with two tasks is in every larger view too, so one swap covers all views.

## Why the README example sets PM_DATABASE_URL
- Compose checks every `${...:?}` variable of the file before it runs any service. `docker compose config` stops without `PM_DATABASE_URL`, also for the `operator` service.

# Packet 046, review round 4 (Codex, tip 29e31e7)

## Why the load sets READ COMMITTED
- The operator engine set no isolation level, so the load used the server default. `default_transaction_isolation` can name another level for the database or the role.
- At `REPEATABLE READ` or `SERIALIZABLE`, the checks and the locks behave differently. For example, a serialization failure can end the load late.
- The command sets the level on its connection before `BEGIN`. The test sets the database default to `serializable` and reads `SHOW transaction_isolation` inside the load.

## Why a missing disclosure_revision row is a refusal
- Without the row, `FOR UPDATE` locks nothing and the increment updates no row. The load committed with exit status 0 and no access change.
- The check runs in the preflight, before the first lock. The runtime role has no `DELETE` on the table, so the row cannot go away between the check and the lock.
- `dev-seed` has the same gap. This packet does not change it. The PR draft lists it under Follow-ups.

## Why the preflight checks outbox_pos
- `publish()` takes `nextval('outbox_pos')` after `COPY`. Without the sequence, the load failed late with a raw `ProgrammingError`.
- The schema has three sequences, all now in the preflight. It has no identity or serial column, and `COPY` writes every ID. `disclosure_revision` is the only singleton row.

## Why the workload split is 20/10
- David decided it after round 3. With 10 Contributors, only 10 of the 30 accounts read task boards.
- The new list is `0006`-`0025` and `0056`-`0065`. All are enabled, and `0056`-`0060` still read organisation projects only.

## Why the digest covers the workload list
- At seed 46 the new split gives the same rows. The rows change only at the seeds where the largest board needs extra writer grants, for example seeds 1, 15 and 48.
- Packet 033 records the digest to name its data, and the workload list is part of that data. A row digest gave the same value for two different lists.
- So the digest covers the rows and then the workload list. The generator version is 4, with a new pinned digest.

# Packet 046, review round 5 (Codex, tip 69c7afc)

## Why the FOR UPDATE lock is the row check
- Round 4 counted the `disclosure_revision` row before the lock. A transaction that holds the row can delete it while the load waits. The load then got no row, bumped nothing and exited with `0`.
- Under `READ COMMITTED`, a `FOR UPDATE` wait on a deleted row returns no row. So the lock query checks the result itself: exactly one row, or a refusal and a rollback.
- The load runs its own `SELECT value FROM disclosure_revision FOR UPDATE`, because `lock_disclosure_revision()` returns nothing. It is the same lock, so DEC-29.4 does not change.

## Why names go through psycopg sql.Identifier
- SQLAlchemy `text()` reads `\:` as an escaped colon. So the quoted name `"p046\:odd"` became `"p046:odd"`, and the check read another table.
- psycopg `sql.Identifier` quotes the name in psycopg itself, and the statement goes to the driver with no SQLAlchemy parsing. The `COPY` statements of the load already used it.
- `ALTER SEQUENCE` and `ANALYZE` name only constants, but they use the same path, so no statement with an identifier goes through `text()`.

## Why the generator version stays 4
- The generated rows, the workload list and the digest do not change in round 5.

# Packet 047

## Why a native select and not a tab list
- KX-09 asks for "a labelled column selector with counts". A native select is labelled, works by tap and by keyboard, and needs no custom key handling.
- A tab list needs arrow-key handling and roving focus. That is more code to test, and jsdom cannot prove the key handling.
- Screen readers announce the option text, so the count is part of each option.

## Why the session storage holds the choice
- The brief asks that the choice survives a reload. Page memory does not survive a reload.
- The page address is the other place that survives a reload. A `column` query key fails the AT-108 address checker (`ADDRESS_QUERY` in `e2e/tests/browser-state.ts`). Packet 048 changes that checker in parallel, and this packet does not run the E2E test.
- The session storage holds a project ID and a column key only (DEC-29.5). `clearBrowserState()` clears it on sign-out and on an account switch. The AT-108 storage check runs after that clear.
- The key includes the project ID, so a choice on one board does not apply to another board.

## Why the hook is the only breakpoint
- Main stacked the columns with a CSS media query at 60rem. The narrow view needs the same width in JavaScript, to render one column and the selector.
- Two copies of one number can drift apart. Vitest cannot read the stylesheet (Vite gives an empty string for CSS in tests), so a test cannot compare them.
- So the stylesheet now follows the class `board-narrow`, which the board sets from the hook.

## Why 60rem
- Four columns of 14rem, three gaps of 1rem and 2rem of page padding need 61rem. Below that, four columns do not fit.
- The value is the breakpoint of main, so the change in layout width is nil. Tablets in portrait and 200% zoom on a 1280-pixel screen also get the selector. 04 section 2 allows a selector "at narrow widths".

## Why the other columns are not rendered
- CSS alone can hide the other columns. But Vitest runs without the stylesheet, so a test cannot prove that only one column shows.
- Rendering only the chosen column makes the rule testable. The page, the accessibility tree and the tests then show the same single column.

## Why focus handling for the create form
- KX-09 says "Restore focus after dialogs". The create form is the one dialog of the board. It replaces the Create task button, so on main the focus went to the page body when the form opened and again when it closed.
- The board now moves focus to the Title field on open and back to Create task on close. This applies on both viewports, because the form is the same.

# Packet 047, review round 2

## Why the stored choice names its account
- The App purges the browser state only when a `/me` answer differs from an earlier one in the same App. A full page load as another account starts a new App with no earlier account. So no purge runs, and the entry of account A stays.
- The history entries had the same gap. Packet 034 closed it with the account that wrote each entry (PM-33 A). The column choice now follows that rule.
- The board renders only after a confirmed `/me` answer, so it always reads with a known account.

## Why the drag ends on a layout change
- The narrow view renders one column. A viewport change or a column choice can remove the dragged card from the page. The browser then sends its dragend to a detached node, and React never sees it.
- Without that dragend, the drag gate of packet 044 stays active, and every background load waits for ever.
- A load can also remove or move the dragged card. So the rule checks the rendered card, not only the layout.
- The drag ends with a notice. A later drop then does nothing, and the user knows why.

## Why the board heading is the last focus target
- After a failed read, Create task is not rendered. While a load runs, Refresh is disabled, and a disabled button cannot take focus.
- The board heading exists in every board state. `tabindex="-1"` lets the script focus it without adding a tab stop.

# Packet 048: the e2e history state check and the task opening

## Why the test changes and not the app
- The account-switch case expected `null` on the task page of B. It got `account`, `openingTaskId` and `openingProjectId`.
- The purge on the switch sets the state of the task page entry to `null` before its first `await` (`clearBrowserState()`). Only then does `apply()` set the history account to B.
- The screen key holds the user ID, so the task page of B mounts fresh. It reads the purged state, loads the task as B and writes its own opening with the account of B.
- Website relaunch (`...0401`) has organisation visibility, and B is in team Platform of the task (`...0501`). So B reads both IDs.
- So the state is the own state of B. A purge of the own opening of B breaks the packet 043 return after Back and Forward, and it protects nothing.

## Why the checker accepts every combination of the three key groups
- Each group comes from its own write path: `withAccount()` adds `account`, the board adds `projectId` and `query`, and the task page adds the opening.
- A list of only the four key sets seen in the failing runs depends on the order of the writes. A combination rule with a strict value check for each group is simpler and just as strict for data.

## Why the opening is tied to its path
- The opening keys belong to one task entry. An opening on another path means that a state travelled to an entry where no task page wrote it. The checker reports that, so a later change cannot carry an opening of A to another entry unseen.

## Why the account-switch case reads the account of A
- The opening of A and of B hold the same two IDs, because both users read the same task in the same project. Only the account tells them apart.
- The case keeps the account of A from the task opening of A before the switch. After the switch, the state must equal the reads of B and must not hold that account.

## Why `make e2e-dev` did not run
- The brief of this packet asks for the run in its scope and forbids it in its constraints. The prohibition won. A person with write access must run `E2E` on the branch before merge.

# Packet 048, review round 2 (Codex review of 1134e82)

## Why the key check compares each key on its own
- Round 1 compared `keys.join(",")` with a set of joined key lists. A single key named `"openingProjectId,openingTaskId"` produced the same string as two real keys.
- The value checks then looked for the real keys, found none and checked nothing. So any value passed.
- The check now names each unknown key, and it requires each key group to be complete. A key name with a comma is never a known key.
- The search of `e2e/tests/` found no other comparison of a joined list. The other `join()` calls build page text for a text search.

## Why an opening needs its account always
- The app writes the opening only on a signed-in page. `withAccount()` stamps every write while an account is confirmed.
- So an opening without a stamp is a fault in any case, and the check does not need to know the session for this rule.

## Why the session goes into the state check
- An opening of A holds valid IDs. Without the session, the check cannot tell it from an opening of B.
- `expectSignedOut()` passes `account: null`: a signed-out page holds no stamp and no opening.
- `expectSignedInAs()` reads the account of the page with `GET /api/v1/me` and passes it with the IDs that only A reads. These in-page reads carry no interaction marker, as in `visibleData()`.

## Why the account-switch case records the write order
- The openings of A and B hold the same two IDs. A regression that stamps the opening of A again with the account of B gives the same final state.
- The recorder now keeps the tab of each write. The case counts the writes of tab two at the request and at the answer of each task read.
- The run showed the purge, then two task reads of B that start after it, then the opening of B. A re-stamped opening of A has no task read between the purge and the opening.
- The case takes the write order before `ownTaskOpening()`, because that helper reads the task too.

## Why `make e2e-clean` did not run
- The run removed every container, network, volume, image tag and folder of its own. No `pm-app-e2e-*` container was left, so there was nothing to clean.
- The round 1 brief forbade `make e2e-dev` by mistake. Round 2 ran it, and all 37 tests passed.
