## Summary
- Packet 049 is the test-only packet of DEC-47.6 ("Tests for built behaviour", DEC-47.18). It adds tests for six "not run" bullets of `docs/reviews/increment-2-acceptance.md`, section 6.
- API tests (pytest, PostgreSQL 17 in testcontainers) prove the authority and data rules. Vitest tests prove the request bodies and the shown order of the board.
- Every new test passes on the code of `main`. No test is an expected failure. No application code, migration, dependency or workflow changes.

| AT | Bullet | Level | Test | Result |
|---|---|---|---|---|
| AT-05 | Equal assignees, no lead privilege | API | `api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority` | Pass |
| AT-07 | A Contributor of another team edits | API | `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes` | Pass |
| AT-95 | Bullet 5, an assignee removal keeps the position | API | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` | Pass |
| AT-96 | A reorder under a filter uses the visible neighbours | API | `api/tests/test_task_reorder_api.py::test_filtered_reorder_uses_visible_neighbours` | Pass |
| AT-96 | The same, the request of the board | Vitest | `web/src/BoardFilters.test.tsx` "%s under a filter sends the visible neighbours" | Pass |
| AT-98 | The ID stays after a team change | API | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` | Pass |
| AT-139 | Move to while sorted, then clear the sort | API | `api/tests/test_board_sort_api.py::test_move_to_while_sorted_then_clear` | Pass |
| AT-139 | The same, on the board screen | Vitest | `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom" | Pass |

## Spec
- Spec: `docs/specs/049-built-behaviour-tests.md`
- Test plan: `docs/test-plans/049-built-behaviour-tests.md`
- PR draft path: `.ai/pr-description/049-built-behaviour-tests.md`
- Requirements covered:
  - DEC-47.6 (C)
  - AT-05, AT-07, AT-95, AT-96, AT-98 and AT-139 (C), only the DEC-47.6 bullets
  - TK-03, AC-08, KX-02, FND-01, KX-04, KX-10, KX-11 and DEC-44.5 (C): tested, not changed.

## Acceptance Criteria
- [x] AC1: (AT-05) Two assignees are added to one task. Each assignee, in its own test case, edits the title, moves the card, removes the other assignee and adds them again. Every write succeeds, and each activity event names that assignee as the actor. The assignee added first has no extra right. The detail lists the assignees in name order, with only `id` and `name`.
- [x] AC2: (AT-07) A Contributor of Platform and Legacy, and not of Data, edits, assigns and unassigns on a task of team Data. The Contributor is not an assignee. Each write succeeds, and the edit is saved.
- [x] AC3: (AT-95 bullet 5) An assignee removal keeps the card position. The project board rank and the team board rank of the task do not change. The project board and the team board show the same order as before.
- [x] AC4: (AT-96, DEC-44.5) While "Assigned to me" is active, a reorder places the card relative to its visible neighbours.
  - API: the card lands between the two named visible neighbours in the whole column. The hidden cards keep their order. The filtered board shows the new order.
  - Web: Move up and Move down send the visible neighbours as `before_id` and `after_id`. The column reload keeps the filter.
- [x] AC5: (AT-98) The display ID stays after a team change and after a change back. The detail, the card and an exact ID search show the same ID. The stored display number does not change. A later task gets another ID.
- [x] AC6: (AT-139) While the board is sorted by title, Move to places the card at the bottom of the destination column.
  - API: a move with no position puts the card last in the manual order of Blocked. This holds on the project board and on the team board. The sorted board shows it in title order. The board with no sort shows it at the bottom.
  - Web: Move to while sorted sends no position. After the sort is cleared, the board shows the manual order of the answer, with the moved card at the bottom of Blocked.
- [x] AC7: The packet changes no application code. Each test passes, or it is an expected failure with a reason that names the AT.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - AC1 and AC2 are authority tests. A future team or assignee restriction on task writes fails them.
  - The diff holds test files and documents only.

## Validation
- [x] `UV_NO_SYNC=1 make lint`
- [x] `UV_NO_SYNC=1 make test`
- [x] `UV_NO_SYNC=1 make security`
- [x] `UV_NO_SYNC=1 make precommit`
- Results:
  - `make lint`: ruff, ruff format (568 files), mypy (326 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3523 passed, 0 skipped. Vitest 677 passed in 31 files. The web build and the no-eval check pass.
  - `make security`: Bandit, pip-audit and npm audit (web and e2e) report no finding.
  - `make precommit`: ruff and ruff-format pass.
  - `.github/scripts/validate_pr.py` passes on this draft.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- The Vitest AT-139 test uses a stub API. Only the API test proves the bottom placement.
- The other "not run" bullets of the review, section 6, stay open. DEC-47.6 does not name them.
- Packets 029 and 050 run beside this packet. The packet that merges second merges `main` and keeps both changelog entries, with `main` first.
