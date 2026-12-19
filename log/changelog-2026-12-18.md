# Packet 058, round 6 (Codex review of db77b25)

## Why a gone name is a busy refusal
- `LOCK TABLE` resolves each listed name before it waits. A listed table renamed with no new table under its name makes it raise `UndefinedTable` at once.
- The command printed "failed (UndefinedTable)". `_try_lock()` now turns `UndefinedTable` and `InvalidSchemaName` into the busy refusal. `_rows_or_busy()` treats them like a lock timeout.
- The first draft of the test renamed the table while the holder kept its lock. The next try already failed in `LOCK TABLE`, so the read path was not reached. The "read" case now renames just before the reads.

## Why the integration test checks the hand-off
- `_bounded()` returns `None` also after a database error at once. So `result is None` alone passed that path.
- The test now expects one pending examination handed to the cleanup and cancelled. It has no phase check, so the real timer can expire in any phase.

## Why the backstop test holds the writer with an event
- With `gather()` the logout always ended before "resumed", by the setup of the test. It did not show that the backstop ended the hand-off.
- Now an event holds the writer. A separate connection waits until PostgreSQL ends the hand-off backend. Then the logout must succeed, and then the event releases the writer.
- Without the backstop, the test fails at its 20 s `wait_for` limit, after 20.3 s, and does not hang.

## Frame-receive windows
- About 160 sites wait for frames with windows from 0.2 s to 10 s. The windows of 0.2 s and 0.3 s expect no frame.
- The smallest window that requires a frame is 0.5 s, in `test_live_queue_rules.py:147`. The frame arrives under 0.1 ms after the frame before it, also under contention. So no window changes.
- The survey lists these windows as one group (PM-155 A).

## Why two holder tests turn autovacuum off on activity
- The first contention set failed `test_index_holder_refuses_as_busy_without_waiting` in 2 of 10 runs. The refusal was busy with no wait, but all 5 tries failed, not only the path with the table lock.
- A probe with a 1-second naptime showed the cause 3 times out of 3. An autovacuum worker held `SHARE UPDATE EXCLUSIVE` on `activity` and waited for `AccessShareLock` on `ix_activity_task`, the index of the holder.
- The command behaved correctly. The test expected one path. The fixture `no_autovacuum_on_activity` sets `autovacuum_enabled = false` on `activity` for the two tests that expect the path with the table lock, and resets it. With the fixture, the forced probe passed 3 of 3.

## Round 6 runs
- The 17 changed scale load tests passed 30 of 30 without load and 10 of 10 under contention, after the autovacuum fixture.
- The two AC11 bound tests and the backstop test passed 20 of 20 and 10 of 10.

# Packet 058, round 7 (Codex review of 4fbbfc9, PM-156 A)

## Why name errors lead to the identity check
- A sequence under the old name of a renamed listed table makes `LOCK TABLE` raise `WrongObjectType`. Round 6 caught only `UndefinedTable` and `InvalidSchemaName`.
- The command now catches four classes: `UndefinedTable`, `InvalidSchemaName`, `UndefinedObject` and `WrongObjectType`. Then it checks that each listed name still names its listed oid.
- A changed identity gives the busy refusal. Unchanged tables re-raise the error, so a fault with another cause still shows as "failed (...)".
- A sequence can be read, and it has a row. So without the table lock the identity check also runs before a "not empty" refusal.

## Why the bound tests record the timeout
- With `timeout=0` in `_bounded()`, both AC11 bound tests passed. The integration test still found one pending hand-off, and the hand-off test ends the wait itself.
- Both tests now record the timeout of each `asyncio.wait()` in the access module and expect exactly 1.0 seconds.

## Why the swap tests use an event
- The holder swapped the table after the first refused try. The next try came 100 ms later. So a slow swap possibly came after that try.
- Now the load waits after a refused try until the holder has swapped the table and ended its lock.

## The 5-second check of the access engine
- `test_live_access_engine.py:84` waits up to 5 s for the access check to examine a new revision. The check ran after 0.85 to 0.91 s, also under contention. The margin is about 5.5 times, so the check stays.

# Packet 058, round 8 (Codex review of 8e1a9dc, PM-158 A)

## Why the hand-off test records what ended the wait
- The controlled wait ends at the release, at the end of the task, or after a 30-second watchdog. The test did not check which one.
- A scratch run with a release event that nobody sets passed every other assertion. The new check fails it with `['watchdog']` after 30.3 s.

## Other points
- The 5 swap cases passed 10 more runs, so 30 of 30 in total.
- `test_registration_during_tick` gets its closure frame 0.009 s after the commit, and 0.019 s under contention. The 5-second limit stays.
- The test plan credits `test_bound_fires_on_time_with_many_inboxes_and_changes` for AT-102 point 3.
- Spec 058 and the CHANGELOG now say the same as "Open risks". The busy refusal is guaranteed for name-resolution and wrong-object errors after the identity check. Other rename or replace cases are best-effort.

# Packet 062 (PM-157): pacing of the examination loops

## Why one shared Pacer
- Each loop had its own `Pacer` before. Short loops in a row with no await between them add their units in one loop turn. Three loops of 19,999 units each give about 60,000 units in one turn.
- `examine()` now makes one `Pacer` and passes it to `permitted_many()`. The five loops over the subscriptions share its counter. So one turn holds at most 20,000 units of these loops.
- `permitted_many()` makes its own `Pacer` when the caller gives none. The equivalence tests of packet 056 call it alone and stay unchanged.

## Why the test counts list items, not Pacer steps
- A count of `Pacer` steps cannot see a loop that has no step. Such a test passes with the pacing removed.
- The test gives `examine()` counting lists: the entries, the pairs and the results. Each item that a loop takes counts in its loop turn.
- Before the change: 300,000 items in 3 turns, at most 150,000 in one turn. After: 250,000 items in 13 turns, at most 20,000 in one turn. The old code took each list twice in two places, so it took more items.
- With only the new `pacer.step()` lines removed: at most 150,000 items in one turn, and the test fails.

## Why the hand-off test sets the deadline at the session step
- The old test set the absolute deadline 0.5 s ahead before `hand_off()` started. The checkout, the backstop and the revision lock ran inside that window.
- A wrapper of `lock_session()` now sets the deadline 2 s ahead and then runs the real session step. The database still measures the window.
- The second frame waits on an event that nobody sets. Only the guard ends that wait, so no sleep decides the result. The test asserts exactly one sent frame.
- No controlled loop clock. It also moves the timeouts of `asyncio` inside the hand-off.

## What stays unpaced
- The sort of the task and board IDs of one actor is one call. It took 0.055 s for 50,000 UUIDs on this host. A `Pacer` cannot split it. It is a Follow-up in spec 062, with `_entries()`, the `by_user` loop and `_apply()` of the watcher.

# Packet 062, round 2 (Codex review of 87eebae)

## Why one Pacer for the drain and refetch loops too
- `examine()` built the drain input in one more pass, and `_frame_rows()` built its drain map in a comprehension. With all 50,000 subscriptions closed, one turn held 60,251 items.
- The sort loop of `examine()` now builds the drain input. `_frame_rows()` and `_refetches()` take the `Pacer` of `examine()` as an optional argument.
- A direct caller with no `Pacer` gets a new one. So `test_live_set_batches.py` and `test_live_set_stream.py` call them as before.
- `_frame_rows()` now builds the list of subscriptions with frame events in its paced loop. The branch generator then yields a branch for each item, and `batched()` yields every 250 branches.

## Why the old-scope test counts the sorted list
- The argument build and the result loop iterate the sorted old scopes. The test replaces `sorted` in `set_checks` with a sort that returns a counting list.
- `readable_tasks()` also calls `sorted`, but `_batches()` slices that list. Slices do not count.

## Why the hand-off test moves a controlled guard
- Round 1 still set a 2-second window before the first frame. The guard also ended within milliseconds of the 2-second idle backstop.
- The guard check after the wait for the socket reads `Deadlines.guard`. The test replaces `Deadlines` with a class that lets it move the guard.
- The armed timeout of the wait uses the guard of the database: 60 seconds. So the test cannot end the wait through that timeout. It ends the wait itself, and the check after the wait stops the frame.
- The measured database time left is between 50 and 60 seconds in the test. `test_absolute_deadline` covers the real guard timer.

# Packet 062, round 3 (Codex review of fe02e4a)

## Why the all-close test counts subscription reads
- The counts began at the argument of `_frame_rows()`. An unpaced pass in `examine()` that built that argument did not show.
- The entries of the all-close test now count each read of `entry[1]` in a second counter. The pair loop and the sort loop each read it once for each entry.
- With the unpaced pass back, one turn held 50,000 reads, and the test failed.

## Why a role change from no profile
- No fixture had an access change after the inbox cutoff, so `_refetches()` returned before its refetch loop.
- The change `{user_id, from_role: null}` makes the state before read nothing. The contributor has a notification of an Intranet refresh task, so every inbox differs and refetches.
- `inboxes_affected()` returns a list that counts each index read. The refetch loop reads one result for each pending inbox.

## Why the hand-off test records the bound
- The second `ready()` returned at once. A wait bound by the send deadline only still passed the test.
- The send deadline is now 120 seconds, after the 60-second guard. A stand-in for `asyncio` in the hand-off module records the deadline of each `timeout_at()`.

## The actor map step
- No test fails without the step of the actor map in `_readable_old_scopes()`. The map has one item for each actor, at most 1,000, and the loop reads no list that a test can count.
- The step stays, so the shared `Pacer` counts every unit of the examination.

# Packet 062, round 4 (Codex review of bbe9d94)

## Why the guard test has no clock margin
- The test set the absolute deadline before the checkout and asserted more than 50 seconds left. A setup of 10 seconds failed it, also when the guard worked.
- The session now has 3,600 seconds left, and the test asserts only `0 < left <= 3,600`. A slow setup makes `left` smaller, but not 0.
- `test_live_deadlines.py::test_absolute_deadline` covers the guard from the database time.

## Why ready() checks the open timeout
- The recorded bounds also passed when the sender awaited `ready()` before it entered the timeout.
- The stand-in for `asyncio` keeps the deadline of each open `timeout_at()` context. `ready` asserts one open context with the database guard as its bound.

## The actor map step
- Round 3 said that no test can show this step. A `Pacer` two units short of its budget shows it: one pair takes one unit, so only the actor map step can yield.

# Packet 062, round 5 (Codex review of 2ed68bb, PM-161 A)

## Why the guard test turns the backstop off
- The hand-off transaction set the production backstop of 2 seconds. A host that paused the test for 2 seconds ended the transaction with `FAILED`, also when the guard worked.
- The test sets `SET_BACKSTOP` to `SET LOCAL idle_in_transaction_session_timeout = 0`. The hand-off runs the constant as its first statement, so the change is local to that transaction.
- `test_stall_past_backstop_then_sign_out` reads `2s` inside the hand-off and sees PostgreSQL end the backend. `test_statement_order` checks the statement. Both still cover the production backstop.
- PM-161 A: further host-speed cases of this test are Follow-ups, not fixes.

# Packet 064: design system (Tailwind CSS v4, shadcn/ui on Base UI, Studio)

## Why Base UI, and what `shadcn init` added that the packet removes
- David changed the brief on 2026-12-18 from Radix to Base UI, the shadcn/ui default since July 2026. An earlier stopped job had set up shadcn/ui on Radix. Its Tailwind set-up, tokens, brand files and shell were kept. The Radix parts were redone.
- `shadcn init -t vite -b base -p nova` (CLI 4.24.1) ran in a scratch copy of `web/`. It added `@base-ui/react`, `cn`, `tw-animate-css`, `shadcn` and `@fontsource-variable/geist`. `shadcn add` then gave the base-nova components.
- `shadcn` is the whole CLI as a runtime dependency, only for `shadcn/tailwind.css`. No component of the packet uses that file. Geist is a web font that David did not approve, and the mock-up uses system fonts. `tw-animate-css` is approved, but the packet has no animation.

## Why class-variance-authority is not kept
- The brief removes `clsx` from the lock file. `class-variance-authority` 0.7.1 depends on `clsx`, so `clsx` stays in the lock while it is installed.
- An npm override (`"clsx": "npm:cn@0.5.2"`) works with npm 10.9.4: cva imports `{ clsx }` by name, and `cn` exports it. But the local npm is 9.2.0 (Debian). It rejects the alias override with "Invalid comparator", so `make sync` and the Hermes worktrees break with it.
- Button and Badge have four or five variants each. Plain typed maps do the same work with no package.

## Why Button is a native button
- The Base UI Button always sets `tabindex="0"` on a native button (`useFocusableWhenDisabled`, default `tabIndex = 0`). It also wraps the key handlers.
- `BoardNarrow.test.tsx` checks that the card controls have no `tabindex`. The test checks behaviour, so it stays. The packet uses no Base UI Button feature, for example `focusableWhenDisabled`. The owned Button therefore renders `<button>`.
- The Base UI Collapsible trigger (the Menu button) uses the same hook. It is a new control, and no test constrains it.

## Why Move to is not a DropdownMenu
- A Base UI Menu renders its items only when open, with the roles `menu` and `menuitem`. The E2E walk-through and the live-board test click the button "Blocked" in the group "Move T-n to", and the E2E tests must stay unchanged. Move to stays a group of buttons.

## Why the semantic class names stay
- Tests check `card`, `card dragging`, `board board-narrow`, `.filter-summary`, `.inbox .card-id` and more. The brief allows a test change only where a test checks a class name, but no test needed one. `index.css` styles these names in the components layer with the tokens.

## Why the task page keeps its DOM order
- The mock-up puts the facts on the right. A move of the elements in the DOM changes the reading and Tab order. The CSS grid places the facts panel in the second column instead.

## Screenshots
- `e2e/` belongs to packet 063, so the screenshots came from a throwaway driver outside the repository. It imported `e2e/run_e2e.py` unchanged, replaced only `run_playwright`, and mounted its own config and spec into the runner container. The harness cleanup removed the stack.

# Packet 064, round 2 (Codex review of 60049e5)

## Why the wordmark is no link during a resume
- On main the heading was plain text. The Projects link sat in the user bar, which a resumed tab hides until `/me` answers (DEC-29.5). The new wordmark link stayed active, so a click left the page and its draft before the check ended.
- `TopBar` passes no `navigate` to the brand while the user bar is hidden. While the session loads, App passes none anyway.

## Why the focus goes to the Menu button after a menu navigation
- The visit change closes the menu, and Base UI hides the panel with `hidden`. The focused link is then hidden, and Chromium moves the focus to the body.
- A layout effect runs after the commit and before the focus fixup. It moves the focus to the Menu button only when the focus is still in the menu or on the body. A screen that placed the focus elsewhere keeps it.

## Why the disabled look uses colours
- Opacity 0.55 on the element also fades its outline. The outline then measured 2.47:1 on the card colour. Muted text, border and fill tokens keep the outline at 6.26:1.
- The ghost card controls had muted text when they acted, so a dimmed state needed a different colour. They now use the foreground colour, and the dimmed state uses the muted foreground (5.68:1).
- Tailwind finds classes by scanning the source text. A first draft built the hover classes with template strings, and Tailwind generated none of them. The classes are literal now.

## Why lists get role="list" and a marker rule
- Preflight sets `list-style: none` on all lists. Safari with VoiceOver drops the list role of a list without markers.
- The lists that main showed without markers keep that look and get `role="list"`. The other lists get their markers back from a base rule.
- The check lives in the Vitest setup as a MutationObserver. Testing Library cleans up before a setup `afterEach` runs, so the observer records each list when it enters the DOM. The script tests run in Node, so the observer is optional there.

## Why the table boxes have their own names
- The box needs a name because it takes the focus. The section around it is already a region named by the heading. A second region with the same name made `getByRole("region", { name: "Projects" })` find two elements, and a screen reader lists both. The box is "Projects table" instead.

## How the CSP check ran
- `proxy-dev` sends no CSP, and `e2e/` belongs to packet 063. A driver outside the repository reused `e2e/run_e2e.py` and replaced only `run_playwright`.
- In the runner, Playwright served the SPA document and `/assets/` from the built `web/dist` with the header of `security-headers.inc.template`. `/api`, `/auth` and Dex went to the throwaway stack.
- A first run had one CSP console message without a place. The second run tagged each message with its phase. The message came from the positive control, the deliberate inline `<style>` element.

## Lock file
- The first install had moved two Babel packages to 7.29.20 and recorded the optional vitest peer `@opentelemetry/api`. main has neither. Round 2 restored both entries of main and ran `npm install` with npm 9.2 to confirm the lock.
- `npm ci --dry-run` with npm 9.2 removed `node_modules`. A real `npm ci` restored it.

## Commit order
- The spec commit came after the implementation commits. A scripted `git rebase -i origin/main` with `GIT_SEQUENCE_EDITOR` moved it first. `git diff` between the old and the new tip was empty.

# Packet 064, round 3 (Codex review of b925b58)

## Licence notices
- Vite 8 has the option `build.license`. Its type definitions say: true writes `.vite/license.md`, and an object sets `fileName`. The packet uses `third-party-licenses.md` in the root of `dist/`, so a reader finds it next to `index.html`.
- Vite lists only the bundled packages. Tree shaking drops `@floating-ui/react-dom`, `reselect` and `use-sync-external-store` from the bundle, so they are not in the file.

## Narrow inbox link
- CSS cannot show a child of the hidden Menu panel. A second copy of the link gives two inbox links. App therefore places the one inbox node by `useNarrowView()`. A wide screen shows it in the main navigation, a narrow screen in a top bar slot.
- The node mounts again when the viewport crosses the breakpoint. That reads the unread count once more. The feed and the count keep their conditions.

## Focus clearance
- On a narrow screen the open Menu is tall. A sticky bar with that Menu can cover most of the page. The bar is now sticky on a wide screen only.
- On a wide screen the bar can wrap to two rows. A fixed `scroll-padding-top` is then too small. A ResizeObserver writes the bar height to a CSS variable through the CSSOM, which the CSP allows.
- A first value of the fallback was `4rem`. The breakpoint test reads every `rem)` in the stylesheet as a breakpoint, so the fallback is `64px`.

## Focus after a navigation
- The round 2 fallback moved the focus to the Menu button when the focus was on the body. A page link that unmounts its screen also leaves the focus on the body, so the fallback took the focus from main's behaviour.
- The render that sees the new visit runs before the commit removes the old screen. A read of `document.activeElement` there tells where the focus was.

## Lock metadata
- A per-field comparison against main showed the six `libc` fields and three metadata changes. The `libc` fields came from an npm version difference and are back. The three others come from `@base-ui/react`: a run-time dependency and an optional peer.

# Packet 064, round 4 (Codex review of 3f19e23)

## Card controls on touch devices
- `(hover: hover)` is true when the primary pointer can hover. A touch laptop with a mouse, or a tablet with a mouse, matches it, and a tap then hit an invisible control. `(not (any-pointer: coarse))` asks whether any pointer is coarse. The controls now hide only when none is.

## Search from the open narrow Menu
- The round 3 rule moved the focus to the Menu button after any navigation that started in the Menu. A search starts in the Menu too, and the Search screen then focuses its heading. The Menu button took the focus first, so a screen reader announced it before the heading.
- A focus inside `role="search"` is no menu navigation now.

## Inbox link across the breakpoint
- The inbox node moves between the main navigation and the top bar, so React mounts it again. The pattern of the Menu refocus works here too. The render that sees the new layout still has the old DOM, so it can read the focus.

## Reflow
- `overflow-wrap: anywhere` lowers the min-content width of a text box. A grid or flex item still has `min-width: auto` and keeps the width of its content, so the item also needs `min-width: 0`.
- Table cells are left out of the wrap rule. A table in its scroll box keeps its natural width, so the names stay readable, and the box scrolls.

## E2E cleanup
- `run_e2e.py --clean` lists every `pm-app-e2e-*` project on the machine. In round 3 it removed the active run of another job. Round 4 does not use it. Each run cleans up after itself, and a check by run id confirms that nothing of that run is left.

# Packet 064, round 5 (Codex review of 7c66328)

## One focus invariant for the narrow Menu
- Rounds 2 to 4 fixed single cases. Round 5 states one rule and checks every way the Menu or the layout can change. The rule: no change of route, layout or Menu state hides the focused element. When the Menu closes with the focus in it, the Menu button gets the focus. A search submission is the one exception, because the Search screen focuses its heading.

## Why a submit capture marks the search
- Round 4 treated any focus in the search form as "not a menu navigation". Back or Forward with the focus in the search box then closed the Menu and left the focus on a hidden box.
- A submit capture on the Menu panel sees the search form submit before the form handler runs. It marks a non-empty search for the visit that follows and closes the Menu itself. A timer clears the mark after React has rendered the event, so a later Back is a normal visit again.
- A second search on the search screen starts no new visit, because `startSearch` navigates only from another route. The capture closes the Menu, so this case needs no visit.
- An empty search shows the prompt and focuses nothing, so it keeps the normal rule.

## Why the Menu opens on a change to the narrow layout
- On a wide screen the user bar is always open. A zoom into the narrow layout closed it and hid a focused link, search box or Sign out button. The render that sees the new layout still has the old DOM, so it reads the focus and opens the Menu.

## Escape
- The Escape handler sat on the Collapsible root, which also holds the wordmark and the narrow inbox link. It is now on the Menu button and the Menu panel only.

## e2e cleanup instructions
- The test plan still said "then `make e2e-clean`". Reviewers now remove only the resources of their own run id.

# Packet 064, round 6 (Codex review of b910dda)

## Inbox count reader
- React mounts an element again when it moves to another parent. The inbox link moved between the main navigation and the narrow top bar. Each resize reset the count and sent a new count request. Main sends no request on a resize.
- `UnreadCountReader` now holds the count, the polling and the live refresh. App mounts it once, outside the layout. Its key keeps the DEC-29.5 rule: a new session or role reads the count again. The reader reports null when it mounts, so the old count never shows for a new session.

## Menu button on a change to the wide layout
- The Menu button exists on the narrow layout only. The render that sees the wide layout still has the button in the DOM, so it can tell that the button has the focus. After the commit the first navigation link gets it.

## Blank search
- A blank search on the search screen starts no visit, so the visit rule did not close the Menu. The submit capture now closes the Menu and focuses the Menu button for a blank search on every route.
- The visit rule now only sets the refocus mark and never clears it, because the submit capture can set it in the same event.

## Table box (PM-165 A)
- A box that always took the focus added a landmark and a Tab stop that main does not have. The box now takes the role, the name and the Tab stop only while `scrollWidth` is greater than `clientWidth`.
- The Chromium check ran twice. In the first run the reflow walk on the same stack added a project with a 200-character name. The project table then overflowed at 1280 px too. That is the rule. The second run used a fresh stack.

## Invariant wording
- The Search screen focuses its heading after a search and after Back with a remembered term, as on main. The invariant now says that a screen that moves the focus on arrival keeps that focus.

# Packet 063 (automated manual sessions of AT-31 and AT-136)

## Why the tests sample a window and do not wait
- `tests/test_e2e_runner.py` rejects the words `waitForTimeout` and `setTimeout` in e2e tests (packet 032). A fixed wait hides slowness and causes flakes.
- A negative check, for example "the board does not change during the drag", still needs a time window. `observeFor()` samples the page every 200 ms and returns every sample. The window starts only after the trigger is proven, for example after the column frame reached B.
- The held requests use the same window: the test holds the write with `page.route`, samples the pending state for 3 seconds, then releases the write. The manual script holds 10 seconds. 3 seconds keep the run short.

## Why the runner passes Playwright arguments
- The brief asks for 5 runs of the new specs in a row. Five full `make e2e-dev` runs take more than 35 minutes, and `make e2e-dev` has no filter.
- `uv run python e2e/run_e2e.py -- --project manual-sessions --repeat-each 5` uses one stack. The `Run` field `playwright_args` has a default, so `make e2e-dev`, `run_measure.py` and the existing tests do not change.

## Why a keyboard reorder test is test.fixme
- In every run, the focus went to the page after a keyboard Up, Down, Top or Bottom, at 1280 and 375 CSS pixels. A first guess was the DOM move of the card node. The data refuted it, because Up and Top lost the focus too.
- The likely cause is `disabled={busy}` on every card button during the own write. Chromium removes the focus from an element that becomes disabled. Background work uses `aria-disabled`, and the packet 029 live test proves that it keeps the focus.
- jsdom keeps the focus on a disabled button, so the Vitest cases cannot show it.
- A fix needs `web/src`, which this packet does not change. M3 and M4 record the focus and keep their other checks. `manual-m4-reorder-focus.spec.ts` holds the check as `test.fixme`. A run without the fixme failed after each action.

## Why the date fields are an exception of the focus check
- A native date field moves the focus to a segment in the shadow tree of the browser. The field does not match `:focus-visible`, so the outline of `styles.css` does not show. The browser draws its own segment highlight.
- The page cannot style that shadow tree, so the test cannot pass without a CSS change. The test records a `[focus]` line, and spec 063 asks David.

## Why the tests wait for an idle board
- While background work runs (a live reload or the load after "Back to board"), the board controls keep the focus but ignore the action (packet 029). A person presses again. A test that presses once then fails.
- `waitIdle()` waits until "Refresh" is enabled and not `aria-disabled`. It changes no behaviour of the application.

## Licence of axe-core
- `@axe-core/playwright` 4.14.1 and `axe-core` 4.14.1 are MPL-2.0, a weak file-level copyleft licence, by the `license` field of both packages.
- The repository has no licence rule for test tools. A confirmation by legal is a question for David. (Corrected in round 5 of packet 063: this item cited ADR-0000, must-have 10. That must-have belongs to the build-or-buy evaluation that DEC-20 withdrew, and it approves no licence.)
- The files are unmodified and live only in the runner image of `make e2e-dev`. They are not in the application images, the web bundle or a release.

## Why the tests wait for the reload after an own live frame
- An own write of the board comes back as a live frame. 300 ms later the board reloads in the background, and its controls ignore an action. `waitIdle()` alone can pass in the 300 ms gap.
- The repeat runs showed it twice: a dropped "Top" key press in M3, and a dropped click of user A in M4. `settleAfterWrite()` waits for a frame after the write, then for a board read after that frame, then for an idle board.

## A repeat run killed by a parallel cleanup
- One 5-run repeat ended with exit 137 and no failed test. The cleanup of a parallel `make e2e-dev` in the packet 064 worktree removed every `pm-app-e2e-*` project, also this run. The rerun passed. This packet ran `make e2e-clean` only when no other run was active.
