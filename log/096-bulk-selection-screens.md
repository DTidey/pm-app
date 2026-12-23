# Packet 096: bulk selection and the retirement checklist

## 2026-12-23: CSP check of the Dialog (DEC-52.12)
- `shadcn add dialog` (CLI 4.24.1, base-nova) ran in a scratch copy of `web/` under `/dev/shm`. It created `dialog.tsx` only. `package.json` did not change.
- The generated file uses `bg-popover`, `bg-black/10`, the tw-animate-css classes and the button size `icon-sm`. Main has none of them (spec 064). The classes now use the Studio tokens, with no animation.
- A script walked the import graph of `@base-ui/react/dialog` (87 modules) and its external imports in `@base-ui/utils` and `@floating-ui/utils`.
  - No module creates a `<style>` element, sets a `style` attribute string, inserts a CSS rule or uses `adoptedStyleSheets`.
  - The modules that render `<style>` (`utils/styles`, `PrehydrationScript`) belong to Scroll Area, Select, Slider, Tabs and Password Field. The Dialog does not import them.
  - `useScrollLock` sets `element.style` properties through CSSOM. `style-src 'self'` does not block CSSOM changes.
- A Vitest case checks that an open Dialog adds no `<style>` element. The Playwright cases fail on a CSP console message.

## 2026-12-23: the flag in `card_statement()`
- The flag is a correlated `EXISTS` in the card statement, so boards, column pages, moves and reorders agree.
- The eligibility rule copies `eligible_assignees()`: a project task needs project access now, an operational task needs membership of the responsible team. An administrator who is not a member is not eligible for an operational task, as for a new assignee.
- The inner `EXISTS` correlates `task`, `project` and `user` explicitly. `card_statement()` joins `team`, and My tasks joins `task_assignment`, so an implicit correlation could bind the wrong rows.

## 2026-12-23: requests of the administration pages
- The packet 018 tests pin the requests of the users page and the team page. The checklist and the list load only after a button press. Retirement is rare, so the extra press costs little.
- `409 team_has_outstanding_work` keeps the packet 018 message. A test of `AdminTeams.tsx` pins it.

## 2026-12-23: Dialog mount and the live board
- A closed Base UI Dialog root rendered with the board on every live render. The Dialog now mounts only while a preview is open.
- `BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it" failed in some full-file runs. A clean export of main fails the same case 1 time in 2 runs at load 10. It passes alone. It is a timing case of packet 091, not of this packet.

## 2026-12-23: error display without hidden tasks
- The write checks readability before the revisions (packet 087). So a `denied`, `invalid` or `stale` item is readable now, and the screen names it by the display ID that the user selected.
- A `not_found` item can be hidden now. The screen only counts it (AC-27 rule 4 principle).

## 2026-12-23: checks under host load
- The host load was 8 to 14 during the checks. Other packets ran at the same time.
- The full Playwright run had two failures outside this packet: `team-board-order` AT-95 and `at108-first-frame` session expiry. A rerun of these projects passed.
- The new spec needed its own Playwright project. The projects of `playwright.config.ts` list each spec file.
- The Select button name also matches "Clear selection" in Playwright, so the spec uses `exact: true`.

## 2026-12-23: review round 2
- The render case of select mode compared DOM nodes. React keeps the nodes also without `memo`, so the case protected nothing. It now counts the renders of the card title link, which has no `memo`.
- The packet 091 render mock wraps `BoardCard` in its own `memo`. A case that must fail without `memo` cannot use that mock.
- The dialog now keeps the alert text apart from the Confirm block. Only `bulk_rejected` and `bulk_stale` block Confirm, because the same write gets the same answer.
- The administrator case of the flag read the expected value from the membership list of the API. The case now removes the administrator from Platform and expects `True`.
- A task of a retired team shows on no board. The retired case evaluates the selector in SQL, with a Platform task as the control.
- Function size (AGENTS.md): the new functions are 50 lines or fewer. `BoardScreen` was 275 lines on main and is 293 lines now. The select mode moved to `boardBulk.tsx`, so only the wiring stays in `BoardScreen`. A split of `BoardScreen` is a refactor outside this packet.
- `TeamMembers`, `BoardCard` and `BoardColumn` were already more than 50 lines on main. Each now delegates one part to a small component, with no change of behaviour.

## 2026-12-23: rebase on main 750c5ff (PM-287 A)
- Main gained packet 093 (DEC-53 documents) and packet 094 (person fields and `GET /api/v1/people`).
- Three API test inventories had conflicts: `test_cursor_keys.py`, `test_session_binding_inventory.py` and `test_viewer_team_exposure.py`.
  - Each conflict was two new entries at the end of one list. The resolution keeps the entries of packet 094 and packet 096.
  - `test_read_snapshot_inventory.py` and the caller list of `test_cursor_keys.py` merged without a conflict. They hold both entries.
- Packet 094 changes `tasks/schemas.py` and `tasks/service.py` in other places: `PersonRef`, `FieldValue.people` and `check_people()`. `TaskCard` and `card_statement()` keep the flag of this packet.
- The flag reads `task_assignment` only. A person field value is no assignment (03-access-control, rule 4), so packet 094 does not change the flag.
- DEC-53.1 confirms the packet 089 rule of the outstanding-tasks route. The checklist uses that route, so its behaviour does not change.

## 2026-12-23: review round 4
- The checklist selection was a set of IDs that no reload pruned. After the `409 team_has_outstanding_work` reload, a task that left the list still counted, and it took a place under the cap.
- Both selections now follow one rule. A reload removes the IDs that it no longer lists, with the board notice. The count, the cap and the request read the loaded items.
- The toggles use the shared `toggled()` helper of `boardSelection.ts`. It counts only the loaded selected items against the cap of 100.
- Generalising check: the board count, the bar request and the Dialog positions already read the loaded cards. The board cap `full` read the raw set and now reads the loaded cards. `AdminInactiveOwners.tsx` and `BulkDialog.tsx` hold no selection.
- The Base UI Dialog takes the focus when it opens. By default it gives the focus back to the element that had it before. After a confirmed batch, Preview is disabled, so the focus fell to the page body. `finalFocus` now names Preview, or the nearest enabled control.
- The board and search query cost of the flag is not measured. `make measure-live` and `make measure-at130` measure the live workload, not the board query. The PR description records it as a follow-up.
