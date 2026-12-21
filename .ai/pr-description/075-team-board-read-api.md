## Summary

- Spec: `docs/specs/075-team-board-read-api.md`
- Test plan: `docs/test-plans/075-team-board-read-api.md`
- PR draft: `.ai/pr-description/075-team-board-read-api.md`
- Build packet I3-01 of spec 065, "Increment 3 design" (DEC-52.16): the read API of the team boards.
- A team board holds every readable task of the team, project and operational work together (KB-02, TK-01). It is "Unarchived only" (D-06), and it reads in `(team_board_rank, id)` order (KX-04, DEC-23).
- Contributor members and administrators open it (AC-18). A Portfolio viewer, a nonmember, a member of a retired team and a missing team all get the same `404` (AC-02, AT-41). They get it before any check of a cursor, a filter, `limit`, `sort` or `done`.
- A restricted project task that the reader cannot read is absent from the cards, totals, project choices and pages (AT-16).
- No migration, no new dependency and no web change.

## Changes

- New routes:
  - `GET /api/v1/teams/{team_id}/board`: first page of each column, totals and Done window.
  - `GET /api/v1/teams/{team_id}/board/columns/{status}`: Load more and the column reload, with the DEC-40 check.
  - `GET /api/v1/teams/{team_id}/board/people`: the people choices of the assignment filter.
  - `GET /api/v1/teams/{team_id}/board/projects`: the project choices.
  - `GET /api/v1/team-boards`: the teams whose board the actor can open.
- `api/src/pm/modules/boards/service.py`: `BoardScope` (board kind and scope ID) replaces `_Scope`. `read_columns()` and `read_column_page()` serve both boards.
- `api/src/pm/modules/boards/team_board.py` (new): entry, cards with the project, people, projects and the list. The column page checks entry before it opens the cursor.
- `router.py`: the entry dependency `team_board_entry()` comes first on the four team-specific reads, so the `404` comes before every input check. Their OpenAPI responses are `401` and `404`, and their own `400`, `409` and `422`.
- `paging.py`: the cursor binds the board kind. `sorting.py`: manual order uses the rank of the board kind.
- `filters.py`: repeated `project` (at most 50) and `origin`. A project filter excludes operational work. The digest adds these keys only when set.
- `schemas.py`: `TeamBoardCard` is `TaskCard` with `project`. The project board schemas do not change.
- `README.md`: the section "Team board API".
- Route inventories of the tests: the five routes and the team people cursor context.
- Changelog fragment and `log/075-team-board-read-api.md`.

Round 2 (Codex review of `4569764`):

- Point 1: entry before every input check, with the dependency above. Routes checked: board, column page, people, projects and the list. The list has no input to check.
- Point 2: `test_reorder_changes_loaded_range` and `test_reorder_after_loaded_range_pages`.
- Point 3: `test_readable_project_without_cards` expects an empty `200`. `test_project_value_limit` uses one readable project 50 and 51 times.
- Point 4: `test_people_cursor_bound_to_team` with an anchor that is eligible on both teams.
- Point 5: `test_state_entered_at_sort_across_pages`.
- Point 6: the spec and the log say that a restart makes every cursor invalid. Only the format and the digest stay the same under one key.
- Point 7: no `403` in the OpenAPI responses of the team reads.
- Point 8: `test_readme_search()` is separate again.

## Tests

- `api/tests/test_team_board_api.py` and `api/tests/test_team_board_filters_api.py`: 99 cases.
- AT cases by name: `test_at04_team_board_membership`, `test_at06_empty_team_board_shape`, `test_at06_each_state_in_its_column`, `test_at11_shared_task_counted_once`, `test_at16_restricted_task_absent`, `test_at16_restricted_task_absent_from_paging`, `test_at41_viewer_gets_missing_record`.
- Adversarial cases:
  - a restricted `project` value gives the same `422` as an unknown project
  - hidden tasks give no `409`, so the column check is no oracle
  - a project board cursor does not open on a team board, and the reverse
  - a nonmember who can read a project task of the team still gets `404`
  - a denied reader with a bad cursor or an invalid query parameter gets the same `404` as without it (`test_denied_reader_gets_404_before_input_checks`)
  - a reorder with a fixed total gives `409` (`test_reorder_changes_loaded_range`).
- The existing project board tests pass unchanged. `test_project_board_digest_unchanged` recomputes the packet 024 digest.

## Acceptance criteria

- [x] AC1: The five routes exist and need a session. The board shape and the team board list are correct.
- [x] AC2: A team board holds the readable tasks of the team, project and operational together.
- [x] AC3: The same `404` for every entry failure, before every input check. Restricted tasks are absent from cards, totals, choices and pages.
- [x] AC4: "Unarchived only", one card and one count for each task, `(team_board_rank, id)` order.
- [x] AC5: A card holds the `TaskCard` keys and `project`, and no rank.
- [x] AC6: The Done window and the standard sort options work as on the project board.
- [x] AC7: The text, assignment, project and origin filters. A restricted project gives the same `422` as an unknown one.
- [x] AC8: The people route lists the eligible members of the team, names only.
- [x] AC9: The cursor binds the board kind and the whole filter. DEC-40 gives `409`. Hidden changes give no `409`.
- [x] AC10: The project board keeps its behaviour and its cursor digest.
- [x] AC11: The README and the route inventories list the routes.

## Items for the approver

- People choices (P, this spec): spec 065 names the route but not the set. I chose the enabled Contributor and administrator members of the team, the eligible assignees of its operational work. A project task assignee from another team is therefore not a filter choice. Alternative: every reader of each project on the board.
- `GET /api/v1/team-boards` gives a Portfolio viewer an empty list, not `403`.
- An archived project is a valid `project` value with no cards, as on My tasks. The choices list unarchived projects only.
- `ColumnContext.project_id` is now a read-only property over `scope_id`, so `test_sealed_cursor.py` stays unchanged.
- The entry dependency adds one small query for each team board request. The service checks entry again in its own snapshot.
- Security review: done in the spec. Auth/authz is affected (new read routes on the existing `_team_board()` rule). No secrets, dependency, file or network change.

## Not in this PR (Follow-ups)

- I3-02: the team board screen, the navigation and the team board types in `web/src/boardApi.ts`.
- I3-03 to I3-05: drag and reorder, KX-07 position, live updates (`team-board` topic, fan-out, `AccessWatcher`).
- I3-16: custom field filters and sorts on the team board (organisation fields only, CF-13).
- The project board routes keep their check order: FastAPI checks the query parameters first, and the column route opens the cursor before the access check. A change alters their documented `400` and `403` answers. A later packet can align them with the team board.
- No change to the requirement documents, the register or spec 065 is needed.

## Checks

- [x] `make lint`: pass.
- [x] `make test`: pass. 4336 pytest, 1005 Vitest, the build and the no-eval check.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 82 passed, 11 skipped, no resource left after the run.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).
