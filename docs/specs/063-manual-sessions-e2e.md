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
  - `manual-m5-held.spec.ts`, `manual-m5-denied.spec.ts`, `manual-m5-access.spec.ts`, `manual-m5-conflict.spec.ts` and `manual-m5-states.spec.ts`: the five tables of M5.
  - `axe-scan.spec.ts`: the axe-core scans.
- Shared helpers: `manual-support.ts`, `manual-input.ts`, `manual-live.ts` and `axe.ts`.
- Two Playwright projects in `e2e/playwright.config.ts`: `manual-sessions` and `axe`. Both depend on `sign-in`.
- `@axe-core/playwright` 4.14.1 as an exact dev dependency in `e2e/package.json` and `e2e/package-lock.json`.
- `e2e/run_e2e.py`: arguments after `--` go to `playwright test` unchanged. `make e2e-dev` passes none.
- `tests/test_e2e_runner.py`: the pin check accepts the new package, and new runner tests.
- `docs/reviews/increment-2-manual-sessions.md`: a new section "Automated coverage (packet 063)".
- This spec, `docs/test-plans/063-manual-sessions-e2e.md`, `.ai/pr-description/063-manual-sessions-e2e.md`, `CHANGELOG.md`, `README.md` and `log/changelog-2026-12-18.md`.

Out of scope / non-goals:
- Application code in `api/` or `web/src/`. A test that can only pass with an application change gets `test.fixme` and an entry in "Questions for David".
- M6, M8 and M9. They need participants and design judgement, so they stay manual.
- A change of a verdict, of another review or acceptance file, of `docs/requirements/`, of an ADR, of a DEC or of another spec.
- `.github/`, migrations and any dependency other than `@axe-core/playwright`.
- A connection to `pm_app_dev`, to the shared PostgreSQL server or to the demo stack.

## Assumptions
- Each test creates its own project and tasks with unique names. No test reads the demo data in the set-up state. No test depends on another test or on the order.
  - Exception: the search failure test searches for "Website relaunch", which every synthetic user reads.
- A task title never contains a project name, and a project name never contains a task title. The leak checks of AT-108 read both (packet 032).
- Playwright gives each browser context its own focus. A change in context A fires no `focus` event in context B (packet 034). So the focus refresh of `web/src/useBoard.ts` does not run in B.
- The Contributor user has the name `contributor` in the administration list. The `sign-in` project signs in every synthetic user first.

## Proposed behavior / API

### Public interface
- `uv run python e2e/run_e2e.py -- <playwright arguments>`. Example: `-- --project manual-sessions --repeat-each 5`. `make e2e-dev` and `make e2e-clean` do not change.
- `--clean` with Playwright arguments stops with exit code 2.
- No change of the application interface.

### How the tests check the sessions
- Keyboard only (M1): after the sign-in, the test uses `page.keyboard` only. Every element that gets the focus on a Tab must match `:focus-visible`. Its outline must have a style other than `none` and a width of at least 2 pixels (`web/src/styles.css`).
  - Exception: a native date field. Chromium moves the focus to a segment in its own shadow tree and draws its own segment highlight. The field does not match `:focus-visible`, so the outline of the page does not show. The test records a `[focus]` line for it. Refer to "Questions for David".
- No pointer and no drag (M1, M2): an init script counts `pointerdown` and `dragstart` events. M1 expects 0 and 0. M2 expects 0 drag starts.
- Native selects: M1 and M3 choose an option by type-ahead on the focused select. M2 uses `selectOption()`, because headless Chromium draws no option list for a click.
- M3 sends each key press to the control (`locator.press()`), with no pointer. M1 alone checks the Tab order.
- Observation windows: a negative check, for example "the board does not change during the drag", samples the page every 200 ms for a fixed window. The window starts after the trigger is proven, for example after the live frame reached B. `observeFor()` in `manual-support.ts` holds the one implementation.
- Held requests (M5): `page.route` holds the write until the test releases it. The test samples the pending state for 3 seconds, then releases the write. The manual script holds 10 seconds. 3 seconds keep the run short.
- Stubbed 403 (M5): `page.route` answers the write with a 403 problem body. The server never gets the write, and the test checks that. This is a stubbed answer in the style of option D of `docs/reviews/increment-2-acceptance.md`, section 8, item 15. It is not a real denial.
- Conflicts (M5): the test closes the live socket of B with `routeWebSocket`, so the board shows "Reconnecting.". It checks that B read no board between the change of A and the action of B.
- Access loss (M5): a real role change by the service administrator. A `finally` block sets the role back to Contributor.
- Failures (M5): `page.route` aborts the board read or the search read. No container stops.
- Some actions remove or disable the focused control, for example a closed form, a moved card or a reorder. The run output records the focus after them in `[focus]` lines. A focused element must show its indicator.
- Idle board: during background work the board controls keep the focus but ignore an action (packet 029). A test acts on a board control only when "Refresh" is enabled and not `aria-disabled` (`waitIdle()`).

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
- MPL-2.0 is a weak, file-level copyleft licence. ADR-0000, must-have 10, accepts copyleft licences for unmodified internal use and asks legal to confirm.
- The packet uses the files unmodified. They are in the runner image of `make e2e-dev` only. They are not in the application images, the web bundle or a release.
- The repository has no other licence rule for test tools.

## Mapping of the manual steps

| Session and step | Automated test | Notes |
|---|---|---|
| M1 steps 1 to 4 | `manual-m1-keyboard.spec.ts` "M1 (AT-31.1)" | Tab order and focus indicator on every Tab |
| M2 step 1 | `manual-m2-pointer.spec.ts` "M2 (AT-31.2)" | M1 steps 1 to 3 by clicks |
| M2 steps 2 to 5 | the same test | A board of the test with three cards in To Do |
| M3 steps 1 to 10 | `manual-m3-narrow.spec.ts` | 375 by 812 CSS pixels, then 1280 by 900. Step 9 records the focus after each reorder |
| M4 steps 1 to 7 | `manual-m4-live.spec.ts` | The polite live regions and the focus. A real screen reader stays manual. Step 4 records the focus. `manual-m4-reorder-focus.spec.ts` holds the focus check as `test.fixme` |
| M5 held requests, six rows | `manual-m5-held.spec.ts` | 3-second holds |
| M5 denied writes, six rows | `manual-m5-denied.spec.ts` | Stubbed 403 |
| M5 access loss, steps 1 to 3 | `manual-m5-access.spec.ts` | A real role change |
| M5 conflicts, four rows | `manual-m5-conflict.spec.ts` | "Create task" and "Create project" have no conflict state |
| M5 board and search states, five rows | `manual-m5-states.spec.ts` | Empty and no match share one test |
| M7, M1 part | `manual-m1-keyboard.spec.ts` "M7 (AT-136.9)" | A creates and moves a card and changes the task during the journey |
| M7, M2 part | `manual-m2-pointer.spec.ts` "M7 (AT-136.9)" | A moves cards and changes the assignees of the same task after each reorder |
| M7, M4 part | `manual-m4-live.spec.ts` | M4 is a journey with live changes of A by definition |
| M6, M8 and M9 | none | Manual. Refer to "What stays manual" |

### What stays manual
- AT-31.7 and AT-136.9, the screen reader: the tests check the live regions, their politeness and the focus. They cannot check what a screen reader says, or that an announcement does not interrupt the speech.
- M6 (AT-136.8) and M9 (AT-136.29): they need first-time participants.
- M8 (AT-136.10): the comparison with the shared design-system components needs design judgement.
- The pending state as a person sees it: the board has no separate pending indicator (AT-136.2, AT-136.20 and AT-136.24 are Gap). The tests check the disabled controls and the card that stays in place.

## Acceptance criteria
- AC1: `manual-m1-keyboard.spec.ts` completes M1 by keyboard only. Every element that gets the focus on a Tab shows the focus indicator. A native date field is the one exception, and the run records it. The pointer and drag counters stay at 0.
- AC2: `manual-m2-pointer.spec.ts` completes M2 with single clicks. Up, Down, Top and Bottom give the expected order and announcement. No drag starts.
- AC3: `manual-m3-narrow.spec.ts` completes M3 at 375 CSS pixels, by keyboard. At 1280 CSS pixels the board shows four columns. The steps at 375 CSS pixels:
  - one column, and the column selector with counts
  - create, filter and clear
  - the task page and back
  - the move and the reorder.
- AC4: `manual-m4-live.spec.ts`. B holds a pointer drag, and the live frame of A reaches B. For 3 seconds after that frame, the board of B does not change, and B reads no board. After the drop, B shows both changes. The focus of B stays on its control after a remote change. The polite status holds "T-<n> moved down." and "Changed by owner.". The typed text and the focus stay in the editor. The run records the focus after the own reorder of B. `manual-m4-reorder-focus.spec.ts` holds that check as `test.fixme`, with the reason.
- AC5: `manual-m5-held.spec.ts`. The actions are task page Save, Move to, the drag, Top, Create task and Create project. For each one, the pending state holds for 3 seconds with no confirmation. Then the confirmation shows. A second drag during a held move sends no request.
- AC6: `manual-m5-denied.spec.ts`: a stubbed 403 gives the message of each of the six actions. The server state does not change.
- AC7: `manual-m5-access.spec.ts`: a role change to Portfolio viewer closes the open board with "You do not have access to this board." and no write control. The role goes back to Contributor, and a reload shows the write controls.
- AC8: `manual-m5-conflict.spec.ts`: with the live socket closed and no board read of B after the change of A, the pending state holds for 3 seconds. Then the exact conflict message shows for Save, Move to, the drag and Top.
- AC9: `manual-m5-states.spec.ts` shows "No tasks.", "No tasks match the filters.", "The board could not be loaded. Try Refresh.", "You do not have access to this board." for a viewer, and "The search failed." with "Try again".
- AC10: The M7 tests of M1 and M2 complete while A changes the same board and task. Each change of A reaches B live, and the focus of B does not move.
- AC11: `axe-scan.spec.ts` scans the eight screens with the WCAG 2.2 A and AA tags. A violation fails the test. `EXCLUDED_RULES` is the one exclusion list, and this spec lists each entry.
- AC12: `@axe-core/playwright` is pinned exactly at 4.14.1 in `e2e/package.json` and `e2e/package-lock.json`. The repository pin test accepts exactly this package and a patch update on the 4.14 line. It refuses a range, another line, a lock file that disagrees and a third package. The licence is recorded.
- AC13: `e2e/run_e2e.py` passes the arguments after `--` to `playwright test` as separate list items. `make e2e-dev` passes none. `--clean` with arguments stops with exit code 2.
- AC14: `docs/reviews/increment-2-manual-sessions.md` has the section "Automated coverage (packet 063)", which maps each session to its test file. No verdict changes.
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
- A Tab that leaves the page at its end: the focus is on the page body for one step. `tabTo()` goes on, and the next Tab enters the page again.
- A focused control that the action removes, for example a closed form: the test records where the focus went.
- The access-loss test fails between the two role changes: the `finally` block still sets the role back.
- A second drag during a held move: the board queue sends no second request.
- A live frame that reaches B during a drag: the board defers its reload until the drop.

## Test guidance
- AC1 -> `manual-m1-keyboard.spec.ts` "M1 (AT-31.1)"
- AC2 -> `manual-m2-pointer.spec.ts` "M2 (AT-31.2)"
- AC3 -> `manual-m3-narrow.spec.ts`
- AC4 -> `manual-m4-live.spec.ts`, and `manual-m4-reorder-focus.spec.ts` (`test.fixme`)
- AC5 -> `manual-m5-held.spec.ts`
- AC6 -> `manual-m5-denied.spec.ts`
- AC7 -> `manual-m5-access.spec.ts`
- AC8 -> `manual-m5-conflict.spec.ts`
- AC9 -> `manual-m5-states.spec.ts`
- AC10 -> the two "M7 (AT-136.9)" tests
- AC11 -> `axe-scan.spec.ts`
- AC12 -> `tests/test_e2e_runner.py::test_playwright_pinned_exactly`, `test_axe_pin_accepts_a_patch_update`, `test_adversarial_axe_pin_drift_detected`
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
| Inbox | 0 | 23 to 27 |

- The number of rules for the inbox depends on its content. An empty inbox has fewer elements, so fewer rules apply.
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
3. **The focus goes to the page after some actions (AT-31.1).**
   - Observation: the focus is on the page after these actions:
     - "Create" of the project form
     - a "Move to" that moves the card
     - "Save" of the task editor.
   - Result: the next Tab starts at the start of the page.
   - The task create form gives the focus back to "Create task" (KX-09).
   - WCAG 2.2 does not require a focus position here. The manual run passed these steps.
   - Options: A. accept it. B. a fix packet moves the focus to a defined control, as the task create form does. Recommendation: B for the project form, as a small consistency change.

## Follow-ups
- A fix packet for question 1 removes the `test.fixme` of `manual-m4-reorder-focus.spec.ts`.
- A docs packet can cite the packet 063 tests in the run record `docs/reviews/increment-2-catalogue-run.md` for AT-31 and AT-136. This packet changes no other review or acceptance file.
- The tests run as `contributor` only. Scans as `viewer` and `admin` can follow if David wants them.

## Decision log
- 2026-12-18: David Tidey chose the packet and the axe-core scans with `@axe-core/playwright` 4.14.1.
- 2026-12-18: the holds take 3 seconds, not the 10 seconds of the manual script, to keep `make e2e-dev` short. The checks sample the whole hold.
- 2026-12-18: the negative checks use an observation window that starts after the trigger is proven. The repository forbids fixed waits, and a negative check needs a window.
- 2026-12-18: the runner passes arguments after `--` to Playwright, so the new specs can run alone and 5 times in a row. `make e2e-dev` does not change.
- 2026-12-18: the focus loss after a keyboard reorder needs an application change. The main tests record it, and a separate `test.fixme` case holds the check, so the other checks of M3 and M4 keep running.
- 2026-12-18: the date field is an exception of the focus check, with a `[focus]` record. The page cannot style the shadow tree of the browser.
