# Bulk selection and the retirement checklist

**Spec file:** `docs/specs/096-bulk-selection-screens.md`  
**Spec slug:** bulk-selection-screens  
**Status:** In Progress  
**Owner:** Hermes (Claude)  
**Date:** 2026-12-23

## Problem statement
- Packet 087 (I3-09) added the bulk preview and bulk write routes and the outstanding-tasks route. No screen uses them yet.
- An administrator cannot retire a team with outstanding work from the screens (DEC-41.1).
- Users cannot change the assignees or the team of many tasks at once (BK-01).
- Handover support of DEC-52.9 A is missing: the `needs_active_assignee` flag, its board filter and the list of projects with an inactive owner.
- Goal: build packet I3-10 of `docs/specs/065-increment-3-design.md`, section e: "Where users select tasks", "Team retirement checklist" and "Owner and assignee handover".

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| BK-01 | C | `docs/requirements/01-work-management.md` | Select mode on both boards. At most 100 loaded cards. The request holds the selected IDs only |
| BK-02 | C | `docs/requirements/01-work-management.md` | The preview revisions go with the write. The screen shows `bulk_stale` and the reason classes, and never names a hidden task |
| DEC-52.8 | C | `docs/requirements/07-decision-register.md` | Option A: select mode on the project board and the team board, and the retirement checklist |
| DEC-52.9 | C | `docs/requirements/07-decision-register.md` | Option A: the card flag, the board filter value and the read-only administrator list. No owner transfer |
| DEC-52.12 | C | `docs/requirements/07-decision-register.md` | Option A: the Base UI Dialog through `shadcn add dialog`, after the CSP check |
| DEC-52.5, DEC-52.6, DEC-52.7 | C | `docs/requirements/07-decision-register.md` | The two actions of packet 087 and the `change_revision` check, unchanged |
| DEC-41.1, section 5.1 team retirement | C | `docs/requirements/07-decision-register.md`, `01-work-management.md` | The checklist moves the outstanding tasks, then retires the team. `409 team_has_outstanding_work` stays |
| ON-02 (queue and filter part) | C | `docs/requirements/01-work-management.md` | The read-only list of projects owned by suspended or role-ineligible people, and the filter value |
| ON-03 (`needs_active_assignee` part) | C | `docs/requirements/01-work-management.md` | State not Done and no stored assignee currently eligible. Card flag and board filter value |
| ON-03 (archive scope) | P | `docs/requirements/01-work-management.md` | Unchanged. Boards show unarchived tasks only, so the flag and the filter apply to unarchived tasks |
| AC-04 | C | `docs/requirements/03-access-control.md` | An owner must be an enabled Contributor or administrator. The list names the other owners |
| AC-25, AC-27, AC-29 | C | `docs/requirements/03-access-control.md` | Unchanged. A purge also clears the selection and closes the dialog |
| KX-03 | C | `docs/requirements/01-work-management.md` | A new assignment filter value. It narrows `visible_tasks()` only |

Acceptance tests: the BK-01 and BK-02 cases, the DEC-41.1 checklist case, and the P cases of ON-02 and ON-03 (spec 065 build plan row I3-10). AT-106 stays with packet 087.

## Scope
In scope:
- API: the `needs_active_assignee` field of every task card. The board filter value `assignment=needs_active` on both boards. `GET /api/v1/admin/inactive-owner-projects`.
- Web: the Checkbox and Dialog components, select mode on both boards, the bulk dialog, the card flag, the filter value, the retirement checklist on `/admin/teams/{id}` and the inactive-owner list on `/admin/users`.
- Vitest, pytest and Playwright tests.

Out of scope / non-goals:
- Bulk archive (Increment 4, DEC-52.5). Owner transfer (Increment 4, AT-19).
- Selection on My tasks or search (DEC-52.8 B is not selected).
- Any migration, any new dependency, any change to the requirements, the register or spec 065.
- The team report and CSV column of `needs_active_assignee` (02-reporting, Increment 6).

## Assumptions
- "Currently eligible" uses the P eligibility sentence of ON-02 and the rule of `eligible_assignees()` (packet 019, TK-03.P, AC-17).
  - A project task: an enabled Contributor or administrator who can read the project now.
  - An operational task: an enabled Contributor or administrator who is a member of the responsible team, and the team is not retired.
- "Role-ineligible" uses the C sentence of AC-04: the owner is not an enabled Contributor or administrator. A suspended owner is listed as "Suspended". An enabled Portfolio viewer is listed as "Not a Contributor".
- The list holds every project with such an owner, also Closed and archived projects. It shows the status and the archive state. The archive scope of ON-03 stays P and is not used here.

## Proposed behavior / API

### Card flag (ON-03, DEC-52.9)
- `TaskCard` gets `needs_active_assignee: bool`. It is true when the state is not Done and no stored assignee is currently eligible.
- A task without assignees is also true. ON-03 says that the two conditions can overlap.
- `card_statement()` computes it in SQL, so every card answer has it: boards, column pages, moves and reorders.
- The board card shows "Needs an active assignee" when it is true.

### Filter value (ON-02, ON-03, KX-03)
- `assignment=needs_active` on the project board and the team board, also on the column page routes. It narrows the cards to the flag.
- The filter bar offers it as "Needs an active assignee". The page address keeps it, as the other modes.

### Inactive-owner list (ON-02, DEC-52.9)
- `GET /api/v1/admin/inactive-owner-projects?limit=&cursor=`. Administrators only (`user.manage`).
- Items, in project ID order: `id`, `display_id`, `name`, `lifecycle_status`, `archived`, `owner` (`id`, `name`) and `owner_state` (`suspended` or `not_contributor`).
- The answer holds `total` and `next_cursor`. A non-administrator gets `403`. A bad cursor gets `400`.
- The users page (`/admin/users`) shows the list read-only, with a note that owner transfer comes later.
- The list loads after "Show the projects". The users page keeps the requests of packet 018.

### Components (DEC-52.12)
- Checkbox: `web/src/components/ui/checkbox.tsx`, a native `<input type="checkbox">` with the packet 064 tokens.
- Dialog: `web/src/components/ui/dialog.tsx`, from `shadcn add dialog` (CLI 4.24.1, base-nova). Classes that need a token or a package that main does not have use the Studio tokens.
- CSP check: the Dialog import graph creates no `<style>` element and no `style` attribute string. It sets the scroll lock through CSSOM properties, which `style-src 'self'` allows. A Vitest case asserts that an open dialog adds no `<style>` element.

### Select mode (BK-01, DEC-52.8)
- A writer sees "Select" on both boards. It is a toggle button with `aria-pressed`.
- In select mode, each loaded card has a labelled checkbox: "Select T-12".
- The selection bar is a labelled region. It shows "N selected", Clear selection, the action and its values, and Preview.
- Actions: "Replace assignee" (person to remove, person to add or no one) and "Change team" (an active team).
- The selection holds loaded cards only. At 100 selected, the other checkboxes are disabled and the bar says so.
- A board answer that no longer holds a selected card removes it from the selection. The bar status says how many left.
- A live purge clears the selection, closes the dialog and shows the purge notice.
- Leaving select mode clears the selection.

### Bulk dialog (BK-02, DEC-52.7)
- Preview sends `POST /api/v1/tasks/bulk/preview` with the selected IDs in board order.
- The answer opens the Dialog. It names the action, the count, the number of tasks that change and each task with its result.
- Cancel closes the dialog. Nothing changes.
- Confirm sends `POST /api/v1/tasks/bulk` with the `change_revisions` of the preview.
- Success: the dialog closes, the selection clears, the board reloads and the notice says how many tasks changed.
- `409 bulk_stale`: the dialog says which selected tasks changed after the preview, and Confirm is disabled. Cancel, then Preview again.
- `422 bulk_rejected`: the screen names each `denied`, `invalid` or `stale` item by the display ID that the user selected. A `not_found` item is only counted, never named.
- The Dialog takes the focus when it opens. When it closes, the focus goes to Preview. When Preview is disabled, the focus goes to the Select control on a board, or to Retire team on the checklist.
- Only these two refusals disable Confirm. After any other failure of the write, for example a network error, Confirm stays enabled.
- `422 invalid_reference`: "The team or the person is not available."
- `403` and other failures: a general message. A `401` signs out.

### Retirement checklist (DEC-41.1, BK-02)
- The page `/admin/teams/{id}` of a team that is not retired gets a "Retire team" section.
- The checklist loads after "Open the retirement checklist". The member page keeps the requests of packet 018.
- It lists the outstanding tasks of `GET /api/v1/teams/{team_id}/outstanding-tasks`, 100 for each page, with the total and Load more.
- The administrator selects up to 100 tasks, chooses another active team and runs Preview. The Dialog of the boards confirms the move.
- A reload that no longer lists a selected task removes it from the selection, with a notice. The count and the cap read the listed tasks only.
- After each move the list reloads. The administrator repeats until the list is empty.
- "Retire team" calls `POST /api/v1/teams/{team_id}/retire`. A `409 team_has_outstanding_work` shows the packet 018 message "The team has open tasks. Finish them before you retire the team." Then the list reloads.

## Acceptance criteria
- AC1: A writer turns on select mode on the project board and on the team board. Each loaded card gets a labelled native checkbox. The selection bar shows the count and the two actions. A Portfolio viewer has no Select control.
- AC2: The selection holds at most 100 loaded cards. At 100, the other checkboxes are disabled. Leaving select mode clears the selection.
- AC3: A board answer without a selected card removes that card from the selection, with a notice in the bar. A live purge and a denied board read clear the selection and close the dialog.
- AC4: Preview opens the Dialog with the count and the result of each task. Cancel changes nothing. Confirm sends the preview revisions. Success clears the selection, reloads the board and shows the changed count.
- AC5: `409 bulk_stale` and `422 bulk_rejected` show their reason classes and disable Confirm. A `not_found` item is counted, never named. `invalid_reference` has its own message. After a network failure, Confirm stays enabled.
- AC6: The Checkbox is a native input with the packet 064 tokens. The Dialog comes from `shadcn add dialog` with no new package. An open Dialog adds no `<style>` element.
- AC7: The retirement checklist lists the outstanding tasks, moves up to 100 of them to another active team through the preview and the Dialog, repeats, and retires the team. `409 team_has_outstanding_work` shows its own message.
- AC8: Every card answer has `needs_active_assignee`: true when the state is not Done and no stored assignee is currently eligible. The board card shows the flag.
- AC9: `assignment=needs_active` narrows both boards and their column pages to the flagged cards. The filter bar offers it.
- AC10: `GET /api/v1/admin/inactive-owner-projects` lists the projects whose owner is suspended or not a Contributor or administrator, for administrators only, with a cursor. The users page shows the list read-only.
- AC11: The live, access and purge rules and the memoised card render of packet 091 stay. A selection change renders only the cards whose flags changed.
- AC12: Playwright: one select-and-change journey on each board and the retirement checklist.

## Security considerations
- Auth/authz impact:
  - one new read route, for administrators only (`user.manage`)
  - the bulk routes of packet 087 check every task. The screen adds no authority
  - the filter value narrows a `visible_tasks()` statement only (POL-01).
- Input handling or injection risk: the new query value is an enum. The list route takes a limit and a sealed cursor.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - the flag reads the stored assignees of a task that the actor can read. It names nobody
  - the error display never names a `not_found` item, so a hidden task is never named (AC-27 rule 4 principle)
  - a purge drops the selection and the preview, so no task data stays after the access change (AC-29)
  - the list names project owners to administrators only.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. The Dialog uses `@base-ui/react` and `lucide-react`, which main has.
- CSP: the Dialog injects no `<style>` element (DEC-52.12).

## Edge cases
- A selected card moves out of the filter after a live reload. It leaves the selection with a notice.
- The user selects 100 cards, then loads more. The new cards cannot be selected.
- Replace with "no one" removes the person only.
- The person to add is already an assignee of a task. That task loses the old person only (packet 087).
- The checklist team list holds no other active team. Preview stays disabled and the section says so.

## Test guidance
- AC1, AC2 -> `web/src/BoardSelect.test.tsx`: `bk01 select mode on the project board`, `bk01 select mode on the team board`, `bk01 viewer has no select control`, `bk01 selection holds at most 100 cards`.
- AC3 -> `BoardSelect.test.tsx`: `bk01 live reload prunes the selection with a notice`, `bk01 purge clears the selection and closes the dialog`, `bk01 a denied board read (403, 404) ...`.
- AC4, AC5 -> `BoardSelect.test.tsx`: `bk02 preview then confirm sends the preview revisions`, `bk02 cancel changes nothing`, `bk02 stale batch disables confirm`, `bk02 rejected items never name a not_found task`, `bk02 a failed write keeps Confirm ...`.
- AC6 -> `web/src/components/ui/dialog.test.tsx`: `dec52.12 an open dialog adds no style element`. The Playwright cases watch the console for CSP violations.
- AC7 -> `web/src/AdminRetireTeam.test.tsx`: `dec41.1 the checklist moves the selected tasks ...`, `dec41.1 a retirement with outstanding work ...`.
- AC8, AC9 -> `api/tests/test_needs_active_assignee.py` and `BoardSelect.test.tsx` (`on03 the card shows the handover flag`, `on02 the filter value ...`).
- AC10 -> `api/tests/test_inactive_owner_projects.py` and `web/src/AdminRetireTeam.test.tsx` (`on02 the users page lists ...`).
- AC11 -> every existing board, live and purge test, and `BoardSelect.test.tsx` (`bk01 selection renders only changed cards`).
- AC12 -> `e2e/tests/bulk-selection.spec.ts`.

## Decision log
- 2026-12-23: The flag lives in `card_statement()`, so every card answer agrees. A field only on board answers would make move answers disagree with the board.
- 2026-12-23: The error display names `denied`, `invalid` and `stale` items. The write checks readability first, so such an item is readable now. A `not_found` item can be hidden, so it is only counted.
- 2026-12-23: The inactive-owner list is on the users page. Suspension and role changes happen there.
- 2026-12-23: The checklist and the list load on request. The admin tests of packet 018 pin the requests of these pages, and retirement is rare.
- 2026-12-23: The Dialog mounts only while a preview is open. A closed Base UI Dialog root adds work to every live board render (packet 091).
