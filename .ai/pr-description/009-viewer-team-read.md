## Summary
- Implements David's decision of 2026-12-04 (to be recorded as DEC-32) on the two open access questions of packet 008.
- Part 1: a retired team gives no access. Packet 008 already denies. New tests show it on every path, for a Portfolio viewer and a Contributor:
  - the actor holds no retired team
  - a grant to a retired team opens no project, also for a stale actor
  - the project list, its total and the detail leave the project out
  - the team list, its total and the detail leave the retired team out
  - `team.board.read` denies the retired team to its members.
- Part 2: a Portfolio viewer lists and reads the teams that are not retired.
  - `visible_teams()` gives viewers the teams that are not retired. `team.list` allows every enabled actor. `team.read` allows a team that is not retired.
  - The new `TeamViewerView` has `id`, `name` and `retired` only. `TeamViewerPage` holds these items. OpenAPI shows both team schemas.
  - A retired team gives a viewer the same 404 status, body and headers as a missing team.
  - `team.manage`, `team.membership.manage` and `team.board.read` stay denied to viewers, also to a viewer who is a team member.
- Contributors and administrators get the packet 008 answers without change.
- A test walks every API GET route as a viewer and looks for member, grant and board keys. A route inventory test fails for a route that the walk does not know.
- `EXPECTED_TEAMS` in the access fixture and the README table show the teams of each synthetic user.

## Spec
- Spec: `docs/specs/009-viewer-team-read.md`
- Test plan: `docs/test-plans/009-viewer-team-read.md`
- PR draft path: `.ai/pr-description/009-viewer-team-read.md`
- Requirements covered:
  - David's decision 2026-12-04 (to be recorded as DEC-32), parts 1 and 2
  - AC-02 (C, part), AC-04 (C / P, part), AC-16 (C, part), AC-18 (C, part)
  - D-03.P (C / P, part), POL-01 (C), POL-03 (C, part), DEC-19 (C)
  - AT-41 (C, part), AT-109 (C / P, C part for teams).

## Acceptance Criteria
- [x] AC1: `visible_teams()` returns the teams that are not retired to viewers and Contributors. Administrators get every team. A missing or suspended actor gets none.
- [x] AC2: `authorize()` allows `team.list` to every enabled actor and `team.read` on teams that are not retired. Administrators read every team. The other team actions stay as in packet 008.
- [x] AC3: The team list gives a viewer the teams that are not retired, with exactly `id`, `name` and `retired`. The total comes before pagination and never counts a retired team.
- [x] AC4: The team detail gives a viewer exactly `id`, `name` and `retired`. A retired team gives the same 404 status, body and headers as a missing team.
- [x] AC5: Contributors and administrators get the packet 008 answers. A role change applies at the next request, also to the team schema.
- [x] AC6: A retired team gives no access on every path. The paths are project grants, the actor, the team list, the team detail and the team board decision. Retirement applies at the next request.
- [x] AC7: No route gives a viewer members, memberships, grants, team boards or team counts. The route walk fails for an unknown route.
- [x] AC8: OpenAPI lists `TeamViewerView` with exactly `id`, `name` and `retired`, and the team routes show both schemas.
- [x] AC9: `EXPECTED_TEAMS` and the README table list the teams of each synthetic user. `CHANGELOG.md` and the log record the packet.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - `api/src/pm/policy/selectors.py`: `visible_teams()` keeps the retired filter for every role except the administrator.
  - `api/src/pm/policy/actions.py`: the `team.list` and `team.read` rules. The other team actions do not change.
  - `api/src/pm/modules/teams/service.py`: only an enabled Contributor or administrator gets `TeamView`. The choice fails closed.
  - `api/src/pm/modules/teams/schemas.py`: `TeamViewerView` has no field beyond `id`, `name` and `retired`.

## Validation
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make precommit`
- Results:
  - pytest: 1267 passed, 0 skipped in the full run. The PostgreSQL 17, Dex, image and proxy Docker tests ran.
  - `test_viewer_empty_team_page` came after the full run started. A separate run of `api/tests/test_teams_api.py` passed 23 tests.
  - Three mutation checks: the full schema for every actor, no retired filter and a count of the page. Each one failed tests.
  - `lint-imports`: 3 contracts kept. Vitest: 4 files, 54 tests passed.
  - `.github/scripts/validate_pr.py` passed on this draft.
  - No dependency changed. The tests ran in a private virtual environment.
- Not checked:
  - A sign-in on the dev stack in a real browser. The shared development database needs David's approval.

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
- DEC-32 is not in the decision register yet. The parallel docs packet records it. Until then, the spec cites David's decision of 2026-12-04.
- ARCHITECTURE.md 4.5 does not list the action names or the viewer team schema yet. The spec lists these lines under "Follow-ups".
- A viewer now sees how many teams exist that are not retired. This follows the decision. Retired teams stay hidden from viewers.
- Later team boards, team reports and membership routes must keep the viewer deny. The route inventory test fails until somebody adds each new route to the viewer walk.
