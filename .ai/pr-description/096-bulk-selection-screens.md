## Summary
- Spec: `docs/specs/096-bulk-selection-screens.md`
- Test plan: `docs/test-plans/096-bulk-selection-screens.md`
- PR draft path: `.ai/pr-description/096-bulk-selection-screens.md`
- Requirements covered: BK-01, BK-02, DEC-52.8, DEC-52.9, DEC-52.12, DEC-41.1, ON-02 and ON-03 (C parts of DEC-52.9), AC-04 (C). The archive scope of ON-03 stays P.
- Build packet I3-10 of `docs/specs/065-increment-3-design.md`, section e.
- Behaviour change:
  - Select mode on the project board and the team board, with the bulk preview in a Dialog.
  - The team retirement checklist on `/admin/teams/{id}`.
  - The `needs_active_assignee` card flag, the filter value `assignment=needs_active` and a read-only list of projects with an inactive owner.

## Changes
- API:
  - `api/src/pm/policy/selectors.py`: `needs_active_assignee()`, the rule of `eligible_assignees()` as a correlated condition.
  - `api/src/pm/modules/tasks/service.py` and `schemas.py`: `TaskCard.needs_active_assignee`, computed in `card_statement()`.
  - `api/src/pm/modules/boards/schemas.py` and `filters.py`: `AssignmentMode.NEEDS_ACTIVE`.
  - `api/src/pm/modules/projects/inactive_owners.py` (new), `router.py` and `schemas.py`: `GET /api/v1/admin/inactive-owner-projects`.
- Web:
  - `web/src/components/ui/dialog.tsx` (new, `shadcn add dialog`) and `checkbox.tsx` (new, native input).
  - `web/src/boardSelection.ts`, `boardBulk.tsx`, `BoardSelectionBar.tsx`, `BulkDialog.tsx` and `bulkApi.ts` (new). `Board.tsx`, `BoardColumn.tsx`, `BoardCard.tsx` and `boardCardActions.ts`: select mode and the flag.
  - `web/src/api.ts`: the result kind `bulk-refused` for `bulk_rejected` and `bulk_stale`.
  - `web/src/boardFilters.ts`: the filter value. `web/src/boardApi.ts`: the card field.
  - `web/src/AdminRetireTeam.tsx` and `AdminInactiveOwners.tsx` (new), on `AdminTeamMembers.tsx` and `AdminUsers.tsx`.
  - `web/src/styles/index.css`: the flag chip and the selection bar.
- Tests: `api/tests/test_needs_active_assignee.py`, `api/tests/test_inactive_owner_projects.py`, `web/src/BoardSelect.test.tsx`, `web/src/AdminRetireTeam.test.tsx`, `web/src/components/ui/dialog.test.tsx`, `e2e/tests/bulk-selection.spec.ts`. The card key set and the three route inventories add the new field and route.
- The packet files: spec, test plan, this draft, `docs/changelog/unreleased/096-bulk-selection-screens.md` and `log/096-bulk-selection-screens.md`.
- No migration, no new dependency, no change to a requirement, the register or spec 065.

## Tests
- [x] AC1: A writer turns on select mode on both boards. Each loaded card gets a labelled native checkbox. The bar shows the count and the two actions. A Portfolio viewer has no Select control.
- [x] AC2: The selection holds at most 100 loaded cards. At 100, the other checkboxes are disabled. A card that a reload removes frees its place. Leaving select mode clears the selection.
- [x] AC3: A board answer without a selected card removes it from the selection, with a notice. A live purge and a denied board read (403 or 404) clear the selection and close the Dialog.
- [x] AC4: Preview opens the Dialog. Cancel changes nothing. Confirm sends the preview revisions. Success clears the selection, reloads the board and shows the changed count. The Dialog takes the focus and gives it back to Preview, or to the Select control after a confirmed batch.
- [x] AC5: `409 bulk_stale` and `422 bulk_rejected` show their reason classes and disable Confirm. A `not_found` item is counted, never named. `invalid_reference` has its own message. After a network failure, Confirm stays enabled.
- [x] AC6: The Checkbox is a native input with the packet 064 tokens. The Dialog comes from `shadcn add dialog` with no new package. An open Dialog adds no `<style>` element.
- [x] AC7: The retirement checklist moves the outstanding tasks through the preview and the Dialog, repeats and retires the team. `409 team_has_outstanding_work` shows its message. A reload removes a task that left the list from the selection, its count and its cap.
- [x] AC8: Every card answer has `needs_active_assignee`. The board card shows the flag.
- [x] AC9: `assignment=needs_active` narrows both boards and their column pages. The filter bar offers it.
- [x] AC10: `GET /api/v1/admin/inactive-owner-projects` lists the projects with a suspended or role-ineligible owner, for administrators only, with a cursor. The users page shows it read-only.
- [x] AC11: The live, access and purge rules and the memoised card render stay. A selection change renders only the changed cards.
- [x] AC12: Playwright: one select-and-change journey on each board and the retirement checklist.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- One new read route, for administrators only (`user.manage`). The filter value narrows `visible_tasks()` only.
- The screen never names a `not_found` item. A purge drops the selection and the preview (AC-29).
- The Dialog injects no `<style>` element under `style-src 'self'` (DEC-52.12).

## Items for the approver
- "Currently eligible" uses the P eligibility sentence of ON-02 and the rule of `eligible_assignees()`. An administrator who is not a member of the team is not eligible for an operational task.
- The inactive-owner list includes Closed and archived projects. The archive scope of ON-03 stays P.
- The checklist and the list load after a button press, so the packet 018 pages keep their requests.
- `BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" fails in some full-file runs under host load. A clean export of main fails it 1 time in 2 runs at load 10. It passes alone.
- `BoardScreen` in `web/src/Board.tsx` has 293 lines (275 lines on main). The select mode is in `boardBulk.tsx`, so only its wiring stays in `BoardScreen`. A split of `BoardScreen` to 50 lines is a refactor outside this packet. We recommend a separate packet.

## Not in this PR (Follow-ups)
- The query cost of the `needs_active_assignee` flag is not measured at the scale profile. The flag is a correlated `EXISTS` in `card_statement()`, so boards, My tasks, search, task detail and the bulk read all compute it.
- Owner transfer (Increment 4, AT-19). Bulk archive (Increment 4, DEC-52.5).
- The `needs_active_assignee` column of the team report and CSV (02-reporting, Increment 6).
- Selection on My tasks or search is not selected (DEC-52.8 B).

## Checks
Full runs of review round 4, on main `750c5ff` and the final code.
- [x] `UV_NO_SYNC=1 make lint`: passes.
- [x] `UV_NO_SYNC=1 make security`: passes. Bandit, pip-audit and npm audit in `web/` and `e2e/` find nothing.
- [x] `make changelog-check`: passes (31 fragments).
- [x] `PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make test`: the second full run passes at load 3.6 to 3.9. pytest: 4965 passed. Vitest: 1360 passed, 4 expected fail, 63 files. The build and the no-eval check pass.
  - The first full run started at load 1.9. The load rose to 10.8 during the run. pytest passed, 4965 of 4965.
  - In that run, `scripts/eslint-config.test.mjs` "the normal lint run ignores the fixture and finds no error" took 5173 ms. Its limit is 5000 ms. It passed on rerun alone, 6 of 6.
  - We waited until the load was below 4, then ran the second full run.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 120 passed, 11 skipped, 0 failed (10.7 minutes). The run includes the 3 cases of the `bulk-selection` project.
- [x] `.github/scripts/validate_pr.py` (fake event, `base.sha` = `origin/main` `750c5ff`, `head.sha` = `HEAD`): passes.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
