## Summary
- Packet 049 is the test-only packet of DEC-47.6 ("Tests for built behaviour", DEC-47.18). It adds tests for six "not run" bullets of `docs/reviews/increment-2-acceptance.md`, section 6.
- API tests (pytest, PostgreSQL 17 in testcontainers) prove the authority and data rules. Vitest tests prove the request bodies and the shown order of the board.
- Round 2 (Codex review of `41900fc`): each write in a new test is now followed by a check of its effect. The round 1 API test for AT-139 repeated a packet 044 test, so round 2 removes it.
- Round 3 (Codex review of `5ed4eaa`): the tests now assert every precondition on stored rows, compare whole states, and wait for final UI values.
- Round 4 (final, Codex review of `5aca8c5`): the AT-98 test no longer requires the next display number, because the sequence can have gaps. AT-05 checks the stored team. AT-95 checks both orders right before the first removal.
- Every new test passes on the code of `main`. No test is an expected failure. No application code, migration, dependency or workflow changes.

| AT | Bullet | Level | Test | Result |
|---|---|---|---|---|
| AT-05 | Equal assignees, no lead privilege | API | `api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority` | Pass |
| AT-07 | A Contributor of another team edits | API | `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes` | Pass |
| AT-95 | Bullet 5, an assignee removal keeps the position | API | `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position` | Pass |
| AT-96 | A reorder under a filter uses the visible neighbours | API | `api/tests/test_task_reorder_api.py::test_filtered_reorder_uses_visible_neighbours` | Pass |
| AT-96 | The same, the request of the board | Vitest | `web/src/BoardFilters.test.tsx` "%s under a filter sends the visible neighbours" | Pass |
| AT-98 | The ID stays after a team change | API | `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change` | Pass |
| AT-139 | Move to while sorted, then clear the sort | API | `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` (packet 044, existing, not added) | Pass |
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
- [x] AC1: (AT-05) Two assignees are added to a task of team Data. Neither assignee is a member of Data. Each assignee acts in its own test case:
  - It edits the title, and the stored title changes.
  - It moves the card, and the stored column changes.
  - While both assignees are still assigned, it adds a third person, Admin. The stored assignees are then Admin, Contributor and Stranger.
  - It removes the other assignee and adds them again. The stored assignees change each time.
  - Each activity event after the two first adds names that assignee as the actor. The add event names Admin.
  - The detail lists the assignees in name order, with only `id` and `name`.
- [x] AC2: (AT-07) A Contributor of Platform and Legacy, and not of Data, writes on a task of team Data. The Contributor stays unassigned.
  - The Contributor edits the title, and the stored title changes.
  - The Contributor adds another person, and the stored assignment is added.
  - The owner adds another person first. The Contributor removes that person, and the stored assignment is removed.
  - The last activity event names the Contributor as the actor.
- [x] AC3: (AT-95 bullet 5) An assignee removal keeps the card position.
  - First, the card is reordered on the project board and on the team board. Its ranks then differ from its creation ranks and from the bottom.
  - Before the removals, the stored assignees are Contributor and Stranger.
  - After each of two removals, the answer and the stored assignees lose that person.
  - After each removal, both ranks and both column orders stay the same.
- [x] AC4: (AT-96, DEC-44.5) While "Assigned to me" is active, a reorder places the card relative to its visible neighbours.
  - API: the card lands between the two named visible neighbours in the whole column. Every other card keeps its place in the whole column. The filtered board shows the new order.
  - Web: Move up and Move down send the visible neighbours as `before_id` and `after_id`. The column reload keeps the filter.
- [x] AC5: (AT-98) The display ID stays after a team change and after a change back. The detail and the card show the same ID. An exact ID search returns one hit, with the task ID and the display ID of the task. The stored display number does not change. The sequence can have gaps (ARCHITECTURE.md), so the test checks no number of another task.
- [x] AC6: (AT-139) While the board is sorted by title, Move to places the card at the bottom of the destination column.
  - API: the existing test `api/tests/test_task_drop_api.py::test_sorted_drop_goes_to_bottom` (packet 044) proves the placement. This packet adds no API test for AT-139.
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
  - `make lint`: ruff, ruff format (570 files), mypy (326 files), import-linter (4 contracts kept), tsc and ESLint pass.
  - `make test`: pytest 3522 passed, 0 skipped (round 4). Round 2 removed the repeated AT-139 API test. Vitest 677 passed in 31 files. The web build and the no-eval check pass.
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
- The other "not run" bullets of the review, section 6, stay open. DEC-47.6 does not name them.
- Packets 029 and 050 run beside this packet. The packet that merges second merges `main` and keeps both changelog entries, with `main` first.

## Follow-ups
- AT-96 (`api/tests/test_task_reorder_api.py`, the filtered reorder test): the test reads the full board. A later test can read the column through `column_page()` too.
- Round 4 review: the AT-05 test always added Stranger first. Hermes added the second add order, so each actor acts as the first and the second assignee.
