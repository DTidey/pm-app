# Let Portfolio viewers list and read teams

**Spec file:** `docs/specs/009-viewer-team-read.md`  
**Spec slug:** viewer-team-read  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-04

## Problem statement
- Problem: packet 008 left two access questions open in its "Follow-ups":
  - Does a grant to a retired team, or membership of a retired team, give access? Packet 008 denies.
  - Can a Portfolio viewer list teams? Packet 008 denies. `GET /api/v1/teams` gives 403 to a viewer, and `GET /api/v1/teams/{team_id}` gives 404.
- David decided both questions on 2026-12-04 (to be recorded as DEC-32):
  1. A grant to a retired team, or membership of a retired team, gives no access. The packet 008 behaviour stays.
  2. A Portfolio viewer can list and read the teams that are not retired. The viewer sees the team name and the status only.
- Goal: change the team policy and the team routes for viewers. Keep every other team action denied for viewers. Show with tests that a retired team gives no access on every path.
- Affected area:
  - `pm.policy.selectors.visible_teams()` and the `team.list` and `team.read` rules in `pm.policy.actions`
  - the teams module: a viewer response model, the service and the route annotations, and OpenAPI
  - the expected team lists of the access fixture, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-04.md`
  - the tests.
- Expected outcome:
  - A viewer gets 200 on the team list and on a team that is not retired. The answer holds `id`, `name` and `retired` only.
  - A viewer gets the "not found" 404 for a retired team and for a missing team.
  - Contributors and Service administrators get the packet 008 answers without change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| David's decision 2026-12-04 (to be recorded as DEC-32), part 1 | To record | 07-decision-register.md (parallel docs packet) | A retired team gives no access through a grant or a membership. Tests on every path |
| David's decision 2026-12-04 (to be recorded as DEC-32), part 2 | To record | 07-decision-register.md (parallel docs packet) | A Portfolio viewer lists and reads the teams that are not retired, with the name and the status only |
| AC-02 | C | 03-access-control.md, section 2 | Part: team boards and operational and team detail reports stay denied to viewers, also for direct requests. A team name is not a team detail report. No member, membership, grant or count of members goes to a viewer |
| AC-04 | C / P | 03-access-control.md, section 2 | Part: the current role at each request decides the team schema. Membership of a retired team gives nothing |
| AC-16 | C | 03-access-control.md, section 2 | Part: `team.manage` and `team.membership.manage` stay administrator-only |
| AC-18 | C (DEC-01) | 03-access-control.md, section 2 | Part: `team.board.read` stays denied to viewers, also to a viewer who is a team member |
| D-03.P | C / P | 03-access-control.md, section 3 | Part: the viewer team total counts only the teams that the viewer can see |
| POL-01 | C | ARCHITECTURE.md 4.5 | The viewer team reads go through `visible_teams()` and `authorize()`. The count comes from the same selector before pagination |
| POL-03 | C | ARCHITECTURE.md 4.5 | Part: the viewer team total never counts a retired team |
| DEC-19 | C | 07-decision-register.md, ARCHITECTURE.md 10.2 | OpenAPI shows the viewer team schema |
| AT-41 | C | 03-access-control.md, section 5.1 | Part: team boards stay denied to a viewer (decision test) |
| AT-109 | C / P | 03-access-control.md, section 5.1 | C part, as far as teams go: the viewer team schema does not show whether a team has work in a project |

The parallel docs packet records DEC-32. This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.

## Scope
In scope:
- `visible_teams(actor)`: a Portfolio viewer sees the teams that are not retired.
- `authorize()`: `team.list` for every enabled actor. `team.read` for every enabled actor on a team that is not retired, and for administrators on every team.
- `TeamViewerView` and `TeamViewerPage` in `pm.modules.teams.schemas`. The service selects the schema from the role. The routes and OpenAPI show both schemas.
- Tests for each role and relation, the retired-team tests for every path and at least 3 adversarial cases.
- `EXPECTED_TEAMS` in `pm.operator.access_fixture`, the README fixture table, `CHANGELOG.md` and the log.

Out of scope / non-goals:
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.
- Write endpoints, administration screens, team boards, team reports, live events and workers (Increment 2 and later).
- Sign-in, sessions and CSRF.
- Python, Node and TypeScript versions. No dependency changes.

## Assumptions
- "Status" in David's decision means the `retired` flag. Teams have no other status column (ARCHITECTURE.md 5.1).
- A viewer never sees a retired team. `retired` is therefore always `false` in a viewer answer. We keep the field, because David asked for the status, and the viewer schema then stays a subset of `TeamView`.
- The team description is free text. It can name members or describe work, so the viewer schema leaves it out.
- An administrator still sees retired teams in the list and on the detail route. This is team administration under AC-16, not access through a grant or a membership.
- A viewer cursor uses the same `teams` cursor context as a Contributor cursor. A cursor holds only a team name and an ID. A cursor from another user moves the start of the page only. It never adds a team to the result.

## Proposed behavior / API
### Public interface
- `pm.policy.selectors.visible_teams(actor)`:
  - no actor or a disabled actor: no row
  - a service administrator: every team
  - a Contributor or a Portfolio viewer: the teams that are not retired.
- `pm.policy.actions`:

| Action | Record | Allowed for (packet 009) | Packet 008 |
|---|---|---|---|
| `team.list` | none | every enabled actor | Contributor, administrator |
| `team.read` | team | administrator on every team. Other enabled actors on a team that is not retired | Contributor, administrator |
| `team.manage` | team or none | administrator | no change |
| `team.membership.manage` | team | administrator | no change |
| `team.board.read` | team | administrator, or a Contributor member of a team that is not retired | no change |

- `pm.modules.teams.schemas`:
  - `TeamView` (no change): `id`, `name`, `description`, `retired`. For Contributors and administrators.
  - `TeamViewerView` (new): `id`, `name`, `retired`. For Portfolio viewers.
  - `TeamViewerPage` (new): `items` (a list of `TeamViewerView`), `total`, `next_cursor`.
  - All schemas forbid extra fields.
- Field choice for `TeamViewerView`:
  - `id`: the client needs it for the detail route. The cursor also holds it.
  - `name`: David's decision.
  - `retired`: the status in David's decision.
  - No `description`, members, memberships, grants, boards or counts.
- `pm.modules.teams.service`: an enabled Contributor or administrator gets `TeamView`. Every other actor gets `TeamViewerView`. The viewer schema is the default, so a new role gets the smaller schema.

### Inputs / outputs
- `GET /api/v1/teams?limit=&cursor=`:
  - every enabled actor: 200 with a page from `visible_teams(actor)`, ordered by name and ID
  - `total` comes from the same selector before the cursor and the limit, in one `REPEATABLE READ` snapshot (no change)
  - the response schema is `TeamPage` or `TeamViewerPage`.
- `GET /api/v1/teams/{team_id}`:
  - a team that the actor can see: 200 with `TeamView` or `TeamViewerView`
  - a missing team, or a team that the actor cannot see: 404 with `{"type": "not_found", "title": "The record was not found.", "status": 404}`.
- OpenAPI keeps the 401 and 400 answers of the list and the 401 and 404 answers of the detail. The list keeps the 403 answer, because `authorize()` still guards `team.list` with deny by default.

### Routes that return team data
We checked every route and selector that returns team data:
- `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}`: this packet.
- `GET /api/v1/projects/{project_id}`: the manager schema holds the grant list with team names. `project.manage_access` and `project_grants()` need the Contributor or administrator role, so a viewer never gets it (packet 008).
- `GET /api/v1/projects`: the general schema has no team field.
- `GET /api/v1/me`: no team field.
- `/auth/*`, `/healthz` and `/readyz`: no team data.
- There is no route for members, memberships, team boards or team reports. A test walks every GET route of the application as a viewer and fails for a route that it does not know.

### Examples
```text
GET /api/v1/teams              (Portfolio viewer) -> 200 {"items": [{"id": "...", "name": "Data", "retired": false}, {"id": "...", "name": "Platform", "retired": false}], "total": 2, "next_cursor": null}
GET /api/v1/teams/<Legacy id>  (Portfolio viewer) -> 404 {"type": "not_found", "title": "The record was not found.", "status": 404}
GET /api/v1/teams/<Data id>    (Contributor)      -> 200 {"id": "...", "name": "Data", "description": null, "retired": false}
```

## Acceptance criteria
- AC1: `visible_teams()` returns these teams:
  - to a Portfolio viewer and to a Contributor: the teams that are not retired
  - to an administrator: every team
  - to a missing or suspended actor: no team.
- AC2: `authorize()` allows `team.list` to every enabled actor. It allows `team.read` to an administrator on every team and to other enabled actors on a team that is not retired. `team.manage`, `team.membership.manage` and `team.board.read` stay as in packet 008, so a viewer gets none of them, also as a team member.
- AC3: `GET /api/v1/teams` gives a Portfolio viewer 200 with the teams that are not retired, ordered by name. Each item has exactly the keys `id`, `name` and `retired`. `total` comes from the same selector before pagination and never counts a retired team. A second page keeps the total.
- AC4: `GET /api/v1/teams/{team_id}` gives a Portfolio viewer 200 with exactly the keys `id`, `name` and `retired` for a team that is not retired. A retired team gives the same 404 status, body and headers as a missing team.
- AC5: Contributors and administrators get the packet 008 answers: the same teams, the same totals and the `TeamView` keys. A role change applies at the next request, also to the team schema.
- AC6: A retired team gives no access on every path. Retiring a team removes this access at the next request. The paths are:
  - A project grant to a retired team opens nothing.
  - The actor holds no retired team.
  - The team list and the team detail leave out a retired team for viewers and Contributors.
  - `team.board.read` denies a retired team to its Contributor members.
- AC7: No route gives a Portfolio viewer team members, memberships, grants, team boards or team counts. A test calls every GET route of the application as a viewer and fails for an unknown route.
- AC8: OpenAPI lists `TeamViewerView` with exactly the properties `id`, `name` and `retired`. The team routes show both team schemas.
- AC9: `EXPECTED_TEAMS` in the access fixture and the README table list the teams that each synthetic user sees. `CHANGELOG.md` and `log/changelog-2026-12-04.md` record the packet.

## Security considerations
- Auth/authz impact:
  - This packet widens viewer access. A viewer now reads the names of the teams that are not retired. This follows David's decision of 2026-12-04 (to be recorded as DEC-32).
  - `team.manage`, `team.membership.manage` and `team.board.read` keep deny by default for viewers.
  - The schema choice fails closed. Only an enabled Contributor or administrator gets `TeamView`.
- Input handling or injection risk: no new input. The cursor checks of packet 008 apply.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - A viewer sees the team names and IDs. The viewer sees no description, member, membership, grant or count of members.
  - A retired team gives the same 404 as a missing team, so a viewer cannot find retired team IDs.
  - The total counts only the teams that the viewer can see.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - Check that `TeamViewerView` has no field beyond `id`, `name` and `retired`.
  - Check that the service gives `TeamView` only to an enabled Contributor or administrator.
  - Check that `visible_teams()` keeps the retired filter for every role except the administrator.

## Edge cases
- A viewer who is a member of a team that is not retired, and a viewer with no membership.
- A viewer who asks for a retired team and for a team ID that does not exist.
- A viewer page with `limit=1`, so the total stays 2 on both pages.
- A viewer who becomes a Contributor, and a Contributor who becomes a viewer, between two requests.
- A team that is retired between two requests.
- An empty viewer page: both page schemas give the same JSON.

## Test guidance
- AC1 -> `api/tests/test_team_selectors.py`
- AC2 -> `api/tests/test_authorize.py` (`test_team_list_and_read`, `test_team_board`, `test_administration`)
- AC3 -> `api/tests/test_teams_api.py` (`test_team_list`, `test_viewer_team_list_fields`, `test_viewer_team_pagination`)
- AC4 -> `api/tests/test_teams_api.py` (`test_viewer_team_detail_fields`, `test_team_detail_access`)
- AC5 -> `api/tests/test_teams_api.py` (`test_team_detail`, `test_team_list`), `api/tests/test_access_changes.py::test_downgrade_applies_next_request`, `api/tests/test_actor.py::test_dependency_uses_current_role`
- AC6 -> `api/tests/test_retired_teams.py`
- AC7 -> `api/tests/test_viewer_team_exposure.py`
- AC8 -> `api/tests/test_teams_api.py::test_openapi_team_schemas`
- AC9 -> `tests/test_workflow_docs.py::test_readme_access_fixture`, `api/tests/test_teams_api.py::test_fixture_teams_per_user`

## Follow-ups
- The parallel docs packet records DEC-32 in `docs/requirements/07-decision-register.md`.
- These document changes need a separate packet, because this packet must not edit `docs/ARCHITECTURE.md` or `docs/requirements/`:
  - ARCHITECTURE.md 4.5: record the action names of `authorize()`, with `team.list` for every enabled actor and `team.read` for teams that are not retired.
  - ARCHITECTURE.md 4.5 or 10.2: record the viewer team schema (`id`, `name`, `retired`) beside the viewer project schema.
  - 01-work-management, section 5.1, or 03-access-control: state that a retired team gives no access through a grant or a membership (DEC-32 part 1).
  - 03-access-control, AC-02: state that a viewer can read team names, and that team boards and team detail reports stay denied.
- Increment 2: team boards, team reports and the administration screens keep the viewer deny. Their tests must add their routes to the viewer route walk.

## Decision log
- 2026-12-04: the viewer schema has `id`, `name` and `retired`. `id` serves the detail route. `retired` is the status in David's decision. `description` stays out, because free text can name members.
- 2026-12-04: the service selects the schema from the role. An enabled Contributor or administrator gets `TeamView`. Every other actor gets the smaller schema, so the choice fails closed.
- 2026-12-04: no new action for the schema choice. A new action changes the action catalogue beyond David's decision.
- 2026-12-04: the list keeps `authorize(actor, "team.list")` and the documented 403. The rule now allows every enabled actor, but deny by default stays in place.
- 2026-12-04: a test walks every GET route as a viewer. A later route that returns team data then fails the test until somebody reviews it.
