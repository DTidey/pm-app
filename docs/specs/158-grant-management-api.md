# Add the grant management API

**Spec file:** `docs/specs/158-grant-management-api.md`  
**Spec slug:** grant-management-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- The owner and administrators must add and remove project grants and change the project visibility (AC-12, AC-03). Main has no route for these changes. Only the operator code writes grants.
- Each change is an access change (AC-25 rule 20). It must bump the disclosure revision, close unreadable subscriptions and purge partial views (AC-27, AC-29).
- This packet is build packet I4-09b of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan. The build plan marks I4-09b as risky, so it has its own PR.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-12 | C | 03-access-control | The owner or an administrator adds and removes grants and changes the visibility |
| AC-03 | C | 03-access-control | Organisation or restricted visibility. User and team grants open a restricted project |
| AC-01 | C | 03-access-control | A grant never confers a role. A Portfolio viewer with a grant reads the project only |
| AC-25 rule 20 | C | 03-access-control | Each grant and visibility change bumps the disclosure revision in its own transaction |
| AC-27 rules 17 and 18 | C | 03-access-control | The watcher closes each subscription that the user can no longer read |
| AC-28 | C | 03-access-control | The check runs inside the write transaction. The AT-106 pairs through the route |
| AC-29 rules 1 and 2 | C | 03-access-control | The grant list is a manager value. A view with partial loss gets `view.refetch` |
| LIF-03 | C | 01-work-management | Access management works in every project state, an archived project included |
| OPS-03 | C | 04-non-functional-and-operations | Each change writes an audit row for the off-host security log |
| DEC-28.5 | C | 07-decision-register | The `pm.audit` logger feeds the off-host security log |
| DEC-29.4 | C | 07-decision-register | The lock order of each write |
| DEC-32.1 | C | 07-decision-register | A retired team gives no access and gets no new grant |
| DEC-45.15 | C | 07-decision-register | The grant removal trigger of AT-107 |
| DEC-47.2, DEC-50.6 | C | 07-decision-register | The AT-106 pairs and the grant-dependent write |
| DEC-62.4 | C | 07-decision-register | Visibility has its own route under access management |
| DEC-62.11 | C | 07-decision-register | Candidate pages of 20 and no limit on the grants of a project |
| DEC-62.12 | C | 07-decision-register | The project history holds the grant and visibility changes |
| DEC-62.15 | C | 07-decision-register | `Timeouts(lock="2s", statement="10s")` for every access-change write |
| DEC-62.18 | C | 07-decision-register | Builds I4-09b as spec 147 designs it |

## Scope

In scope:

- Migration `0020`, as the `0020` row of spec 147, section i.
- `POST /api/v1/projects/{project_id}/grants` and `DELETE /api/v1/projects/{project_id}/grants/{grant_id}`.
- `PUT /api/v1/projects/{project_id}/visibility` with `If-Match`.
- `GET /api/v1/projects/{project_id}/grants` and `GET /api/v1/projects/{project_id}/grant-candidates`.
- The `access.changed` payloads, the audit rows and the project history entries of these writes.
- The `_Before.undo()` branches of the grant and visibility payloads in `pm.live.affected`.
- The AT-106 pairs through the grant route, the AT-15 regression case and the AT-102 cases with the grant route.

Out of scope / non-goals:

- The owner transfer route and the payload keys `from_user_id` and `to_user_id` (I4-10).
- The access screen of the project page (I4-11). The only web change is the minimal history guard of section "Web history guard".
- Updates, archive, custom fields and the other Increment 4 packets.
- Any migration other than `0020`. Any new dependency.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main ends at `0021_risk_issue.py` at `e9de931`, with packets 155, 157, 159 and 160 merged.
- `0021` of packet 159 is on `0019`. This packet adds `0020` on `0021`. So the chain is `0019`, `0021`, `0020`.
- The revision keeps its number `0020`, as spec 147 section i.
- `0019` adds `task.archived` and `task.restored` to `ck_activity_action`. `0021` adds the five `risk_issue.*` actions. So the old action list of `0020` is the new list of `0021`.

## Proposed behavior / API

### Public interface

- `api/src/pm/db/migrations/versions/0020_project_grants.py` (new).
- `api/src/pm/modules/projects/grants.py` (new): `add_grant()`, `remove_grant()`, `access_changed()`, `check_manager()` and `ACCESS_TIMEOUTS`.
- `api/src/pm/modules/projects/visibility.py` (new): `set_visibility()`.
- `api/src/pm/modules/projects/grant_reads.py` (new): `list_grants()` and `grant_candidates()`.
- `api/src/pm/modules/projects/router.py`: the five routes.
- `api/src/pm/modules/projects/schemas.py`: `GrantCreate`, `GrantList`, `GrantCandidate`, `GrantCandidatePage`, `VisibilityChange`, `GrantChangedEntry` and `VisibilityChangedEntry`.
- `api/src/pm/modules/projects/enums.py`: `GranteeKind`.
- `api/src/pm/modules/projects/history.py`: the grant and visibility entries.
- `api/src/pm/modules/projects/service.py`: `grant_views()`.
- `api/src/pm/modules/activity/enums.py`: four new actions.
- `api/src/pm/common/problems.py`: `409 grant_exists` and the OpenAPI responses.
- `api/src/pm/live/affected.py`: the undo branches.

### Authority (C, AC-12, LIF-03)

- Every route uses `project.manage_access`. Its rule on main allows an administrator, or the owner with the Contributor role, in every project state.
- A user who cannot read the project gets `404`, the same answer as for a missing project.
- A reader who does not manage the project gets `403`.

### Grant add

- The body names exactly one of `user_id` and `team_id`. Another body gets `422`.
- A suspended user, a missing user or a missing team gets `422 invalid_reference`, as `add_member()` answers.
- A retired team gets `409 team_retired` (DEC-32.1).
- A duplicate grant gets `409 grant_exists`. The unique indexes find it.
- The answer is `201` with `GrantView`: the grant ID, `grantee_type` and `grantee {id, name}`.
- A grant can name a Portfolio viewer. It never changes a role (AC-01).
- A grant on an organisation-visible project is stored. It takes effect when the project is restricted.

### Grant removal

- The route deletes the grant row. The answer is `204`.
- A grant ID that is not a grant of this project gets `404`. Nothing changes.

### Visibility change

- The body holds `visibility`, `organisation` or `restricted`. `If-Match` holds `project.revision`.
- No `If-Match` gets `428`. A stale one gets `409 revision_conflict` with the current project.
- A change raises the revision by 1. The answer is `200` with `ProjectManagerView` and the new `ETag`.
- New P detail: the current visibility changes nothing. The answer is `200` with no revision, bump, entry or event, as the project edit of packet 150 answers.
- New P detail: a change also writes `project.changed {change: detail}` with the changed key `visibility`. An open project page then reads the new value (spec 147 section h).

### Reads

- `GET /grants` returns `{items: [GrantView]}`, oldest first, with no limit (DEC-62.11).
- `GET /grant-candidates?kind=user|team&q=&cursor=` returns 20 enabled users or teams that are not retired, by name and ID.
- Each candidate holds `id` and `name` only. The page holds `kind`, `items` and `next_cursor`. No total.
- `q` filters names, case-insensitive, with `%`, `_` and `/` escaped. At most 200 characters.
- A cursor of another project or another kind gets `400 invalid_cursor`.

### The access change (C, AC-25 rule 20, AC-28, DEC-29.4, DEC-62.15)

- Each write runs in `run_protected_write()` with `access_change=True` and `Timeouts(lock="2s", statement="10s")`.
- Lock order, in this sequence:
  - the `disclosure_revision` row `FOR UPDATE` (DEC-29.4 step 1)
  - the fresh actor, read with no lock
  - the project row (DEC-29.4 step 2), `FOR SHARE` for a grant change and `FOR NO KEY UPDATE` for a visibility change
  - for a grant add, then the user or team row `FOR SHARE` (DEC-29.4 step 5).
- Each change calls `bump_disclosure_revision()` once. The `access.changed` payloads:
  - `{kind: "project.grant_added", project_id, user_id}` or `{..., team_id}`
  - `{kind: "project.grant_removed", project_id, user_id}` or `{..., team_id}`
  - `{kind: "project.visibility_changed", project_id}`.
- Each change writes one `admin_audit` row through `write_audit()`. The action is the `kind`. The operator account is `api:<actor ID>`. The target user is the user grantee, or null.
- The audit details hold `project_id` and, for a grant, `grant_id`, `grantee_type` and `grantee_id`. For a visibility change they hold `from_visibility` and `to_visibility`.
- Each change writes one project history entry with the same details, without `project_id`. The audience is the owner and administrators (DEC-62.12).
- The history route shows a grant entry with `grantee_type` and `grantee {id, name}`, with the current name. It shows a visibility entry with `from_visibility` and `to_visibility`.
- New P detail: the history route leaves out `project.owner_changed` until I4-10 adds its writer and its entry schema.

### Live effects (C, AC-27 rules 17 and 18, AC-29 rule 2)

- `_Before.undo()` in `pm.live.affected` gets three branches, chosen by `kind`:
  - `project.grant_added`: the grant was absent. The before-state actor gets it in `hidden_grants`.
  - `project.grant_removed`: the grant was present. The before-state actor gets it in `restored_grants`.
  - `project.visibility_changed`: the project had the other visibility. The actor gets `replaced_visibility`.
- The undo runs newest first. For one grant, the oldest change decides.
- The visibility undo starts from the visibility in the examination snapshot. Each payload swaps the two values. This is exact because an unchanged visibility writes no payload.
- `inboxes_affected()` and `team_boards_affected()` use these branches through `_Before`. A `{kind, project_id}` payload is not a whole-state change, so the branch decides the cards of that project.
- `views_affected()` needs no branch. A grant or visibility change names no field. A task page or a project board stays wholly readable or closes.
- Purge cases:
  - A user who loses the project: each project board, project page and task page subscription of that project gets `subscription.closed`.
  - A team board watcher who loses the cards of the project gets `view.refetch` (AT-107).
  - An inbox with a notification whose readability changes gets `view.refetch`.
- No-purge cases: a watcher who keeps the cards gets nothing. A grant on an organisation-visible project gives no frame.

### Web history guard

- The project history panel of packet 154 shows the entries of the manager history. The new entries reach it at once.
- `EntryText` in `web/src/ProjectHistory.tsx` shows each new action with a short neutral text:
  - `project.grant_added`: "granted access to the team Data" or "the user" and the name
  - `project.grant_removed`: "removed access from" and the same grantee text
  - `project.visibility_changed`: "changed the visibility to" and the label of the new value.
- An empty grantee name shows "a user" or "a team". The text never shows a grantee ID.
- Any other action shows "changed the project." The text reads no field of such an entry.
- No new component and no access screen.

### Migration `0020`

- `GRANT INSERT, DELETE ON project_access_grant` to the runtime role, as `0005` does for `team_membership`.
- `ck_activity_action` adds `project.grant_added`, `project.grant_removed`, `project.visibility_changed` and `project.owner_changed`. It holds every action of `0021` too, the task archive and risk/issue actions included.
- The downgrade revokes the grants. It restores the older check as `NOT VALID`, so no history entry goes.
- `down_revision` is `0021`. Refer to "Assumptions".
- The downgrade restores the check of `0021` as `NOT VALID`, so it keeps the task archive and risk/issue actions.

### Examples

```http
POST /api/v1/projects/019ae4c0-0000-7000-8000-000000000206/grants
Content-Type: application/json

{"team_id": "019ae4c0-0000-7000-8000-000000000102"}
```

The answer is `201` with `{"id": "...", "grantee_type": "team", "grantee": {"id": "...", "name": "Data"}}`.

```http
PUT /api/v1/projects/019ae4c0-0000-7000-8000-000000000201/visibility
If-Match: "1"
Content-Type: application/json

{"visibility": "restricted"}
```

The answer is `200` with `"visibility": "restricted"`, `"revision": 2` and `ETag: "2"`.

## Acceptance criteria

- AC1: Migration `0020` gives the runtime role exactly `SELECT, INSERT, DELETE` on `project_access_grant` and adds the four actions to `ck_activity_action`. It upgrades and downgrades as section "Migration `0020`" states.
- AC2: `POST /grants` adds a user or a team grant with `201`. A suspended or missing user and a missing team get `422 invalid_reference`. A retired team gets `409 team_retired`. A duplicate gets `409 grant_exists`. A refusal changes nothing.
- AC3: `DELETE /grants/{grant_id}` deletes the grant row with `204`. A grant of another project or an unknown ID gets `404`, and nothing changes.
- AC4: `PUT /visibility` with `If-Match` changes the visibility and raises the revision. No `If-Match` gets `428`, a stale one `409`. The current visibility changes nothing.
- AC5: Every route allows the owner with the Contributor role and administrators, in every project state. Another reader gets `403`. A user who cannot read the project gets `404`. A grant to a Portfolio viewer gives read access and no role.
- AC6: Each write runs as an access change with the `Timeouts` of DEC-62.15. It bumps the disclosure revision once and writes the `access.changed` payload, one audit row and one history entry, as section "The access change" states.
- AC7: `GET /grants` and `GET /grant-candidates` serve managers only. Candidates are enabled users or teams that are not retired, 20 for each page, with the ID and the name only.
- AC8: The AT-106 pairs pass through the grant route with controlled pauses. Removal first: the grantee's task edit gets `404`, and nothing commits. Edit first: it stays, and the next edit gets `404`. A RAG change commits in both orders.
- AC9: The watcher closes the subscriptions of a user who loses the project (AT-88). The AT-102 cases pass with the grant route.
- AC10: The undo branches give `view.refetch` to a team board or an inbox with partial loss. This covers AT-107 and the visibility test of spec 147 section d. A view that keeps its data gets nothing.
- AC11: The AT-15 regression case passes. The removal of one of two routes keeps the task readable and writable. The removal of the last route denies the next read and edit.
- AC12: The project history panel shows the grant and visibility entries with a neutral text and no grantee ID. An unknown action shows a neutral text and does not fail.

## Security considerations

- Auth/authz impact:
  - Five new routes. Every check runs on the project row that the fresh actor reads, inside the transaction (AC-28).
  - An unreadable project gives the same `404` as a missing project. A non-manager gets `403` before any grantee check, so a denied user learns nothing about grantees.
  - A grant changes no role (AC-01). The tests check the role and the task denial of a granted Portfolio viewer.
- Access effects:
  - Each write bumps the disclosure revision, so the watcher re-checks every subscription (AC-25 rule 20).
  - The undo branches find the partial views. The log lists the tests that fail without the branches, with the pytest summary lines.
- Data exposure or privacy impact:
  - The grant list and the candidates are manager values (AC-12, AC-29 rule 1). Viewers and non-owner Contributors get `403`.
  - Candidates hold the ID and the name only. No email, role or team list.
  - `409 team_retired` tells a manager that an ID is a retired team. It gives no name. Candidate pages leave retired teams out.
  - The `access.changed` payload and the audit hold IDs and visibility values only. The live frames carry no payload key.
- Input handling or injection risk: the bodies are strict schemas. The candidate text is `StorableText` with 200 characters at most, and `autoescape` escapes the `LIKE` wildcards. SQLAlchemy binds every value.
- Denial of service: candidate pages hold 20 items. The access-change `Timeouts` bound the hold of the global lock, and a blocked write gets a retryable `503`.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers: the migration widens the runtime role to `INSERT, DELETE` on `project_access_grant`. No `UPDATE`.

## Edge cases

- A grant to a team with a suspended member: the member reads nothing, because suspension comes before every route.
- A grant added and removed in one examination: the before-state has no grant. No view changes.
- Two visibility changes in one examination: the before-state is the snapshot value.
- A grant on an organisation-visible project: stored, with no frame. It takes effect after a change to restricted.
- The removal of a grant whose team is retired: the before-state grant still opens nothing (DEC-32.1).
- An archived project: the grant and visibility routes work. The RAG route still refuses (DEC-27).

## Test guidance

- AC1 -> `api/tests/test_project_grants_migration.py`, `test_access_migration.py::test_runtime_role_access_privileges`, `test_database.py::test_alembic_upgrade_and_downgrade`
- AC2 -> `test_project_grants_api.py`: `test_at14_24_user_grant_added`, `test_at14_team_grant_added`, `test_add_refusals`, `test_add_body_refused`, `test_add_both_grantees_refused`, `test_add_unknown_key_refused`
- AC3 -> `test_project_grants_api.py`: `test_at24_grant_removed`, `test_remove_other_grant_not_found`
- AC4 -> `test_project_grants_api.py`: `test_visibility_changed`, `test_visibility_revision_rules`, `test_visibility_value_refused`
- AC5 -> `test_project_grants_api.py`: `test_non_manager_forbidden`, `test_non_manager_forbidden_before_grantee_checks`, `test_at38_56_57_viewer_cannot_remove_own_grant`, `test_unreadable_not_found`, `test_archived_project_accepts_access_changes`, `test_at14_viewer_grant_confers_no_role`
- AC6 -> `test_project_grants_api.py`: `test_access_change_mode`, `test_history_entries`, and the payload and audit checks of the AC2 to AC4 tests
- AC7 -> `test_project_grants_api.py`: `test_candidates`, `test_candidate_pages`, `test_candidate_text_limit`. The inventory tests of the new reads
- AC8 -> `test_project_grants_access.py`: `test_at106_route_removal_first_rejects_grantee_edit`, `test_at106_route_edit_first_stays`, `test_at106_route_removal_against_rag`. `test_gap_access_api.py::test_at106_7_12_grant_removal_rejects_grantee_edit` as a regression
- AC9 -> `test_project_grants_access.py`: `test_at88_102_removal_closes`, `test_purge_paths_close_every_lost_view`, `api/tests/test_project_grants_handoff.py`
- AC10 -> `test_project_grants_access.py`: `test_at107_removal_refetches_team_board`, `test_visibility_restricted_refetches_team_board`, `test_grant_on_organisation_project_no_refetch`, `test_removal_refetches_inbox_only_when_affected`, `test_grant_added_refetches_inbox`, `test_mixed_restrict_then_removal_refetches_once`, the four `test_undo_*` tests
- AC11 -> `test_project_grants_access.py::test_at15_route_removes_one_of_two_routes`
- AC12 -> `web/src/ProjectHistory.test.tsx`
- Written updates (packet 155) -> `test_project_grants_access.py`: `test_updates_follow_grant_removal`, `test_at45_2_grant_change_keeps_update_time`, `test_undo_ignores_update_payloads`

## Decision log

- 2026-12-30: Migration number `0020`, as spec 147 section i. The first round put it on `0017`, because `0018` and `0019` were on parallel branches.
- 2026-12-30 (round 2): packet 155 merged with `0018`. The merge of main re-points `0020` to `0018`. `0018` adds no action, so the action lists stay.
- 2026-12-31 (round 4): packet 157 merged with `0019`, which adds two task actions. The merge of main re-points `0020` to `0019`. The old action list of `0020` gets the two task actions.
- 2026-12-31 (round 5): packet 159 merged with `0021` on `0019`, which adds five `risk_issue.*` actions. The merge of main re-points `0020` to `0021`. The old action list of `0020` gets the five risk/issue actions.
- 2026-12-30: P detail: the undo branches dispatch on `kind`, not on the payload keys. A team grant payload has the keys of no earlier branch, but the `kind` is the clear signal.
- 2026-12-30: P detail: the visibility undo swaps the two values from the snapshot value. Spec 147 gives the payload `project_id` only. So the route writes no payload for an unchanged visibility.
- 2026-12-30: P detail: a visibility change writes `project.changed {change: detail}`. `ProjectView` shows the visibility, so open project pages read the new value.
- 2026-12-30: P detail: a grant change writes no `project.changed`. A viewer then gets no event for a manager-only change (AC-27 rule 9). Other manager tabs refresh with I4-11.
- 2026-12-30: P detail: a missing team gets `422 invalid_reference`, as a missing user does. Spec 147 names only the user case.
- 2026-12-30: P detail: the grant add locks the project row `FOR SHARE`, because the grant changes no project column. The visibility change locks it `FOR NO KEY UPDATE`.
