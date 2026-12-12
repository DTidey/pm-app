# Change the project link of a task

**Spec file:** `docs/specs/043-project-link.md`  
**Spec slug:** project-link  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-11

## Problem statement
- AC-15 (C) defines the project-link change of a task. No route on `main` changes the project link. Packet 019 refused a `project_id` field (DEC-42.2).
- DEC-42.2 (C): "A separate packet builds the project-link change, with AT-17 and AT-18."
- DEC-47.1 (C): the project-link packet comes before Increment 2 acceptance. "The R-008 gate stays: 'Increment 2 feature acceptance. AT-105 must pass' (DEC-37.8)."
- DEC-47.18 (C) lists what this packet closes:
  - AC-15 (DEC-42.2), AT-17, AT-18 and AT-105 (the R-008 gate)
  - the AT-106 project-link scenario (DEC-47.2)
  - the project-link change part of AT-95 bullet 6
  - the AT-98 project-link move.
- Expected outcome:
  - An actor with the AC-15 authority moves a task to another project, to no project (operational work) or from operational work to a project.
  - The task keeps its ID, display ID, assignments and history. Access and board inclusion follow the destination.
  - The task detail screen shows the control only to an actor with the authority. It shows the destination audience before the move saves.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-15 | C | 03-access-control.md | All three directions. "Ordinary task edit permission is insufficient. This applies to every write path." The link route and the general update use one code path |
| Section 2.1 | C (DEC-37.8, DEC-01, DEC-04) | 03-access-control.md | The read-the-task rule, the AC-17 rule for an operational source, the missing-task answer for every denial, the preview of what becomes visible |
| AC-17 | C (DEC-01) | 03-access-control.md | "A project-link change still needs AC-15 and destination eligibility." An operational source needs membership of the team. A detachment needs membership of the team |
| AC-08 | C | 03-access-control.md | "The project-link exception in AC-15 overrides ordinary task editing." The general update applies AC-15 when it changes the link |
| AC-18, AC-04 | C (DEC-01) | 03-access-control.md | Retained assignees get no access to a restricted destination. The read selectors do not change |
| AC-25 rule 20 | C (DEC-31.4, DEC-37.3) | 03-access-control.md, section 2.4 | A project-link change increments the disclosure revision in its transaction |
| AC-28 rules 1 to 5 and rule 8 | C (DEC-37.3) | 03-access-control.md, section 2.8 | The link is ordered against a concurrent access change and a concurrent owner change |
| "Change task project link" | C / P | 01-work-management.md, section 6.4 | C parts: destination or no project, and the expected revision. Also the rule inside general updates, and the ID and history kept. Also access and board inclusion recomputed, the detachment team rule and the preview statements. The P revalidation at save is not built (Follow-ups) |
| KX-04 | C (DEC-23) | 01-work-management.md | "A task that leaves a board and later returns goes to the bottom of its column on that board." |
| KX-07 | C | 01-work-management.md | "Only display project-link controls to an actor who can perform that operation. The server enforces the same rule." Pending, saved, denied and conflict states |
| LIF-03 | C (DEC-37.3) | 01-work-management.md | "Change project link into or out of the project": Open only. An archived task: denied |
| TK-03.P, section 5.1 | C (DEC-10, DEC-04) | 01-work-management.md | The move keeps the stored assignments. New assignments use the current eligibility of the destination |
| ACT-01 | C | 01-work-management.md | One activity entry with the old and new project IDs. Labels are resolved at read time and redacted |
| CF-17, AC-25 rule 23 | C (DEC-28.1, DEC-37.3) | 01-work-management.md, 03-access-control.md | The preview states the removal. No custom field exists yet, so the move removes nothing |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | One lock order, `disclosure_revision` `FOR UPDATE` first, no lock upgrade |
| DEC-37.9 | C | 07-decision-register.md | The write uses `run_protected_write()`. The write inventory lists the new route |
| DEC-26 | C | 07-decision-register.md | The display ID does not change |
| DEC-47.1, DEC-47.2, DEC-47.18, DEC-42.2 | C | 07-decision-register.md | The scope of this packet |
| Spec 025 section c, ARCHITECTURE.md 6.3 | P | `docs/specs/025-live-updates-design.md` | The events of the write, with the existing event types and payload keys |

AT mapping:
- AT-17 (C): every case.
- AT-18 (C): identity, history and assignments persist, destination visibility applies, and the general update runs the same check. There are no comments yet (Increment 3).
- AT-105 (C): both cases, as written, except the comments. The preview and the preservation of comments wait for Increment 3, which delivers comments. The preview states that comments become visible.
- AT-106 (C, AC-28): the project-link scenario (DEC-47.2). Refer to "AT-106 project-link scenario" and "Risks and open items".
- AT-95 bullet 6 (C): the project-link change part.
- AT-98 (C): the display ID stays after a project-link move.
- AT-101 (C): not in this packet. A later validation packet runs its project-link case (DEC-45 PM-14 A).

## Scope
In scope:
- `POST /api/v1/tasks/{task_id}/project-link` (the link endpoint).
- `PATCH /api/v1/tasks/{task_id}` accepts `project_id` and runs the same code path.
- `GET /api/v1/tasks/{task_id}/project-link-options`: the destinations that the actor can choose, with the audience of each.
- The policy action `task.link_project`.
- The new activity action `task.project_changed`, its read entry and migration revision `0009`.
- The web control on the task detail screen.
- Tests, the test plan, `CHANGELOG.md`, `log/changelog-2026-12-11.md` and the PR draft.

Out of scope / non-goals:
- The AT-101 project-link case (DEC-45 PM-14 A). Bulk team changes (Increment 3). The RAG change (Increment 4).
- Live delivery of the events to clients (packets 028 and 029). No change to `api/src/pm/live/` or to the event types.
- The P revalidation of the preview at save (01-work-management, "Change task project link", P part).
- The P flag on ineligible retained assignees (01-work-management, section 5.1, P part).
- Grant removal and owner transfer routes (Increment 4). The AT-106 tests simulate them.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs and `.github/`. Refer to "Follow-ups".
- New dependencies.

## Assumptions
- The responsible team does not change in a project-link change (01-work-management, P: "The task keeps its responsible team"). A request that changes both the project link and the team gets `422`.
- "A denied request gets the same response as for a missing task" (section 2.1, DEC-37.8) applies to every denial of a project-link request. Refer to "Decision log".
- Comments and custom fields do not exist yet. The preview states that comments become visible, as 01-work-management requires. The CF-17 statement shows for a project source.
- Portfolio viewers read no task (AC-02). So the destination audience names Contributors and service administrators only.

## Proposed behavior / API
### Public interface
- `POST /api/v1/tasks/{task_id}/project-link`:
  - Body: `{"project_id": "<uuid>"}`, or `{"project_id": null}` for operational work. The field is required. Other fields get `422`.
  - Header: `If-Match: "<detail revision>"`. A missing or malformed header gets `428 if_match_required`.
  - Answer: `200` with the task detail and `ETag`. The same answers as the general update otherwise.
- `PATCH /api/v1/tasks/{task_id}`:
  - The body can hold `project_id` (a UUID or `null`) with `title` and `description`.
  - A body with `project_id` and `team_id` gets `422`.
  - The link endpoint calls the same service function with a body that holds only `project_id`. So both paths run the same checks.
- `GET /api/v1/tasks/{task_id}/project-link-options`:
  - Answer: `200` with `{"team", "detach", "destinations", "total"}`.
  - `team`: the team whose Contributor members read operational work. It is `null` for a retired team, because its membership gives no access (DEC-32.1).
  - `detach`: true when the actor can move the task to operational work.
  - `destinations`: each project that the actor can move the task into, in name order, at most 200. Each item has `project`, `visibility`, `owner`, `people` and `teams`.
  - `owner`: `null` when the owner reads no task, that is a suspended owner or an owner without the Contributor or administrator role.
  - `people`: the enabled Contributors and administrators with a named grant. `teams`: the granted teams that are not retired.
  - Round 2: the route derives these readers inside its read snapshot with the rule of the read policy (`task_reader()` in `policy/selectors.py`).
  - `total`: the number of destinations before the limit.
  - A task that the actor cannot read gets `404`. An actor with no authority gets `200`, `detach: false` and no destinations.
  - The route reads its actor in its snapshot (`actor_snapshot()`, packet 039).
- `api/src/pm/policy/actions.py`: `Action.TASK_LINK_PROJECT = "task.link_project"`, with `ProjectLinkRecord(task, source, destination)`.
- `api/src/pm/modules/tasks/link.py`: the write helpers of the link.
- `api/src/pm/modules/tasks/link_options.py`: the options read.
- `api/src/pm/modules/tasks/edit.py`: `update_task()` detects a link change and restarts as an access change.
- `api/src/pm/modules/activity/`: the action `task.project_changed` and its entry `{from_project, to_project}`.

### Authority (`task.link_project`)
Every rule must pass. Otherwise the answer is `404`, the same as for a missing task. Round 2: this also applies to a request that names the current project, for example on an archived task. A text-only update keeps its packet 019 answer, `403`.
1. The actor reads the task now (`visible_tasks()`, section 2.1). A Portfolio viewer reads no task.
2. The actor is an enabled Contributor or administrator, and the task is not archived (LIF-03).
3. A project source: the actor manages it (the owner with the Contributor role, or an administrator). The source is Open: not archived, and Planned, Active or On Hold (LIF-03).
4. A project destination: the actor manages it, and it is Open (LIF-03). A destination that the actor cannot see is a missing destination.
5. An operational source or an operational destination: the actor is a member of the responsible team, or an administrator (AC-17). A retired team gives no membership (DEC-32.1).
6. The general update rule (`task.update`) also passes.

The three AC-15 directions follow from these rules:

| Direction | Rules |
|---|---|
| Operational to project P | 1, 2, 4 (owner of P), 5 (member of the team) |
| Project A to operational | 1, 2, 3 (owner of A), 5 (member of the team) |
| Project A to project B | 1, 2, 3 (owner of A), 4 (owner of B) |

A body with the current project changes nothing. It runs as a general update with no link change.

### Lock order (DEC-29.4)
A body with another project uses two transactions, as the team change of packet 036 does:
1. The shared attempt: `disclosure_revision` `FOR SHARE`, the fresh actor and the first read of the task. The read shows another project, so the attempt rolls back. It writes nothing.
2. The restart: `disclosure_revision` `FOR UPDATE` as the first lock. There is no lock upgrade.
3. The fresh actor (no lock), then the first read of the task again (no lock).
4. The source and the destination project rows `FOR SHARE`, in ID order (step 2).
5. A project destination: the four column locks of its project board, in key order (step 3).
6. The task row `FOR NO KEY UPDATE` (step 4).
7. The checks, then `If-Match`. Then the task update, the activity entries, the increment of the disclosure revision and the outbox lock (step 6).

The write takes no new kind of lock. It uses `lock_projects()`, `lock_columns()` and `_lock_task()`.

### Effects
- `project_id` changes. `id`, `display_number`, `team_id`, the assignments and the activity stay.
- `project_board_rank`: the bottom of the current column on the destination board (KX-04), or `NULL` for operational work. `team_board_rank` stays: the task stays on its team board.
- `scope_revision` and `detail_revision` increment by one. `updated_at` and `updated_by` change.
- One activity entry `task.project_changed` with `{"from_project_id", "to_project_id"}`. A `null` value is operational work. The read resolves the labels with `visible_projects()`. A project that the reader cannot read now is redacted (ACT-01).
- `bump_disclosure_revision()` increments the revision in the same transaction (AC-25 rule 20).
- Read access follows the destination at once, through the existing selectors (AC-04, AC-17, AC-18).
- New assignments use `eligible_assignees()` of the destination (TK-03.P).

### Events (spec 025 section c, ARCHITECTURE.md 6.3)
In this order, after the detail events of a text change in the same body:
1. A project source: `task.left_board` with the source `project_id` and `boards: ["project"]`.
2. `column.changed` with `change: "scope"`, the destination `project_id` and the boards of the task after the move.
3. `task.changed` with `change: "scope"` and `fields: ["project_id"]`.
4. `access.changed` with `kind: "task.project_changed"`, `task_id`, the destination `project_id` and `team_id`. `bump_disclosure_revision()` adds it and sends `NOTIFY disclosure_changed`.

The payload keys of `access.changed` have no source project key. `task.left_board` carries the source project. Refer to "Follow-ups".

### Web (KX-07)
- The task detail screen asks for the options after each load of the task, also a focus reload with unchanged task details. Ownership, memberships and grants can change the options, and the task fields do not show them.
- Each options answer belongs to the load that asked for it. The screen discards an older answer.
- The task page shows the answer of a refused move. It stays visible when the refreshed options hide the form.
- Round 3: the preview and "Move task" use only options of the current task load. While newer options load, the form keeps the list, disables the confirmation and says "The choices are being refreshed."
- "Back to board" returns to the board that opened the task, with its filters, also after a move or a detachment (packet 024).
- Round 3: the history entry of the task page keeps that board, so a remount after Back and Forward still finds it.
- The "Change project" button shows only when `detach` is true or a destination exists.
- The form lists the destinations. "Operational (no project)" shows when `detach` is true.
- Before the user confirms, the form shows:
  - the destination audience
  - "The task description, comments and activity become visible to this audience."
  - for a project source: "The move removes the task's values in the custom fields of <source>."
  - the description that becomes visible.
- Pending, saved, denied and conflict states use the task page rules of packet 019.

### Inputs / outputs
- Inputs: the task ID, the destination (`project_id` or `null`) and the expected detail revision.
- Outputs: the task detail. The ETag is the new detail revision.
- Error handling:
  - `404 not_found`: every denial and a missing or invisible destination.
  - `409 revision_conflict` with the current detail: a stale `If-Match`, for an actor who passed every check.
  - `422`: a body error, also `project_id` with `team_id`.
  - `428 if_match_required`: no valid `If-Match`.
  - `503 write_conflict_retry`: the retry limit of `run_protected_write()`.

### Examples
```text
POST /api/v1/tasks/<operational Platform task>/project-link {"project_id": "<Intranet>"} If-Match: "1"  (owner) -> 200
POST /api/v1/tasks/<operational Data task>/project-link     {"project_id": "<Intranet>"} If-Match: "1"  (owner) -> 404
PATCH /api/v1/tasks/<operational Data task>                 {"project_id": "<Intranet>"} If-Match: "1"  (owner) -> 404
POST /api/v1/tasks/<operational Data task>/project-link     {"project_id": "<Intranet>"} If-Match: "1"  (admin) -> 200
POST /api/v1/tasks/<Intranet task>/project-link             {"project_id": null}         If-Match: "1"  (owner) -> 200
PATCH /api/v1/tasks/<Intranet task> {"project_id": "<Research>", "team_id": "<Data>"}   If-Match: "1"  (owner) -> 422
```

### AT-106 project-link scenario
- Each test holds one transaction open at a fixed point and starts the other. Then it releases the first. No sleeps.
- The revocations:
  - A downgrade of the actor to Portfolio viewer, through `PATCH /api/v1/users/{user_id}`.
  - An owner transfer of the destination project. No route exists (Increment 4). The test runs it as an access change on the owner role: `disclosure_revision` `FOR UPDATE`, the project update, then the increment.
  - A grant removal. No route exists (Increment 4). The test runs it in the same way.
  - A removal of the actor's team membership, through the membership route (the AC-17 condition).
- Revocation first: the link gets `404` and nothing commits.
- Link first: the link stays. The next link request of the actor gets `404`.
- Grant removal: AC-15 gives no project-link authority through a grant. So the move commits in both orders. The test checks the commit order and the loss of read access of the grantee. Refer to "Risks and open items".

## Acceptance criteria
- AC1: The link endpoint changes the project link in all three AC-15 directions for an actor who passes every authority rule. The answer is `200` with the task detail and the new `ETag`.
- AC2: AT-17. A Contributor who does not manage every affected project gets `404` in each direction. A target owner can attach. A source owner can detach. Project A to project B needs both ownerships or the administrator role.
- AC3: The general update with `project_id` runs the same checks and gives the same answers as the link endpoint. Ordinary edit permission is not enough. A body with `project_id` and `team_id` gets `422`.
- AC4: AT-105 and section 2.1. Each denial gets the same `404` as a missing task, on both write paths. This includes an owner of the destination who cannot read the task. An administrator can attach an operational task of any team.
- AC5: AC-17. A detachment needs membership of the responsible team or the administrator role. An attachment of an operational task needs the same.
- AC6: LIF-03. A Completed, Cancelled or archived source or destination gives `404`. An archived task gives `404` for every request that names `project_id`, on both write paths. A text-only update of an archived task keeps `403`.
- AC7: AT-18 and AT-98. The task keeps its ID, display ID, team, assignments and activity. Destination visibility applies at once. A reader who loses access gets `404`.
- AC8: KX-04 and AT-95 bullet 6. The card goes to the bottom of its column on the destination project board. The team board order does not change. A task that leaves a project board and returns goes to the bottom of its column there.
- AC9: ACT-01. The move writes one `task.project_changed` entry. The read shows the old and new project labels, redacted for a reader who cannot read a project now. Migration `0009` adds the action to `ck_activity_action`. The new activity read leaves out an action that it does not know, with no error. A rollback to an image before packet 043 fails on the activity read of a task that has a `task.project_changed` row. Refer to "Rollback limit" in "Risks and open items".
- AC10: AC-25 rule 20. A link change increments the disclosure revision exactly once, in its transaction. A refused link change and a body with the current project do not increment it.
- AC11: DEC-29.4. The link change rolls back its shared attempt, then restarts with `disclosure_revision` `FOR UPDATE` first. The locks follow the DEC-29.4 order with no lock upgrade. The lock inventory lists the new sites.
- AC12: AT-106 project-link scenario and AC-28. The revocations are a downgrade, an owner transfer and a membership removal. In both orders, the link is rejected with nothing committed, or it stays and the next request is denied. Against a grant removal, the link commits in both orders and the grantee loses read access. A concurrent move of the same task waits and then gets `409`.
- AC13: The events of spec 025 section c, in the order of "Events". No event names a title, a name or text.
- AC14: The options route returns the destinations and `detach` that the authority rules allow, each with its audience. The audience names only people who read tasks, by the read policy. A task that the actor cannot read gets `404`. The route reads its actor in its snapshot.
- AC15: KX-07. The web control shows only for an actor with options. The options reload after each task load and discard stale answers. The preview and the confirmation use only options of the current load. Before confirmation it shows the destination audience, the 01-work-management statements and the description. The page shows the saved, denied, conflict and failure answers, also when the control goes. "Back to board" keeps the opening board, also after a remount.
- AC16: The write inventory, the route inventory and the read snapshot inventory list the new routes. `CHANGELOG.md`, the log entry, the test plan and the PR draft describe the change.

## Security considerations
- Auth/authz impact:
  - A new write that changes who can read a task. It needs the AC-15 ownership rules, the read-the-task rule and AC-17.
  - Every denial gets the missing-task `404`. A caller cannot learn whether a task or a destination exists.
  - The general update applies the same rules, so no other path bypasses AC-15.
  - The write is an access change. It increments the disclosure revision and holds the row exclusively (AC-28).
- Input handling or injection risk: the bodies are strict Pydantic models. The statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - The options route lists the grants of a destination only to an actor who manages it (AC-12).
  - The audience lists names, never email addresses.
  - The events and the activity hold identifiers only.
  - The preview shows only the description, which the actor can already read.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Availability: a link change holds `disclosure_revision` exclusively for one short transaction, as other access changes do (DEC-37.15).
- Security notes for reviewers and testers:
  - Check that the link endpoint and the general update call one function.
  - Check that the authorisation comes before the `If-Match` check, so a denied caller never gets the `409` body.
  - Check that the shared attempt raises before any lock after `disclosure_revision`.

## Edge cases
- The current project as the destination: `200`, nothing changes, no increment, no activity.
- An operational task with `project_id: null`: the same as the current project.
- A destination that is missing, invisible or not a UUID: `404` or `422`.
- A Contributor who owns the destination but is not a member of the team of an operational task: `404` (AT-105).
- An owner of the source who is not a member of the team: a detachment gets `404` (AC-17).
- A move from an organisation project to a restricted project: other readers lose access at once.
- A body with `title` and `project_id`: one task update, two activity entries, one increment.
- A link change and a text change of the same task at the same moment: the second waits, then gets `409`.
- A Done task of a retired team: a Contributor cannot detach it (no membership). An administrator can.
- An archived destination project: it is not in the options. A direct request gets `404`.
- A restricted destination with a suspended owner, or an owner who is a Portfolio viewer: the audience leaves the owner out.
- An administrator detaches a Done task of a retired team: the operational audience names administrators only.

## Test guidance
- AC1 -> `api/tests/test_project_link_api.py`: `test_attach_operational_task`, `test_detach_project_task`, `test_move_between_projects`
- AC2 -> `test_project_link_api.py`: `test_at17_ownership_matrix`
- AC3 -> `test_project_link_api.py`: `test_general_update_same_answers`, `test_text_and_link_in_one_update`, `test_link_body_rules`, `test_link_with_team_change_refused`, `test_link_revision_rules`. `api/tests/test_task_edit_api.py`: `test_invalid_body`
- AC4 -> `api/tests/test_project_link_denials.py`: `test_at105_owner_not_member`, `test_denials_match_missing_task`
- AC5 -> `test_project_link_denials.py`: `test_detach_needs_membership`
- AC6 -> `test_project_link_denials.py`: `test_lifecycle_denials`, `test_archived_task_link_requests`
- AC7 -> `test_project_link_api.py`: `test_identity_and_history_kept`, `test_destination_visibility_applies`
- AC8 -> `test_project_link_api.py`: `test_card_goes_to_bottom`, `test_leave_and_return_goes_to_bottom`
- AC9 -> `test_project_link_api.py`: `test_activity_entry`, `test_activity_redaction`. `api/tests/test_project_link_migration.py`. `api/tests/test_activity_unknown_actions.py`. `api/tests/test_database.py`: `test_alembic_upgrade_and_downgrade`
- AC10 -> `api/tests/test_project_link_access.py`: `test_link_bumps_once`, `test_no_bump_without_change`, `test_link_rollback_keeps_revision`
- AC11 -> `test_project_link_access.py`: `test_link_restarts_as_access_change`. `api/tests/test_lock_order_board.py`: `test_project_link`. `api/tests/test_lock_inventory.py`
- AC12 -> `test_project_link_access.py`: `test_at106_downgrade`, `test_at106_owner_transfer`, `test_at106_membership_removal`, `test_at106_grant_removal`, `test_move_waits_for_link`, `test_concurrent_links`, `test_link_against_team_change`
- AC13 -> `test_project_link_access.py`: `test_link_events`, `test_link_events_operational`
- AC14 -> `api/tests/test_project_link_options.py`, also `test_every_offered_choice_works`, `test_owner_who_reads_no_task`, `test_detach_task_of_retired_team`
- AC15 -> `web/src/TaskProjectLink.test.tsx`. `web/src/TaskDetail.test.tsx`: `a focus reload refreshes the assignee candidates`
- AC16 -> `api/tests/test_write_inventory.py`, `api/tests/test_route_protection.py`, `api/tests/test_read_snapshot_inventory.py`, `api/tests/test_viewer_team_exposure.py`, review of the documents

## Follow-ups
- `api/src/pm/live/outbox.py` (packet 028 or later): the `access.changed` payload keys have no source project key. Proposed: add `from_project_id` and `to_project_id`. This packet uses the existing keys only, because packet 028 changes `api/src/pm/live/` in parallel.
- ARCHITECTURE.md 4.5, "Action names": add `task.link_project` (packet 043). Proposed wording: "`task.link_project` (added 2026-12-11, packet 043). The actor reads the task and manages every affected project. An operational source or destination also needs membership of the team, or the administrator role (AC-15, AC-17)."
- ARCHITECTURE.md 4.5, "Write helper": proposed wording: "P: Packet 043 builds the project-link change with the restart of packet 036. The source and destination project rows are locked `FOR SHARE` in ID order, then the four columns of the destination project board."
- ARCHITECTURE.md 7.5: the project-link part of the "task scope" trigger now has an implementation.
- ARCHITECTURE.md 10.2: the routes `POST /api/v1/tasks/{task_id}/project-link` and `GET /api/v1/tasks/{task_id}/project-link-options`.
- Spec 035, "Write paths": add the path "project link" with the lock list of this spec.
- 06-delivery-and-acceptance: result notes for AT-17, AT-18, AT-105, the AT-95 bullet 6 project-link part, the AT-98 project-link move and the AT-106 project-link scenario. Proposed wording: "Result (2026-12-11): packet 043 passes <test> through its API tests."
- 01-work-management, "Change task project link": the P revalidation of the preview at save is not built. A later packet builds it, or a DEC removes it.
- 01-work-management, section 5.1: the P flag on ineligible retained assignees after a project move is not built.
- Next DEC (David, 2026-12-11). Proposed wording: "AT-106: for a project-link move, a grant removal does not reject the write, because grants give no link authority (AC-15)."
- Migration `0006` has the same downgrade exposure as `0009`. A downgrade keeps the rows of its new actions (NOT VALID). A reader that predates an action fails on such a row. From packet 043, the activity read leaves out unknown actions. A reader of an earlier image still fails on these rows. Refer to "Rollback limit".
- Decide whether the tolerant activity reader ships in a release before the project-link write (expand/contract), or the documented rollback limit is accepted.
- "Back to board" (PM-84 A): another user can move the task before its first detail load. Then the opening board is the new project, and the page ignores the board return.
- Increment 3 (comments): the AT-105 preview and the AT-18 preservation of comments. The preview text already names comments.

## Risks and open items
- Rollback limit (round 3). Before a rollback to an image before packet 043, count the `task.project_changed` rows in `activity`. If there are any, roll forward with a fix instead. The other option is expand and contract: ship the tolerant activity reader alone in an earlier release. Migration `0006` has the same limit for its actions.
- AT-106 grant removal (David's decision, 2026-12-11). A project grant never gives project-link authority (AC-15). So a grant removal cannot reject a project-link move. For a project-link move, the grant-removal pair proves the commit order only. The grantee loses read access in both orders. `test_at106_grant_removal` expects `200` in both orders and checks the loss of access. A Follow-up proposes the DEC wording.
- Packet 028 changes `api/src/pm/live/` in parallel. The `access.changed` payload has no source project key until a later change adds it.

## Decision log
- 2026-12-11: every denial of a project-link request gets `404`. Section 2.1 (C, DEC-37.8) says "A denied request gets the same response as for a missing task." The ARCHITECTURE.md 4.5 rule "visible records that the actor must not change return `403`" is P. The C rule wins.
- 2026-12-11: the link endpoint calls `update_task()` with a body that holds only `project_id`. One code path makes the AC-15 rule "This applies to every write path" true by construction.
- 2026-12-11: the link change restarts as an access change, as the team change of packet 036 does. The current project is known only after the first lock, and DEC-29.4 forbids a lock upgrade.
- 2026-12-11: the write locks the four columns of the destination project board, as packet 036 locks the four columns of the new team board. The source board gets no rank, so it needs no column lock. The exclusive `disclosure_revision` lock already orders every other protected write.
- 2026-12-11: a body that changes the project link and the team gets `422`. AC-17 and AC-15 then need two destination checks, and 01-work-management (P) keeps the team in a project-link change.
- 2026-12-11: the options route lists the destination audience on the server. The actor manages each listed destination, so it can read the grants (AC-12). The web needs no second request.
- 2026-12-11: `access.changed` names the destination project. The source project is in `task.left_board`. Packet 028 owns the payload keys.
- 2026-12-11 (round 2): the options reload after every task load. Ownership, memberships and grants change the options, and the task fields do not show them. The assignee candidates of packet 019 had the same flaw, and they now reload in the same way.
- 2026-12-11 (round 2): the audience uses `task_reader()`, the read-policy rule for people, inside the options snapshot. A retired team gives a `null` operational audience.
- 2026-12-11 (round 2): the activity read filters unknown actions in SQL, so the page, the total and the cursor agree.
- 2026-12-11 (round 3): the tolerant reader does not protect a rollback to an earlier image, because that image has the old reader. The spec states the rollback limit, and the packet stays whole (Follow-ups).
- 2026-12-11 (round 3): each options answer keeps the task load that asked for it. The preview and the confirmation use only an answer of the current load. The assignee Add follows the same rule.
- 2026-12-11 (round 3): the opening board lives in the history entry of the task page, merged with the board return. A remount after a move reads it again.
- 2026-12-11 (round 2): every denial of a request with `project_id` is `404`, also for the current project. The scope check before the authorisation can give `409` only after a concurrent scope change, and the `disclosure_revision` lock prevents one. So no denied caller can reach it.
