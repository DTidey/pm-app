# Packet 160: written updates screen

## 2026-12-30: build choices

- Own PR: the build plan pairs I4-06 with I4-08. I4-08 needs the risks/issues API of I4-07, which is not on main. So I4-06 has its own PR. The spec records this as a P change of spec 147.
- No API change: the six routes of packet 155 and the manager view of the project read give every screen need. The latest update is the first item of the ordinary list, as spec 155 states.
- Who sees the controls: the manager view (the answer with `revision`) goes only to the owner and administrators. Packet 152 already uses it for the edit form. The administrator views use `me.role`. The server checks every request again.
- One live subscription: a second `useLiveProject` call for the section opens a second subscription to the same topic. Instead, `useLiveProject` collects the change types of its 300 ms window and passes them to `reload`. The board header ignores the argument. The page reads the project for `detail` and `counts`, and the update lists for `updates` and `withdrawn`.
- Fail closed after a withdrawal: the frame names no update. So the page reads the first page again. If that read fails, the list is hidden with "The updates did not reload. Try Refresh." Without this, a failed read keeps the withdrawn update on the page (AC-29).
- Load more after a live read: the live read replaces the list with the first page. A kept second page can hold an update that the read did not check.
- Administrator list: `include_withdrawn=true` returns every update. The list shows the withdrawn items only, filtered in the browser. A page can then show fewer than 50 items. "No withdrawn update." shows only when no further page exists. A filter route is a follow-up.
- Restore: no `If-Match`, as spec 155 states. The state check `409 update_not_withdrawn` orders two restorations.
- Conflict base: after `409 revision_conflict` the `current` update becomes the base. If `current` is no update record, the Dialog takes the newer revision of the next list read. This is the rule of the RAG Dialog of packet 154.
- Focus: Cancel, Close and a successful correction return the focus to the button that opened the Dialog. A successful withdrawal or restoration moves the item out of its list, so the focus goes to the section heading.
- Age: whole days from the render time, never below zero. It does not count down live.
- Lists: `tests/test_design_tokens.py` refuses a utility class on a `ul` or `ol`. The lists have `role="list"` and no class. Each `li` has the spacing.
- Shared `.venv`: every Python run used `UV_NO_SYNC=1` and `uv run --no-sync`.

## 2026-12-31: check results

- `make lint`, `make security`, `make changelog-check` and the PR validator passed.
- `make e2e-dev`: 150 passed. The three new axe-core scans found 0 violations.
- `make test`: pytest 5,853 passed. One Vitest test of `App.test.tsx` failed while the browser run loaded the host. The test covers the interaction marker of the project list, which this packet does not change.
- The rerun of that test alone passed 3 times of 3, and the whole file passed. An earlier full Vitest run passed every test. The build and the no-eval check ran by hand after the rerun and passed.

## 2026-12-31: review fixes

- Closed read flag: before the fix, a later read cancelled the fail-closed read. Load more then appended to a list that held the withdrawn update, and a failed Refresh kept it. Now a withdrawal signal sets one flag, and only an ok first-page answer clears it.
- Paths that change the shown list:
  - an ok first-page answer: shows the new page and clears the flag
  - a denied first-page answer: hides the list
  - a failed first-page answer: hides the list while the flag is set, and keeps it otherwise
  - an ok Load more answer: counts only when no first-page read started after it, and Load more never starts while the flag is set
  - a denied Load more answer: hides the list
  - the closed administrator list: shows nothing and clears its own flag.
- Separate counters: a first-page read raises the Load more counter too, so a Load more answer that is still due is dropped. Load more no longer cancels a first-page read.
- Gone Dialog: the ordinary list must hold the update when it is on a loaded page by the list order. If it does not, or the list shows nothing, the Dialog hides the body and the typed text and disables Save. The restore Dialog is out of this rule, because only administrators open it and they read withdrawn bodies.
- Button names: an `aria-label` that starts with the visible text and names the publication time. `aria-describedby` is gone.
- Conflict message: the string was new in this packet, so it now reads "Someone changed the update after you opened it."

## 2026-12-31: check results after the review fixes

- The checks ran on `827b72c`. `make lint`, `make security` and `make changelog-check` passed.
- `make e2e-dev`: 150 passed, with 0 axe-core violations.
- `make test` ran after the browser run, not beside it: pytest 5,853 passed, Vitest 1,695 passed, and the build and the no-eval check passed.

## 2026-12-31: focus rule, fetch coverage and AT-12.20

- Focus: a corrected update keeps its item, so the focus returns to Correct. Only a withdrawal or a restoration moves the item out of its list. The focus then goes to the section heading.
- Fetch coverage: every fetch of the list hook, the Dialogs and the revisions Dialog now has a test for its ok, denied and failed answers. New tests filled the gaps of the list reads, the restore and the revisions reads.
- AT-12.20: the catalogue case is "a project whose only update is withdrawn". The live withdrawal test and the viewer step of the browser test cover it. The empty-list test now cites AC1 only.

## 2026-12-31: check results after the focus and coverage fixes

- The checks ran on `5f83da5`. `make lint`, `make security` and `make changelog-check` passed.
- `make e2e-dev`: 150 passed, with 0 axe-core violations.
- `make test` ran after the browser run: pytest 5,853 passed, Vitest 1,708 passed, and the build and the no-eval check passed.

## 2026-12-31: inventory order and refusal message

- Inventories: the `project-updates` entry moved to the end of the `projects` array of `e2e/playwright.config.ts`. In `testSupport.ts` the update list constant follows the last route constant, and its default answer is the last branch.
- `ProjectOverview.tsx` appends `updates` and `withdrawn` at the end of its change set. No other shared list changed.
- Refusal message: a `404` or `409 update_withdrawn` rereads the lists, and the update leaves them. The form error now sits outside the hidden fields, so the specific message stays. The new test failed before the fix.
- The open Dialog state no longer stores the opener. The focus target ref holds it.
- `tests/test_e2e_at108.py`: an adversarial case found the at108 block by the end of the project list. With `project-updates` last, that text no longer matched. The case now uses the at108 timeout and its `use` line as the anchor. It still detects a removed cache switch.

## 2026-12-31: check results after the inventory and refusal fixes

- The first full run on `2c2dc02` had one failure: `test_adversarial_at108_project_change_detected`. The entry above records the fix.
- The checks then ran on `9457633`. `make lint`, `make security` and `make changelog-check` passed.
- `make e2e-dev`: 150 passed, with 0 axe-core violations.
- `make test` ran after the browser run: pytest 5,853 passed, Vitest 1,710 passed, and the build and the no-eval check passed.

## 2026-12-31: withdrawal removal, function length and status line

- Withdrawal paths and their result when the reread fails:
  - own withdrawal: the item leaves the list at once, and the reread sets the closed read flag
  - `404` on a correction or a withdrawal: the same
  - `409 update_withdrawn`: the same
  - live `withdrawn` frame: the reread sets the flag, as before
  - restoration by an administrator: the update returns, so nothing leaves the ordinary list.
- A `403` is no withdrawal. It reads the page again as before.
- Function length: every function that this packet adds has at most 50 lines. `ProjectOverview` had 136 lines on main and `useLiveProject` had 90. This packet adds 10 and 5 lines to them. Splitting them is a change to packets 152 and 153, so it is not in this packet. The new routing of change types moved to `useUpdateRouting()`.
- Status line: a publish and a Dialog save clear it when they start, so an error never shows beside an old success text.

## 2026-12-31: check results after the withdrawal and length fixes

- The checks ran on `141683b`. `make lint`, `make security` and `make changelog-check` passed.
- `make e2e-dev`: 150 passed, with 0 axe-core violations.
- `make test` ran after the browser run: pytest 5,853 passed, Vitest 1,714 passed, and the build and the no-eval check passed.

## 2026-12-31: Dialog base revision and restore 404

- Base revision: the Dialog took every newer list revision as its base. A live reread after a correction elsewhere then let a stale save pass with the new `If-Match`. Now the base stays at the opening revision.
- Only two answers change the base: the `current` of a `409 revision_conflict`, and the next list revision after a `409` with no update record.
- Places that set a revision or `If-Match`:
  - Correct and Withdraw Dialogs: the base revision, changed only after a `409`
  - Restore Dialog: no `If-Match`, as spec 155 states
  - publish form: no `If-Match`, because a publication creates a record
  - revisions Dialog and lists: reads only.
- Restore `404`: a restored update is not in the ordinary list. So the answer no longer drops an item there or sets its closed read flag.

## 2026-12-31: check results after the base revision fix

- The checks ran on `1e1230d`. `make lint`, `make security` and `make changelog-check` passed.
- `make test`: pytest 5,853 passed, Vitest 1,717 passed, and the build and the no-eval check passed.
- `make e2e-dev`, first run: 148 passed and 2 failed. The failures were `at108-back-forward.spec.ts` and `at108-two-tabs.spec.ts`, both in the sign-in of the second user.
- These cases do not open the project page. The second run on the same commit passed all 150 tests.
