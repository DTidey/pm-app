# Tests for built behaviour (DEC-47.6)

**Spec file:** `docs/specs/049-built-behaviour-tests.md`  
**Spec slug:** built-behaviour-tests  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-13

## Problem statement
- The Increment 2 acceptance review (`docs/reviews/increment-2-acceptance.md`, section 6) marks six bullets as "not run". The behaviour is built, but no test proves it.
- DEC-47.6 (C) answers section 8, item 6: "add the tests in a small test packet". The DEC-47.18 build plan names this packet "Tests for built behaviour (test-only)".
- Goal: one test for each DEC-47.6 bullet, at the level that proves the rule.
- Expected outcome: each bullet has a test on `main`. The application code does not change.

The six bullets of DEC-47.6:
- AT-05: each of several assignees has the same write authority, with no lead privilege.
- AT-07: a Contributor who is a member of another team edits the task.
- AT-95 bullet 5: an assignee removal keeps the card position.
- AT-96: a reorder while a filter is active places the card relative to its visible neighbours (DEC-44.5).
- AT-98: a display ID stays after a team change.
- AT-139: Move to while a sort is active, then a cleared sort shows the moved card at the bottom.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| DEC-47.6 | C | 07-decision-register.md | Adds the tests for the six bullets |
| AT-05 | C | 06-delivery-and-acceptance.md | Tests "no special lead-assignee privilege" |
| AT-07 | C | 06-delivery-and-acceptance.md | Tests an edit by an unassigned Contributor of another team |
| AT-95 | C | 06-delivery-and-acceptance.md, section 5.13 | Tests bullet 5 for an assignee removal |
| AT-96 | C | 06-delivery-and-acceptance.md, section 5.13 | Tests the filter bullet |
| AT-98 | C | 06-delivery-and-acceptance.md, section 5.13 | Tests "never change" after a team change |
| AT-139 | C | 06-delivery-and-acceptance.md, section 5.14 | Tests bullet 2 (Move to part), bullet 3 and bullet 4 on the project board |
| TK-03 | C | 01-work-management.md | Equal assignees |
| AC-08 | C | 03-access-control.md | Any Contributor who can view the task edits it, whatever the team or the assignment |
| KX-02 | C | 01-work-management.md | The stable task ID |
| FND-01 | C | 01-work-management.md | An exact display ID search finds the task |
| KX-04 | C | 01-work-management.md | Edits and assignee changes keep the card position |
| KX-10 | C | 01-work-management.md | A reorder under a filter uses the visible neighbours |
| KX-11 | C | 01-work-management.md | Sort by, and the manual order after the sort is cleared |
| DEC-44.5 | C | 07-decision-register.md | A reorder stays available while filters are active |

## Scope
In scope:
- API tests with pytest and PostgreSQL 17 in testcontainers, for the authority and data rules.
- Vitest tests for the placement requests and the sort behaviour of the web board.
- This spec, the test plan, the PR draft, a `CHANGELOG.md` entry and a log entry.

Out of scope / non-goals:
- A change to application code in `api/src/` or `web/src/`, other than test files.
- Migrations, new dependencies, E2E changes, `docs/requirements/`, `docs/ARCHITECTURE.md`, ADRs, other specs and `.github/`.
- The bullets that DEC-47.6 does not name, for example:
  - the AT-96 live bullet (packet 029)
  - AT-95 bullet 3 and the drag part of AT-139 bullet 2 (no packet)
  - the AT-98 project-link part (no packet)
  - the team-board repeat of AT-139 (Increment 3).

## Assumptions
- The behaviour is built. If a test shows a difference from the AT, the test stays and is marked as an expected failure (`xfail(strict=True)` or `it.fails`). The packet then reports the difference and does not fix the code.
- Result: all six bullets pass. No test is an expected failure.

## Existing tests
None of the six bullets has a test on `main`. These tests are near, but do not prove the bullet:
- AT-05: `api/tests/test_task_assignees_api.py::test_cards_show_assignees` shows three assignees on one card. No assignee writes.
- AT-07: `api/tests/test_task_edit_denials.py::test_who_can_write` uses Platform members and a Contributor of no team. `api/tests/test_task_move_api.py::test_who_moves` covers the move part (a Platform member moves a task of team Data).
- AT-95 bullet 5: `test_cards_show_assignees` covers the addition only.
- AT-96: `api/tests/test_task_reorder_api.py::test_between_neighbours` uses neighbours with no hidden card between them.
- AT-98: `api/tests/test_task_edit_api.py::test_team_change` does not check the display ID.
- AT-139: `web/src/BoardOrder.test.tsx` "Sort by updates the address, reloads, and turns reordering off" shows the Move to control while sorted. `api/tests/test_task_reorder_api.py::test_new_task_and_move_to_go_to_bottom` shows the placement with no sort.

## Proposed behavior / API
### Public interface
- No change. The packet adds tests only.
- Test files that change:
  - `api/tests/test_task_assignees_api.py`
  - `api/tests/test_task_edit_denials.py`
  - `api/tests/test_task_edit_api.py`
  - `api/tests/test_task_reorder_api.py`
  - `api/tests/test_board_sort_api.py`
  - `web/src/BoardFilters.test.tsx`
  - `web/src/BoardOrder.test.tsx`

### Inputs / outputs
- Inputs: the existing API routes and the board screen.
- Outputs: test results.
- Error handling: no change.

### Examples
```bash
uv run pytest api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority -q
npm --prefix web test -- BoardOrder -t "cleared sort"
```

## Acceptance criteria
- AC1: (AT-05) Two assignees are added to one task. Each assignee, in its own test case, edits the title, moves the card, removes the other assignee and adds them again. Every write succeeds, and each activity event names that assignee as the actor. The assignee added first has no extra right. The detail lists the assignees in name order, with only `id` and `name`.
- AC2: (AT-07) A Contributor of Platform and Legacy, and not of Data, edits, assigns and unassigns on a task of team Data. The Contributor is not an assignee. Each write succeeds, and the edit is saved.
- AC3: (AT-95 bullet 5) An assignee removal keeps the card position. The project board rank and the team board rank of the task do not change. The project board and the team board show the same order as before.
- AC4: (AT-96, DEC-44.5) While "Assigned to me" is active, a reorder places the card relative to its visible neighbours.
  - API: the card lands between the two named visible neighbours in the whole column. The hidden cards keep their order. The filtered board shows the new order.
  - Web: Move up and Move down send the visible neighbours as `before_id` and `after_id`. The column reload keeps the filter.
- AC5: (AT-98) The display ID stays after a team change and after a change back. The detail, the card and an exact ID search show the same ID. The stored display number does not change. A later task gets another ID.
- AC6: (AT-139) While the board is sorted by title, Move to places the card at the bottom of the destination column.
  - API: a move with no position puts the card last in the manual order of Blocked. This holds on the project board and on the team board. The sorted board shows it in title order. The board with no sort shows it at the bottom.
  - Web: Move to while sorted sends no position. After the sort is cleared, the board shows the manual order of the answer, with the moved card at the bottom of Blocked.
- AC7: The packet changes no application code. Each test passes, or it is an expected failure with a reason that names the AT.

## Security considerations
- Auth/authz impact: none. The tests check the AC-08 write authority. They do not change it.
- Input handling or injection risk: none.
- Secrets or credential handling: none. The tests use the existing synthetic sessions.
- Data exposure or privacy impact: none.
- File system access impact: none.
- Network or external service impact: none. The API tests use a PostgreSQL 17 test container.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: AC1 and AC2 are authority tests. A future change that adds a team or assignee restriction to task writes fails them.

## Edge cases
- AC1: the add order is not the name order, so a "first assignee" cannot hide behind the name order.
- AC1: each assignee acts in its own test case, so both the first and the second assignee are tested.
- AC3: the card is not in creation order before the removal, so a reset to creation order fails the test.
- AC4: hidden cards lie between the visible neighbours.
- AC5: the team changes twice, and the ID survives the return to the first team.
- AC6: the manual order of Blocked is not the title order, so the two orders differ.

## Test guidance
- AC1 -> `api/tests/test_task_assignees_api.py::test_assignees_have_equal_authority[stranger]` and `[contributor]`
- AC2 -> `api/tests/test_task_edit_denials.py::test_member_of_another_team_writes[patch]`, `[assign]` and `[unassign]`
- AC3 -> `api/tests/test_task_assignees_api.py::test_assignee_removal_keeps_position`
- AC4 -> `api/tests/test_task_reorder_api.py::test_filtered_reorder_uses_visible_neighbours[up]` and `[down]`
- AC4 -> `web/src/BoardFilters.test.tsx` "Move T-5 up under a filter sends the visible neighbours"
- AC4 -> `web/src/BoardFilters.test.tsx` "Move T-1 down under a filter sends the visible neighbours"
- AC5 -> `api/tests/test_task_edit_api.py::test_display_id_stays_after_team_change`
- AC6 -> `api/tests/test_board_sort_api.py::test_move_to_while_sorted_then_clear`, `web/src/BoardOrder.test.tsx` "Move to while sorted, then a cleared sort shows the card at the bottom"
- AC7 -> `git diff --stat main` shows test files and documents only. `make test` passes.

## Follow-ups
- The other "not run" bullets of `docs/reviews/increment-2-acceptance.md`, section 6, stay open. Examples are AT-31 and AT-96 keyboard activation alone, AT-137, AT-110, AT-111, AT-38, AT-41 and AT-15. DEC-47.6 does not name them.

## Open risks
- The web AT-139 test uses a stub API. The bottom placement itself is proved only by the API test.

## Decision log
- 2026-12-13: API tests for the authority and data rules, Vitest tests for the request bodies and the shown order. The server decides the placement, so AT-96 and AT-139 have a test at both levels.
- 2026-12-13: AT-07 uses the existing "contributor" user. The fixture makes this user a member of Platform and Legacy, not of Data. The test checks this before the write, so a fixture change cannot make it pass by accident.
- 2026-12-13: The move part of AT-07 already has a test (`test_who_moves`). This packet does not repeat it.
