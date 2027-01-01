# Add owner transfer and the access screen

**Spec file:** `docs/specs/165-owner-access.md`  
**Spec slug:** owner-access  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-31

## Problem statement

- The owner and administrators must transfer the ownership of a project (AC-12, D-02, AT-19). Main has no route for it. Packet 120 sets the AT-106 owner transfer with SQL.
- The grant and visibility routes of packet 158 have no screen. The owner and administrators must manage access on the project page (AC-12, AC-03).
- The administrator list of projects with an inactive owner (ON-02) offers no transfer action.
- This packet holds build packets I4-10 and I4-11 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design. The build plan pairs I4-10 and I4-11 in one PR.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-12 | C | 03-access-control | The owner or an administrator transfers the ownership and manages grants and visibility on the project page |
| D-02 (owner transfer) | C (DEC-62.3) | 03-access-control | The new owner is an active Contributor/administrator. The former owner keeps only the access of other routes |
| AT-19 | C (DEC-62.3) | 03-access-control | The transfer route and the transfer screen |
| AT-39 (ownership transfer part) | C (DEC-62.3) | 03-access-control | Grants confer no role. The role of the former owner stays |
| AT-39 (historical references) | P | 03-access-control | Updates and history entries keep the former owner as their author |
| AC-04 | C / P | 03-access-control | Suspension and role come before ownership. A role-ineligible owner has no owner power |
| AC-10 note 6, AT-103 | C | 03-access-control | The RAG history follows the current owner at each request |
| AC-25 rule 20 | C | 03-access-control | An owner transfer bumps the disclosure revision in its own transaction |
| AC-27 rules 17 and 18 | C | 03-access-control | The watcher closes the project page of a former owner who lost the project |
| AC-28 rules 1, 5 and 8 | C | 03-access-control | The transfer and an owner-only write are ordered. The AT-106 pairs pass through the route |
| AC-29 rules 1 and 2 | C | 03-access-control | A project page that loses the manager values gets `view.refetch` |
| ON-02 | C (DEC-52.9) | 01-work-management | The "Transfer owner" action of the administrator list |
| LIF-03 | C | 01-work-management | The transfer works in every project state |
| OPS-03, DEC-28.5 | C | 04, 07 | The transfer writes an audit row for the off-host security log |
| DEC-29.4 | C | 07-decision-register | The lock order of the transfer |
| DEC-47.2, DEC-50.6 | C | 07-decision-register | The AT-106 owner-only RAG pairs |
| DEC-52.9 | C | 07-decision-register | Owner transfer in Increment 4 |
| DEC-62.3 | C | 07-decision-register | Decision 3 option A: no grant for the former owner |
| DEC-62.12 | C | 07-decision-register | The project history holds the owner change |
| DEC-62.15 | C | 07-decision-register | `Timeouts(lock="2s", statement="10s")` for the transfer |
| DEC-62.18 | C | 07-decision-register | Builds I4-10 and I4-11 as spec 147 designs them |

## Scope

In scope:

- `PUT /api/v1/projects/{project_id}/owner` with `If-Match` and `user_id` (I4-10).
- `GET /api/v1/projects/{project_id}/owner-candidates` for the owner picker (new P detail).
- The `access.changed` payload of the transfer, the keys `from_user_id` and `to_user_id`, and the `_Before.undo()` branch.
- The project page check of the access watcher on a role change and on an owner transfer.
- The audit row, the `project.owner_changed` history entry and its entry schema.
- The access section of the project page and the ON-02 list action (I4-11).

Out of scope / non-goals:

- The project archive (I4-12b), the archive views (I4-13), custom fields and the team board refetch race (packet 164).
- Any migration. Migration `0020` of packet 158 already allows `project.owner_changed` in `ck_activity_action`.
- Any new dependency.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the acceptance catalogues. Refer to "Follow-ups".

## Assumptions

- Main is at `2fa5515`, with packet 158 merged. Migrations end at `0020`.
- `ck_activity_action` of `0020` holds `project.owner_changed`. `api/tests/test_project_grants_migration.py` checks it.
- The fixture of `pm.operator.access_fixture` gives the owner a Platform membership. Research pipeline has a Platform team grant.

## Proposed behavior / API

### Public interface

- `api/src/pm/modules/projects/owner.py` (new): `transfer_owner()`.
- `api/src/pm/modules/projects/grant_reads.py`: `owner_candidates()` and the shared page helper `_page()`.
- `api/src/pm/modules/projects/router.py`: the two routes.
- `api/src/pm/modules/projects/schemas.py`: `OwnerChange`, `OwnerCandidatePage` and `OwnerChangedEntry`.
- `api/src/pm/modules/projects/history.py`: the owner entry. Every `project.*` action of the enum is readable.
- `api/src/pm/common/problems.py`: `422 owner_unchanged` and `OWNER_RESPONSES`.
- `api/src/pm/live/outbox.py`: `from_user_id` and `to_user_id` in `PAYLOAD_KEYS[EventType.ACCESS_CHANGED]`.
- `api/src/pm/live/affected.py`: the `project.owner_changed` branch of `_Before.undo()`.
- `api/src/pm/live/project_affected.py` (new): `project_pages_affected()`.
- `api/src/pm/live/access.py`: the project page rule `_project_refetches()`.
- Web: `ProjectAccess.tsx`, `ProjectOwnerTransfer.tsx`, `AccessCandidates.tsx`, `AccessConfirm.tsx`, `accessApi.ts` and `accessWrite.ts` (new). `ProjectOverview.tsx`, `ProjectHistory.tsx`, `AdminInactiveOwners.tsx`, `AdminUsers.tsx`, `projectsApi.ts` and `api.ts` change.

### Owner transfer (C, AC-12, D-02, AT-19, DEC-62.3)

- The route uses `project.manage_access`. It allows an administrator, or the owner with the Contributor role, in every project state (LIF-03).
- A user who cannot read the project gets `404`. Another reader gets `403`, before any check of the target.
- The body holds `user_id` only. Another key gets `422`.
- No `If-Match` gets `428`. A stale one gets `409 revision_conflict` with the current project. The revision check comes before the target checks.
- The current owner as the target gets `422 owner_unchanged`. Nothing changes, and no revision is bumped. This applies also to a role-ineligible owner.
- A missing, suspended or Portfolio viewer target gets `422 invalid_reference`. Nothing changes.
- A transfer sets `owner_id`, raises `project.revision` by 1 and adds no grant for the former owner (Decision 3 A).
- New P detail: the answer is `204` with the new revision in `ETag`. After the transfer the former owner reads no manager view, and possibly not the project. The client reads the project again.

### The access change (C, AC-25 rule 20, AC-28, DEC-29.4, DEC-62.15)

- The transfer runs in `run_protected_write()` with `access_change=True` and `Timeouts(lock="2s", statement="10s")`.
- Lock order, in this sequence:
  - the `disclosure_revision` row `FOR UPDATE`
  - the fresh actor, read with no lock
  - the project row `FOR NO KEY UPDATE` (DEC-29.4 step 2)
  - the target user row `FOR SHARE` (DEC-29.4 step 5), so a suspension or a role change is ordered with the transfer.
- The transfer calls `bump_disclosure_revision()` once with `{kind: "project.owner_changed", project_id, from_user_id, to_user_id}`.
- It writes one `admin_audit` row: action `project.owner_changed`, operator `api:<actor ID>`, target user the new owner, details `project_id`, `from_user_id` and `to_user_id`.
- It writes one `project.owner_changed` history entry with `from_user_id` and `to_user_id`. The audience is the owner and administrators (DEC-62.12).
- It writes `project.changed {change: detail}` with the changed key `owner`, so open project pages read the new owner (spec 147 section h).
- The history route shows the entry with `from_owner {id, name}` and `to_owner {id, name}`, with the current names.

### Owner candidates (new P detail)

- `GET /owner-candidates?q=&cursor=` pages 20 enabled Contributors and administrators by name and ID, without the current owner.
- Each candidate holds `id` and `name` only. The page holds `items` and `next_cursor`. No total.
- The rules of the grant candidates apply: managers only, `404` and `403` as above, `q` at most 200 characters with `%`, `_` and `/` escaped.
- A cursor of another project, or of the grant candidates, gets `400 invalid_cursor`.
- Reason: spec 147 asks for "a picker of active Contributors/administrators". The grant candidates hold Portfolio viewers too.

### Live effects (C, AC-27 rules 17 and 18, AC-29 rules 1 and 2)

- `_Before.undo()` gets one branch, chosen by `kind`: `project.owner_changed` sets the owner of the project before the change to `from_user_id`. The undo runs newest first, so the oldest transfer of one project decides. The before-state actor gets `replaced_owners`.
- `inboxes_affected()` and `team_boards_affected()` use the branch through `_Before`. A former owner who loses the cards of a restricted project on a team board gets `view.refetch`.
- New: the access watcher re-checks each project page that stays readable (`_project_refetches()`). The page gets `view.refetch` when the manager status of its user differs before and after the changes.
- The manager status is `is_manager()`: an administrator, or the owner with the Contributor role.
- Two changes alter it: a role change of the user (`from_role`) and an owner transfer of the project. A change that names no ID affects every project page. Other changes affect no project page.
- Examples:
  - an owner downgraded to Portfolio viewer: every open tab of the project page gets `view.refetch`
  - a former owner who keeps the read through a grant: `view.refetch`
  - a former owner who loses the read: `subscription.closed`
  - a new owner: `view.refetch`, because the page gains the manager values.
- New P detail: a page that gains the manager values also gets `view.refetch`. Spec 147 says that the check "compares the manager view before and after". The refetch then shows the access section to the new owner.

### Access section (I4-11, C AC-12, AC-03)

- The project page shows the section "Access" only with the manager view. Viewers and other Contributors see no access control.
- Visibility: the current value and one button to change it. The confirmation of a change to restricted names the owner, the administrators and the grants that keep access. It says that every other user loses access. It shows no count.
- Grants: the list with the grantee kind and name. Each row has "Remove" with a confirmation. A kind choice (user or team) and a candidate search add a grant. On an organisation project the section says that grants take effect when the project is restricted.
- Owner: the current owner and "Transfer owner". The dialog searches the owner candidates. The confirm button acts only after a choice.
- The transfer confirmation names the new owner. On a restricted project it says that the previous owner loses access unless another grant or route applies. It says that the transfer adds no grant.
- Refusals keep the open dialog and name the cause:
  - `409 revision_conflict`: the project changed, and the page reads it again
  - `409 grant_exists` and `409 team_retired`
  - `422 invalid_reference` and `422 owner_unchanged`
  - `403` and `404`: the user cannot manage the access, and the page reads the project again
  - retryable `503`: the server was busy, and nothing changed.
- Live: a save, a `project.changed` frame and a `view.refetch` make the page read the project again. The section shows the values of that read. `view.refetch` and `subscription.closed` purge the page, which closes the section and every open dialog.
- New P detail: a grant change writes no `project.changed` (packet 158). So another open manager tab shows a new grant after its next read, for example after Refresh or another `detail` change.
- The ON-02 list of projects with an inactive owner gets an "Action" column. Its link "Transfer owner" opens `/projects/{project_id}/overview#project-access`. The project page moves the focus to the access section.
- The project history shows the owner entry: "transferred the ownership from" the former owner "to" the new owner. An empty name shows "a user".

### Examples

```http
PUT /api/v1/projects/019ae4c0-0000-7000-8000-000000000201/owner
If-Match: "1"
Content-Type: application/json

{"user_id": "019ae4c0-0000-7000-8000-000000000003"}
```

The answer is `204` with `ETag: "2"`.

## Acceptance criteria

- AC1: `PUT /owner` with `If-Match` sets the owner to an enabled Contributor or administrator with `204` and the new `ETag`. It adds no grant for the former owner.
- AC2: A missing, suspended or Portfolio viewer target gets `422 invalid_reference`. The current owner gets `422 owner_unchanged`. No `If-Match` gets `428`, a stale one `409`. A refusal changes nothing.
- AC3: The route allows the owner with the Contributor role and administrators, in every project state. Another reader gets `403`, also a role-ineligible owner. A user who cannot read the project gets `404`.
- AC4: The transfer runs as an access change with the `Timeouts` of DEC-62.15 and the lock order of DEC-29.4. It bumps the disclosure revision once and writes the `access.changed` payload, one audit row, one history entry and `project.changed {detail}`.
- AC5: After a transfer the new owner has the owner powers and reads the RAG history. The former owner gets `403` on owner-only writes and on the history, and keeps only the read of other routes (AT-19, AT-103).
- AC6: The AT-106 pairs pass through the transfer route with controlled pauses. Transfer first: the former owner's RAG change gets `403`, and nothing of it commits. RAG change first: it stays, and the next one is denied.
- AC7: `GET /owner-candidates` serves managers only. It pages 20 enabled Contributors and administrators without the current owner, with the ID and the name only.
- AC8: `_Before.undo()` undoes an owner transfer. A team board or an inbox of a former owner with partial loss gets `view.refetch`.
- AC9: A project page that stays readable gets `view.refetch` when a role change or a transfer changes the manager status of its user. An owner with the page open in two tabs who is downgraded to Portfolio viewer gets it in both tabs. A grant removal gives the owner's page nothing.
- AC10: The project page shows the access section to the owner and administrators only. Viewers and other Contributors see no access control.
- AC11: The section adds and removes user and team grants, and changes the visibility with a confirmation that names the grants that keep access.
- AC12: The section transfers the ownership with a confirmation that states the loss of access of the previous owner on a restricted project. Conflict, `422` and retryable `503` answers keep the dialog with their message.
- AC13: The section reads the project again on `project.changed` and `view.refetch`, and closes on an access loss. The ON-02 list action "Transfer owner" opens the access section of the project.
- AC14: The project history shows the owner entry with both names and no ID.

## Security considerations

- Auth/authz impact:
  - Two new routes. Every check runs on the project row that the fresh actor reads inside the transaction (AC-28).
  - An unreadable project gives the same `404` as a missing project. A non-manager gets `403` before any target check, so a denied user learns nothing about the target.
  - The target check reads the role and the suspension of the target under `FOR SHARE`. A Portfolio viewer can never become the owner, so ownership never gives owner powers to a role without them (AC-04).
  - The transfer adds no grant (DEC-62.3). A former owner without another route loses the project at once.
- Access effects:
  - The transfer bumps the disclosure revision, so the watcher re-checks every subscription (AC-25 rule 20).
  - The project page rule finds the pages that lose the RAG history and the grant list (AC-29 rules 1 and 2). The log lists the tests that fail without it.
- Data exposure or privacy impact:
  - Owner candidates hold the ID and the name only. No email, role or team list. Only managers read them.
  - The `access.changed` payload and the audit hold IDs only. The live frames carry no payload key.
  - The web section shows grantee names only, never an ID.
- Input handling or injection risk: the body is a strict schema with one UUID. The candidate text is `StorableText` with 200 characters at most, and `autoescape` escapes the `LIKE` wildcards. SQLAlchemy binds every value.
- Denial of service: candidate pages hold 20 items. The access-change `Timeouts` bound the hold of the global lock, and a blocked transfer gets a retryable `503`.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers: the ON-02 list gets one navigation link for each row. The link sends no request. The transfer needs the confirmation on the project page.

## Edge cases

- A restricted project whose former owner has no other route: the former owner's project page closes, and the next read is `404`.
- A former owner with a team grant or a user grant keeps the read. The page refetches without the manager values.
- An administrator transfers a project whose owner is suspended or a Portfolio viewer: the project leaves the ON-02 list.
- Two transfers of one project in one examination: the before-state owner is the oldest `from_user_id`.
- A transfer and a role change of the same user in one examination: both undo, and the manager status before uses both.
- An archived project: the transfer works (LIF-03). The RAG route still refuses (DEC-27).

## Test guidance

- AC1 -> `api/tests/test_project_owner_api.py::test_at19_1_8_18_19_owner_transfer`, `test_at19_6_restricted_former_owner_loses_access`
- AC2 -> `test_project_owner_api.py`: `test_at19_10_13_target_refusals`, `test_at19_16_17_owner_unchanged`, `test_owner_unchanged_for_ineligible_owner`, `test_owner_revision_rules`, `test_owner_body_refused`
- AC3 -> `test_project_owner_api.py`: `test_at19_9_admin_transfers_inactive_owner`, `test_at19_14_15_38_44_45_owner_non_manager_forbidden`, `test_owner_unreadable_not_found`, `test_archived_project_accepts_transfer`
- AC4 -> `test_project_owner_api.py`: `test_owner_access_change_mode`, `test_at19_1_8_18_19_owner_transfer`. The write inventory
- AC5 -> `test_project_owner_api.py::test_at103_13_15_rag_history_follows_owner`. `api/tests/test_project_owner_catalogue.py`
- AC6 -> `api/tests/test_project_owner_access.py`: `test_at106_45_46_route_transfer_first_rejects_rag`, `test_at106_47_48_route_rag_first_stays`
- AC7 -> `test_project_owner_api.py`: `test_owner_candidates`, `test_owner_candidate_pages`. The read inventories
- AC8 -> `test_project_owner_access.py`: `test_undo_owner_branch`, `test_undo_owner_branch_in_selectors`, `test_transfer_refetches_former_owner_team_board`
- AC9 -> `test_project_owner_access.py`: `test_project_pages_affected_cases`, `test_at107_36_38_downgrade_refetches_both_project_tabs`, `test_transfer_refetches_former_and_new_owner`, `test_at88_17_transfer_closes_former_owner_page`, `test_grant_removal_no_owner_refetch`
- AC10 to AC13 -> `web/src/ProjectAccess.test.tsx`, `web/src/AdminRetireTeam.test.tsx`, `e2e/tests/project-access.spec.ts`
- AC14 -> `web/src/ProjectHistory.test.tsx`

## Decision log

- 2026-12-31: P detail: the transfer answers `204` with `ETag`. A manager view for the former owner does not exist after the transfer.
- 2026-12-31: P detail: a new route `GET /owner-candidates`. The grant candidates hold Portfolio viewers, and the picker must offer valid targets only.
- 2026-12-31: P detail: the revision check comes before `owner_unchanged` and the target checks, as for the visibility change.
- 2026-12-31: P detail: `owner_unchanged` wins over `invalid_reference` for a role-ineligible owner. The answer names the real cause.
- 2026-12-31: P detail: the transfer writes `project.changed {detail}` with the key `owner`, as spec 147 section h lists `owner` under `detail`.
- 2026-12-31: P detail: a project page that gains the manager values also gets `view.refetch`. Spec 147 compares the manager view before and after.
- 2026-12-31: P detail: grant changes stay without a live event to other manager tabs (packet 158). Such an event reaches viewers too (AC-27 rule 9).
- 2026-12-31: P detail: the ON-02 action is a link with the address fragment `#project-access`. The project page moves the focus to the section.
