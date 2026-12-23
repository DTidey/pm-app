# Test Plan: bulk-selection-screens

Path: `docs/test-plans/096-bulk-selection-screens.md`

## What changed
- API: `needs_active_assignee` on every task card, the filter value `assignment=needs_active` and `GET /api/v1/admin/inactive-owner-projects`.
- Web: the Checkbox and Dialog components, select mode on both boards, the bulk Dialog, the card flag, the filter value, the retirement checklist and the inactive-owner list.
- New tests: 2 pytest files, 3 Vitest files and 1 Playwright file.

## Acceptance tests (06)
- No AT names the screens of I3-10. The spec 065 build plan names the BK-01 and BK-02 cases, the DEC-41.1 checklist case and the P cases of ON-02 and ON-03.
- AT-106 stays with packet 087. This packet does not change the bulk routes.
- AT-108 and the AC-29 purge cases run unchanged in the existing Vitest and Playwright files.

## Acceptance criteria coverage
- AC1: `web/src/BoardSelect.test.tsx`:
  - "bk01 select mode on the project board: a labelled checkbox on each card and a bar with the count"
  - "bk01 select mode on the team board changes the team of the selected card"
  - "bk01 a viewer has no select control"
- AC2: `BoardSelect.test.tsx`:
  - "bk01 the selection holds at most 100 cards, and leaving select mode clears it"
  - "bk01 a reload without a selected card frees its place under the cap"
- AC3: `BoardSelect.test.tsx`:
  - "bk01 a reload without a selected card removes it from the selection with a notice"
  - "bk01 a live purge clears the selection and closes the dialog"
  - "bk01 a denied board read (403)" and "(404) clears the selection and closes the dialog". No task of the old answer stays on the page.
- AC4: `BoardSelect.test.tsx`:
  - "bk02 preview then confirm sends the selected IDs and the preview revisions"
  - "bk02 cancel closes the dialog and sends no write"
- AC5: `BoardSelect.test.tsx`:
  - "bk02 a stale batch names the changed task and disables Confirm"
  - "bk02 a rejected preview counts a not_found item and never names it"
  - "bk02 an unavailable team has its own message"
  - "bk02 a failed write keeps Confirm, and a second Confirm sends the write again"
  - "bk02 the dialog takes the focus and gives it back after Cancel, Escape and Confirm"
- AC6: `web/src/components/ui/dialog.test.tsx`:
  - "dec52.12 an open dialog adds no style element"
  - "dec52.12 Escape closes the dialog through onOpenChange"
  - "the checkbox is a native input with its label"
- AC7: `web/src/AdminRetireTeam.test.tsx`:
  - "dec41.1 the checklist moves the selected tasks to another team, repeats, then retires"
  - "dec41.1 a retirement with outstanding work shows the conflict and reloads the list"
  - "dec41.1 a retired team has no checklist"
  - "dec41.1 a reload without a selected task drops it from the count and the cap"
- AC8: `api/tests/test_needs_active_assignee.py`:
  - `test_on03_card_flag_on_project_board`
  - `test_on03_card_flag_follows_project_access`
  - `test_on03_card_flag_operational_needs_membership`: the administrator is removed from Platform first, so the flag is `True`
  - `test_on03_card_flag_administrator_on_project_task`
  - `test_on03_card_flag_retired_team`: the condition is read in SQL, because no board shows a retired team
  - `test_on03_flag_on_move_answer`
  - and `BoardSelect.test.tsx` "on03 the card shows the handover flag".
- AC9: `test_needs_active_assignee.py`:
  - `test_on02_filter_needs_active_on_project_board`
  - `test_on02_filter_needs_active_on_column_page`
  - `test_on02_filter_needs_active_on_team_board`
  - and `BoardSelect.test.tsx` "on02 the filter value goes to the API and to the address".
- AC10: `api/tests/test_inactive_owner_projects.py`:
  - `test_on02_list_names_suspended_and_viewer_owners`
  - `test_on02_list_excludes_enabled_contributor_owners`
  - `test_on02_list_follows_a_suspension`
  - `test_on02_list_pages_with_cursor`
  - `test_on02_list_for_administrators_only`
  - and `AdminRetireTeam.test.tsx` "on02 the users page lists the projects with an inactive owner, read-only".
  - The route is in the inventories of `test_read_snapshot_inventory.py`, `test_viewer_team_exposure.py` and `test_session_binding_inventory.py`.
- AC11: `BoardSelect.test.tsx` "bk01 a selection change renders only the cards whose flags changed". It counts the renders of each card title link. Without `memo` on `BoardCard`, the case fails. Every existing board, live, drag, order and purge case runs unchanged.
- AC12: `e2e/tests/bulk-selection.spec.ts`:
  - "BK-01, BK-02, DEC-52.6, ON-03: select mode on the project board removes a person"
  - "BK-01, DEC-52.8: select mode on the team board changes the team"
  - "DEC-41.1, BK-02: the retirement checklist moves the outstanding tasks and retires the team"

## Adversarial cases
- `test_on02_filter_needs_active_refuses_people`: selected people with the new mode give `422`.
- `test_on02_filter_unknown_mode_refused`: a near-miss value of the mode gives `422`.
- `test_on02_filter_cursor_bound_to_mode`: a column cursor of `needs_active` is refused under another mode.
- `test_on02_list_refuses_a_foreign_cursor`: a cursor of the user list and a malformed cursor give `400`.
- "bk02 a rejected preview counts a not_found item and never names it": the hidden task is only counted.

## Mutation checks
Each check changed the code, ran the case and restored the code.
- `memo` removed from `BoardCard`: "bk01 a selection change renders only ..." fails.
- `bulk.clear()` removed from the denial path of `Board.tsx`: both "bk01 a denied board read ..." cases fail.
- `blocksConfirm()` true for every failure: "bk02 a failed write keeps Confirm ..." fails.
- An administrator counted as eligible on an operational task: `test_on03_card_flag_operational_needs_membership` fails.
- The retired check removed from the membership rule: `test_on03_card_flag_retired_team` fails.
- The pruning of the checklist selection turned off: "dec41.1 a reload without a selected task ..." fails.
- `finalFocus` removed from the Dialog: "bk02 the dialog takes the focus ..." fails at the Confirm step.

## Commands
- `make lint`, `make test`, `make security`, `make changelog-check`.
- `flock /dev/shm/pm-e2e.lock make e2e-dev` for the Playwright file.
