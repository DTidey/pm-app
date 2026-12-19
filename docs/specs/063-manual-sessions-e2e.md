# Automated manual sessions for AT-31 and AT-136 (Playwright and axe-core)

**Spec file:** `docs/specs/063-manual-sessions-e2e.md`  
**Spec slug:** manual-sessions-e2e  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-18

## Problem statement
- David Tidey ran the manual sessions of `docs/reviews/increment-2-manual-sessions.md` by hand on 2026-12-18. All sessions passed.
- A manual session is evidence for one commit only. A later change can break a journey, and nobody sees it until the next manual run.
- Goal: Playwright runs the checks of the sessions M1 to M5 and M7. They run on every `make e2e-dev` and in the `E2E` workflow.
- Goal: axe-core scans the Increment 2 screens against WCAG 2.2 A and AA.
- Affected area: `e2e/` (new specs, one new dev dependency, one runner option) and the repository tests of `e2e/`.
- Expected outcome: a repeatable evidence for AT-31 and AT-136. The automated tests do not replace the manual record. They do not change a verdict.
- David chose this packet on 2026-12-18. Packet 061 is reserved for the Increment 2 acceptance decisions (DEC-50). Packet 062 runs in parallel and changes only `api/src/pm/live/` and API tests.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-31 | C / P | docs/requirements/06-delivery-and-acceptance.md, 5.6 | Automates the checks of AT-31.1, AT-31.2, AT-31.4 and AT-31.7 in Playwright. The screen-reader part of AT-31.7 stays manual |
| AT-136 | C / P | 06, 5.14 | Automates the C items of AT-136.1 (pending state, confirmation, stubbed 403, access loss, 409, board and search states) and the live part of AT-136.9 |
| UX-01 | P | docs/requirements/01-work-management.md | Runs the C items of the checklist on every `E2E` run |
| SC-08, DEC-11 | C | 01-work-management.md, 07-decision-register.md | Keyboard-only and single-click journeys. Exact pins for the new test dependency |
| KX-07, KX-09, KX-10 | C | 01-work-management.md | The confirmations, the narrow view with the column selector and the non-drag reorder actions |
| DEC-47.7 | C | 07-decision-register.md, section 5.26 | The manual record stays the evidence of DEC-47.7. The tests add repeatable evidence |
| DEC-38, DEC-39 | C | 07-decision-register.md | The tests run in Playwright in the existing `E2E` workflow. The workflow does not change |

AT mapping: refer to "Mapping of the manual steps".

The packet changes no requirement, no marker, no decision, no verdict and no application code.

## Scope
In scope:
- New Playwright specs in `e2e/tests/`, on the existing harness and its throwaway database:
  - `manual-m1-keyboard.spec.ts`: M1 and the keyboard part of M7.
  - `manual-m2-pointer.spec.ts`: M2 and the pointer part of M7.
  - `manual-m3-narrow.spec.ts`: M3.
  - `manual-m4-live.spec.ts`: M4, which is also the M4 part of M7.
  - `manual-m4-reorder-focus.spec.ts`: the focus after a keyboard reorder, as `test.fixme`. Refer to "Questions for David".
  - Round 2: `manual-m1-focus.spec.ts`: four known focus losses of M1, each as `test.fixme`.
  - Round 2: `manual-m4-announce.spec.ts`: the announcement of a second change, as `test.fixme`.
  - Round 3: `manual-m5-conflict-values.spec.ts`: the current title of A in the editor form after a Save conflict, as `test.fixme`.
  - Round 4: `manual-m3-focus.spec.ts`: the focus after "Clear filters", as `test.fixme`. `manual-m1-focus.spec.ts` gets two more cases.
  - Round 4: `manual-m5-recorder.spec.ts`: three negative controls of the page-side recorders, on a static page.
  - `manual-m5-held.spec.ts`, `manual-m5-denied.spec.ts`, `manual-m5-access.spec.ts`, `manual-m5-conflict.spec.ts` and `manual-m5-states.spec.ts`: the five tables of M5.
  - `axe-scan.spec.ts`: the axe-core scans.
- Shared helpers: `manual-support.ts`, `manual-input.ts`, `manual-live.ts`, `manual-announce.ts` (round 2) and `axe.ts`.
- Two Playwright projects in `e2e/playwright.config.ts`: `manual-sessions` and `axe`. Both depend on `sign-in`.
- `@axe-core/playwright` 4.14.1 as an exact dev dependency in `e2e/package.json` and `e2e/package-lock.json`.
- `e2e/run_e2e.py`: arguments after `--` go to `playwright test` unchanged. `make e2e-dev` passes none.
- `tests/test_e2e_runner.py`: the pin check accepts the new package, and new runner tests. Round 2: the pin check also compares the root entry of the lock file with `e2e/package.json`.
- `docs/reviews/increment-2-manual-sessions.md`: a new section "Automated coverage (packet 063)".
- This spec, `docs/test-plans/063-manual-sessions-e2e.md`, `.ai/pr-description/063-manual-sessions-e2e.md`, `CHANGELOG.md`, `README.md` and `log/changelog-2026-12-18.md`.

Out of scope / non-goals:
- Application code in `api/` or `web/src/`. A test that can only pass with an application change gets `test.fixme` and an entry in "Questions for David".
- M6, M8 and M9. They need participants and design judgement, so they stay manual.
- A change of a verdict, of another review or acceptance file, of `docs/requirements/`, of an ADR, of a DEC or of another spec.
- `.github/`, migrations and any dependency other than `@axe-core/playwright`.
- A connection to `pm_app_dev`, to the shared PostgreSQL server or to the demo stack.

## Assumptions
- Each test creates its own project and tasks with unique names. No test reads the demo data. No test depends on another test or on the order. Round 3: the project-list scan and the search retry also use their own project.
- A task title never contains a project name, and a project name never contains a task title. The leak checks of AT-108 read both (packet 032).
- Playwright gives each browser context its own focus. A change in context A fires no `focus` event in context B (packet 034). So the focus refresh of `web/src/useBoard.ts` does not run in B.
- The Contributor user has the name `contributor` in the administration list. The `sign-in` project signs in every synthetic user first.

## Proposed behavior / API

### Public interface
- `uv run python e2e/run_e2e.py -- <playwright arguments>`. Example: `-- --project manual-sessions --repeat-each 5`. `make e2e-dev` and `make e2e-clean` do not change.
- `--clean` with Playwright arguments stops with exit code 2.
- Round 3: the validation recipe of this packet has no `make e2e-clean`. It is a recovery step only. A separate check must first show no running e2e stack of another job (test plan, "Commands", and README, "Browser smoke test").
- No change of the application interface.

### How the tests check the sessions
- Keyboard only (M1): after the sign-in, the test uses `page.keyboard` only. Every element that gets the focus on a Tab must match `:focus-visible`. Its outline must have a style other than `none` and a width of at least 2 pixels (`web/src/styles.css`).
  - Exception: a native date field. Chromium moves the focus to a segment in its own shadow tree and draws its own segment highlight. The field does not match `:focus-visible`, so the outline of the page does not show. The test records a `[focus]` line for it. Refer to "Questions for David".
- No pointer and no drag (M1, M2): an init script counts `pointerdown` and `dragstart` events. M1 expects 0 and 0. M2 expects 0 drag starts.
- Native selects: M1 and M3 choose an option by type-ahead on the focused select. M2 uses `selectOption()`, because headless Chromium draws no option list for a click.
  - Round 4: the option must exist before the typing, and the select must hold its value after it.
- Set-up layout (M2 and M3, round 4): the board of the test has the layout of the manual script. To Do has three cards, In Progress and Blocked one each, and Done one recent card. One To Do card and the Blocked card have the team Data.
- Round 2: M1, M3 and the keyboard steps of M4 reach each control with Tab or Shift+Tab (`tabTo()`) and press keys with `page.keyboard`. They use no `locator.press()`, `locator.focus()` or `locator.click()`. A control outside the Tab order fails.
- Round 2: `tabTo()` accepts the focus on the page only when the focus leaves the page at its end. The element before must be the last element of the page in the Tab order.
- Round 4: after each key that activates a control in M1, M3 and M4, `press()` checks the focus at once. Focus on the page fails.
  - `pressAcross()` and the option `boundary` of `tabTo()` name the only places where the focus can be on the page.
  - Such a place is a page load, a navigation, or a known gap with its `test.fixme` case.
- Observation windows: a negative check, for example "the board does not change during the drag", samples the page every 200 ms for a fixed window. The window starts after the trigger is proven, for example after the live frame reached B. `observeFor()` in `manual-support.ts` holds the one implementation.
- Held requests (M5): `page.route` holds the write until the test releases it. The test samples the pending state for 3 seconds, then releases the write. The manual script holds 10 seconds. 3 seconds keep the run short.
  - Round 3: a recorder of the live regions starts before the first action. It must show no confirmation before the release.
  - Round 3: after the confirmation, the test loads the page again and checks that the page sent exactly one write.
  - Round 5: during the hold, the visible page text must show no confirmation of the row. The patterns need a display ID or a fixed phrase, so no test data matches them.
  - Round 5: in the board rows, all four columns must stay as before the action.
  - Round 6: the form buttons of the Save and create rows must be visible and disabled during the hold. In the Top row, every card on the board keeps its controls, all visible and disabled.
  - Round 7: each move notice names the card that B acted on, by its seeded display ID.
- Stubbed 403 (M5): `page.route` answers every matching write with a 403 problem body, so no write reaches the server. The test checks that the page tried exactly one write and that the stored state did not change. This is a stubbed answer in the style of option D of `docs/reviews/increment-2-acceptance.md`, section 8, item 15. It is not a real denial.
- Conflicts (M5): the test closes the live socket of B with `routeWebSocket`, so the board shows "Reconnecting.". Round 2:
  - The read recorder of B runs from the change of A until the write of B reaches the test. It must count no board read and no task read.
  - The write must carry the stale value: the revisions of the move, the column of the reorder or the `If-Match` revision of the save.
  - The server answer must have the status 409. After the conflict, the card controls are on again.
  - Save: the page heading shows the title of A, and the field keeps the draft of B. The "Current values" list of the form is for a live change only (packet 030).
  - Round 5: the pending samples compare all four columns, and the visible page text shows no conflict message before the answer.
  - Round 5: after the 409, each listed card keeps its control count. Its Move to buttons and its valid reorder buttons pass `toBeEnabled()`, which also fails on `aria-disabled`.
  - Round 6: the Save samples also read the visible page text, and no conflict message shows before the answer.
- Pending state (M5, round 2): before the action the test counts the controls of the card. Each sample of the hold must show the same count, all visible and all disabled. A card with no controls never passes.
- Access loss (M5): a real role change by the service administrator. A `finally` block sets the role back to Contributor.
  - Round 3: before the change, B shows the live board with its card and four columns. After the change, with no reload, the alert shows, and the card, the columns and the write controls are gone.
  - Round 7: the board has two cards in To Do. Before the downgrade and after the reload, a Move to button and a reorder button are visible and enabled.
- Failures (M5): `page.route` aborts the board read or the search read. No container stops.
  - Round 6: "No tasks." and "No tasks match the filters." must each be visible in its column.
- Round 2: after an action that removes or replaces the focused control, the focus must be on an element with a visible indicator. Focus on the page fails. Each known focus loss is a separate `test.fixme` case, and the main tests skip only that one check.
- Live changes (M7, round 2): after each change of A, B must show the visible result, for example the moved card or the new assignee. In the keyboard flow, the same element keeps a visible focus. Round 3:
  - The focus check runs after each visible update, also between the create and the move of A.
  - In the pointer flow, B clicks the filter toggle before each change, so a clicked control has the focus. The same element keeps it.
  - M7 has four cards in To Do. "Bottom" puts the card fourth, and one more "Up" returns it to third, as the M7 row of the manual script says.
- Announcements (M4, round 2): a polite region has `role="status"` with no `aria-live` or with `aria-live="polite"`. A MutationObserver in the page records each change of a status region. A new record after the change of A proves a new announcement.
  - Round 4: the recorders also read each added and removed node, and the old value of changed text. A region that the page inserts and removes in one batch is still recorded. `manual-m5-recorder.spec.ts` proves it on a static page.
  - Round 7: in step 1, the recorder starts before A selects Blocked and runs until B drops. It must record no announcement.
- Idle board: during background work the board controls keep the focus but ignore an action (packet 029). A test acts on a board control only when "Refresh" is enabled and has no `aria-disabled` (`waitIdle()`).

### axe-core scans
- Tags of `AxeBuilder`: `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa` and `wcag22aa`.
- The tag `wcag22a` does not exist in axe-core 4.14. WCAG 2.2 adds no level A rule that axe-core can test.
- Screens, all as `contributor`:
  - the project list and the project form
  - the board at 1280 and at 375 CSS pixels
  - the task page, My tasks, search and the inbox.
- A violation fails the test. The test attaches the violations as JSON and prints one `[axe]` line for each violation.
- Exclusions: `EXCLUDED_RULES` in `e2e/tests/axe.ts` is the one list. It is empty. Refer to "axe-core results".

### Licence of the new dependency
- `@axe-core/playwright` 4.14.1 and `axe-core` 4.14.1 use the Mozilla Public License 2.0 (MPL-2.0). The `license` field of both `package.json` files says so.
- MPL-2.0 is a weak, file-level copyleft licence. Its conditions apply to the MPL files when someone distributes them, and to changes of those files.
- The packet uses the files unmodified. They are in the runner image of `make e2e-dev` only. They are not in the application images, the web bundle or a release.
- The repository has no licence rule for test tools.
- Round 5: an earlier version of this section cited ADR-0000, must-have 10, as an approval of copyleft licences. That must-have is a criterion of the build-or-buy evaluation, which DEC-20 withdrew. It is not a licence approval, so this section no longer relies on it.
- A confirmation by legal is open. Refer to "Questions for David".

## Mapping of the manual steps

| Session and step | Automated test | Notes |
|---|---|---|
| M1 steps 1 to 4 | `manual-m1-keyboard.spec.ts` "M1 (AT-31.1)" | Tab order and focus indicator on every Tab. Gaps: four focus losses, `manual-m1-focus.spec.ts` (`test.fixme`) |
| M2 step 1 | `manual-m2-pointer.spec.ts` "M2 (AT-31.2)" | M1 steps 1 to 3 by clicks. The choice of the team in the native select by pointer stays manual. The test uses `selectOption()` |
| M2 steps 2 to 5 | the same test | A board of the test with three cards in To Do |
| M3 steps 1 to 10 | `manual-m3-narrow.spec.ts` | 375 by 812 CSS pixels, then 1280 by 900. Gap: the focus after a keyboard reorder, `manual-m4-reorder-focus.spec.ts` (`test.fixme`) |
| M4 steps 1 to 7 | `manual-m4-live.spec.ts` | The polite live regions, the focus and the typed text. A new announcement after step 4 and after the first change of A in step 5. A real screen reader stays manual. Gaps: the focus after Down (`manual-m4-reorder-focus.spec.ts`) and the second announcement (`manual-m4-announce.spec.ts`), both `test.fixme` |
| M5 held requests, six rows | `manual-m5-held.spec.ts` | 3-second holds |
| M5 denied writes, six rows | `manual-m5-denied.spec.ts` | Stubbed 403 |
| M5 access loss, steps 1 to 3 | `manual-m5-access.spec.ts` | A real role change |
| M5 conflicts, four rows | `manual-m5-conflict.spec.ts` | "Create task" and "Create project" have no conflict state. Gap: the current title in the editor form after a Save conflict, `manual-m5-conflict-values.spec.ts` (`test.fixme`) |
| M5 board and search states, five rows | `manual-m5-states.spec.ts` | Empty and no match share one test |
| M7, M1 part | `manual-m1-keyboard.spec.ts` "M7 (AT-136.9)" | A creates and moves a card and changes the task during the journey |
| M7, M2 part | `manual-m2-pointer.spec.ts` "M7 (AT-136.9)" | A moves cards and changes the assignees of the same task after each reorder. Four cards in To Do: Bottom puts the card fourth, and Up returns it to third |
| M7, M4 part | `manual-m4-live.spec.ts` | M4 is a journey with live changes of A by definition |
| M6, M8 and M9 | none | Manual. Refer to "What stays manual" |

### What stays manual
- AT-31.7 and AT-136.9, the screen reader: the tests check the live regions, their politeness and the focus. They cannot check what a screen reader says, or that an announcement does not interrupt the speech.
- M6 (AT-136.8) and M9 (AT-136.29): they need first-time participants.
- M8 (AT-136.10): the comparison with the shared design-system components needs design judgement.
- The pending state as a person sees it: the board has no separate pending indicator (AT-136.2, AT-136.20 and AT-136.24 are Gap). The tests check the disabled controls and the card that stays in place.

## Acceptance criteria
- AC1: `manual-m1-keyboard.spec.ts` completes M1 by keyboard only. Every element that gets the focus on a Tab shows the focus indicator. A native date field is the one exception, and the run records it. The pointer and drag counters stay at 0. Round 2: focus on the page fails. Round 4: each activation checks the focus at once. `manual-m1-focus.spec.ts` holds each of the six known focus losses as `test.fixme`.
- AC2: `manual-m2-pointer.spec.ts` completes M2 with single clicks. Up, Down, Top and Bottom give the expected order and announcement. No drag starts. The choice of the team by pointer stays manual. Round 4: the board has the set-up layout, and every column is in the set-up state at the end.
- AC3: `manual-m3-narrow.spec.ts` completes M3 at 375 CSS pixels, by keyboard. It reaches each control with Tab. After "Create", the focus is back on "Create task". Round 4: the board has the set-up layout. The selector shows "Done (1)", and the filter Data shows "Blocked (1)". The focus after "Clear filters" is a `test.fixme` case. At 1280 CSS pixels the board shows four columns. The steps at 375 CSS pixels:
  - one column, and the column selector with counts
  - create, filter and clear
  - the task page and back
  - the move and the reorder.
- AC4: `manual-m4-live.spec.ts`. B holds a pointer drag, and the live frame of A reaches B. For 3 seconds after that frame, the board of B does not change, and B reads no board. After the drop, B shows both changes. The focus of B stays on its control after a remote change. The polite status holds "T-<n> moved down." and "Changed by owner.". Each is a new announcement in steps 4 and 5. The typed text and the focus stay in the editor. `manual-m4-reorder-focus.spec.ts` holds the focus check after the own reorder of B, and `manual-m4-announce.spec.ts` holds the second announcement of step 6. Both are `test.fixme`, with the reason. Round 3: a recorder of the board columns starts before the move of A and counts no change during the drag. Round 7: no announcement from the start of the move of A until the drop.
- AC5: `manual-m5-held.spec.ts`. The actions are task page Save, Move to, the drag, Top, Create task and Create project. For each one, the pending state holds for 3 seconds with no confirmation. The card keeps its controls, and all are visible and disabled. A recorder that starts before the first action shows no confirmation before the release. Then the confirmation shows. The page sends exactly one write, also after a second drag during a held move and after a reload. Round 5: the visible page text shows no confirmation during the hold, and the board rows keep all four columns still. Round 6: the form buttons are visible and disabled, and the Top row makes sure that every card on the board has its controls off. Round 7: each move notice names the acted-on card.
- AC6: `manual-m5-denied.spec.ts`: a stubbed 403 answers every matching write and gives the message of each of the six actions. The page tries exactly one write, also after the stored-state read. The stored state does not change, for each of the six actions. The "Create project" case reads its own seeded project in the list.
- AC7: `manual-m5-access.spec.ts`: B shows the live board with its card and columns. A role change to Portfolio viewer closes the open board with "You do not have access to this board.", with no reload. The card, the columns and the write controls are gone. The role goes back to Contributor, and a reload shows the write controls. Round 7: a Move to button and a reorder button are visible and enabled before the downgrade and after the reload.
- AC8: `manual-m5-conflict.spec.ts`: the live socket of B is closed. B reads no board and no task between the change of A and its write, and the write carries the stale revision or column. The pending state holds for 3 seconds. For Save, it is "Saving." with Save and Cancel visible and off. No message shows before the answer. Then the server answers 409, and the exact conflict message shows for Save, Move to, the drag and Top. The controls are on again afterwards. `manual-m5-conflict-values.spec.ts` holds the current title in the editor form as `test.fixme`. Round 5: after the 409, each card keeps its control count, and its Move to and valid reorder buttons are enabled.
- AC9: `manual-m5-states.spec.ts` shows "No tasks.", "No tasks match the filters.", "The board could not be loaded. Try Refresh.", "You do not have access to this board." for a viewer, and "The search failed." with "Try again". Round 6: each empty-state message is visible in its column.
- AC10: The M7 tests of M1 and M2 complete while A changes the same board and task. B shows the visible result of each change of A. After each visible update, the same element keeps the focus of B, in the keyboard and in the pointer flow. M7 of M2 uses four cards and ends with Bottom, then Up.
- AC11: `axe-scan.spec.ts` scans the eight screens with the WCAG 2.2 A and AA tags. The inbox scan waits for a real assignment notification from another user. A violation fails the test. `EXCLUDED_RULES` is the one exclusion list, and this spec lists each entry.
- AC12: `@axe-core/playwright` is pinned exactly at 4.14.1 in `e2e/package.json` and `e2e/package-lock.json`. The repository pin test accepts exactly this package and a patch update on the 4.14 line. It refuses a range, another line, a lock file that disagrees and a third package. Round 2: it also refuses a root entry of the lock file that disagrees with `e2e/package.json`. Round 3: it refuses an `axe-core` version outside the range of the locked adapter entry. Round 4: the range tests use fixed metadata, and an adapter patch that raises the minimum is covered. The licence is recorded.
- AC13: `e2e/run_e2e.py` passes the arguments after `--` to `playwright test` as separate list items. `make e2e-dev` passes none. `--clean` with arguments stops with exit code 2.
- AC14: `docs/reviews/increment-2-manual-sessions.md` has the section "Automated coverage (packet 063)", which maps each session to its test file and lists each gap with its `test.fixme` case. No verdict changes.
- AC15: `make lint`, `make test`, `make security`, `make precommit` and `make e2e-dev` pass. The new specs pass 5 runs in a row. The PR draft reports the run time of `make e2e-dev` before and after.

## Security considerations
- Auth/authz impact: none in the application. The access-loss test changes the role of the synthetic Contributor user on the throwaway stack and sets it back in a `finally` block.
- Input handling or injection risk: the runner passes the Playwright arguments as list items to `docker run`, with no shell. A test checks that shell text stays one item.
- Secrets or credential handling: none new. The tests use the public development passwords of the synthetic users, as the existing specs do.
- Data exposure or privacy impact: none. The throwaway database holds synthetic data only. The axe-core attachments hold page markup of synthetic data in `e2e/test-results/`, which git ignores.
- File system access impact: none new.
- Network or external service impact: none. axe-core runs in the browser of the runner. It sends nothing out.
- Dependency or supply-chain impact: one new dev dependency, `@axe-core/playwright` 4.14.1 with `axe-core` 4.14.1, pinned exactly with integrity hashes in the lock file. Both are MPL-2.0. They are in the runner image only. `npm --prefix e2e audit` runs in `make security`.
- Security notes for reviewers/testers: the stubbed 403 is a browser-side answer. It proves the messages, not the server rule. The API tests prove the server rule.

## Edge cases
- A Tab that leaves the page at its end: the focus is on the page body for one step. `tabTo()` accepts it only after the last element of the page.
- A focused control that the action removes, for example a closed form: focus on the page fails. A `test.fixme` case holds each known loss.
- A second matching write during a stub: it gets the same answer, and the count shows it.
- The access-loss test fails between the two role changes: the `finally` block still sets the role back.
- A second drag during a held move: the board queue sends no second request.
- A live frame that reaches B during a drag: the board defers its reload until the drop.

## Test guidance
- AC1 -> `manual-m1-keyboard.spec.ts` "M1 (AT-31.1)", and `manual-m1-focus.spec.ts` (`test.fixme`)
- AC2 -> `manual-m2-pointer.spec.ts` "M2 (AT-31.2)"
- AC3 -> `manual-m3-narrow.spec.ts`
- AC4 -> `manual-m4-live.spec.ts`, and `manual-m4-reorder-focus.spec.ts` and `manual-m4-announce.spec.ts` (`test.fixme`)
- AC5 -> `manual-m5-held.spec.ts`
- AC6 -> `manual-m5-denied.spec.ts`
- AC7 -> `manual-m5-access.spec.ts`
- AC8 -> `manual-m5-conflict.spec.ts`, and `manual-m5-conflict-values.spec.ts` (`test.fixme`)
- AC9 -> `manual-m5-states.spec.ts`
- AC10 -> the two "M7 (AT-136.9)" tests
- AC11 -> `axe-scan.spec.ts`
- AC12 -> `tests/test_e2e_runner.py::test_playwright_pinned_exactly`, `test_axe_pin_accepts_a_patch_update`, `test_adversarial_axe_pin_drift_detected`, `test_adversarial_lock_root_drift_detected`, `test_satisfies` and `test_adversarial_axe_core_below_range_detected`
- AC13 -> `tests/test_e2e_runner.py::test_runner_command_passes_playwright_arguments`, `test_main_passes_playwright_arguments`, `test_adversarial_playwright_arguments`
- AC14 -> review of the document
- AC15 -> the runs in the PR draft

## axe-core results
The final runs scanned eight screens as `contributor`. Each scan found 0 violations and 0 "incomplete" results (items for a person to review).

| Screen | Violations | Rules passed |
|---|---|---|
| Project list | 0 | 24 |
| Project form | 0 | 25 |
| Board, 1280 CSS pixels | 0 | 27 |
| Board, 375 CSS pixels | 0 | 27 |
| Task page | 0 | 28 |
| My tasks | 0 | 25 |
| Search | 0 | 24 |
| Inbox, with one assignment notification | 0 | 27 |

- Round 2: the inbox scan waits for a real notification, so it scans an inbox with an item. An empty inbox gave 23 rules in round 1.
- Exclusions: none. `EXCLUDED_RULES` in `e2e/tests/axe.ts` is empty.
- An automated scan finds only a part of the WCAG faults. A scan with 0 violations does not prove conformance. The keyboard, focus and live region checks of M1 to M4 add to it.

## Questions for David
1. **A keyboard reorder loses the focus (AT-31.4 step 9, AT-31.7 step 4).**
   - Observation: in every packet 063 run, the focus went to the page after a keyboard reorder. This applies to Up, Down, Top and Bottom, at 1280 and at 375 CSS pixels. A Tab then starts again at the start of the page.
   - Likely cause: during its own write, the board sets `disabled` on every card button (`web/src/ReorderControls.tsx` and `web/src/BoardColumn.tsx`, `disabled={busy}`), also on the focused button. Chromium takes the focus away from an element that becomes disabled. Background work uses `aria-disabled` and keeps the focus (packet 029), so `e2e/tests/live-board.spec.ts` passes.
   - The Vitest cases use jsdom, which keeps the focus on a disabled button. So they do not show it.
   - The manual run of 2026-12-18 passed these steps. A real screen reader can keep its own reading position, so a person can miss the lost focus.
   - The same rule can apply to "Move to" while the card stays in its column. A moved card leaves the column, so its button goes away in any case.
   - Options: A. a fix packet keeps the focused control focusable during the write, for example with `aria-disabled` for the focused control. B. a DEC accepts the focus loss for Increment 2. Recommendation: A, because SC-08 and AT-31 ask for a keyboard journey that keeps its place.
   - `manual-m4-reorder-focus.spec.ts` holds the check as `test.fixme`. A packet 063 run without the fixme failed after each of the four actions.
2. **A native date field shows the browser highlight, not the page outline (AT-31.1).**
   - Observation: "Start date (optional)" and "Target date (optional)" of the project form do not match `:focus-visible` in Chromium, so the 3-pixel outline of `web/src/styles.css` does not show. The browser shows its own highlight on the focused segment.
   - Options: A. accept the browser highlight as the focus indicator. B. a fix packet adds an outline for `input[type="date"]:focus-within`. Recommendation: B, because it costs one CSS rule and gives one indicator style on every control.
3. **The focus goes to the page after some actions (AT-31.1 steps 1, 3 and 4).**
   - Observation: the focus is on the page after these actions:
     - "Create project", which opens the form
     - "Create" of the project form
     - a "Move to" that moves the card to another column
     - "Save" of the task editor.
   - Result: the next Tab starts at the start of the page. Manual M1 says "The focus is always visible" and "The focus stays visible".
   - The task create form gives the focus to its title field and back to "Create task" (KX-09).
   - The manual run passed these steps.
   - Options: A. accept it. B. a fix packet moves the focus to a defined control, as the task create form does. Recommendation: B, because the manual steps ask for a visible focus.
   - Round 2: `manual-m1-focus.spec.ts` holds each of the four checks as `test.fixme`. A run without the fixme failed each one with the focus on the page.
   - Round 4: three more actions leave the focus on the page. A run without the fixme failed each one:
     - "Edit" on the task page opens the editor (AT-31.1 step 4), in `manual-m1-focus.spec.ts`.
     - While the create of a task runs, the focused "Create" button is off (AT-31.1 step 2, AT-31.4 step 3), in `manual-m1-focus.spec.ts`. After the create, the focus returns to "Create task".
     - "Clear filters" removes its own button (AT-31.4 step 4), in `manual-m3-focus.spec.ts`.
   - The pending create has the cause of question 1: a write sets `disabled` on the focused button.
4. **A second change of the same user is not announced again (AT-31.7 step 6).**
   - Observation: B types in the editor. A moves the task, and "Changed by owner." is announced. A then changes the title. The text stays "Changed by owner.", so the status region does not change.
   - A screen reader announces a live region when its content changes. So B gets no announcement of the second change.
   - The manual script expects "the same outcome as step 5". The manual run passed step 6.
   - Options: A. a fix packet makes each change produce a new announcement, for example by naming the change or by clearing the region first. B. accept one announcement for a series of changes. Recommendation: A, because step 6 of M4 asks for it.
   - `manual-m4-announce.spec.ts` holds the check as `test.fixme`. A run without the fixme failed at the second announcement. The first announcement passed.
5. **The editor form does not show the current title after a Save conflict (M5 conflicts, task page "Save").**
   - Observation: after the 409, the alert says "The current values are shown. Your changes are kept." The page heading shows the title of A. The field keeps the draft of B.
   - The form itself shows no current value. The form takes the current task as its base, and the page reloads the task, so the "Current values" list of the form is empty.
   - The round 2 brief reads the manual step as the current title in the editor form.
   - Options: A. a fix packet keeps the list of current values in the form after a conflict. B. accept the page heading as the current values. Recommendation: A, because the message points to the form.
   - `manual-m5-conflict-values.spec.ts` holds the check as `test.fixme`. A run without the fixme failed at its last check, the title of A in the form.
6. **Legal confirmation of the MPL-2.0 licence (round 5).**
   - Observation: `@axe-core/playwright` and `axe-core` are MPL-2.0. The repository has no licence rule for test tools, and ADR-0000 approves no licence.
   - The files are unmodified and only in the runner image of `make e2e-dev`.
   - Options: A. accept the test tool as it is. B. ask legal to confirm MPL-2.0 for test tools. Recommendation: A, unless your organisation asks for a review of each new licence.

## Follow-ups
- A fix packet for question 1 removes the two `test.fixme` cases of `manual-m4-reorder-focus.spec.ts`. A fix for question 3 removes the four of `manual-m1-focus.spec.ts`.
- A fix for question 4 removes the one of `manual-m4-announce.spec.ts`. A fix for question 5 removes the one of `manual-m5-conflict-values.spec.ts`.
- A fix for the round 4 cases of question 3 removes the two new cases of `manual-m1-focus.spec.ts` and the one of `manual-m3-focus.spec.ts`.
- A docs packet can cite the packet 063 tests in the run record `docs/reviews/increment-2-catalogue-run.md` for AT-31 and AT-136. This packet changes no other review or acceptance file.
- The tests run as `contributor` only. Scans as `viewer` and `admin` can follow if David wants them.

## Decision log
- 2026-12-18: David Tidey chose the packet and the axe-core scans with `@axe-core/playwright` 4.14.1.
- 2026-12-18: the holds take 3 seconds, not the 10 seconds of the manual script, to keep `make e2e-dev` short. The checks sample the whole hold.
- 2026-12-18: the negative checks use an observation window that starts after the trigger is proven. The repository forbids fixed waits, and a negative check needs a window.
- 2026-12-18: the runner passes arguments after `--` to Playwright, so the new specs can run alone and 5 times in a row. `make e2e-dev` does not change.
- 2026-12-18: the focus loss after a keyboard reorder needs an application change. The main tests record it, and a separate `test.fixme` case holds the check, so the other checks of M3 and M4 keep running.
- 2026-12-18: the date field is an exception of the focus check, with a `[focus]` record. The page cannot style the shadow tree of the browser.
- 2026-12-19 (round 2, Codex review of `db19ee3`): focus on the page fails. Each known focus loss and the missing second announcement become separate `test.fixme` cases, so no check is weaker than its manual step.
- 2026-12-19: after a 409 of Save, the test reads the current title in the page heading. The form shows its "Current values" list for a live change only, and the page reloads the task after the 409.
- 2026-12-19: the choice of the team by pointer stays manual. The team list is a native select, and headless Chromium draws no option list.
- 2026-12-19 (round 3, Codex review of `8317c68`): recorders start before the first action, and write counts follow a reload. The M7 pointer flow checks the focus, and the tests use no demo data.
- 2026-12-19: the validation recipe has no `make e2e-clean`. In round 2 it removed a live run of packet 066. It stays a recovery step after a separate check.
- 2026-12-19 (round 4, Codex review of `b0dfbaa`): the spec commit moved to the start of the branch (AGENTS.md, spec first). The reorder kept the base `8eb6ac7` and the final tree.
- 2026-12-19: three more focus losses became `test.fixme` cases. The main tests press across each one as a named boundary.
- 2026-12-19 (round 5, Codex review of `c3bce95`): the branch moved onto `origin/main` `3073441` (packet 062). The 12-18 log keeps both packets, packet 062 first. The spec commit stays first.
- 2026-12-19: the licence assessment no longer cites ADR-0000. It rests on the MPL-2.0 metadata, the unmodified files and the use in the runner only.
- 2026-12-19 (round 6, Codex review of `0ff5b15`): "buttons are off" needs visible buttons, and the Top row covers every card on the board. The empty-state messages must be visible.
- 2026-12-19 (round 7, Codex review of `d623524`): the move notices name the acted-on card, and the M4 drag recorder covers the whole wait. Access loss proves enabled write controls with two cards.
