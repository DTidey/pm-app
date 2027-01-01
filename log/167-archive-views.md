# Packet 167: archive views and switches

## 2027-01-01: where the routes live

- The brief asks for the new routes outside `projects/router.py`, because packet 165 changes that file.
- The project board and the team board live in `boards/router.py`. So no router owns both archived paths now.
- The routes live in the new module `tasks/archived_router.py`, registered next to the task router in `main.py`.

## 2027-01-01: the counts by scope

- Spec 147, Decision 7 and DEC-62.7 name the project list and the project page. So the reading of the build plan row needs no new decision.
- `counted_project_tasks()` gets a scope parameter. Its default keeps the condition of main, because the live counts mapping of packet 153 and its tests use it.
- The page reads the project again for a scope other than the default. So the change to `ProjectOverview.tsx` is one component and one link.

## 2027-01-01: the project entry point of the archived view

- Spec 147 says "Contributors and administrators only (AC-02)". The project board refuses a viewer with `403`, because the viewer can read the project. The archived list does the same with `project.board.read`.
- The team entry point follows the team board: one `404` for every denied case, checked in a dependency before the query values.

## 2027-01-01: the order of the archived lists

- Spec 147 names no order. The lists use display ID descending, the order of My tasks (DEC-44.6). The spec records it as P.

## 2027-01-01: the new `archived` fields

- The search page must label an archived project, and the board of an archived project must show its notice. So `SearchProject` and `BoardProject` get `archived`.
- Search reads the flags of the shown projects in one more query. The search branches and their query plans do not change.
- Four tests pinned the old key sets or the text "archived" in a body. Each gets the new key or a narrower check.

## 2027-01-01: the switch in the address

- AC-29 rule 10 allows IDs and values, never content. The switch writes `archive_scope=include_archived` with `replaceQuery()`.
- My tasks already keeps its filters in the address, so the switch joins `myFilterQuery()`. Clear filters also clears it.
- The search term stays out of the address. A new search from the top bar starts with the switch unchecked.

## 2027-01-01: the shared inventories

- New entries go at the end of `test_read_snapshot_inventory.py`, `test_viewer_team_exposure.py` and the worst cases of `test_cursor_keys.py`.
- One exception: the caller list of `test_every_cursor_context_has_a_worst_case` compares with a sorted list. So `modules/tasks/archived_views.py` goes in its sorted place.
- `e2e/playwright.config.ts` lists each spec as a project. The new spec gets its entry at the end.

## 2027-01-01: review round 2

- The new search edge case was wrong. A search from the search page does not navigate, so the remounted results read the switch from the address. The spec now states both cases, and a Vitest case pins them.
- The restore message table gets rows for `archive-unchanged`, `not-found` and a plain failure. Each result kind with a message has one row.
- A Vitest case confirmed a dangling filter. Under Include archived, the user filters by an archived project, then unticks the switch. The filter kept the project, and the list was empty.
- The fix is in the web only. After the switch goes off, the first options answer drops each team or project filter that it no longer offers. Teams get the same rule, because a team can also appear only through archived rows.
- Other filter ids keep the behaviour of packet 024. An address with an unknown id still sends it, and the API decides.

## 2027-01-01: the check runs

- The first full `make test` had 3 pytest failures. Two were the route list of `test_session_binding_inventory.py`. The new routes were bound, but the list did not name them.
- The third was `test_project_archive_api.py::test_at25_1_8_at26_4_11_boards_counts_and_flags` of packet 166. It read the list counts under Include archived and expected main's rule, which left out a task with its own flag.
- DEC-62.7 makes Include archived count every task. The test checks which tasks returned after a restore, so it now reads the default scope. The project is unarchived then, so the expected counts stay the same.
- The full Vitest run under load had one timing failure in `App.test.tsx`. It passed alone and with its file.

## 2027-01-01: merge of main

- Packet 165 merged into main as `256d105d` while this packet ran. The branch merges it with `git merge --no-ff`, as the lane rule asks.
- Three inventory files conflicted: `test_read_snapshot_inventory.py`, `test_session_binding_inventory.py` and `test_viewer_team_exposure.py`.
- Both branches appended to the same lists. Each file keeps the packet 165 owner candidates entry first, then the two packet 167 archived list entries. No entry repeats.
- `ProjectOverview.tsx`, `projectsApi.ts`, `route.ts`, `projects/router.py` and `e2e/playwright.config.ts` merged with no conflict.
