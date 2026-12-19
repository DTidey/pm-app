# Test Plan: manual-sessions-e2e

Path: `docs/test-plans/063-manual-sessions-e2e.md`

## What changed
- New Playwright specs in `e2e/tests/` run the checks of the manual sessions M1 to M5 and M7 of `docs/reviews/increment-2-manual-sessions.md`. The Playwright project is `manual-sessions`.
- New axe-core scans in `e2e/tests/axe-scan.spec.ts` check eight screens against WCAG 2.2 A and AA. The Playwright project is `axe`.
- `@axe-core/playwright` 4.14.1 is a new exact dev dependency of `e2e/`.
- `e2e/run_e2e.py` passes the arguments after `--` to `playwright test`.
- `tests/test_e2e_runner.py` accepts the new pin and tests the new runner option.

## Acceptance tests (06)

| AT | Status | Part | Level | Test |
|---|---|---|---|---|
| AT-31.1 | C | The journey by keyboard only, with a visible focus | Playwright | `manual-m1-keyboard.spec.ts` "M1 (AT-31.1)" |
| AT-31.2 | C | The journey with single clicks and no drag, and the reorder actions | Playwright | `manual-m2-pointer.spec.ts` "M2 (AT-31.2)" |
| AT-31.4 | C | The narrow view with the column selector, by keyboard | Playwright | `manual-m3-narrow.spec.ts` |
| AT-31.7 | P | Announcements during a drag and an edit, no focus move | Playwright, without a screen reader | `manual-m4-live.spec.ts`, and `manual-m4-reorder-focus.spec.ts` (`test.fixme`) |
| AT-136.1 | C | Pending state, confirmation, stubbed 403, access loss, 409, board and search states | Playwright | `manual-m5-held.spec.ts`, `manual-m5-denied.spec.ts`, `manual-m5-access.spec.ts`, `manual-m5-conflict.spec.ts`, `manual-m5-states.spec.ts` |
| AT-136.9 | P | The accessibility journeys with live changes of another user | Playwright, without a screen reader | the two "M7 (AT-136.9)" tests and `manual-m4-live.spec.ts` |
| AT-136.10 | P | The screens of M8, automated scan only | Playwright with axe-core | `axe-scan.spec.ts` |

- AT-136.8 and AT-136.29 (M6 and M9) have no automated test. They need participants.
- AT-136.10 (M8) stays manual. The axe-core scan adds evidence. It does not compare the screens with the design-system components.

## Acceptance criteria coverage
- AC1: `manual-m1-keyboard.spec.ts` "M1 (AT-31.1)".
  - `tabTo()` presses Tab until the named control has the focus. After each Tab, the focused element must match `:focus-visible` with an outline of at least 2 pixels. The date fields are the exception, with a `[focus]` record.
  - The test chooses the team by type-ahead on the focused select.
  - `countInput()` counts `pointerdown` and `dragstart`. The test expects 0 and 0, and a page that did not load again.
  - Round 2: `tabTo()` fails when the focus lands on the page, except after the last element of the page. `focusAfterAction()` fails when the focus is on the page.
  - Round 2: `manual-m1-focus.spec.ts` holds four `test.fixme` cases, one for each known focus loss:
    - "Create project" opens the form
    - "Create" of the project form
    - a "Move to" that changes the column
    - "Save" of the task editor.
  - Round 4: `press()` checks the focus right after each activating key. `tabTo()` starts from the page only at a named boundary.
  - Round 4: `manual-m1-focus.spec.ts` adds two `test.fixme` cases: "Edit" opens the editor, and the pending create of a task.
  - Round 7: the move notice of step 3 must name the card that moved, by the display ID that the card shows.
- AC2: `manual-m2-pointer.spec.ts` "M2 (AT-31.2)". It clicks through M1 steps 1 to 3, then Up, Down, Top and Bottom on the third card of a board of the test. It checks each notice, each position and the final order. It expects no `dragstart` and at least one `pointerdown`. The team choice uses `selectOption()`, and that pointer part stays manual.
  - Round 4: the board has the set-up layout of the manual script. At the end, all four columns are in the set-up state.
  - Round 7: the move notice of M1 step 3 by clicks names the card that moved.
- AC3: `manual-m3-narrow.spec.ts`. Round 2: the test reaches each control with `tabTo()` and presses keys with `page.keyboard`. The ten steps of M3 at 375 by 812 CSS pixels:
  - one column region, and the selector options with counts
  - each column by the arrow keys
  - create, then the team filter Data and Clear filters
  - the task page and "Back to board"
  - Move to and back, and the four reorders
  - four columns at 1280 CSS pixels.
  - Round 3: after "Create", the focus must be back on "Create task". Each write waits for its own live reload.
  - Round 4: the set-up layout gives "Done (1)", and the filter Data gives "Blocked (1)". The team option must exist before the typing.
  - Round 4: `manual-m3-focus.spec.ts` (`test.fixme`) holds the focus after "Clear filters".
- AC4: `manual-m4-live.spec.ts`.
  - Step 1: B holds a pointer drag. A moves a card. The column frame reaches B. For 3 seconds after it, the board and the status of B stay the same. B reads no board, and the card keeps the class `dragging`.
  - Step 2: after the drop, B shows the drop and the move of A. The pointer press left the focus on the page, and it stays there after the drop.
  - Step 3: the focus of B stays on "Down" when the change of A reaches the board.
  - Step 4: the polite status says "T-<n> moved down.". A MutationObserver proves a new announcement.
  - Step 5: the typed text and the focus stay in the editor. "Changed by owner." is a new announcement in a role=status region with no `aria-live` or with `aria-live="polite"`.
  - Step 6: the text and the focus stay, and the polite region still holds the notice.
  - `manual-m4-reorder-focus.spec.ts` (`test.fixme`) holds the check of the focus after each keyboard reorder.
  - `manual-m4-announce.spec.ts` (`test.fixme`) holds the check of a new announcement after the second change of A.
  - Round 3: a recorder of the board columns starts before the move of A in step 1. It must count no change during the drag.
  - Round 4: the recorders read added and removed nodes and old text values. `manual-m5-recorder.spec.ts` holds three negative controls on a static page.
  - Round 7: `recordAnnouncements()` starts before A selects Blocked in step 1. Before the drop, the log holds no announcement.
- AC5: `manual-m5-held.spec.ts`. Six tests. `holdRequest()` holds the write. `expectPending()` samples the page every 200 ms for 3 seconds. Each sample must be the pending state. Round 2: the card keeps the count of controls from before the action, and all are visible and disabled. The page sends exactly one write. Then the test releases the write and expects the confirmation. For Move to and the drag, the test also holds the reload, so "The move is saved." shows first.
  - Round 3: a recorder of the live regions starts before the first action. Before the release it must hold no confirmation.
  - Round 3: after the confirmation, the test loads the page again. The page sent exactly one write.
  - Round 5: each sample also reads the visible page text for the confirmation patterns of `CONFIRMATIONS`. The board rows compare all four columns with a capture from before the action.
  - Round 6: `offState()` samples each form button as visible and disabled, and `expectOff()` makes sure of it before the release. `boardControls()` samples every card of the Top row board.
  - Round 7: the Move to, drag and Top notices match the seeded display ID of the acted-on card.
- AC6: `manual-m5-denied.spec.ts`. Six tests. Round 2: the route answers every matching write with a 403 problem body, and `count()` must be 1. The test expects the message. Then it reads the stored state with the API for each of the six actions:
  - Save: the title and the detail revision
  - Move to and the drag: the status and the order of To Do
  - Top and Create task: the order of To Do
  - Create project: every page of the project list.
  - Round 4: the count is checked again after the stored-state read. The "Create project" case finds its own seeded project in the list.
- AC7: `manual-m5-access.spec.ts`. The administrator sets "Role for contributor" to Portfolio viewer. The board of B shows the access message, and no Move to group, no reorder group and no "Create task" stays. A `finally` block sets the role back. After a reload, the write controls show again.
  - Round 3: before the change, the live board shows its card and four columns. After the change, with no reload, the card, the columns and the write controls are gone, and the alert shows.
  - Round 7: the board has two cards. Before the downgrade and after the reload, two buttons are visible and enabled: Move to of the first card and Up of the second card.
- AC8: `manual-m5-conflict.spec.ts`. Four tests. The live socket of B is closed, and the board shows "Reconnecting.". Round 2:
  - The read recorder counts board and task reads of B from the change of A until the write of B reaches the test. The count must be 0.
  - The write carries the stale value. A move sends the old revisions, a reorder sends the column `todo`, and a save sends the old `If-Match` revision.
  - The pending state holds for 3 seconds with the same control count, all disabled, and no alert.
  - The answer has the status 409, and the exact conflict message shows. The page tried exactly one write. The controls are on again.
  - Save: the page heading shows the title of A, and the field keeps the draft of B.
  - Round 3: Save checks "Saving." with Save and Cancel visible and off in each sample, and both on after the 409. A recorder that starts before the action shows no message before the answer.
  - Round 3: `manual-m5-conflict-values.spec.ts` (`test.fixme`) holds the current title of A in the editor form.
  - Round 5: the pending samples compare all four columns and read the visible page text for the conflict messages.
  - Round 5: after the 409, each listed card keeps its control count. Its three Move to buttons and its valid reorder buttons are visible and pass `toBeEnabled()`.
  - Round 6: the Save samples read the visible page text for the conflict messages.
- AC9: `manual-m5-states.spec.ts`. Four tests:
  - empty and no match
  - the loading failure, and a working Refresh afterwards
  - the viewer denial
  - the search failure, and a working "Try again" afterwards.
  - Round 3: the search failure test searches for its own project, and the retry shows that project.
  - Round 6: the test finds each exact message in its column with `getByText()` and needs it visible.
- AC10: the two "M7 (AT-136.9)" tests. `liveChanges()` lets A create and move a card on the board of B and change the task of B. The test waits until B shows each change and checks that the focus of B did not change. In the M2 variant, A moves a card in another column or changes the assignees of the reordered task after each reorder. Round 2: B must show each result: the moved card in its column, or the assignee on the card. The button that B clicked must stay the same element. The keyboard variant also needs a visible focus on the same element before and after each change.
  - Round 3: `liveChanges().board` checks the focus after the create of A shows and again after the move shows.
  - Round 3: in the pointer flow, B clicks the filter toggle before each change. That button has the focus, and the same element keeps it after the visible update.
  - Round 3: M7 of M2 seeds four cards in To Do. Bottom puts the card fourth, and one more Up returns it to third.
- AC11: `axe-scan.spec.ts`. Six tests scan eight screens. `scan()` attaches the violations and fails on any violation. Round 2: the owner assigns a new task to the Contributor user, and the inbox scan waits until that notification shows.
  - Round 3: the project-list scan waits for its own project, not the demo data.
- AC12: `tests/test_e2e_runner.py::test_playwright_pinned_exactly`, `test_axe_pin_accepts_a_patch_update`, `test_adversarial_axe_pin_drift_detected` and `test_adversarial_lock_root_drift_detected` (round 2).
  - Round 3: `satisfies()` checks the locked `axe-core` version against the range of the locked adapter entry. `test_adversarial_axe_core_below_range_detected` refuses 4.14.0.
  - Round 4: the range tests use fixed metadata. `test_adapter_patch_raises_the_axe_core_minimum` covers a patch that raises the minimum.
- AC13: `tests/test_e2e_runner.py::test_runner_command_passes_playwright_arguments`, `test_main_passes_playwright_arguments` and `test_adversarial_playwright_arguments`.
  - Round 4: the README command block has no `make e2e-clean`. The recovery text says that the check can miss a run that still builds its images.
- AC14: review of `docs/reviews/increment-2-manual-sessions.md`.
- AC15: the runs in "Results".

## Adversarial cases
1. A second drag during a held move sends no second move request (`manual-m5-held.spec.ts`, drag test, `held.count()` is 1).
2. A stubbed 403 never reaches the server: each denied test reads the server state after the message.
3. A stale card is really stale: the conflict tests fail when B read a board after the change of A.
4. The access-loss test sets the role back in a `finally` block, also when a check fails.
5. The pin test refuses these changes:
   - a range, another line or a lock file that disagrees
   - an axe-core of another line
   - a third package, an extra lock entry or a missing axe package.
6. The runner refuses `--clean` with Playwright arguments, and passes shell text as one list item.
7. The input counter detects a page that loaded again, so a full page load cannot hide a pointer press.
8. Round 2: a second matching write during a stub gets the same answer, and `count()` shows it. No write passes the stub.
9. Round 2: a card with no controls never counts as pending, because the empty list gives false.
10. Round 2: the lock file root that disagrees with `e2e/package.json` fails the pin test.
11. Round 3: an `axe-core` version under the minimum of the recorded range fails the pin test.
12. Round 3: a short confirmation between two actions of a held case still fails, because the recorder starts before the first action.
13. Round 3: a duplicate write after the confirmation fails, because the count follows a reload.
14. Round 4: a status region that the page inserts and removes in one batch is recorded (`manual-m5-recorder.spec.ts`).
15. Round 4: a focus loss right after an activation fails, also when the next Tab finds the next control.

## Edge cases
- A Tab past the end of the page puts the focus on the page body for one step. `tabTo()` goes on.
- A board control during background work ignores the action. `waitIdle()` waits until the board is idle.
- The select type-ahead buffer joins two quick choices. M3 uses the arrow keys for the column selector.
- The notice of a reorder can show before the column reload ends. The tests poll the order.

## Mutations checked during the packet
- Without the fixme, `manual-m4-reorder-focus.spec.ts` fails after each of the four reorders, at 1280 CSS pixels. Round 1 of M3 recorded the same at 375 CSS pixels.
- Round 2: without the fixme, each of the four cases of `manual-m1-focus.spec.ts` fails with "an element has the focus", the focus on the page.
- Round 2: without the fixme, `manual-m4-announce.spec.ts` fails at the second announcement. The first announcement passes.
- Round 2: the first version of the Save conflict check looked for the "Current values" list after the 409 and failed. The page shows the title of A in its heading instead.
- Round 3: without the fixme, `manual-m5-conflict-values.spec.ts` fails at its last check, the title of A in the form.
- Round 3: without the fixme, both cases of `manual-m4-reorder-focus.spec.ts` fail, at 1280 and at 375 CSS pixels.
- Round 4: without the fixme, each of the three new cases fails at its focus check: the pending create, "Edit" and "Clear filters".

## Generalising check of round 5
- "No confirmation" checks that read only the live regions: the six held rows and the four conflict rows. Each now also reads the visible page text.
- "The board stays still" checks that sample one column: the held rows Move to, drag and Top, and the three conflict board rows. Each now compares all four columns.
- "The buttons are on again" checks that accept a lower count: the conflict rows. They now need the same count and enabled buttons by name. The held rows make no such claim.

## Generalising check of round 6
- "Message shows" assertions on a container: the empty and no-match states, and the skipped form-values case. Each now needs the exact text visible.
- The M7 pointer checks of the assignee text read a visible card. The M7 step names no message, so they stay as they are.
- "Buttons are off" with no visibility: the held Save, Create task and Create project rows. Each now needs the buttons visible too.
- Hold samples with no visible-text check: the Save conflict row. It now reads the visible page text, as its sibling rows do.
- "Buttons are off" on one column where the step names the other buttons: the held Top row. It now covers every card on the board.

## Generalising check of round 7
- Confirmation patterns with any task ID where the step names the acted-on card. The hits are the held Move to, drag and Top rows, and the move notices of M1 and M2. Each now matches the ID of that card.
- The "created" notices name a new task, whose ID nobody knows before the action. They stay as they are.
- "No announcement" made once at the end of a wait: M4 step 1. The held and conflict rows already start their recorders before the action.
- "Controls return" on a fixture where a control can never be on: access loss, with one card. It now has two cards. The conflict rows expect no reorder for a card that is alone in its column.

## Generalising check of round 4
- Page-side recorders that read only the target of a mutation: `recordAnnouncements()` and `recordBoardChanges()`. Both now read added and removed nodes. No other helper has a MutationObserver.
- `tabTo()` calls after an activation that start from the page with no named boundary: `tabTo()` now fails on them. The first run found three: the pending create (M1, M3), "Edit" (M1) and "Clear filters" (M3).

## Generalising check of round 3
The search covered the new tests and the documents. These are the hits and what changed:
- Absence checks after a state change with no check before: the access test. It now checks the card and the columns before the change.
- Recorders that start after the first action: the held cases, the conflict cases and the M4 drag window. Each recorder now starts before the action.
- Write counts only before the answer: the held cases. They now count after the confirmation and after a reload.
- "Last clicked" checks where the claim is the focus: the M7 pointer flow. It now checks the focused element.
- A check at one viewport while the documents name two: the reorder focus case. It now runs at 1280 and at 375 CSS pixels.
- Demo data: the project-list scan and the search retry. They now use their own project.
- Coverage rows that claim a `test.fixme` check: the M4 row of the coverage section and of the spec. They now name the gap.
- An inexact label match ("Column", "Role for contributor") resolved to two elements and failed the tests. The tests now match exactly.

## Merge with packet 064
The merge of `origin/main` `002d934` (packet 064) gave 80 passed and 2 failed (run `364540e9117a`). The fixes:

| Test | Cause | Fix |
|---|---|---|
| `manual-m3-narrow.spec.ts:97` (M3, AT-31.4) | At 375 CSS pixels, the closed narrow Menu holds "Signed in as ... (Role)", so `signIn` timed out | At 960 CSS pixels (60rem) or less, `signIn` opens the Menu and checks the text. It then closes the Menu, with the focus on Menu |
| `axe-scan.spec.ts:36` (board at 375 CSS pixels) | axe-core measured `#7f7971` on `#fffdf9` (4.23:1). That is `#6b655c` at about 87% opacity, mid-way through the 120 ms fade-in of the card controls after the resize | `scan()` waits for each running CSS transition to end. At rest, `#6b655c` gives 5.68:1 on the card |

- The wide sign-in check does not change. No axe rule is off.
- No colour and no file in `web/` changed. The brief expected a colour defect, but the data shows a scan during a fade. Refer to `log/changelog-2026-12-19.md`.
- Results after the fixes:
  - `UV_NO_SYNC=1 make lint` and `UV_NO_SYNC=1 make security`: pass.
  - `UV_NO_SYNC=1 uv run --no-sync pytest -q`: 3967 passed.
  - `npm test` and `npm run build` in `web/`: pass.
  - Full e2e run `1aca6286fa03`: 82 passed, 11 skipped (the `test.fixme` cases), 0 failed. The board at 375 CSS pixels has 0 violations.
  - No `make e2e-clean`. The run removed its own stack.

## Commands
```bash
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make precommit
UV_NO_SYNC=1 make e2e-dev
UV_NO_SYNC=1 uv run --no-sync python e2e/run_e2e.py -- --project manual-sessions --project axe --repeat-each 5
```

Round 3: the routine recipe has no `make e2e-clean`. A normal run of `make e2e-dev` removes its own stack.

`make e2e-clean` is a recovery step only, never a routine last step. It removes every `pm-app-e2e-*` project on the host, also a live run of another job. Before you run it:

1. Run a separate check of the running e2e stacks, for example `docker ps -a --format '{{.Names}}' | grep pm-app-e2e`.
2. Read the result. Run `make e2e-clean` only when the check lists no stack of another run.
   - The check can miss a run that still builds its images and has no container yet. So run the global clean only on a host where no other job runs.
3. Another run is active, and your run left a stack? Then remove only the containers, networks and image tags with the unique name of your run.

## Results
Round 7 (Codex review of `d623524`, on `origin/main` `3073441`):
- `UV_NO_SYNC=1 make lint`: pass. Ruff, ruff format (675 files), mypy (364 files), import-linter (4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pass. Pytest 3908 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue, pip-audit no known vulnerability, and `npm audit` 0 vulnerabilities in `web/` and `e2e/`.
- `UV_NO_SYNC=1 make precommit`: pass.
- `UV_NO_SYNC=1 make e2e-dev`, final run: 82 passed, 11 skipped (the eleven `test.fixme` cases). Playwright 7.6 minutes, the whole run 8 min 35 s.
- The projects `manual-sessions` and `axe` alone took 3.31 minutes. No other e2e job ran during the final run. Other jobs loaded the host.
- 5 runs in a row of the projects `manual-sessions` and `axe`: 184 passed, 55 skipped, 0 failed, 0 flaky. Retries are 0. A run of packet 066 overlapped with the first 3 minutes.
- axe-core: 0 violations on each of the eight screens, in the final run and in each of the 40 scans of the repeat run.
- No `make e2e-clean`. Each run removed its own stack, and a separate check after each run listed no stack of this packet.

Round 6 (Codex review of `0ff5b15`, on `origin/main` `3073441`):
- `UV_NO_SYNC=1 make lint`: pass. Ruff, ruff format (675 files), mypy (364 files), import-linter (4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pass. Pytest 3908 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue, pip-audit no known vulnerability, and `npm audit` 0 vulnerabilities in `web/` and `e2e/`.
- `UV_NO_SYNC=1 make precommit`: pass.
- `UV_NO_SYNC=1 make e2e-dev`, final run: 82 passed, 11 skipped (the eleven `test.fixme` cases). Playwright 6.9 minutes, the whole run 7 min 31 s.
- The projects `manual-sessions` and `axe` alone took 3.02 minutes. A watcher of the running stacks saw no other e2e job during the run.
- 5 runs in a row of the projects `manual-sessions` and `axe`: 184 passed, 55 skipped, 0 failed, 0 flaky. Retries are 0.
- axe-core: 0 violations on each of the eight screens, in the final run and in each of the 40 scans of the repeat run.
- No `make e2e-clean`. Each run removed its own stack, and a separate check after each run listed no stack of this packet.

Round 5 (Codex review of `c3bce95`, on `origin/main` `3073441`):
- `UV_NO_SYNC=1 make lint`: pass. Ruff, ruff format (675 files), mypy (364 files), import-linter (4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pass. Pytest 3908 passed, with the tests of packet 062. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue, pip-audit no known vulnerability, and `npm audit` 0 vulnerabilities in `web/` and `e2e/`.
- `UV_NO_SYNC=1 make precommit`: pass.
- `UV_NO_SYNC=1 make e2e-dev`, final run: 82 passed, 11 skipped (the eleven `test.fixme` cases). Playwright 6.7 minutes, the whole run 7 min 17 s.
- The projects `manual-sessions` and `axe` alone took 2.94 minutes. A watcher of the running stacks saw no other e2e job during the run.
- 5 runs in a row of the projects `manual-sessions` and `axe`: 184 passed, 55 skipped, 0 failed, 0 flaky. Retries are 0.
- axe-core: 0 violations on each of the eight screens, in the final run and in each of the 40 scans of the repeat run.
- No `make e2e-clean`. Each run removed its own stack, and a separate check after each run listed no stack of this packet.

Round 4 (Codex review of `b0dfbaa`):
- `UV_NO_SYNC=1 make lint`: pass. Ruff, ruff format (671 files), mypy (363 files), import-linter (4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pass. Pytest 3893 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue, pip-audit no known vulnerability, and `npm audit` 0 vulnerabilities in `web/` and `e2e/`.
- `UV_NO_SYNC=1 make precommit`: pass.
- `UV_NO_SYNC=1 make e2e-dev`, final run: 82 passed, 11 skipped (the eleven `test.fixme` cases). Playwright 7.4 minutes, the whole run 8 min 34 s.
- The projects `manual-sessions` and `axe` alone took 3.24 minutes. A watcher of the running stacks saw no other e2e job during the run.
- 5 runs in a row of the projects `manual-sessions` and `axe`: 184 passed, 55 skipped, 0 failed, 0 flaky. Retries are 0.
- axe-core: 0 violations on each of the eight screens, in the final run and in each of the 40 scans of the repeat run.
- No `make e2e-clean`. Each run removed its own stack, and a separate check after each run listed no stack of this packet.

Round 3 (Codex review of `8317c68`):
- `UV_NO_SYNC=1 make lint`: pass. Ruff, ruff format (671 files), mypy (363 files), import-linter (4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pass. Pytest 3892 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue, pip-audit no known vulnerability, and `npm audit` 0 vulnerabilities in `web/` and `e2e/`.
- `UV_NO_SYNC=1 make precommit`: pass.
- `UV_NO_SYNC=1 make e2e-dev`, final run: 79 passed, 8 skipped (the eight `test.fixme` cases). Playwright 6.7 minutes, the whole run 7 min 20 s.
- The projects `manual-sessions` and `axe` alone took 2.96 minutes. A watcher of the running stacks saw no other e2e job during the run.
- 5 runs in a row of the projects `manual-sessions` and `axe`: 169 passed, 40 skipped, 0 failed, 0 flaky. Retries are 0.
  - The first repeat failed once: the held Top case counted the controls during a board load. `readyControls()` now waits for an idle board, and the rerun passed.
- axe-core: 0 violations on each of the eight screens, in the final run and in each of the 40 scans of the repeat run.
- No `make e2e-clean`. Each run removed its own stack, and a separate check after each run listed no stack of this packet.

Round 2 (Codex review of `db19ee3`):
- `UV_NO_SYNC=1 make lint`: pass. Ruff, ruff format (671 files), mypy (363 files), import-linter (4 contracts kept), tsc and ESLint.
- `UV_NO_SYNC=1 make test`: pass. Pytest 3881 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit reports no issue, pip-audit no known vulnerability, and `npm audit` 0 vulnerabilities in `web/` and `e2e/`.
- `UV_NO_SYNC=1 make precommit`: pass.
- `UV_NO_SYNC=1 make e2e-dev`, final run: 79 passed, 6 skipped (the six `test.fixme` cases). Playwright 9.6 minutes, the whole run 10 min 30 s.
- Before the packet: 46 passed, Playwright 3.6 minutes, the whole run 6 min 13 s.
  - The measured increase is 6.0 minutes, more than the 5-minute limit of the brief. The host ran parallel e2e jobs (load average 8 to 11).
  - The unchanged tests took 4.92 minutes in this run and 3.44 minutes before the packet. The new projects took 4.37 minutes, and 2.95 minutes in round 1.
- 5 runs in a row of the projects `manual-sessions` and `axe`: 169 passed, 30 skipped (six `test.fixme` cases, 5 times), 0 failed, 0 flaky. Retries are 0.
- axe-core: 0 violations on each of the eight screens, in the final run and in each of the 40 scans of the repeat run.
- `UV_NO_SYNC=1 make e2e-clean`: nothing remains. It also removed a live run of the packet 066 worktree, because the container check and the clean went out in one batch.

Round 1: `make e2e-dev` 79 passed and 1 skipped in 7.3 minutes of Playwright. 5 runs in a row: 169 passed, 5 skipped, 0 failed, 0 flaky.
