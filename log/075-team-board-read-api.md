# Packet 075: the team board read API (I3-01)

## 2026-12-21: design choices inside spec 065, section a

- Spec 065 names the people route but not the set of people. The choice is the eligible assignees of the team's operational work (`eligible_assignees(None, team_id)`): enabled Contributor and administrator members of a team that is not retired. It reuses a selector and names nobody outside the team. A project task of the team can have an assignee from another team, and the filter cannot select that person. The PR draft lists this for the approver.
- Cards: `TaskCard` has no project. KX-02 needs the project name or "Operational" on a team board card. A subclass `TeamBoardCard` adds `project`, so the project board response stays byte for byte the same. Pydantic serialises a field by its declared type, so the team board needs its own column and page schemas.
- `ColumnContext.project_id` became `scope_id`, with a `board` field at the end. `test_sealed_cursor.py` builds the context by position and reads `CONTEXT.project_id`, so a read-only property `project_id` keeps that test unchanged, as the brief asks.
- Filter digest: the project and origin keys enter the canonical JSON only when they are set. A packet 024 project board filter keeps its digest, so the project board cursor payload is the same as before under the same key. A test recomputes the packet 024 digest. Round 2 corrects the first text: the key is random for each process, so no cursor survives a restart or a deployment.
- Entry: `visible_teams()` and then `authorize(TEAM_BOARD_READ)`. Every failure gives `NotFoundError`, unlike the project board, which gives `403` to a viewer who can see the project. Spec 065 asks for the answer of a missing record (AC-02, AT-41).
- Retired team: the administrator board shows whatever the population holds. A retired team has no outstanding work (DEC-41.1, DEC-43), so it shows Done tasks. The service adds no state filter. If the invariant ever breaks, such a filter hides data that an administrator needs.
- `GET /api/v1/team-boards` for a Portfolio viewer gives an empty list, not `403`. The list answers which boards the actor can open.
- `project` values are checked against `visible_projects()`, as on My tasks. An archived project is therefore a valid value with no cards. The project choices still list unarchived projects only (D-06).
- The column change check (DEC-40) uses the totals and loaded IDs of the reader's own view, so a hidden task gives no `409`. A test covers this, because the check must not be an oracle for hidden work (AT-16).
- No migration. `task.team_board_rank` and `ix_task_team_board` exist since `0004`.
- No web change. The web client has no generated API types. I3-02 adds the team board types to `web/src/boardApi.ts`.

## 2026-12-21: round 2, Codex review of 4569764

- Point 1: `team_column_page()` opened the cursor before the entry check. A denied reader with a bad cursor got `400`, not `404`. The service now checks entry, then opens the cursor, then checks the filter references.
- Generalising check: FastAPI checks the query parameters (`limit`, `sort`, `dir`, `done`, `origin`, the `project` count) and the filter dependencies before the route body runs. A service-only fix therefore still gave `422` first.
- Fix: a route dependency, `team_board_entry()`, declared before every other dependency on the four team-specific reads. FastAPI 0.168 solves dependencies in signature order and checks the route's own query parameters after them. An exception in the entry dependency stops the request at once.
- Cost: one more small entry query for each request. The service keeps its own entry check in its snapshot, so a change between the two reads still gives `404`.
- Routes checked: the board, the column page, people and projects take the dependency. `GET /api/v1/team-boards` has no input that the actor does not own, so it needs none.
- Rejected: `limit`, `sort` and `done` as plain strings parsed in the service. The routes then lose their typed OpenAPI parameters.
- Project board: its column route has the same order, and it gives `403` to a viewer of a visible project. A change alters its documented answers, so the PR lists it as a follow-up.
- Point 2: both DEC-40 tests also changed the total. New tests move `team_board_rank` only, check that the total stays the same and expect `409`. A reorder only after the loaded range still pages.
- Point 3: the empty-result test seeds the project on another team only. The limit test uses one readable project 50 and 51 times, so only the length limit can give the `422`.
- Point 4: the anchor person of the people cursor is eligible on both teams. The test first shows that the cursor opens on its own team.
- Point 5: a `state_entered_at` sort test in an order that differs from the manual order, across pages of one card, in both directions.
- Point 6: see the corrected filter digest entry above.
- Point 7: the four team-specific reads declare `401` and `404`, not `403`.
- Point 8: the first version of the README test took over the body of `test_readme_search()`, because the edit replaced its `def` line. Both tests are separate again, and the diff against main adds lines only.
