## Summary
- Packet 123 is part D of the Increment 3 gap tests. It adds tests for the 10 screen Gap cases of group D in `docs/reviews/increment-3-acceptance.md`, section 8. David approved the packet on 2026-12-25.
- Spec: `docs/specs/123-i3-gap-tests-screens.md`. Test plan: `docs/test-plans/123-i3-gap-tests-screens.md`.
- Result for the 10 cases: all 10 pass. No expected failure. No deferral candidate.
- The packet changes no application code, migration, dependency or requirement.

## Changes
- `web/src/Board.test.tsx`: AT-04.10, a project board with Platform and Data cards.
- `web/src/BoardDrop.test.tsx`: AT-97.36, a custom field sort turns drag-to-reorder in a column off.
- `web/src/BoardFieldFilters.test.tsx`: AT-61.7, no filter control for a URL field.
- `web/src/MyTasks.test.tsx`: AT-97.41, My tasks has no sort control, also with a custom field sort in the address.
- `web/src/Search.test.tsx`: AT-97.42, the search page and the header form have no sort control.
- `web/src/TaskDiscussion.test.tsx`: AT-29.11, the time of the hide on the moderation line.
- `web/src/TaskFields.test.tsx`: AT-122.15, no email address on the task page picker, and AT-82.5, a task page opened after a move.
- `web/src/TaskProjectLink.test.tsx`: AT-123.2, the CF-17 statement in the move confirmation.
- `e2e/tests/comments.spec.ts`: AT-09.8, a comment added from the team board and read from the project board.
- Spec, test plan, this PR draft, `docs/changelog/unreleased/123-i3-gap-tests-screens.md` and `log/123-i3-gap-tests-screens.md`.
- Each case is a new test. No existing assertion changes.

## Tests

| Case | Test (file::test) | Result |
|---|---|---|
| AT-04.10 | `web/src/Board.test.tsx`::"AT-04.10: the project board shows the cards of both teams" | Pass |
| AT-09.8 | `e2e/tests/comments.spec.ts`::"AT-09.8: a comment added from the team board shows on the task opened from the project board" | Pass |
| AT-29.11 | `web/src/TaskDiscussion.test.tsx`::"AT-29.11: the screen shows the time of the hide to an administrator" | Pass |
| AT-61.7 | `web/src/BoardFieldFilters.test.tsx`::"AT-61.7: the filter bar has no control for the URL field" | Pass |
| AT-82.5 | `web/src/TaskFields.test.tsx`::"AT-82.5: a task page opened after the move shows no value or label of a field of A" | Pass |
| AT-97.36 | `web/src/BoardDrop.test.tsx`::"AT-97.36: a custom field sort turns drag-to-reorder in a column off" | Pass |
| AT-97.41 | `web/src/MyTasks.test.tsx`::"AT-97.41: My tasks offers no sort by a custom field" | Pass |
| AT-97.42 | `web/src/Search.test.tsx`::"AT-97.42: the search page offers no sort by a custom field" | Pass |
| AT-122.15 | `web/src/TaskFields.test.tsx`::"AT-122.15: the person picker on the task page shows no email address" | Pass |
| AT-123.2 | `web/src/TaskProjectLink.test.tsx`::"AT-123.2: the move confirmation states that the move removes the values of the named P1 fields" | Pass |

## Items for the approver
- No expected-fail test. Every case passes on the code of `a0fbc40`.
- No deferral candidate. No case needs a feature of a later increment.
- AT-82.5: the test stubs the removal activity entry with `project.name: null`, the form for a project that the reader cannot see. The API side of this entry for a reader of B only is case AT-82.3 and AT-82.4 of group A. This test does not depend on it.

## Not in this PR (Follow-ups)
- The cases of groups A, B, C and E.
- A docs packet records the results of these cases in the run record. The catalogue stays unchanged.

## Checks
- [x] AC1: (AT-04.10) Platform and Data cards, each with its team, in their columns.
- [x] AC2: (AT-09.8) A comment added from the team board shows on the task opened from the project board.
- [x] AC3: (AT-29.11) The moderation line shows the time of the hide.
- [x] AC4: (AT-61.7) No filter control for the URL field. The single-select control shows.
- [x] AC5: (AT-82.5) No label or value of a field of the old project on a task page opened after the move.
- [x] AC6: (AT-97.36) A custom field sort turns drag-to-reorder in a column off. A drop in another column still moves.
- [x] AC7: (AT-97.41, AT-97.42) My tasks and the search page offer no sort by a custom field.
- [x] AC8: (AT-122.15) The picker on the task page shows no email address.
- [x] AC9: (AT-123.2) The confirmation names the fields whose values the move removes.
- [x] AC10: No application code change. No expected failure was necessary.
- [x] Security review: tests only, no meaningful security impact. AT-82.5 and AT-122.15 prove two exposure rules on the screens.
- Results on the packet commit (all with `UV_NO_SYNC=1`):
  - `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
  - `make test`: pytest 5364 passed in 26 minutes 21 seconds. Vitest 1561 passed in 78 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make changelog-check`: 56 fragment files and the Unreleased section pass.
  - `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
  - `flock /dev/shm/pm-e2e.lock make e2e-dev`: 143 passed in 13.8 minutes. "[e2e] PASSED". The new AT-09.8 test passed. The cleanup of the run reported that no container, network, volume, image tag or folder remains. So `make e2e-clean` did not run, because it also removes the runs of other jobs.
