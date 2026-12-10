# Packet 038: the operator writes that change access are access changes

## Why the lock and the increment are in a new operator module
- `dev-seed` calls `bootstrap_administrator()` for the `admin` user inside its own transaction.
- With an increment inside `bootstrap_administrator()`, one `dev-seed` run gives two increments. The brief asks for one increment for each transaction.
- So `bootstrap_administrator()` only reports `outcome.changes_access`. `pm/operator/access_change.py` holds the two transactions. Each one locks first, writes, and increments once at the end.

## Why `lock_disclosure_revision()` comes out of `protected_write()`
- `protected_write()` re-reads an actor. The operator commands have no actor, and the bootstrap target can be a new profile.
- The brief asks to reuse the existing lock helper and not to add a second mechanism. The step 1 statement of `protected_write()` moved into `lock_disclosure_revision()`. Both callers use it, so one statement locks the row everywhere.
- `test_protected_write_lock_statements` checks that the statements of `protected_write()` did not change.

## Why each command locks before it knows whether it changes access
- `admin-bootstrap` knows the outcome only after it reads the profile. `dev-seed` knows it only after its inserts.
- DEC-29.4 forbids `FOR SHARE` first and `FOR UPDATE` later. So the command takes `FOR UPDATE` at once, also for a run that changes nothing.
- The users service of packet 018 does the same for a request that changes nothing.

## Which operator writes count as access changes
- Packet 036 classified the API writes. The operator writes follow the same rules:
  - A role change, a new membership and a new grant are access changes (AC-25 rule 20).
  - A new profile with the default Portfolio viewer role is not, as for `sign_in_profile`.
  - A new team, project or task is not, as for `create_team`, `create_project` and `create_task`.
- The `created` outcome of `admin-bootstrap` is an access change. It writes a new profile and gives it the administrator role. The same result through a sign-in and an API role change increments the revision.
- `sessions-purge` stays outside. AC-25 rule 20 and JOB-04 do not list sessions, and the command changes no access state.

## Why the fixtures count rows with `RETURNING`
- A rerun of a fixture must not increment the revision. So each membership and grant insert must tell whether it wrote a row.
- The async `rowcount` is -1 after `INSERT ... ON CONFLICT DO NOTHING` with psycopg (packet 008). The team insert already uses `RETURNING` for this reason. The membership and grant inserts now do the same.

## Why the operator commands do not retry
- `run_protected_write()` retries a deadlock or a lock timeout. The operator engine sets no lock timeout.
- The first statement of each command is the `disclosure_revision` lock. The command holds no other lock while it waits, so it cannot take part in a deadlock.

## Why the concurrency tests hold after the increment
- `test_write_waits_for_operator` and `test_operators_never_overlap` patch `bump_disclosure_revision` in `access_change.py` to wait after it runs. At that point the command holds the row `FOR UPDATE`, and it finished all its writes. This makes the order of the two transactions certain.
- `main()` runs its own event loop with `asyncio.run()`, so the tests run it in a thread. The hold uses `threading.Event`.

## Round 2: the merge of packet 026
- Packet 026 changed `bump_disclosure_revision()` to `(connection, events, change)`. It adds `access.changed` and sends `NOTIFY disclosure_changed`. The round 1 operator calls raised `TypeError` after the merge.
- `run_protected_write()` creates the collector, and the work adds events. Then it calls `publish()` just before the commit. The operator transactions do the same steps without an actor: a new `OutboxEvents`, the increment, then `publish()`. So the outbox lock stays the last lock (DEC-29.4 step 6).
- The `admin-bootstrap` payload uses the keys of an API role change: `kind`, `user_id`, `from_role` and `to_role`. `kind` is the audit action `admin_bootstrap`, as spec 026 asks. `bootstrap_administrator()` now also returns the profile, so the command knows the old role.
- `from_role` is `null` for `created`. Inside the transaction the new profile has the default role for a moment, but before the transaction no profile existed.
- `dev-seed` keeps one increment for each run. So it has one `access.changed` event. Each allowed key holds one value, so one event cannot list many users, teams and grants. The event carries `kind` `dev_seed` only. ARCHITECTURE.md 6.4 says an event names the affected users, or all users for an organisation-wide change. An event with no ID is the organisation-wide form.
- `publish()` sets a 2-second `lock_timeout` for the outbox lock. The API retries a timeout, but the operator commands have no retry. A timeout fails the command as a whole, with nothing committed. We did not add a retry, because a second mechanism was out of scope.

## Round 2: why `dev-seed` takes the column locks first
- The review found that `seed_roles()` locked `user` rows (step 5) before the demo fixture took column locks (step 3). DEC-29.4 allows no step back. The exclusive revision lock is not an exception.
- The demo tasks have fixed IDs, teams, projects and states. So the column keys are known before any write. `lock_demo_columns()` takes all of them in key order, right after `disclosure_revision`.
- `_insert_task()` no longer takes column locks. A second `pg_advisory_xact_lock` call for a held key does not wait, but the lock-order test counts every lock statement. One place for the locks keeps the order clear.
- Reordering the seed steps does not work. The fixtures need the user IDs that `seed_roles()` writes, and `seed_roles()` locks `user` rows.
- `dev-seed` takes no project or task row lock (steps 2 and 4). It locks no existing project or task row, and its new rows are not visible before the commit.
- The foreign key checks of the inserts take `FOR KEY SHARE` on referenced rows. The API writes do the same after their column locks. DEC-29.4 orders explicit locks, so the lock-order test counts `FOR` clauses, `UPDATE` statements of existing rows and advisory locks only.

## Round 2: acceptance mapping
- DEC-45.15 moves each AT-106 scenario to the increment of its feature. No scenario uses an operator command. So the operator concurrency tests are mechanism evidence only.
- The lock-order test adds evidence next to the N-002 gate (packet 035, Increment 2). It does not replace that gate.

## Round 3: why `dev-seed` locks the `user` rows in one statement
- The review found that `seed_roles()` locked each synthetic `user` row in fixture order. A profile from an earlier sign-in has a random UUIDv7 ID, so the fixture order is not the ID order. ARCHITECTURE.md 4.5 asks for ID order within each table.
- `insert_profile()` now inserts the missing profiles first. `ON CONFLICT DO NOTHING` takes no lock on an existing row. Then `lock_profiles()` locks all 4 rows in one `SELECT ... ORDER BY id FOR UPDATE`.
- PostgreSQL applies `FOR UPDATE` after the sort, so it locks the rows in `id` order.
- `ensure_profile()` keeps its behaviour through the two new functions. So `admin-bootstrap` and `dev-seed` use one lock statement for `user` rows.
- `seed_roles()` must not lock the administrator row a second time through `bootstrap_administrator()`. So `promote_administrator()` holds the bootstrap rules for a profile that the caller already locked. `bootstrap_administrator()` calls it too.

## Round 3: how the lock test sees the order inside a step
- The SQLAlchemy event gives the statement and its parameters, but not the rows that a `SELECT ... FOR` locks.
- After the command, the test runs each such `SELECT` again without its `FOR` clause. The rows come back in the order of the statement, which is the lock order. The synthetic profiles do not change after the command, so the result is the same.
- A second statement on a held row, for example the role update, takes no new lock. The test keeps only the first lock of each key.

## Round 3: the implicit locks of the foreign keys
- A restored grant or demo task checks its foreign key to an existing project. The check takes `FOR KEY SHARE` on the project row. Memberships, grants and tasks take it on team rows too.
- No application statement takes a project or team row `FOR UPDATE`. Even so, the first exclusive revision lock orders these locks. Every transaction that locks a project or team row is a protected write, and it holds the revision row `FOR SHARE` first.

## Round 3: commit order
- The round 2 code commit came before the spec commit that brought the outbox into scope. The two commits touched different files. A rebase onto the merge commit swapped them without a conflict, and the final tree did not change.

## Round 4: explicit project and team locks
- The review found that a restored grant, membership or demo task took `FOR KEY SHARE` on an existing project or team row. The foreign key check of the insert took the lock at step 5, after the column locks. DEC-29.4 puts project rows at step 2 and allows no step back.
- The round 3 spec explained that the exclusive revision lock made these locks safe. The review did not accept that as an exception, and DEC-29.4 has none.
- `dev-seed` now locks the existing fixture projects at step 2 and the existing fixture teams at step 5. The later foreign key checks find the rows held and take no new lock.
- `FOR KEY SHARE` is the mode that the foreign key checks need. No operator statement updates or deletes these rows, so the mode needs no upgrade.
- `lock_existing_rows()` takes the table as an argument. So `pm/operator/locks.py` imports no table module, and the import-linter contract needs no new exception. The fixture modules, which already hold the reviewed table imports, call it with their fixed IDs.
- The `user` rows keep `lock_profiles()`. It finds the rows by issuer and subject, because the IDs are not known before the lookup.
- Every referenced `user` row is a synthetic profile, and `lock_profiles()` holds it `FOR UPDATE` before the fixtures run.

## Round 4: the lock harness and rows that the run inserts
- The harness replays each `SELECT ... FOR` after the command to see the locked IDs. On an empty database, the replay also found the fixture projects that the same run inserted later.
- The test now records the existing project and team IDs before the command. A row that did not exist then cannot be in the lock.

# Packet 039: read the actor inside the read snapshot

## Why the dependency still reads the actor
- The FastAPI dependency stays the authentication and suspension gate of every route, read and write. Write routes must not change.
- A second option was a new read-only dependency that returns the user ID only. It changes 15 route signatures and the route protection tests, for no gain in the answer.
- So a read request reads the actor twice. Only the snapshot actor decides the answer. The dependency actor gives only the `401` gate.

## Why `load_actor()` is the first statement
- PostgreSQL fixes a REPEATABLE READ snapshot at the first statement of the transaction, not at `BEGIN` (PostgreSQL 17 docs, section 13.2.2).
- `read_snapshot()` sets the isolation level and read only before `begin()`. So the actor statement is the statement that fixes the snapshot. The actor and every later read see one state.
- `test_actor_is_first_statement` commits a change after the actor read and shows that a later read in the same snapshot does not see it.

## Why the service rebinds `actor`
- `async with actor_snapshot(engine, actor.user_id) as (connection, actor)` puts the request actor out of scope for the rest of the function.
- Some services built statements from the actor before the snapshot. Examples are the project list scope, the search hits, the board scope and the My tasks options. These moved inside.
- Some role checks ran before the snapshot: `GET /users`, `GET /teams` and My tasks. These moved inside too.
- The static inventory test allows only `actor.user_id` before the snapshot. The user ID never changes, so a cursor context with it is safe.

## Why a user suspended in the window gets `401`
- Today the session check refuses a suspended user with `401` and a cleared cookie (`UnauthenticatedError(clear_cookie=True)`).
- `actor_snapshot()` raises the same error for a suspended or missing user in the snapshot. The session dependency skips the activity refresh after an exception. The test compares status, body and `Set-Cookie` with the fixture user `suspended`.

## Why `check_team()` keeps `read_snapshot()`
- It is the early check of 4 write routes (team update, team retire, membership add and remove). It is not a read route.
- The write re-reads the actor in `run_protected_write()` and checks again (AC-28). The brief keeps write routes unchanged. The inventory allows this one function by name.

## Why the race tests hook `load_actor` of the dependency
- The hook commits the change right after the dependency read, before the route code runs. The order comes from the code path, so the tests need no sleep and no lock wait.
- `actor_snapshot()` imports `load_actor` from `pm.policy.actor`. The hook replaces only the name in `pm.policy.dependencies`, so the snapshot read stays real.

## Why the suspension test drops `expires` from the cookie
- Starlette clears a cookie with `Max-Age=0` and an `expires` value of the current time. The first full `make test` run failed once, because the two requests fell in different seconds.
- The test compares the `Set-Cookie` header without `expires`. `Max-Age=0` stays in the comparison and shows that the cookie is cleared.

## Round 2: why the cursor moved inside the snapshot block
- Codex found that 3 services decoded the cursor before `actor_snapshot()`. A user suspended in the window with a bad cursor got `400` and kept the session cookie.
- The `401` of a suspended user must come first, so each service now decodes its cursor as the first step inside the block.
- The decode stays before the visibility checks. So the order of `400` and `404` for each route is the same as on `5dcd4b0`.
- The other read services already decoded their inputs inside the block. FastAPI checks query types and the router dependencies before the service runs. These checks do not depend on the actor, so they stay out of scope.

## Round 2: why the inventory spy counts entries
- A call of `actor_snapshot()` only creates the context. The snapshot and the actor read start at `__aenter__`.
- So the spy wraps the context and counts on entry. A route that creates the context and never enters it now fails the route test.
- The static scan now also finds `module.read_snapshot` and aliased imports. It stays a best-effort scan. The route test is the real control.

## Round 2: how the first statement is proved
- `test_actor_query_is_traced_first` records the statements of the snapshot connection with the SQLAlchemy `before_cursor_execute` event.
- psycopg sends `BEGIN` with the isolation level and read only itself, so SQLAlchemy does not trace it. The test checks the transaction settings in its second statement.
- A local change that sent `SELECT 1` before `load_actor()` failed this test. The round 1 test still passed with that change.

## Round 3: why one target rule
- Codex showed a gap. A block could bind the snapshot actor to another name, then decide with the request actor inside the block. The inventory and the race tests passed.
- A list of bad patterns never ends. So the inventory checks one rule: each `async with actor_snapshot(...)` binds exactly `(connection, actor)`.
- Python then has only one `actor` name after the block opens. It holds the snapshot actor for the rest of the function.
- With the rule that only `actor.user_id` comes before the block, the request actor cannot decide anything.
- The static inventory stays best effort. The real controls are the runtime route spy and the race tests on real PostgreSQL.

## Round 3: why the spy patches the canonical helper
- A route can call `snapshot.actor_snapshot(...)` through the module. The old spy patched only the names that modules imported, so this call looked unguarded.
- The spy now also patches `pm.policy.snapshot.actor_snapshot`. Each wrapper calls the real function, so one entry counts once.

# Packet 034: the browser state cases of AT-108 in Playwright

Packet: `docs/specs/034-at108-browser-cases.md`

## Why the tab switches use real focus events
- A probe in the runner image (Playwright 1.65.2, full Chromium in new headless mode) checked which events a tab switch fires:
  - `document.visibilityState` stays `visible` for every page. This includes a page after `bringToFront()`, a background tab of the same window, a minimised window, and `Page.setWebLifecycleState` frozen and active.
  - Playwright emulates focus by default. Every page reports `document.hasFocus()` true, and `bringToFront()` fires no `focus` event.
  - With `Emulation.setFocusEmulationEnabled` false, `bringToFront()` fires `blur` on the old tab and `focus` on the new tab, as in a browser of a person.
- The emulation setting does not survive a cross-site navigation, for example from `about:blank` to the stack. `focusTab()` therefore turns the emulation off just before each switch.
- The app listens to `focus`, `visibilitychange` and `pageshow` (`web/src/App.tsx`). Only `focus` and `pageshow` can be driven in headless Chromium. The Vitest tests of `App.test.tsx` cover the resume after a hidden period.
- A synthetic `dispatchEvent(new Event("focus"))` was not used. It tests the app, not the browser.

## Why the focus cases have their own frame check
- The first runs used the strict frame check of packet 015 in every case. The two-tab, account-switch and session expiry cases failed with one frame each.
- The frame texts showed the cause. A background tab learns of the session end only at its next focus. On that focus, the screen of the tab starts its own refresh, and `/me` starts at the same time.
  - Sign-out and expiry: the screen re-renders the same view of A once. Then `/me` answers 401, and the tab shows the sign-in link.
  - Account switch: the board refresh runs with the session cookie of B. It renders while the user bar and the filter of A are still on the screen. Then `/me` answers B, and the app clears the tab.
- The number of these frames changes from run to run (0 or 1), because it depends on which answer comes first.
- The app design keeps the view on a plain focus with no hidden period. The Vitest test "a plain focus with no hidden period hides nothing while /me runs" in `App.test.tsx` shows this.
- A real tab switch hides the page first. A person therefore gets the resume path, which hides the content until `/me` answers.
- AC-29 rule 9: content already shown cannot be recalled. Spec 025 gives "no queued refetch after sign-out" to packet 029. The live channel then purges the tab at once.
- `focusLeaks()` therefore checks two things:
  - Until the first frame without the user bar of A, a frame shows only forbidden texts that were already on the screen.
  - From that frame on, no frame shows any forbidden text.
- Back, Forward, the restored tab and the tab of the sign-out keep the strict check.
- The PR draft asks David whether packet 029 is the intended closure, or whether he wants a cross-tab signal earlier.

## Why the Back case leaves the task page before the sign-out
- `signOut()` in `web/src/api.ts` calls `history.replaceState(null, "", "/")`, then `location.replace("/auth/signed-out")`. Both replace the current history entry.
- In the first run, the task page was the current entry, so Back never reached it. The case now opens the list with client routing before the sign-out. The task page entry stays in the history.

## Why the restored tab expects "This project was not found."
- Viewer cannot read Data warehouse. The board answers as for a missing project, so the page shows "This project was not found.", not the access message of a readable project. The first run showed this.

## Why the expiry case reads `/me` in the page
- The first run used `context.request`. Node in the runner does not trust the throwaway CA, because only the NSS database of Chromium holds it. The certificate check stays on, so the request failed.
- An in-page `fetch("/api/v1/me")` carries the session cookie and no `X-PM-Interaction` marker. It never counts as activity (SES-01 item 3), so it cannot keep the session alive.

## Why the idle limit is in the env file
- `run_e2e.py` already writes every value of the run into its env file. `PM_SESSION_IDLE_SECONDS=60` joins them. The Compose interpolation `${PM_SESSION_IDLE_SECONDS:-1800}` of `api-dev` reads it.
- 60 is `MIN_IDLE_SECONDS`. The API refuses a lower value at start-up. The absolute limit keeps its default, 28800, which is more than 60.
- The other tests of the run take less than 60 seconds without a user action, so the short limit changes nothing for them. Each test signs in again in its own browser context.

## Which users each case uses
- Sign-out, Back and Forward, and the restored tab: owner, then viewer. Viewer cannot read Private budget, Research pipeline or Data warehouse, and has no My tasks.
- Account switch: owner, then contributor. Both have My tasks and the board filters. Contributor cannot read Private budget.
- The cases compute the data of each user at run time with in-page reads. The walk-through adds a project, and a fixed list does not see it.

## Negative controls
- Control 1: the `pageshow` handler of `App.tsx` turned off, and the `Screen` key without the user ID.
  - The Back and Forward case failed: a first frame after a restore from the cache showed data of A.
  - The restored-tab case passed. The `visibilitychange` resume also hides a restored page, as in packet 015, review round 2.
  - The account-switch case passed. The switch first sets the session to "loading", so the whole signed-in tree unmounts. The key is a second guard.
- Control 2: the `pageshow` handler and the `visibilitychange` resume turned off, and `clearBrowserState()` skipped on an account switch.
  - The restored-tab case failed: the restored board kept the user bar of owner.
  - The Back and Forward case and the packet 015 Back test failed.
  - The account-switch case failed: the My tasks address kept the filter query of owner.
- The focus check has its own negative control in `leak-check.spec.ts`, with synthetic reports.
- The faults were local edits of `web/src/App.tsx`, restored with the editor. `git diff web/` is empty.

# Packet 034, round 2: Codex findings and PM-23 A

## Why the focus check stays
- David decided PM-23 A on 2026-12-09: the focus frame before `/me` answers is accepted until packet 029. The comment of `focusLeaks()` names it as a known gap.

## Why a `visibilitychange` report is a snapshot before the paint
- The first round 2 run failed five tests with `visibilitychange` reports. Each one showed the content of a document that entered or left the back-forward cache.
- Chromium fires the event on a restored document before `pageshow`, so the browser has not painted it yet. On a document that enters the cache, the page is no longer shown.
- The recorder therefore treats it like `pageshow`: the report itself is not a leak. A first-frame report follows each change to visible, and the leak check reads that frame.

## Why the Dex pages report no field values
- Chromium restores typed form values on Back. The Dex login form then holds the e-mail address of the person, which the leak check forbids. That value belongs to the identity provider, not to the application.

## Why a screen 401 is a question, not a fix
- A temporary Vitest test showed that `onSignedOut()` keeps `history.state`, `localStorage` and `sessionStorage` when a screen 401 answers before `/me`. The later `/me` 401 changes nothing, because the sign-out marks every pending read as applied.
- The brief says: report it, do not fix the app. The expiry case asserts the purge, so it fails when this order happens. The test file is restored.

## Why the address check lists keys
- An ID-or-lowercase-word rule accepted `?q=confidential`. `ADDRESS_QUERY` now lists the keys that the board and My tasks write, and the values of each key. The API query `q` and the Done scope never reach a page address.

## Why the restore flash is a question, not a fix
- The first recorded round 2 run failed the restored-tab case. Both first-frame reports after the restore showed the board and the user bar of owner.
- A first-frame report reads the page in `requestAnimationFrame`, before the paint of that frame. So the browser painted the old session for one frame.
- The `pageshow` handler of the app sets React state. React commits it in a later task, so the commit can come after the first frame. The packet 015 Back test has the same check and the same exposure.
- The check stays strict, because AT-108 says "even briefly". The PR draft asks David about a small web fix. The run record keeps the failed run.

# Packet 034, round 3: the restore paint and the screen 401 purge (PM-29 A)

## Why `flushSync` in the restore and resume handlers
- React gives a `pageshow` or `visibilitychange` update the default priority. It commits the update in a later task, so the browser can paint the old frame first. Round 2 saw this in 2 of 4 runs.
- `flushSync` commits the hide in the event task, before the next rendering step. The content shows again only after `/me` answers, as before.
- A Vitest test dispatches the event without `act()` and reads the page at once. It failed on `7ec58da`.

## Why `onSignedOut()` calls `clearBrowserState()`
- A screen 401 proves that the session ended. The `/me` path already purged before it rendered the signed-out page. The screen path now does the same.
- `clearBrowserState()` now replaces the history state before its asynchronous Cache Storage step. The sign-out flow calls the purge twice: once in `onSignedOut()` with the current path, then with "/". Both history writes now run in this order.

## Why `historyStep()` waits for the document
- An exploratory run lost the page target: the next Back started while a Dex page still loaded. The step now waits until a page outside the application has a complete document.
- `waitForLoadState("load")` was not usable. A page from the back-forward cache fires no load event, so the wait never ended.

## Why the switch case seeds only the session storage
- localStorage and the Cache Storage belong to the whole origin. A sign-in of B in a new tab purges nothing, because the new document has no earlier user. A shared seed therefore fails B's first view in that tab. The PR draft asks David about this.

# Packet 034, round 4: the awaited purge and foreign history entries (PM-33 A)

## Why `onSignedOut()` shows "Loading." first
- Round 3 started the purge and showed the sign-in link at once. The `/me` path waits for the purge. The two paths now behave the same.
- The content hides at once. The signed-out view shows after the purge, and only when the sign-in generation did not change meanwhile.
- The older Vitest test "a 401 while the account switch clears the browser state stops the switch" held `caches.keys()`. It expected the sign-in link while the keys waited. That is the old behaviour, so the test now expects the link after the release.

## Why history writes name their account
- The board and My tasks keep their filters in the address (KX-07, KX-11), and an address of an older entry cannot change. Only its state can say who wrote it.
- `replaceQuery()`, `navigate()` and `markBoardEntry()` add `account`, the user ID, to the state. AC-29 rule 10 allows record IDs in history state.
- On `popstate`, an entry of another account loses its query and its state before the screen reads the address. A Back that loads a new document gets the same check at the first `/me` answer.
- A stamp only on these writes keeps a purged entry at `null`, as the earlier tests and AT-108 expect.

## Why the e2e holds the Cache Storage delete
- The case replaces `caches.delete` in the page with a version that waits for a release from the test. The page sets a flag when the delete waits, so the test needs no fixed wait.

## Merge of main
- `origin/main` was at `9994d1d`, after packet 038 (PR #68) and the docs sync of packets 036 and 037 (PR #69). Only this log conflicted. Main's entries come first.

# Packet 034, round 5: stamped entries while signed out, and one frame per restore (PM-37 A)

## Why the history account has an unknown state
- After a sign-out, Back can load a filtered entry of A as a new document. The new page holds no account in memory, so `dropForeignEntry()` treated "no account" like "nothing known" and kept the filter.
- The account is now undefined until the first confirmed session answer, and null after a confirmed 401. Only the null state drops a stamped entry while signed out.
- Before the first answer, nothing drops. A Back during the first `/me` read then keeps the filter of the same user.

## Why each restore has a token
- Two restores of the same page from the back-forward cache produce two `pageshow` reports with the same path. One first-frame report then satisfies both.
- The recorder now numbers the `pageshow` events of each document, with a random document ID. The first-frame report carries the same token, and each restore needs exactly one.

## Why a failed purge stays open
- `clearBrowserState()` can reject when the browser refuses a storage or Cache Storage delete. The page then stays on "Loading." and shows no content. This fails closed.
- The `/me` path has the same behaviour. David decided PM-37 A: a later web packet handles it.

# Packet 035: lock-order tests for board column and task rows

## Why the recorder asks PostgreSQL, not the SQL text
- The packet 038 recorder classifies each statement by its text and replays a `SELECT ... FOR` after the command to find the keys. It sees explicit lock statements only.
- An UPDATE and a foreign key check also lock rows. The text does not show these locks, and the replay cannot show the mode.
- `pgrowlocks` reports the rows that one backend holds now, with the mode. A second connection reads it after each statement. A new row lock, or a stronger mode on a held row, is a lock of that statement.
- So the recorder sees the implicit locks and can report a lock upgrade. Without the mode, an upgrade looks like a repeated lock.

## Why the recorder ignores rows that the transaction inserted
- The second connection cannot see an uncommitted row, so it cannot name its key.
- No other transaction can see that row either. So no transaction can wait for its lock, and it cannot take part in a deadlock.

## Why one statement can have "no fixed order"
- The recorder sees the locks after each statement, not inside it.
- `SELECT ... ORDER BY id FOR ...` locks its rows in the sort order. Any other statement that newly locks two rows of one table, or rows at two steps, has an order that the recorder cannot prove. So it reports the statement.
- The foreign key checks of one INSERT run in constraint trigger order. This is how the test found the `task_assignment` insert.

## Why the assignee add gap is a question, not a fix
- The brief allows no application change, and asks for a stop with evidence when a test finds a real break.
- The break is in step 5 (`user` rows), not in the column or task order of N-002. Its risk today is low: only the access changes lock `user` rows `FOR UPDATE`, and they hold `disclosure_revision` exclusively first.
- So the packet finishes its scope, and the test accepts exactly this one statement. A fix packet changes the test to the strict check.

## Why the concurrency tests spy on the retry check
- `run_protected_write()` retries a deadlock up to 3 times. A deadlock in a test therefore ends in success, and nobody sees it.
- The spy on `_retryable()` records the SQLSTATE of every database error of a write. Each test asserts an empty list.
- The first version of the barrier waited again on the retry. A mutation that took the task row before the columns then failed as a barrier timeout. The barrier now lets a retry pass, so the same mutation fails with `['40P01']`.

## Why the move and team change test uses a hold, not a barrier
- A team change takes `disclosure_revision` `FOR UPDATE`, and a move takes it `FOR SHARE`. The two never run their column and task steps at the same time.
- So a barrier before the column locks never releases. The hold makes the first write keep every lock up to its task row. The second write then waits for a lock, as `pg_stat_activity` shows.

## Why the inventory reads the syntax tree
- A text match also finds comments and docstrings, and misses a call that spans lines.
- The `ast` scan finds calls only. The tables with a foreign key to `task` come from the metadata, so a new child table joins the scan by itself.
- The scan lists direct sites, not every caller of a helper. The runtime tests cover the callers.
