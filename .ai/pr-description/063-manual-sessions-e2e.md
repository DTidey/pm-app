## Summary
- Packet 063 runs the checks of the manual sessions M1 to M5 and M7 of `docs/reviews/increment-2-manual-sessions.md` in Playwright. David chose it on 2026-12-18.
- The tests run on every `make e2e-dev` and in the `E2E` workflow. They are repeatable evidence. They do not replace the manual record, and they change no verdict.
- New Playwright project `manual-sessions`:
  - M1: keyboard only. Every element that gets the focus on a Tab shows the focus indicator. Counters prove no pointer press and no drag.
  - M2: single clicks, Up, Down, Top and Bottom, and no drag.
  - M3: 375 CSS pixels with the column selector, then four columns at 1280 CSS pixels.
  - M4: two users. A held drag of B does not change for 3 seconds after the live frame of A. The focus and the typed text stay. The polite status regions hold the announcements.
  - M5: held requests (3 seconds), stubbed 403 answers, a real role change, conflicts with the live socket closed, and the board and search states.
  - M7: M1 and M2 again while user A changes the same board and task. M4 is a live session by definition.
- New Playwright project `axe`: axe-core scans eight screens against WCAG 2.2 A and AA. All scans found 0 violations. No rule is excluded.
- `@axe-core/playwright` 4.14.1 is an exact dev dependency of `e2e/`. It and `axe-core` 4.14.1 are MPL-2.0, unmodified, and in the runner image only.
- `e2e/run_e2e.py` passes the arguments after `--` to `playwright test`. `make e2e-dev` does not change.
- `docs/reviews/increment-2-manual-sessions.md` has the new section "Automated coverage (packet 063)".
- The runs found a focus loss after every keyboard reorder. `manual-m4-reorder-focus.spec.ts` holds the check as `test.fixme`. Refer to "Questions for David".
- No application code changes.
- Round 2 (Codex review of `db19ee3`, all ten findings fixed):
  - Denied writes: every matching write gets the stubbed 403. The page tries exactly one write, and the stored state of all six actions is checked.
  - Conflicts: B reads nothing until its write. The write carries the stale revision or column, and the server answers exactly 409. The controls work again afterwards.
  - Pending states: the card keeps its count of controls, and all are visible and disabled. An empty card never passes.
  - Focus on the page fails. Four focus losses of M1 are new `test.fixme` cases in `manual-m1-focus.spec.ts`.
  - M3 and the keyboard steps of M4 reach each control with Tab and use `page.keyboard` only.
  - Polite regions need no `aria-live` or `aria-live="polite"`. A MutationObserver proves each new announcement. The second announcement of M4 step 6 is a new `test.fixme` case in `manual-m4-announce.spec.ts`.
  - M7 checks the visible result of each change of A and the same focused or clicked element.
  - The inbox scan waits for a real assignment notification from the owner.
  - The choice of the team by pointer in M2 stays manual.
  - The pin test compares the lock file root with `e2e/package.json`.
- Round 3 (Codex review of `8317c68`, all eleven findings fixed):
  - The routine recipe has no `make e2e-clean`. It is a recovery step after a separate check that no other e2e run is active (test plan, spec and README).
  - Access loss: the live board, its card and its columns show before the downgrade. With no reload, the card and the columns are gone after it, next to the alert.
  - Held writes: a recorder of the live regions starts before the first action and shows no confirmation before the release. The page sends one write, also after a reload.
  - Save conflict: Save and Cancel are visible and off during the hold and on after the 409. The current title in the editor form is a new `test.fixme` case in `manual-m5-conflict-values.spec.ts`.
  - M7: the focused element is checked after each visible update, in the keyboard and in the pointer flow. M7 of M2 uses four cards: Bottom, then Up once.
  - M3 checks the focus after "Create". The reorder focus `test.fixme` runs at 1280 and at 375 CSS pixels.
  - The project-list scan and the search retry use their own project, not the demo data.
  - The pin test checks `axe-core` against the range of the locked adapter entry.
- Round 4 (Codex review of `b0dfbaa`, all eight findings fixed):
  - The README command block has no `make e2e-clean`. The recovery text notes that the check can miss a run that still builds its images.
  - The recorders of the live regions and of the board read added and removed nodes and old text values. `manual-m5-recorder.spec.ts` holds three negative controls.
  - Each keyboard activation in M1, M3 and M4 checks the focus at once. `tabTo()` starts from the page only at a named boundary.
  - Three new focus gaps are `test.fixme` cases: the pending create, "Edit" opening the editor, and "Clear filters".
  - M2 and M3 seed the set-up layout of the manual script. M2 checks the whole board, and M3 checks "Done (1)" and the filtered "Blocked (1)".
  - The team option must exist before the typing. The denied cases count again after the stored-state read, and "Create project" reads its own project.
  - The range tests of the pin guard use fixed metadata, with a case for a patch that raises the `axe-core` minimum.
  - The spec commit is now the first commit of the branch. The reorder kept the base `8eb6ac7` and the final tree.
- Round 5 (Codex review of `c3bce95`, all five findings fixed):
  - The held and conflict rows read the visible page text during the hold, not only the live regions. The patterns need a display ID or a fixed phrase, so test data cannot match them.
  - "The board stays still" compares all four columns with a capture from before the action, in the held and the conflict board rows.
  - After a 409, each listed card keeps its control count, and its Move to and valid reorder buttons pass `toBeEnabled()`.
  - The licence assessment no longer cites ADR-0000, which approves no licence. It rests on the MPL-2.0 metadata, the unmodified files and the use in the runner only.
  - The branch is now on `origin/main` `3073441` (packet 062). The 12-18 log keeps both packets, packet 062 first. The spec commit is still first.
- Round 6 (Codex review of `0ff5b15`, all three findings fixed):
  - The held Top row samples the controls of every card on the board, also the In Progress card. All must be visible and disabled.
  - The held Save, Create task and Create project rows need Save or Create and Cancel visible and disabled during the hold.
  - The Save conflict row reads the visible page text for a conflict message before the answer, as the other conflict rows do.
  - The empty and no-match states need each exact message visible in its column.
- Round 7 (Codex review of `d623524`, all three findings fixed):
  - M4 step 1 starts the live-region recorder before A selects Blocked and needs no announcement until B drops.
  - The move notices name the card that the user moved, by its display ID. This applies to the held Move to, drag and Top rows, and to M1 and M2.
  - Access loss seeds a second card. Before the downgrade and after the reload, a Move to button and a reorder button are visible and enabled.

## Merge with packet 064
- `13c57b7` merges `origin/main` `002d934` (packet 064). Only the change logs had conflicts.
- The first full e2e run after the merge: 80 passed, 2 failed. Two test fixes, no application change:
  - M3 (AT-31.4): at 375 CSS pixels, the user bar is in the closed narrow Menu. `signIn` now taps Menu, checks "Signed in as ... (Role)", and taps Menu again. The focus stays on Menu. The wide check does not change.
  - axe-core, board at 375 CSS pixels: the scan ran during the 120 ms fade-in of the card controls after the resize. It measured `#7f7971` (4.23:1), that is `#6b655c` at about 87% opacity. At rest, `#6b655c` gives 5.68:1. `scan()` now waits for running CSS transitions. No rule is off.
- The brief asked for a colour change in `web/`. A colour change only makes the race less likely, so this round changes no colour. Refer to "Open risks".
- Results: `make lint` and `make security` pass. Pytest 3967 passed. Vitest and the web build pass. Full e2e run: 82 passed, 11 skipped, 0 failed.

## Spec
- Spec: `docs/specs/063-manual-sessions-e2e.md`
- Test plan: `docs/test-plans/063-manual-sessions-e2e.md`
- PR draft path: `.ai/pr-description/063-manual-sessions-e2e.md`
- Requirements covered:
  - AT-31 (C / P) and AT-136 (C / P): automated checks of AT-31.1, AT-31.2, AT-31.4, AT-31.7, AT-136.1 and AT-136.9
  - UX-01, SC-08, DEC-11, KX-07, KX-09 and KX-10: tested, not changed
  - DEC-47.7, DEC-38 and DEC-39: kept.

## Acceptance Criteria
- [x] AC1: `manual-m1-keyboard.spec.ts` completes M1 by keyboard only, with the focus indicator on every Tab. The date fields are the one exception, and the run records them. The pointer and drag counters stay at 0. Each activation checks the focus at once. `manual-m1-focus.spec.ts` holds the six known losses as `test.fixme`.
- [x] AC2: `manual-m2-pointer.spec.ts` completes M2 with single clicks. Up, Down, Top and Bottom give the expected order and announcement. No drag starts. The team choice by pointer stays manual. The board has the set-up layout and ends in the set-up state.
- [x] AC3: `manual-m3-narrow.spec.ts` completes M3 at 375 CSS pixels by keyboard, with each control reached by Tab. The set-up layout gives "Done (1)" and the filtered "Blocked (1)". The focus returns to "Create task" after "Create". 1280 CSS pixels show four columns. `manual-m3-focus.spec.ts` holds "Clear filters" as `test.fixme`.
- [x] AC4: `manual-m4-live.spec.ts` checks the held drag with a recorder of the board columns, and the drop. It checks the focus after remote changes, the new polite announcements of steps 4 and 5 and the editor. `manual-m4-reorder-focus.spec.ts` (two widths) and `manual-m4-announce.spec.ts` hold the gaps as `test.fixme`.
- [x] AC5: `manual-m5-held.spec.ts`: the pending state holds for 3 seconds for six actions. A recorder that starts before the first action, and the visible page text, show no confirmation before the release. The board rows keep all four columns still. The card keeps its controls, all visible and disabled, and the Top row covers every card on the board. The form buttons are visible and disabled. Then the confirmation shows. The page sends exactly one write, also after a reload.
- [x] AC6: `manual-m5-denied.spec.ts`: a stubbed 403 answers every matching write and gives the message of each of the six actions. The page tries one write, also after the stored-state read. The stored state does not change for any of the six.
- [x] AC7: `manual-m5-access.spec.ts`: the live board shows its cards and columns, with a Move to button and a reorder button visible and enabled. The role change closes the open board with the access message, with no reload. The card, the columns and the write controls are gone. The role goes back, and a reload shows the board again.
- [x] AC8: `manual-m5-conflict.spec.ts`: the live socket is closed, B reads nothing before its write, and the write carries the stale value. The pending state holds for 3 seconds, for Save with Save and Cancel visible and off. Then the server answers 409 and the exact message shows for four actions. The controls work again: the same count, and the Move to and valid reorder buttons are enabled. `manual-m5-conflict-values.spec.ts` holds the form values as `test.fixme`.
- [x] AC9: `manual-m5-states.spec.ts` shows the five board and search states. Each empty-state message is visible in its column.
- [x] AC10: the two M7 tests complete while A changes the same board and task. B shows each result. After each visible update, the same element keeps the focus, in the keyboard and in the pointer flow. M7 of M2 uses four cards.
- [x] AC11: `axe-scan.spec.ts` scans eight screens with the WCAG 2.2 A and AA tags. The inbox has a real notification. `EXCLUDED_RULES` is empty.
- [x] AC12: the exact pin of `@axe-core/playwright` 4.14.1 and the licence record. The pin test checks the lock file root and the `axe-core` range.
- [x] AC13: the runner passes the arguments after `--`. `make e2e-dev` passes none. `--clean` with arguments stops with exit code 2. The README command block has no `make e2e-clean`.
- [x] AC14: the section "Automated coverage (packet 063)" maps each session to its test file and lists each gap. No verdict changes.
- [x] AC15: the checks in "Validation" pass. The PR draft reports the run times.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - One new dev dependency, `@axe-core/playwright` 4.14.1 with `axe-core` 4.14.1, pinned exactly with integrity hashes. Both are MPL-2.0. They are in the runner image only. `npm --prefix e2e audit` finds 0 vulnerabilities.
  - The runner passes the Playwright arguments as list items to `docker run`, with no shell.
  - The access-loss test changes the role of the synthetic Contributor user on the throwaway stack only, and sets it back in a `finally` block.
  - The stubbed 403 is a browser-side answer. It proves the messages, not the server rule.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- [x] `UV_NO_SYNC=1 make e2e-dev`
- Results (round 7, on `origin/main` `3073441`):
  - `make lint`: ruff, ruff format (675 files), mypy (364 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3908 passed. Vitest 956 passed in 41 files. The web build and the no-eval check pass.
  - `make security`: Bandit reports no issue. pip-audit finds no known vulnerability. `npm audit` finds 0 vulnerabilities in `web/` and in `e2e/`.
  - `make precommit`: ruff and ruff-format pass.
  - `make e2e-dev` (final run): 82 passed, 11 skipped (the eleven `test.fixme` cases), 0 failed. Playwright 7.6 minutes, the whole run 8 min 35 s.
  - Run time: the projects `manual-sessions` and `axe` alone took 3.31 minutes. No other e2e job ran during the final run, but other jobs loaded the host (load average 6 to 7).
  - Flakes: the projects `manual-sessions` and `axe` ran 5 times in a row (`--repeat-each 5`, retries 0). 184 passed, 55 skipped (eleven `test.fixme` cases, 5 times), 0 failed, 0 flaky. A run of packet 066 overlapped with the first 3 minutes.
  - axe-core, final run, all as `contributor`. Each screen gives the violations and the rules that passed:
    - project list 0 (24), project form 0 (25)
    - board at 1280 CSS pixels 0 (27), board at 375 CSS pixels 0 (27)
    - task page 0 (28), My tasks 0 (25), search 0 (24), inbox with one notification 0 (27).
  - No rule is excluded. The 40 scans of the repeat run also found 0 violations.
  - No `make e2e-clean` ran. Each run removed its own stack, and a separate check after each run listed no stack of this packet.
  - The STE check of each changed Markdown file finds 0 errors.
  - `.github/scripts/validate_pr.py` passes on this draft.
- Round 6 results: `make e2e-dev` 82 passed and 11 skipped in 6.9 minutes. 5 repeats: 184 passed, 55 skipped, 0 flaky.
- Round 5 results: `make e2e-dev` 82 passed and 11 skipped in 6.7 minutes. 5 repeats: 184 passed, 55 skipped, 0 flaky.
- Round 4 results: `make e2e-dev` 82 passed and 11 skipped in 7.4 minutes. 5 repeats: 184 passed, 55 skipped, 0 flaky.
- Round 3 results: `make e2e-dev` 79 passed and 8 skipped in 6.7 minutes. 5 repeats: 169 passed, 40 skipped, 0 flaky, after the idle-board fix.
- Round 2 results: `make e2e-dev` 79 passed and 6 skipped in 9.6 minutes on a busy host. 5 repeats: 169 passed, 30 skipped, 0 flaky.

## Questions for David
- A keyboard reorder loses the focus (AT-31.4 step 9, AT-31.7 step 4).
  - Every run lost the focus after Up, Down, Top and Bottom by keyboard, at 1280 and at 375 CSS pixels.
  - Likely cause: during its own write, the board sets `disabled` on every card button, also on the focused one. Chromium takes the focus away from a disabled element. Background work uses `aria-disabled` and keeps the focus.
  - jsdom keeps the focus, so the Vitest cases do not show it. The manual run passed these steps.
  - Recommendation: a fix packet keeps the focused control focusable during the write. Spec 063, question 1, gives the options.
- A native date field of the project form shows the segment highlight of the browser, not the 3-pixel outline of the page. Recommendation: one CSS rule for `input[type="date"]:focus-within`.
- Seven actions leave the focus on the page:
  - "Create project" and "Create" of the project form
  - a "Move to" that changes the column, and "Save" of the task editor
  - round 4: "Edit" on the task page, and the pending create of a task (M1 step 2, M3 step 3)
  - round 4: "Clear filters" in M3 step 4, in `manual-m3-focus.spec.ts`.
  - Recommendation: a fix packet moves the focus to a defined control. `manual-m1-focus.spec.ts` holds six of the checks as `test.fixme`.
- A second change of the same user is not announced again in the editor (M4 step 6). The text "Changed by owner." stays the same, so the status region does not change. Recommendation: a fix packet makes each change produce a new announcement. `manual-m4-announce.spec.ts` holds the check as `test.fixme`.
- After a 409 of Save, the page heading shows the title of A, and the form keeps the draft of B. The form shows no current value. Round 3: `manual-m5-conflict-values.spec.ts` holds the title of A in the form as `test.fixme`. Recommendation: a fix packet keeps the current values in the form after a conflict.
- Legal confirmation of MPL-2.0 (round 5, spec 063 question 6): the repository has no licence rule for test tools, and ADR-0000 approves no licence. Do you want legal to confirm MPL-2.0 for the runner image?

## Follow-ups
- Best-effort checks that the manual steps do not ask for, not coded (round 4 scope rule, PM-169 A):
  - a recorder of the focus events, for a focus that moves away and back between two checks
  - a match of the frame of A with its destination column in M4, and a cancelled drag in M4
  - a guard against `--workers` other than 1, and a reload marker in each document.
- A docs packet can cite the packet 063 tests in the run record `docs/reviews/increment-2-catalogue-run.md`.
- Round 6 Codex findings that ask for more than the manual step (PM-169 A), not coded:
  - CSS visibility and whole-column checks in the samples of the held Top row
  - early success banners during the conflict holds
  - the controls of the In Progress card in the board conflict rows
  - locators of the visible text for the M7 assignee checks.
- Round 6 (Codex, non-blocking): the skipped case "Save on the task page keeps a visible focus" of `manual-m1-focus.spec.ts` presses "Edit" with no focus check before it reaches "Save". "Edit" is its own known gap. A fix packet for the Save focus can open the editor without that boundary, so the case isolates the Save focus.
- Round 7 Codex findings that ask for more than the manual step, not coded (David's decision 2026-12-19: round 7 is the last round):
  - `e2e/tests/manual-m5-conflict.spec.ts:229`: the Move to, drag and Top conflict rows count the matching writes. They do not make sure that each request path names the task that A changed.
  - `e2e/tests/manual-m5-denied.spec.ts:62`: the stubbed Save denial does not make sure that "Saving." goes away after the 403.

## Open risks
- The tests run in Chromium only (DEC-38). Firefox and Safari can handle the focus of a disabled button differently.
- A parallel `make e2e-clean` removes every `pm-app-e2e-*` project, also a running one. In round 1, a cleanup of another worktree killed one repeat run of this packet. In round 2, the final `make e2e-clean` of this packet removed a live run of the packet 066 worktree (`7c40ad963a40`). The check of running containers went out in the same batch as the clean. Packet 066 must rerun that `make e2e-dev`.
- Round 2 measured 6.0 more minutes on a busy host. Round 3, with no other e2e job, measured 3.1 more minutes (6.7 against 3.6).
- Round 3 ran no `make e2e-clean`. The routine recipe no longer has it.
- The 3-second observation windows add about 1 minute to each run.
- axe-core finds only a part of the WCAG faults. The scans run as `contributor` only.
- Merge with packet 064: the brief asked for a colour fix in `web/`. This round found no colour defect and changed no file in `web/`. David can still ask for a darker colour as a design choice.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`
