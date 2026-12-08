# Packet 020: accept setup-uv patch tags in the workflow tests

## Why a line check and not a major tag
- setup-uv publishes only full version tags. It has no `v10` major tag (`log/changelog-2026-12-02.md`). The workflows must therefore pin `vX.Y.Z`.
- Before this packet, two tests pinned `v10.4.1`. Dependabot PR #46 (`v10.4.2`) failed them. Every later setup-uv update fails the same way.
- David's decision 2026-12-07 (packet 020): the tests accept any full tag on the 10 line. A v11 tag still fails, as the other version-line guards do (DEC-11).

## Why one helper module
- `tests/workflow_support.py` holds the rule once. `test_repo_config.py` and `test_e2e_workflow.py` import it. Two copies of a regular expression can drift.
- `tests/container_support.py` already uses this pattern. The default pytest import mode `prepend` puts `tests/` on `sys.path`, because `tests/conftest.py` is there. A plain import therefore works.

## Why mask, not split the list
- `mask_setup_uv` replaces the setup-uv value with a placeholder. The test then compares the whole list.
- This keeps the order check and the exact values of the other actions and steps in one assertion.
- A v11 tag is not masked. The assertion diff then shows the real tag.

## Why the placeholder is an object (review round 2)
- Round 1 used the string `astral-sh/setup-uv@<v10 line>`. `mask_setup_uv` left this string unchanged, so a workflow with this literal in both files passed every test.
- `SETUP_UV` is now an object with identity equality. `yaml.safe_load` returns only plain values, so no workflow value can be equal to it.
- A related gap: `test_e2e_workflow_steps` builds one list from `uses` values and step names. A step with the name `astral-sh/setup-uv@v10.4.1` and no `uses` key passed it. `test_e2e_workflow_actions_match_ci` caught that case, but the step test now also checks the `uses` values alone.
- The mismatch test derives its new tag from the loaded tag. A fixed tag such as `v10.99.0` changes nothing when the workflows already use it.

## Why `[0-9]` and `fullmatch`
- `\d` matches every Unicode digit, for example the Arabic-Indic zero. `[0-9]` matches ASCII digits only.
- `fullmatch` rejects a trailing new line. `re.match` with `$` accepts one.

## Why no second match test
- `test_e2e_workflow_actions_match_ci` already compares the setup-uv version of `e2e.yml` with `ci.yml`.
- The packet moves this comparison into `action_problems`. An adversarial test feeds it a changed copy of each file. No test reads a changed file from disk.

## Proof on throwaway copies
- The script copied `tests/`, `api/tests/`, `.github/workflows/` and `pyproject.toml` to `/dev/shm/p020/proof/<scenario>` and changed the tags there.
- `api/tests/` is needed because `tests/conftest.py` loads `api/tests/docker_gate.py`.
- The script deleted the copies. The branch keeps `v10.4.1` in both workflows.

# Packet 021: bring CLAUDE.md up to date with main

## Why a packet for one guidance file
- `validate_pr.py` counts only `README.md`, `CHANGELOG.md` and text files under `docs/`, `.ai/` and `.github/` as docs. `CLAUDE.md` is code for the validator.
- David's decision 2026-12-07 (option 1 of the docs-016-sync review): the `CLAUDE.md` update is its own packet. The validator does not change.

## Why the Dependabot order of AGENTS.md
- `test_agents_github_enforcement` checks `` `e2e/package.json`, `e2e/package-lock.json`, `e2e/Dockerfile` `` after `deploy/compose/compose.yaml` in `AGENTS.md`.
- `DEPENDABOT_ALLOWED_ROOT_FILES` in `validate_pr.py` uses the same source order. `CLAUDE.md` now uses it too, and a test compares the lists.
- The old exact string in `test_claude_md_local_stack` ended with `compose.yaml` or workflow YAML files. It cannot stay with three more files in the list, so the assertion checks the longer list. The meaning is the same.

## Why tests against the sources
- A fixed string in a test only proves what the writer typed. It does not find the next drift.
- The new tests read these sources:
  - the workflow names and the `.PHONY` targets
  - the `git ls-files` top-level folders and the `sqlalchemy[asyncio]` pin
  - the Dependabot list of `AGENTS.md` and `validate_pr.py`. A new workflow, target or folder on `main` then fails until `CLAUDE.md` names it.
- The folder test uses `git ls-files`, not the file system. Untracked folders such as `.venv/`, `.dev-certs/` or `node_modules/` then do not count.
- The make comment test first checks the `Makefile` recipe. A removed step then fails the test, so the comment cannot keep naming it.

## Why pointers for the operator commands
- The `dev-seed` and `admin-bootstrap` commands are long and carry issuer values. `README.md` owns them and its tests check them. `CLAUDE.md` names the commands and points to the README sections.

## Gaps reported, not fixed
- `README.md` does not list `make spike-0008-v11` in its target table.
- "Numbered packet system" tells agents to look in `docs/specs/` for the highest prefix. Open branches (017, 018) are not in `docs/specs/` on `main`.

# Packet 017, review round 1: column requests, long reloads and reload messages

Packet: `docs/specs/017-board-order.md`

## Why a request generation for each column

- Load more read the loaded cards before its request and appended the answer after it. Sometimes a reload after a reorder answered first. The late Load more answer then wrote the old order back.
- A counter for each column now marks the newest request. A reload or a Load more increments it. An answer with an older number changes nothing. A reload also ends a pending Load more, so its button works again.
- A new board answer already drops every column change, because the changes belong to one board answer.

## Why the reload follows the cursors

- The server gives at most 200 cards for each request. Load more can load more than 200 cards, so a reload with one request lost cards (KX-04).
- The reload asks for the first page with the loaded count, at most 200. Then it follows `next_cursor` until every loaded card is back or the column ends.
- A `409` between two pages means that the column changed during the reload. The reload then starts once more from the first page. A second `409` gives the reload alert.

## Why the messages wait for the reload

- The messages said "The column is reloaded." before the reload answered. A failed reload left the old order on screen with a message that said the opposite.
- The reload now returns its result. The reason of a failure gets "The column is reloaded." only after a successful reload. A failed reload shows its own alert. A `403` or `404` reload says that access or the project is gone, as the board does.
- The generalising check found the same pattern in Move to. `useApiData().reload()` now resolves with the kind of the newest answer, so the move message can use it.

## Why the Done column keeps its window

- A column answer of the Done column has its own `done_window`. The note under the column showed the window of the first board answer, so its counts and cutoff disagreed with the cards (KX-05).
- The newest Done column answer now sets the window of the note. A new board answer replaces it again.

# Packet 017, review round 2: task row lock order, board answer identity and the shown order

Packet: `docs/specs/017-board-order.md`

## Why the reorder locks the whole column

- DEC-29.4 step 4 locks task rows in ID order. The reorder locked the moved task first. The respace and the repair then wrote other rows, which took their locks later and in another order.
- With equal keys on both boards, a project-board reorder held one task and waited for a second. A team-board reorder held the second and waited for the first. The deadlock retry hid it, but the rule was broken.
- Which rows the respace and the repair write depends on the keys. A smaller lock set needs a plan of every write before the locks, and a check of the set after them.
- The reorder therefore locks the moved task and every task of the named column in one statement, ordered by `id`, before any write. The column lock already serialises every rank writer of the column, so these row locks wait only for writes without that column lock.
- The mode is `FOR NO KEY UPDATE`, the mode of every later `UPDATE`, so no lock is upgraded.

## Why column requests belong to one board answer

- The request generation of round 1 covered one column only. A Refresh gave a new board answer, but a To Do reload of the old answer was still current for its column. Its late answer then reset the column changes to the old board answer, and a Done page of the new answer disappeared.
- A new board answer now makes every pending column request stale and ends a pending Load more. A column answer for an older board answer changes nothing.
- A layout effect records the shown board answer in the same commit. So no answer callback runs between the new render and the record.

## Why each board answer keeps its order

- `useApiData` keeps the old answer on screen while a new one loads. The reorder gate read the newest Sort by choice. After the sort was cleared, the sorted cards were reorderable, and their neighbours rewrote the manual order.
- Each board answer now carries the order and the Done scope of its request. Reordering needs a manual choice and a shown answer in manual order.
- Load more and column reloads send the order and the Done scope of the shown answer. Its cursors are bound to them, so the server does not refuse them with `400`.

# Packet 017, review round 3: one board request at a time

Packet: `docs/specs/017-board-order.md`

## Why one rule replaces the per-case guards

- Rounds 1 and 2 each found another web answer that arrived out of order and wrote over newer state. Each fix added a guard for one case, and the next review found another case.
- David decided on 2026-12-07 to replace the guards with one rule: the board runs at most one request at a time.
- `useSerialQueue()` runs every board request in the order it starts. A request starts at once when the queue is idle, so the timing of a single request does not change.
- `useBoard()` owns the board data and every board request: board loads, column reloads, Load more, Move to, reorders and Create task.
- A write and the reload after it are one unit. The reload reads the board answer that is current when it runs, so a Refresh can never throw the reload away.

## Why the controls are disabled as well

- The queue alone keeps the answers in order. A queued reorder still uses the neighbours of the cards that the user saw, and a pending Refresh can replace those cards.
- So Refresh, Move to, Load more, drag and the four reorder actions are disabled while the queue is busy. A user acts only on cards that no pending request replaces.
- Sort by, the Done scope and a window focus stay available. They replace the whole board answer, so a queued load is correct.

## What became smaller

- `useColumnPages.ts`, `useReorderTask.ts` and `useMoveTask.ts` are gone. The request generations, the shown-board ref and the reload result of `useApiData` are gone.
- `useApiData` is the packet 013 version again. The project list and the team list of the form still use it.
- The column answer still checks that its board answer is shown. That is the second line of defence, not the rule.

## Known limit

- A request that never answers keeps the queue busy. The browser ends it with a network error after its own timeout. A page reload also ends it.

# Packet 017, review round 6: Create task through the guarded queue

Packet: `docs/specs/017-board-order.md`

- Create task used the raw board queue. A create queued behind a Refresh still sent its POST after the board closed, and its handlers ran on the closed form.
- Create now goes through the same guard as every other board request. The guard gives the form `null` when the board closed, and the form stops.
- The raw queue moved from `serialQueue.ts` into `useBoard.ts` and is private there. So no new call site can bypass the guard.
- A late `401` is the one answer that still counts after the close. It ends the session for the whole app (packet 013). The packet 013 test for an account switch during a create found this.

# Packet 022: pull the pinned images before the e2e stack starts

## The failure
- Every `E2E` run on `main` failed at the stack start: runs 47701415222, 47779803459 and 47792185290.
- `run_e2e.py` starts the stack with `--pull never`. The `dex` service is not built, and a new runner has no copy of its image. The developer host had the image in its cache, so the local run passed.
- David's decision 2026-12-07: fix the E2E workflow failure (card t_386cf828).

## Why a pull step and not a different pull policy
- `--pull missing` on the stack start also fixes the failure. But then the stack start can pull any image, and the run has no place to refuse a reference without a digest.
- A separate step checks every reference first and then pulls. The stack start, `migrate` and `dev-seed` keep `--pull never`, as packet 015 set them.

## Why the list comes from the Compose model
- `config --format json` gives the service name and the `build` key. `config --images` gives only the references. The error for a missing digest names the service, and the selection uses the `build` key.
- A new service without a `build` key gets into the list with no code change.
- The model holds the database passwords of the run. `compose_model` never puts the model into a message. A failed `config` shows the error output only.

## Why one `compose pull` with `--ignore-buildable`
- Compose pulls the reference exactly as the Compose file writes it, tag and digest.
- `--ignore-buildable` is a second guard. Compose skips a service that it can build, also when a later change passes one by mistake.
- The command names the selected services. Without names, `compose pull` pulls every service of the profiles.
- Compose 5.8.0 on this host and Compose 5.1.3 on the runner image `ubuntu-26.04` have the option. The release notes from v2.39.2 to v5.8.1 do not name it, so it is older.

## Why after the build
- The build already needs the network for the base images. A network problem shows up there first.
- The env file exists before the build, so the Compose model is complete.

## Why the cleanup does not change
- A pulled image is a pinned third-party image, as the base images of the build. Another run at the same time can use it. A removal of a shared image can break that run.
- The image tags of a run are `pm-app*:e2e-<id>` only. A test shows that no pulled reference is one of them, and that `make e2e-clean` selects none.

## Images that the run does not build
- Dex: no path onto a new runner before this packet. Now the pull step.
- PostgreSQL 17 (`PM_E2E_POSTGRES_IMAGE`): `up db` pulled it with the default policy. Now the pull step pulls it first.
- The base images of both Dockerfiles, the uv image and the Dockerfile frontend: BuildKit pulls them during the build. All are pinned by digest. No change.

## Codex round 1: no copy of a pin in the tests
- Round 1 of `test_pulled_images_of_the_e2e_model` compared the model with a literal copy of the Dex version and digest. Dependabot updates `deploy/compose/compose.yaml`, so each Dex update failed the required `test` job.
- The test now reads the Dex reference from `compose.yaml` and checks its digest. The unit tests use synthetic `v0.0.0` references.
- A search of the new test code found no other copy of a pin. The PostgreSQL reference already came from `api/tests/conftest.py`.
- Pins on `main` that stay on purpose: `api/tests/conftest.py` (the one source of the PostgreSQL test image), and three adversarial cases in `tests/test_dockerfile.py`.
- Proof: with another Dex tag and digest in a changed `compose.yaml`, the pull tests passed. The file was then restored.

## Codex round 2: the failure paths of the pull step
- Round 1 tested the pull command with a fake that always succeeded. No test reached a failed or a stalled pull.
- A stalled command raised `subprocess.TimeoutExpired` up to the run log. Its text shows the command line, not the step. AC5 requires the step name.
- Fix: `execute_pull_step` wraps `execute` for `config` and `pull`. A timeout becomes `<step> timed out after <n> s`. The other steps keep their behaviour.
- Tests run the real `smoke_test` and `run_steps` with a fake Docker host. A failed or stalled step stops the run before the database start, and the cleanup runs.
- A walk through the failure modes of the spec found one more gap: a service that is not a map. A new case covers it.
- DEC-39 is in the decision register since PR #47 (merge `954b9c4`). The spec now cites it as recorded. The follow-up for the decision of 2026-12-07 names no number. The requester assigns it.

# Packet 019: task detail, task edit, assignees and activity

## Why project-link change is not built
- The Increment 2 row of 06, section 2.3 names "task detail", "assignment notifications" and "activity". It does not name project-link changes. AT-17 and AT-18 have no increment.
- DEC-37.8 (C) needs a confirmation that shows what becomes visible to the destination readers before the move saves. 01-work-management, section 6.4 adds a server check of that preview (P). No design for the preview exists.
- The brief said: stop and ask when the scope is unclear. The spec asks David. The general update has no project field, so no path changes a project link today (AC-15).

## Why assignee changes take no If-Match
- D-05 asks for optimistic checks of replacement detail edits. Adding or removing one person is not a replacement.
- With `If-Match` on assignee changes, an open editor gets a conflict after another user adds an assignee. D-05 says "unrelated detail edits do not cause conflicts".
- The task row lock serialises assignee changes of one task. An add of an existing assignee changes nothing, so a double click and two concurrent adds give one row, one event and one notification.

## Why a team change locks all four columns of the new team board
- The update reads the task first, without a lock. A concurrent move can change the workflow column before the task row lock.
- The card goes to the bottom of its current column on the new team board (KX-04). The write must hold the lock of that column. Locking all four columns in key order covers every column where the card can land. The lock order stays DEC-29.4.
- The brief said "the bottom of its To Do column". KX-04 says "the bottom of its column on that board". The document wins.

## Why 428 and not 409 for a missing If-Match
- A client without `If-Match` did not read a revision. A conflict body with the current state does not answer that request. `428 Precondition Required` names the missing header.

## Why the notification event is the activity row
- NT-02 asks for a unique recipient and event pair. The activity row is the one record of the assignment event, and it is written in the same transaction. A separate event table repeats the same facts.

## Why the downgrade keeps history
- Revision `0006` adds four activity actions. A downgrade to `0005` restores the old check as `NOT VALID`. The rows of the new actions stay, and new rows of those actions are refused. No history is deleted.

## Why the task page has its own request guard
- Packet 017 requires that no board request or state update runs after the board closes. The task page is a separate screen and takes the same rule. A request starts only while the page is open, and its answer changes nothing after the page closed. A late `401` still reaches the app shell.
- Writes run one at a time. After a write, the page reloads the task and the activity, so nothing changes on screen before the server answers.

## Known limit
- `web/src/adminAccess.test.tsx` (packet 018) failed twice in 18 runs on this host, once in the full suite and once alone. It waits on a `/me` answer with the default `findBy` timeout of 1 second. Packet 019 does not change admin code or that test.

# Packet 019, review round 1: guarded requests, kept drafts and the candidate cursor

## Why a failed reload keeps the page
- After a conflict or a denial, the page reloads the task. Before the fix, a failed reload replaced the loaded task with the error, and the editor closed with the unsaved text.
- KX-07 says "do not discard unsaved text". A network error or a server error says nothing about access. So the page keeps what it shows and adds an alert.
- A 404 still replaces the page, because the reader can no longer read the task (RT-03 exception). A 401 still ends the session.

## Why every request goes through the page guard
- The candidate list checked once that the page was open, then requested more pages after the user left. The team list of the editor used `useApiData`, which drops a late 401.
- One guard now covers every request of the page. It sends nothing after close and hands a late 401 to the app shell. One rule is simple to check, as in packet 017.

## Why the candidate list follows the team
- Eligibility depends on the responsible team for an operational task. After a team change, the old list offered people of the old team. The server refused them, but the select was wrong.

## Why the anchor uses the eligible set
- The cursor holds a user ID only. The page query filters the eligible people, but the anchor lookup read all users. A cursor that named another user then gave 200 instead of the 400 of the spec.

## David's decisions (PM-6 A)
- Project-link change: a separate packet. Retired-team move check: not decided here. Status-change notifications: Increment 3. Team change: the bottom of the current column.

# Packet 019, review round 2: pending saves, conflict display and late writes

## Why the fields are disabled while a save waits
- The form closes on a saved answer. Text that the user typed after Save was then lost. KX-07 says "do not discard unsaved text".
- Disabled fields are the simplest correct rule. The save answers fast, so the user waits only briefly.

## Why the conflict task shows at once
- After a 409, the form saves against the `current` task of the answer. Before the fix, a failed reload kept the old task on the page. The message "The current values are shown" was then false. The user then overwrote changes that the user never saw.
- Now every task in a write answer shows at once. Older reloads still in flight change nothing.

## Why a write checks the page again after its reload
- The write awaited the reload and then returned its result. When the page closed during the reload, the caller still showed a notice and changed state. Now the write answers null, as the guard does for every other request.

# Packet 023: refuse a move out of Done for a task of a retired team

## Why the check is the last check of the move
- The move already answers `404` for an invisible task, `409 revision_conflict` for stale revisions and `403` for a denied move.
- The new `409 team_retired` comes after all of them. A user who cannot see or move the task learns nothing about the team.
- The stale check stays before the new check. The user then reloads the card and gets `team_retired` on the next attempt.

## Why a team row lock, when `disclosure_revision` already orders the writes
- A retirement takes `disclosure_revision` FOR UPDATE (`access_change=True`). Every move holds it FOR SHARE. So a retirement and a move never overlap.
- The check still reads the team row FOR SHARE, step 5 of DEC-29.4, after the task row. A future write that changes `team.retired` without the access-change lock is then still ordered with the move.
- FOR SHARE conflicts with the FOR NO KEY UPDATE lock of the retirement. No lock upgrade, no new deadlock path.

## Why only "out of Done"
- DEC-41.1: a retired team has no unarchived task outside Done. Its archived tasks get `403` before the new check.
- A move into Done finishes work. DEC-41.1 asks for that, so the rule does not refuse it.
- A move from Done to Done changes nothing. It returns before any team read.

## Why the reorder and the edit do not change
- The reorder gives `409 reorder_conflict` when the named column is not the current column. It never changes the column.
- The edit (packet 019) changes the title, the description and the team. It keeps `workflow_state`.
- The board drag reorders inside one column only. "Move to" is the only board control that changes the column.

## Why no disabled control on the board
- The card has the team ID and the name only. The board does not know that a team is retired.
- A `retired` field on the card is a schema change of every card answer. The server check is the control, so the packet keeps the card schema.

## Test notes
- The fixture team Data has one member (`viewer`). The operational test uses Platform, whose members are `owner` and `contributor`.
- `test_retirement_after_concurrent_move` wraps `_apply_move` so the move holds its locks after its update. The retirement then waits on `disclosure_revision`.

# Packet 024: My tasks and the project board filters

## Why the free-text term is not in the address
- The brief said "Filters stay in the URL". KX-07 (C, DEC-29) says that free-text filter terms stay in page memory and never go to the page address or the history state. The requirement wins.
- The address holds the assignment mode, the people and the teams. These are IDs and option keys.
- The app shell holds the text of each board in a `Map` for the signed-in user. The `Screen` key holds the user ID, so sign-out and an account switch drop the map.

## Why the text returns only on a return from the task page
- A text term that came back on every visit would surprise a user who opens a board from the project list.
- The board marks its own history entry with `{projectId, query}` just before a card link opens a task. "Back to board" also pushes this state. The board restores the text only when its entry has this state for the same project.
- The board does not write its history state on mount. An App test checks that an account switch leaves `history.state` empty. A state written on mount fails that test.

## Why 422 and not a silent drop
- The brief asked to decide between `422` and ignoring the value. A silent drop shows a wider board than the user asked for, and the summary then lies.
- A hidden team and a missing team get the same body, so the answer discloses nothing. The web drops malformed address values before it sends them. For a `422`, the board names the cause and offers Clear filters.

## Why the cursor holds a filter digest
- KX-04 binds a page request to the filters. The digest is SHA-256 over the canonical filter: the trimmed text, the mode, and the sorted people and teams.
- The digest has a fixed length. A 200-character term with multi-byte characters cannot push the sealed cursor over 1,024 characters.
- The canonical form ignores the order of repeated values and the outer spaces of the text. A test sends the same filter in another spelling, and the cursor still opens.

## How DEC-40 works with filters
- The fingerprint uses the filtered loaded IDs and the filtered total. A filtered column therefore has its own total and its own fingerprint.
- An assignee change that makes a card match inside the loaded range changes the fingerprint, so the client gets `409 column_changed`.
- A new card or a reorder outside the filter changes neither, so Load more continues. A test checks that every matching card still comes once.

## Why no migration
- The board filter reads one project. `ix_task_project_board` limits the rows to that project, at most about 5,000 (KX-04). `ILIKE` over these rows needs no other index.
- My tasks starts from `ix_task_assignment_user`. One person holds a small part of the 50,000 tasks of FIX-02.
- A trigram index (`pg_trgm`) needs an extension on the central PostgreSQL service. It belongs to global search (FND-01), which searches every task.

## Why the old-filter cancel uses a generation, not the filter value
- A filter change from A to B and back to A gives the same filter value as before. An aborted read of the first A would then count as current, and its "failed" answer would show an error.
- Each filter change adds 1 to a generation. A read of an older generation does not start, and its answer changes nothing. The abort only frees the queue sooner.
- Writes get no abort signal. An aborted write can still commit on the server, and the user then gets no answer. A move that runs during a filter change shows its message, and its reload uses the new filter.

## Why the filter options load when the controls open
- Every board request runs in the packet 017 queue. Options at mount add two requests before the first user action. Many board tests count the requests of the queue.
- The controls open at once when the address holds people or teams, so the summary can name them.

## Why My tasks sorts by display ID descending
- KX-11 says that My tasks keeps its own sort rule. MY-01 names no order.
- A display ID never changes, so the keyset paging cannot skip or repeat a row. The newest task comes first.

## Why the My tasks options come from the user's own rows
- Every option is then in scope and gives at least one row (AC-21).
- The server still accepts any team or project that the actor can see. A hidden or missing one gives `422 invalid_reference`.

## Why the state filter and the Done inclusion are one parameter
- MY-01 asks for a state filter and an explicit Done inclusion. Without `state`, the default is To Do, In Progress and Blocked. A request that names `done` includes it explicitly.
- The page shows four state checkboxes. Done starts unchecked. At least one state stays checked.

## Why the landing page changes the e2e steps
- `signIn()` opens `/`. A Contributor now lands on My tasks, so the walk-through and the Back test select "Projects" first.
- "My tasks" joins the signed-in-only texts of the leak check, because the user bar shows it.

## Packet 024 review round 2 (Codex)

### Why a shown page keeps its filters and its load
- Load more read the cursor of the old page and the filters of the new choice. A click during a filter reload sent a mixed request, and its `400` replaced the new results.
- Now each shown page keeps the filters and the load that produced it. Load more sends the cursor with those filters only. It waits while a replacement load is in flight. Its answer applies only to the same shown page.
- The button is disabled while a reload runs, and the hook refuses the call too. A test calls the hook directly, so the second guard has its own proof.

### Why the options loader stops at the first 401
- The loader waited for every people page before it looked at the team answer. A team `401` with a stalled people request kept the board on screen after the session ended. The packet 019 rule says that a `401` ends the session at once.

### Why the option lists use the reference selectors
- My tasks offered the teams of readable rows. A project task stays readable when its responsible team retires, but a Contributor cannot see a retired team. Selecting it gave `422`.
- The options now pass `visible_teams()` and `visible_projects()`, the selectors of the reference check. The board team list (`GET /api/v1/teams`) and the people list already used the selectors of their checks.

### Why a visit count and not the search string
- `useRoute()` kept only the path. A navigation to `/my-tasks` from `/my-tasks?state=done` did not render again, and the page kept the old filters.
- A key on the search string fails too, because the page writes its own filters with `replaceState()`. The route state then holds an old search, and the next navigation to the same address changes nothing.
- A visit count adds 1 on each `pushState()` navigation and each `popstate`. `replaceState()` adds nothing, so the page stays mounted while the user filters.
- The board keeps its project key. Two entries of the same board are never next to each other with another query. A return from the task page always passes another route.

### Why any number of digits after `T-`
- FND-01 says that a `T-` term matches display IDs only. A 20-digit term fell back to title matching. Now it matches nothing.

## Packet 024 final round (Codex, PM-7 A)

### Why the pending Load more belongs to its page
- Round 2 kept one flag for the pending Load more. After a filter change, the flag of the old request blocked the Load more of the new page. The late old answer then cleared the flag of the new request.
- Now the hook keeps the shown page that sent the pending request. A new shown page releases it. Only the owner clears it, and only while its page is shown.

### Why a dropped follow-up read keeps the write feedback
- A reorder or a move reads the board again after the write. Round 1 made that read stop the whole unit after a filter change. The `403` or `409` reason of the write then never showed.
- Now the follow-up read alone drops. The answer of the old filter changes nothing. The write reports its reason without a reload claim, and the load of the new filter runs next in the queue.
- The move, placement and rank rules of packets 017 and 023 do not change. The fix stays in the filter and queue code of this packet.

### Why the My tasks states use the board order
- The router sorted the states by name, and the default kept the board order. No `state` and the explicit default states then gave two cursor contexts for one filter.
- Now both use the order of `WorkflowState`. A cursor continues across the two forms. Another effective filter still gives `400`.

### How the checks ran without the private venv
- The final round allowed no installs. The shared `.venv` points at David's checkout through `pm_app.pth`.
- The checks ran with `UV_NO_SYNC=1` and `PYTHONPATH=<worktree>/api/src`. `PYTHONPATH` comes before the `.pth` entry, so Python imports the worktree code. The shared `.venv` did not change.
