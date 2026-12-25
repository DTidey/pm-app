# Propose the Increment 3 design and build plan

**Spec file:** `docs/specs/065-increment-3-design.md`  
**Spec slug:** increment-3-design  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-20

## Summary

This packet is a design packet. It changes no code, no requirement document, no ARCHITECTURE.md and no ADR. It gives one design for Increment 3, "Daily team working", and a build plan in packets. David approves the design by answering "Decisions for David". A later docs packet records the DEC. This packet records no DEC and marks nothing C.

The recommended design in one list:

- Team boards: new read routes under `/api/v1/teams/{team_id}/board` on the existing `task.team_board_rank` order. A team board shows each readable task of the team once, with project and operational origin together.
- Team board live: a `team-board:{team_id}` topic on the existing hub, with `column.changed` and the first writer of `task.left_board`.
- Comments: a new `task_comment` table. Plain text, author edit with `If-Match`, administrator hide and unhide, no delete.
- Notifications: status and comment notifications for current eligible assignees, with the activity row as the event. No new table.
- Task-change history: the existing `activity` table gets comment and custom field actions. Readers see old values only for fields that they can read now.
- Bulk actions: one atomic route for up to 100 selected tasks. Assignee replacement and responsible-team change in Increment 3. Bulk archive comes with the archive writes in Increment 4.
- Team retirement: a checklist on the administration team page that uses the bulk team change, then the existing retire route.
- Custom fields: the storage model of ARCHITECTURE.md 5.2 (`field_definition` and `custom_values JSONB`), task fields only. Both tiers, all nine types, filters and Sort by on boards.
- Job worker: accept ADR-0008 and run Procrastinate 3.12.0 in a `worker` service. Its first job is the CF-10 option mapping and type conversion.
- KX-07: Back to board restores the loaded pages and the scroll position from a session-bound memory store. The history state keeps only its confirmed content.
- No new ADR. ARCHITECTURE.md 5.2 already holds the custom field storage model, and ADR-0008 and ADR-0009 hold the other architecture choices.

## Problem statement

- Increment 3 is the "3 · Daily team working" row of 06-delivery-and-acceptance, section 2.3. Several later decisions moved more work into it:
  - DEC-41.1: the team-retirement checklist and bulk reassignment (BK-02)
  - DEC-42.3: the status-change and comment notifications of NT-01
  - DEC-44.9: the team board filters and the custom field filters
  - DEC-45.15: the replacement gates that need team boards
  - DEC-47.2: the AT-106 bulk team change scenario
  - DEC-47.4: the team board part of AT-06
  - DEC-47.17: the KX-07 usable position
  - DEC-45, build-plan conditions 3 and 4: the AT-101 validation packet and the AT-86 team-board departure part.
- Main has none of these features. The groundwork that exists is in "Current state on main".
- Goal: one design that David can approve before any Increment 3 code, and an ordered build plan in small packets.

## How to read the markers

Each design statement has one basis:

- **C (ID)**: a confirmed rule or a selected DEC binds the statement.
- **P (source)**: proposed text in a requirement document, ARCHITECTURE.md or an ADR. This packet keeps it unless it says otherwise.
- **New**: a proposal of this packet. It has no basis in the documents yet. "Decisions for David" lists each New choice that needs an answer. The other New choices are design detail that the DEC docs packet records as P.

## Requirements covered

This packet implements no requirement. It designs the implementation of the rules below. The build packets implement them.

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| SC-02, TK-01, KB-01, KB-02 | C | docs/requirements/01-work-management.md | Designs the team board |
| KX-01–KX-05, KX-09 | C | docs/requirements/01-work-management.md | Applies the board contract to the team board |
| KX-06 | C | docs/requirements/01-work-management.md | Designs task creation from a team board |
| KX-07 | C | docs/requirements/01-work-management.md | Designs the usable position (DEC-47.17) and the custom field and discussion sections |
| KX-10, KX-11 | C | docs/requirements/01-work-management.md | Applies manual order and Sort by to the team board and to custom fields |
| CO-01 | C / P | docs/requirements/01-work-management.md | Designs comments. The P parts stay P |
| D-01, D-05 | C / P | docs/requirements/01-work-management.md | One task record across boards. Comments append |
| NT-01, NT-02, NT-03 | C | docs/requirements/01-work-management.md | Designs the status and comment notifications |
| ACT-01 | C | docs/requirements/01-work-management.md | Designs the new activity actions |
| BK-01, BK-02 | C | docs/requirements/01-work-management.md | Designs bulk actions |
| ON-02, ON-03 | C / P | docs/requirements/01-work-management.md | Designs the handover support. The P parts need Decision 9 |
| Section 5.1, team retirement | C / P | docs/requirements/01-work-management.md | Designs the retirement checklist (DEC-41.1) |
| CF-01–CF-17 | C / P | docs/requirements/01-work-management.md | Designs custom fields on tasks. CF-05 "required when created" is Increment 4 |
| RT-01–RT-04 | C | docs/requirements/01-work-management.md | Designs the live team board and the live comment and status notifications |
| LIF-03 | C | docs/requirements/01-work-management.md | Applies the comment, bulk, reorder and custom field rows |
| AC-09, AC-17, AC-18, AC-19, AC-22 | C | docs/requirements/03-access-control.md | Applies them to comments, team boards and history |
| AC-23–AC-26 | C | docs/requirements/03-access-control.md | Designs the custom field authority |
| AC-27 | C / P | docs/requirements/03-access-control.md | Designs the team board topic. The 5-second value stays P |
| AC-28, AC-29 | C | docs/requirements/03-access-control.md | Applies them to bulk actions, the job and the team board |
| JOB-01 (durable job) | C / P | docs/ARCHITECTURE.md, section 7.3 | Designs the first worker job. Procrastinate stays P until Decision 1 |
| Page and write response, live update delivery | C | docs/requirements/04-non-functional-and-operations.md, section 5 | States the performance checks of the new reads |

## Sources

These rules and decisions bind the design. The quotes are short. The source documents hold the full text.

Scope of Increment 3:

- C (DEC-14, 06-delivery-and-acceptance, section 2.3, Increment 3 row): "Mixed team boards, comments, comment/status notification completion, task-change history, approved bulk actions and owner/assignee handover support."
- C (same row, DEC-16): "custom field definitions and values for both tiers on tasks", "all nine field types", "administration screens for field definitions".
- C / P (same row): "the durable job worker (P: the proposed Procrastinate library ...) runs select-option removal mapping (CF-10)".
- C (same row): "One shared task operates across boards without duplicate counts. Selected notifications respect current access. Inactive ownership/assignment and bulk cases pass."
- C (same row, DEC-21, DEC-24, DEC-28, N-012): AT-54–AT-61 for tasks, AT-97 (custom fields), AT-99, AT-122, AT-123 and the team-board parts of AT-95 and AT-139.
- C (DEC-18, 06, section 2.3): no calendar, timeline, automations, formula or relation fields, attachments, email notifications or saved personal views.

Decisions that moved work into Increment 3:

- C (DEC-41.1): "Bulk reassignment comes with BK-02 in Increment 3." The service keeps `409 team_has_outstanding_work`.
- C (DEC-42.3): "The notification of current assignees about a workflow-state change or a new comment comes in Increment 3."
- C (DEC-44.9): team board filters by project and by Project/Operational origin (KX-03), and custom field filters (CF-13), wait for Increment 3.
- C (DEC-45.15): "The team board parts move to Increment 3 acceptance." This covers AT-100, AT-104, AT-92, AT-107 and the AT-106 bulk team change.
- C (DEC-45, build-plan condition 3): a later validation packet runs AT-101 with its project-link case. It depends on "the Increment 3 live team board".
- C (DEC-45, build-plan condition 4): "Only the team-board departure part [of AT-86] waits for Increment 3."
- C (DEC-47.2): "The bulk team change comes in Increment 3."
- C (DEC-47.4): AT-06 is "2 (team board in 3)".
- C (DEC-47.17): "Increment 3 delivers the usable position of KX-07, that is the scroll position and the loaded pages on Back to board."
- C (DEC-47.7): "The comment journey of AT-31 waits for comments."

Rules that shape the design:

- C (KB-02, KX-02 by DEC-03): "Display each permitted task once. Person assignments do not determine its team-board membership."
- C (AC-18, DEC-01): "Only Contributor members of the selected team and service administrators can open its board". Then the server filters every project task by project visibility.
- C (KX-04, DEC-23): each board has its own manual order. A task that leaves a board and returns goes to the bottom of its column.
- C (CO-01, AC-09): contributors and administrators with task access comment. Authors edit their own comments. Administrators hide comments and the records stay.
- C (NT-01): "Omit the actor." "Editing an existing comment does not create another notification."
- C (NT-02): one row for each recipient and event. "Do not copy comment bodies."
- C (BK-01): at most 100 explicit selected IDs. "Bulk archive is limited to Done tasks initially." No bulk project-link change and no bulk workflow move.
- C (BK-02): "One stale, denied or invalid item prevents the whole batch." "Commit one activity event per changed task."
- C (ACT-01, AC-22): "Do not expose old text through ordinary activity." Old labels resolve against current access.
- C (CF-10): "The server applies a type conversion or an option mapping to all stored values in one transaction."
- C (AT-58): "A background job must apply the mapping to all affected records in one database transaction".
- C (CF-12, AC-25 rule 22): before and after values in task activity, shown only when the reader can read the field now.
- C (CF-17, AC-25 rule 23): a project move removes the source project's custom field values. Only the administrator audit keeps them.
- C (DEC-29.1, AC-27): live events carry identifiers and a coarse change type only.
- C (DEC-45.4): "ADR-0008 stays Proposed until the first job needs it."
- C (DEC-46.4): "Increment 4 builds the explicit archive switch, with the archive writes."
- C (DEC-11, DEC-15, DEC-30.2): the stack stays. No Redis. A new runtime dependency needs a decision with its pin.

## Readiness

06-delivery-and-acceptance, section 2.2, names the rules that need approval before Increment 3 begins.

| Rule | Met | By | Parts that stay P |
|---|---|---|---|
| C (DEC-31.4): CF-04–CF-14 and AC-23–AC-26 have approval before Increment 3 | Yes | DEC-31.4 (2026-12-02). The three parts that section 5.10 of the register left open are C by DEC-37.3 (2026-12-06) | None inside CF-04–CF-14. The "no silent truncation" paragraph of 01, section 12.1, stays P |
| C (DEC-31.4): CF-15 has approval before Increment 3 | Yes | DEC-31.4. The person sort is C by DEC-27 | None |
| C (DEC-37.3): CF-16, CF-17 and D-06 have approval before Increment 3 | Yes | DEC-37.3 | The CF-16 picker page limits (01, section 12.1, P) |
| C (DEC-05 due date): "Bulk details before Increment 3" | Yes, for the rules | DEC-05, selected by DEC-31.1. BK-01 and BK-02 are C | The documents leave three details open. Decisions 5, 6 and 7 ask them |
| OI-05 due gates (CF-04–CF-14 and AC-23–AC-26 before Increment 3) | Yes | DEC-31.4 closed OI-05 | None |

Other conditions that are not section 2.2 rules:

- Increment 2 acceptance is open. `docs/reviews/increment-2-acceptance.md`, section 8, has open items. Packet 061 (DEC-50) answers them in parallel. This design does not depend on the answers. The build packets start when David says so.
- ADR-0008 is Proposed (DEC-45.4). The CF-10 job is the first job that needs it. Decision 1 asks for the status change.
- The catalogue questions Q3 and Q4 (`docs/acceptance/increment-2-catalogue.md`, section 10.1) touch team boards. Answered 2026-12-20, DEC-50.3 A and DEC-50.4 A: AT-130.11, AT-130.13, AT-95.12 and AT-95.13 are Increment 3 cases. AT-130.12 and AT-95.14 are Increment 4 cases. "Acceptance mapping" lists the effect.

## Current state on main

Main is at `2ac535e`, with packets 063, 064, 066 and 067 merged. Migration head is `0010` (`0010_task_change_revision.py`).

What exists for each scope item:

- **Team boards (groundwork only).**
  - `task.team_board_rank` (`text COLLATE "C"`, not null) and the index `ix_task_team_board` exist (migration `0004`).
  - `Action.TEAM_BOARD_READ` and the rule `_team_board()` exist in `api/src/pm/policy/actions.py`. The rule allows a Contributor member of a team that is not retired, or an administrator.
  - `authorize_team_board()` in `api/src/pm/modules/tasks/placement.py` checks a placement on a team board. `Board` in `api/src/pm/modules/tasks/enums.py` has `project` and `team`.
  - The module function `boards()` in `api/src/pm/live/outbox.py` already lists `team`. `_board()` in `api/src/pm/live/fanout.py` returns no frame for a team board ("Increment 3"). `parse_topic()` in `api/src/pm/live/topics.py` does not parse `team-board`.
  - Gaps: no team board route, screen, topic or filter. `web/src/route.ts` has no team board route.
- **Project board.** `project_board()` and `column_page()` in `api/src/pm/modules/boards/service.py` read a project board through the private `_Scope`. `filter_conditions()` and `filter_digest()` are in `api/src/pm/modules/boards/filters.py`. The sort options are in `api/src/pm/modules/boards/sorting.py`. `DONE_WINDOW` is 30 days.
- **Comments.** None. `web/src/TaskDetail.tsx` says "no comments yet". `TaskProjectLink.tsx` already states that comments become visible to the destination audience.
- **Notifications.** Table `notification` (migration `0006`). `NotificationKind` in `api/src/pm/modules/notifications/enums.py` has `ASSIGNMENT` only. `KINDS` in `api/src/pm/modules/notifications/inbox.py` maps `task.assignee_added` to it. `record_assignment_notification()` writes a row. `record_assignment()` in `api/src/pm/modules/tasks/assignment.py` skips the actor.
- **Activity.** `record_task_activity()` in `api/src/pm/modules/activity/service.py` writes the audience `task_readers`. `ActivityAction` has seven task actions. `task_activity()` in `api/src/pm/modules/activity/reading.py` reads newest first and redacts labels that the reader cannot read now. `web/src/TaskActivity.tsx` shows it.
- **Administrator audit.** `write_audit()` in `api/src/pm/auth/bootstrap.py` writes `admin_audit`. The team routes use it. No route reads it.
- **Bulk actions.** None.
- **Team retirement.** `retire_team()` in `api/src/pm/modules/teams/service.py` refuses with `TEAM_HAS_OUTSTANDING_WORK` when `_outstanding_work()` finds a task that is not Done and not archived. Its docstring says that no reassignment tool exists yet.
- **Single team change.** `update_task()` in `api/src/pm/modules/tasks/edit.py` changes the team with `If-Match`. It raises `scope_revision` and bumps `disclosure_revision` (packet 036). The card goes to the bottom of its column on the new team board (DEC-42.4).
- **Project move.** `link_values()` in `api/src/pm/modules/tasks/link.py` builds the project-link change. There are no custom values to remove yet.
- **Custom fields.** None. No `field_definition` table, no `custom_values` column and no people picker.
- **Job worker.** None. `procrastinate==3.12.0` is only in the `spike` dependency group of `pyproject.toml`. `run_purges()` in `api/src/pm/live/purge.py` runs the outbox, notification and session purges in the API process (DEC-45.17).
- **KX-07 return.** `BoardReturn` in `web/src/route.ts` holds the project ID and the filter query. Back to board restores the filters and the sort, not the loaded pages or the scroll position.
- **Live hub.** `LiveHub` in `api/src/pm/live/hub.py`, `event_frames()` in `api/src/pm/live/fanout.py` and `AccessWatcher` in `api/src/pm/live/access.py`. `OutQueue` in `api/src/pm/live/outqueue.py` merges identical frames and folds pending frames into one `view.refetch` at its limits.
- **Design system.** `web/src/components/ui/` holds Button, Input, Textarea, NativeSelect, Label, Badge, Card and Collapsible (packet 064, style `base-nova`).
- **Settings.** No limit is a `PM_` setting. Limits are module constants, for example `MAX_LIMIT` 200 in `api/src/pm/common/pagination.py` and `ASSIGNEES_MAX` 100 in `api/src/pm/modules/tasks/enums.py`.

## Scope

In scope:

- The design of each Increment 3 item (sections a to j).
- The build plan, the acceptance mapping and the decisions for David.
- The follow-up document changes for the later docs packet.

Out of scope / non-goals:

- Code, tests, dependencies, migrations and requirement documents.
- The answers to `docs/reviews/increment-2-acceptance.md`, section 8. Packet 061 owns them.
- Increment 4 work: project pages, the archive writes, owner transfer, grant management, organisation fields on projects and risks/issues, and CF-05 "required when created".
- Reports and exports (Increments 5 and 6).
- DEC-18 items: calendar, timeline, automations, mentions, email and push.

## Assumptions

- Main stays at the stack of DEC-15 and the pins of `pyproject.toml` and `web/package.json`.
- The scale profile FIX-02 (packet 046) is the workload for the performance checks.
- Packet 061 does not change the rules that this design cites. If DEC-50 changes one, the DEC docs packet of this design adapts the design.
- Hermes gives the build packets their numbers when each one starts. The labels I3-01 to I3-23 are placeholders.

## Design

### a. Mixed team boards

**Membership and entry.**

- C (AC-18, DEC-01): a Contributor member of the team or an administrator opens the board. `_team_board()` already decides this. A Portfolio viewer gets the answer of a missing record (AC-02, AT-41).
- C (AC-04, DEC-32.1): membership of a retired team gives no access. An administrator can open a retired team's board. It shows Done tasks only, because the team has no outstanding work (DEC-41.1, DEC-43).
- C (KB-02, TK-01): the board holds every task whose `team_id` is the team, with project and operational origin together. Assignment plays no part.
- C (AC-18, AC-17, AT-16): each project task passes the project visibility selector. A restricted project task that the reader cannot read is absent from cards, counts, filter choices and paging.
- C (D-06): active boards use "Unarchived only". A task is absent when its own flag is set or its project is archived.

**Routes (New).** They follow the project board routes:

- `GET /api/v1/teams/{team_id}/board`: the first page of each column and the column totals.
- `GET /api/v1/teams/{team_id}/board/columns/{status}`: Load more and the column reload, with the DEC-40 column change check.
- `GET /api/v1/teams/{team_id}/board/people`: the people choices of the assignment filter.
- `GET /api/v1/teams/{team_id}/board/projects`: the project filter choices. These are readable unarchived projects that hold a readable task of the team.
- `GET /api/v1/team-boards`: the teams whose board the actor can open, for the navigation. A Contributor gets the teams of `Actor.team_ids`. An administrator gets every team that is not retired.

The service generalises `_Scope` in `api/src/pm/modules/boards/service.py` to a board kind and a scope ID (New). The project board keeps its behaviour. Rejected alternative: a separate team board service. It duplicates the paging, cursor and DEC-40 code.

**One shared task without duplicate counts.**

- P (D-01, ARCHITECTURE.md 5.1): a board is a query over `task`. Each task row appears once on each board where it belongs.
- C (AT-11, DB-05 by DEC-10): the column total counts task rows, so three assignees or two board appearances give one count on each board.
- P (D-01): a status change or a comment through one board saves the one task record. The other board shows it on load.
- C (D-01 and RT-01 by DEC-17): the other board shows it live within about 1 second.
- New: the card query reads assignees in a separate query, as `cards_from_rows()` does now. A join never multiplies rows.

**Cards.**

- C (KX-02): the card shows the display ID, title, responsible team, assignees and the project name or "Operational".
- C (CF-06): a team board shows organisation task fields with "show on cards" only. It never shows project custom fields.
- C (KX-02 by DEC-03): a hidden project label never appears. A task whose project the reader cannot read is not on the board at all.

**Ordering (KX-04, KX-10).**

- C (KX-04, DEC-23): the team board orders each column by `(team_board_rank, id)`. A reorder on the team board changes only `team_board_rank`.
- C (KX-04, DEC-27): without an active sort, a drag to another column on the team board places the card at the drop position there. On the project board, the card goes to the bottom of the column.
- C (KX-04, KX-11, AT-139): with an active sort, a drag to another column puts the card at the bottom of that column on both boards. Move to does the same.
- P (packet 044): `_destination_ranks()` in `api/src/pm/modules/tasks/service.py` already has both paths. A drop with a position uses `plan_placement()`. A sorted drop sends no position, so the card goes to the bottom on every board. New: the team board client keeps this rule, and I3-03 tests both paths on the team board.
- C (KX-10): `POST /api/v1/tasks/{id}/reorder` with `board: team` already exists. Increment 3 adds the web controls on the team board (ReorderControls, drag) and the tests.
- C (AC-08 note 13, AT-104): Move to top and Move to bottom use the whole column, including cards that the actor cannot read. No response or event holds a rank.
- C (KX-04): a task that enters a team board through a team change goes to the bottom of its column (DEC-42.4). Comments, edits and assignee changes keep the position (AT-95 bullet 5).

**Filters (KX-03, DEC-44.9).**

- C (KX-03): title or ID text, one assignment mode, a project filter and a Project/Operational origin filter. Different fields combine with AND. Values of one field combine with OR.
- C (KX-03): "A project filter excludes operational work and explains that result." The filter bar shows that note.
- C (KX-03, D-06): the project choices hold readable unarchived projects only.
- C (CF-13, AC-24 rule 7): custom field filters on a team board offer organisation task fields only. Section f gives the filter forms.
- New: the query parameters are a repeated `project` (at most 50 values) and a repeated `origin` (`project` or `operational`), as on `GET /api/v1/my-tasks`. `filter_digest()` covers them, so a cursor binds the team board filter.

**Sort by (KX-11).** C (KX-11): the five standard options and every active sortable organisation task field. No project custom field. The sort stays in the page address and in the return state.

**Create task (KX-06).** C (KX-06): "On a team board, preselect that team and require a Project or Operational choice." New: `web/src/TaskForm.tsx` gets a team context. The project choice lists projects where the actor can create a task (AC-06). The operational choice needs team membership or the administrator role (AC-17).

**Live updates (ADR-0009 topics).**

- P (ARCHITECTURE.md 6.1, DEC-45.14): the topic `team-board:{team_id}`. `parse_topic()` parses it. The subscribe check is `TEAM_BOARD_READ`, as for the REST read (AC-27 rule 2).
- C (DEC-45.6): the team board topic carries `column.changed` and `task.left_board`. Only the task topic carries `task.changed`.
- New: `_board()` in `fanout.py` emits a frame for each board in the event's `boards` list. A team-board frame uses a `Check` with the team as the board.
- C (AC-27 rule 7, AT-84): a team-board event for a restricted project task goes only to recipients who can read that project.
- C (AC-27 rule 8, AT-86): an operational task event goes only to Contributor members of the team and to administrators.
- C (AC-27 rule 12, AT-86, AT-101): a task leaves a team board in two ways, and both send `task.left_board` on that team board:
  - a team change: the old team board
  - a project-link change that the old project's grants made readable to a watcher. The responsible team stays, but a watcher who can read only the old project loses the card. New: the link writes `task.left_board` for the team board as well as for the old project board.
  - an operational task attached to a restricted project. Before the move, every member of the team read it (AC-17). After the move, a member without a grant to that project cannot read it (AC-18). New: the link writes `task.left_board` on the team board with the old operational scope (no project, the responsible team) in its `Check`.
- C (AC-27 rule 12): the frame goes to each subscriber who is entitled to read the task in its old or new scope at hand-off. New: the `Check` of the frame carries the old scope, that is the old team or the old project. `_old_scope()` in `fanout.py` does this for a team change now. The frame names only the task. It never names the destination project or team.
- P (packet 043): `record_link()` in `api/src/pm/modules/tasks/link.py` already writes `task.left_board` for the old project board only.
- C (AC-29 rule 2, AT-107): a user can lose access to one project but keep the team board. Then the hub sends `view.refetch` on that team board subscription, and the client purges that project's cards (AC-29 rule 3). This also cancels a drag of such a card (RT-02, AT-107).
- C (AC-27 rules 18 and 20): after a membership removal or a team retirement, `AccessWatcher` checks `TEAM_BOARD_READ` again for each affected team board subscription. It closes only the subscriptions that fail it (`subscription.closed`). An administrator passes the rule and keeps the subscription. New: `AccessWatcher` extends its examination to the new topic in this way.
- C (DEC-29.1): the client refetches the loaded window of the column, debounced by 300 ms. `web/src/useLiveBoard.ts` takes a board kind.
- C (RT-05, AT-66): these refetches are background requests. They send no activity marker, so they never refresh the idle clock.
- C (SES-01, DEC-45.8): every team board frame passes the session row lock and the deadline delivery guard at hand-off, as project board frames do.

**Frame checks through coalescing (AC-27 rules 5 and 14).**

- P (packet 028, `api/src/pm/live/outqueue.py`): `OutQueue.push()` counts a pending item before its check. `_pending_full()` then decides a fold, `_fold()` makes a `view.refetch`, and `_collapse_refetches()` reduces a refetch to its topic check at the ceiling.
- New: on a team board, these decisions are observable. A burst of events about hidden tasks can turn a readable `column.changed` into a `view.refetch`. AC-27 rule 14 forbids this.
- New: a team board item is screened before it is queued. The hub runs its task check at once with one set query (`permitted_many()` in `api/src/pm/live/set_checks.py`), batched across the events of one outbox read. An item that fails is dropped and never counts toward `_pending_full()`, `_fold()` or `_collapse_refetches()`.
- New: an item that passes the screen is queued with its task checks. A team board item never falls back to a topic check. At the 64-check bound (`MAX_CHECKS_PER_FRAME`), the item keeps the checks that passed the screen, which are all readable.
- New (stale screens): each screened item records the `disclosure_revision` value of its screen snapshot. The value stays inside the server (AC-27 rule 14).
- New (committed state): before `_pending_full()`, `_fold()`, `_collapse_refetches()` or a slow-client closure acts, the writer opens a short `READ COMMITTED` transaction. It locks the `disclosure_revision` row `FOR SHARE`, as the hand-off does (C, DEC-29.3).
- New: in that transaction it reads the committed revision and screens again every incoming and queued candidate of the subscription with an older revision. It drops those that fail. Only then does it decide a fold, a collapse or a closure, and it releases the lock after the decision.
- New (round 6): a fold never hides that an unauthorised event happened. The fold counts only candidates that passed this screen. At hand-off, the writer chooses the outgoing frame from the changes that are still authorised. A `view.refetch` goes out only when at least one folded change is still readable. Otherwise the readable `column.changed` frames go out as they are.
- New (round 7): the fold is not final when it is queued. At hand-off, under the `disclosure_revision` row lock, the writer recomputes it from the folded changes that are still authorised. One surviving change goes out as its own `column.changed`, exactly as it does without the burst. A `view.refetch` goes out only when two or more authorised changes remain. Test (I3-05): a revocation after the fold and before delivery gives the same frame as the single change alone.
- New: a revocation that commits first is therefore seen. A revocation that commits later waits for the decision. The value that `AccessWatcher` last read plays no part.
- New test (I3-05): a revocation, then one readable frame for the same recipient. The result is the same with and without an earlier screened burst of now-hidden events. The test runs again with `AccessWatcher` paused after the revocation commits. The result is the same.
- New: the final hand-off checks the retained tasks again under the `disclosure_revision` row lock (C, DEC-29.3). A revocation after enqueue therefore drops the frame.
- New tests (I3-05): 50 grouped changes to hidden tasks of one column send no frame and no `view.refetch`. A revocation between enqueue and hand-off drops the frame.
- New test (I3-05): one readable `column.changed`, once alone and once with a hidden burst that crosses the queue limit. The recipient gets the same frames in both runs.

**Phones (KX-09).** C (KX-09, DEC-47.8): the team board reuses `ColumnSelector.tsx` and the narrow layout of the project board.

**Components.** New: the team board reuses `Board.tsx`, `BoardColumn.tsx`, `BoardFilterBar.tsx`, `SortControl.tsx`, `ReorderControls.tsx`, `ColumnSelector.tsx`, `DoneWindowNote.tsx`, `LiveIndicator.tsx` and the packet 064 Button, Badge, Card, NativeSelect, Input and Label. The navigation lists the team boards in `AppShell.tsx` (Collapsible on narrow screens). Rejected alternative: a separate team board component tree. It doubles the board tests.

### b. Comments

**Model (New, from the P data model of 01, section 5, and ARCHITECTURE.md 5.1).**

`task_comment`:

- `id` (UUIDv7), `task_id` (foreign key to `task`), `body` (text).
- `revision` (integer, starts at 1).
- `created_at` and `created_by`. `created_by` is the author. New: one name for one thing, as the ARCHITECTURE.md 5.4 metadata convention gives.
- `edited_at` (nullable).
- `hidden` (boolean), `hidden_at` and `hidden_by` (the moderation actor and time, AT-29).
- `updated_at` and `updated_by`.
- Check `ck_task_comment_body`: not blank and at most 10,000 characters (P, 01 section 12.1).
- Index `ix_task_comment_task` on (`task_id`, `created_at`, `id`).
- Runtime grants: `SELECT`, `INSERT` and `UPDATE`. No `DELETE` (P, ARCHITECTURE.md 5.4, "Comments are hidden, not deleted").

Rejected alternative: comments as rows of `activity`. Activity is append-only and its runtime role has no `UPDATE`.

**Routes (New).**

- `GET /api/v1/tasks/{task_id}/comments`: oldest first (Decision 4), 50 for each page, with a cursor (P, 01 section 12.1, 50 records for each page).
- `POST /api/v1/tasks/{task_id}/comments` with `{body}`. The answer holds the comment and its `ETag`.
- `PATCH /api/v1/comments/{comment_id}` with `If-Match` and `{body}`. A stale revision gives `409 revision_conflict` with the current comment (CON-01 implementation, P).
- `POST /api/v1/comments/{comment_id}/hide` and `POST /api/v1/comments/{comment_id}/unhide`, for administrators only (Decision 3).

**Authority.**

- C (AC-09, CO-01): add needs a Contributor or administrator who can read the task now. A Portfolio viewer gets the answer of a missing task (AC-02, AT-38, AT-41).
- C (AC-09, CO-01): edit needs the author, with the current role and the current task access.
- C (AC-09): hide needs an administrator.
- C (LIF-03): add and edit are allowed in the Open state only. Hide is allowed in every state.
- New: an author cannot edit a hidden comment. The answer is `409 comment_hidden`.
- C (AC-28): every write checks the authority inside its transaction through `run_protected_write()`.

**Reads and hidden text.**

- C (AC-09, AC-27 rule 10, AT-29): an ordinary reader gets a placeholder for a hidden comment: author, times and `hidden: true`, with no body.
- C (AC-09, CO-01): an administrator gets the retained body, marked hidden. P (01 section 5, task comment row, AT-29): the record shows the moderation actor and time.
- C (FND-01): search does not search comments.

**Edit and delete rules (Decision 3, recommended option A).**

- C (CO-01): an author can edit their own comment. There is no time limit, because CO-01 states none (New).
- New: no delete. P (ARCHITECTURE.md 5.4): comments are hidden, not deleted.
- New: an edit replaces the body and sets `edited_at`. Readers see an "Edited" marker (P, CO-01). The old body is not kept.
- New: an administrator can unhide a comment. The unhide clears the flag and keeps the moderation fields of the last hide.

**Activity.**

- New: `task.comment_added` with audience `task_readers` and `details` `{comment_id}`. It holds no text (C, NT-02: "Do not copy comment bodies").
- New: this activity row is the event of the comment notification (section c).
- New: an edit writes no activity entry. The comment itself carries the edited marker. ACT-01 does not list comment edits.
- New: hide and unhide write an `admin_audit` row through `write_audit()`, with the comment and task IDs.

**Live updates.**

- P (ARCHITECTURE.md 6.1): the coarse change `comments`. New: `Change` in `api/src/pm/live/enums.py` gets it.
- New: add, edit, hide and unhide write `task.changed {change: comments}` on the task topic. The client refetches the comment list.
- C (AC-29, AC-09): a hide is a partial access loss for every ordinary reader of the task. The hidden body becomes unreadable. New: the client treats a `comments` change as a purge of that task's discussion. It drops the cached comment pages and the cached link preview of the task, and raises its purge generation. It discards any response to an earlier request. Every tab applies the same purge over the purge channel of section f. New (round 6): this client purge ships in I3-06, with the link preview that shows comment bodies. It applies on a `comments` event, a folded `view.refetch`, a reconnect and in every tab.
- New test (I3-06): reader B has the task page and a cached link preview open in two tabs. An administrator hides a comment. Neither tab shows the body afterwards, also when a slow earlier response arrives late.
- C (AC-27 rule 10, AT-87): the event names only the task. The refetch applies the hidden-comment rule.
- C (DEC-45.9): `change_revision` rises with every change of what the task page shows. The discussion is on the task page (KX-07). New: every comment add, edit, hide and unhide therefore raises `change_revision` under the task row lock, as well as `discussion_revision`.
- C (AT-84, AC-27): a granted board watcher gets an invalidation for each comment. New: a comment also writes `column.changed {change: comments}` on every board of the task, with the usual task check. It changes no rank (C, KX-04). The client refetches the loaded window of that column.
- New: the AT-84 comment case runs in I3-08, after both the comment writer (I3-06) and the team board fan-out (I3-05) exist.

**Screen.** C (KX-07): the task page shows "Discussion" after the description and before the activity. New: it reuses Textarea, Button, Label, Card and Badge ("Edited", "Hidden"). Pending, saved, denied and conflict states follow KX-07. A conflict keeps the unsaved text (RT-03).

**Project-link preview (AT-105).**

- C (01 section 6.4, 03 section 2.1): the move confirmation shows the description and comments that become visible to the destination readers.
- P (01 section 6.4): "If either differs from the preview that the user confirmed, the server rejects the save."
- New: `TaskProjectLink.tsx` lists the comments that the actor can read, without hidden bodies.
- New: a column `task.discussion_revision` (bigint, default 1) rises under the task row lock with every comment add, edit, hide and unhide. Migration `0011` adds it.
- New: `GET /api/v1/tasks/{id}/project-link-options` reads the preview and the token from one `REPEATABLE READ` snapshot. The preview holds the destination audience, the description and the comments that the actor can read.
- New: the `preview_token` is a SHA-256 digest of that snapshot. Its inputs are the task ID, `detail_revision`, `discussion_revision` and the destination scope. The scope is the destination project, or the responsible team for a detachment.
- New: the digest also covers the effective audience of the destination scope. This is the sorted list of user IDs who can read the task there, from the POL-01 selectors. For a project, it covers the owner, named grants and the members of granted teams. For a detachment, it covers the enabled Contributor members of the team and the administrators (AC-17).
- New: a change that adds a reader without a grant change, for example a Contributor who joins a granted team, therefore changes the token.
- New (choice for finding 1 of round 3): a `PATCH /api/v1/tasks/{id}` that changes the project cannot also change the description or the title. The answer is `422 link_with_detail_change`. Thus the write publishes exactly the description at the previewed `detail_revision`.
- New (round 6): a link `PATCH` that also changes `team_id` gets `422 link_with_detail_change` too. On main, `update_task()` in `edit.py` checks a detachment against the old team and saves the new team. The preview and the check therefore always use the final team. A test shows that a refused request leaves the task unchanged.
- New: both write paths send the token: `POST /api/v1/tasks/{id}/project-link` and a `PATCH /api/v1/tasks/{id}` that changes the project. The server computes the digest again inside the write transaction. It uses the same inputs: the task, the scope, the effective audience and the published revisions.
- New: a different digest gives `409 link_preview_changed` with no change. The client shows the new preview and asks for a fresh confirmation.
- New tests (I3-06): after the preview, a comment is added, edited or unhidden, a grant is added to the destination, or the description changes. The server rejects each save on both write paths. A link `PATCH` with a new description gets `422`. A Contributor joins a granted team after the preview, and a member joins the team of a detachment after the preview. Both saves are rejected.
- New (finding 2 of round 4): I3-06 ships the server preview, the token and both save checks together with comment creation. Comments never exist without the link check. I3-07 adds only the comment screens.
- P (main): `linkProject()` in `web/src/taskApi.ts` sends only `project_id` today. A server that requires the token at once breaks Change project until the new client is out.
- New (deploy order inside I3-06): step 1 deploys a server that returns the token and checks it when sent, with the comment routes off. It also deploys the client that sends the token and shows the comment list in the preview. Step 2 makes the token mandatory and turns on the comment routes, in one deploy.
- New: comments therefore never exist without the mandatory check. A client before step 1 gets `428 preview_token_required` after step 2, and the user reloads.
- New test (I3-06): a normal project move right after step 1 and right after step 2, through `POST .../project-link` and through `PATCH`.

### c. Notifications

**Events (C, NT-01, DEC-42.3).**

- A workflow-state change: `move_task()` (drag and Move to). New: the `task.workflow_changed` activity row is the event.
- A new comment: the `task.comment_added` activity row is the event.
- C (NT-01): a comment edit creates no notification.
- C (CF-08, AC-26 rule 4, AT-99): custom field changes create no notification. This includes person fields.

**Recipients.**

- C (NT-01): "current eligible assignees", minus the actor.
- C (TK-03.P, ON-02, AC-17): eligible means an enabled Contributor or administrator who can read the task now. For an operational task, this needs membership of the responsible team.
- New: the write transaction joins the stored assignees of the task with `eligible_assignees(project_id, team_id)` in `api/src/pm/policy/selectors.py`. It uses the task's scope after the change. It removes the actor.
- P (packet 019, `eligible_assignees()`): for an operational task, only enabled members of the responsible team who are not in a retired team qualify. An administrator who left the team does not qualify.
- New: the transaction inserts one row for each recipient, with `ON CONFLICT DO NOTHING` on `uq_notification_recipient_event` (C, NT-02).
- C (NT-02, AC-21): the inbox read already rechecks recipient state, role and task access for rows, links and the unread count. A row whose task the user cannot read now gives no content and no count.
- C (AC-26 rule 4, AT-80): a person in a person field is not an assignee. That person gets no notification.

**Code.**

- New: `NotificationKind` gets `STATUS` and `COMMENT`. `KINDS` maps `task.workflow_changed` and `task.comment_added` to them, and `task.assignee_replaced` to `ASSIGNMENT`.

**Rollback of the inbox reader (New).**

- P (main, `_item()` in `api/src/pm/modules/notifications/inbox.py`): the reader indexes `KINDS[row.action]`. An image before Increment 3 fails on a row of a new kind. The unread count and mark-read do not read the action.
- New: I3-06 ships a tolerant reader before any new kind exists. One selector, `own_supported()` next to `own_visible()` in `inbox.py`, keeps only the user's readable rows whose action is in `KINDS`. The list, the unread count, the cursor anchors, Mark read and Mark all read all use it.
- New: thus a rolled-back image never marks a row that it cannot show. After the roll forward, those rows are still unread.
- New test (I3-06): with one row of an unknown action, the list, the count and Mark all read ignore it, and the row stays unread.
- New: I3-08 and I3-09, which write the new kinds, depend on I3-06. A rollback to any image from I3-06 on keeps the inbox working. It hides the new rows until the roll forward.
- New (rollback limit): a rollback to an image before I3-06, after a new-kind row exists, breaks the inbox list. "Risks and open items" records it.
- New: one writer, `record_task_notifications()`, in `api/src/pm/modules/notifications/service.py`. It serves the move, the comment add and the assignment. `record_assignment()` keeps its rule "newly added people only" (C, NT-01).
- C (RT-04): each new row writes `notifications.changed` on the recipient's `user` topic, as assignment does now.
- New: `web/src/Inbox.tsx` shows "moved T-1042 to Blocked" and "commented on T-1042".
- New: the destination state comes from the event, that is the `to_state` of the `task.workflow_changed` activity row. The current state can describe a later move. A workflow state is a fixed value, not record content.
- C (NT-02): the display ID and the title come from the current task through the normal API. They show only when the user can read the task now.

**Bulk actions.** C (NT-01): a bulk assignee replacement notifies each newly added eligible assignee. New: the event of that notification is the `task.assignee_replaced` activity row (section e). Bulk team change and bulk archive are not workflow changes, so they notify nobody.

Rejected alternative: a `kind` column and a `comment_id` column in `notification`. The activity row already identifies the event, and the unique pair stays (recipient, activity).

### d. Task-change history

**What is shown (C, ACT-01, KX-07 P newest first).** The task page activity lists the existing actions and these new ones:

| Action (New) | Audience | `details` | Shown as |
|---|---|---|---|
| `task.comment_added` | `task_readers` | `comment_id` | "commented" |
| `task.custom_values_changed` | `task_readers` | for each key: `before` and `after`, or `edited: true` for long text | "changed Priority from High to Low" |
| `task.custom_values_removed` | `task_readers` | the removed keys only, no values | "removed the values of the fields of project P" |

- C (CF-12): a value change writes before and after values. Long text writes an edit event without the old text, as for descriptions.
- C (CF-10, CF-12): an option mapping or a type conversion writes one `task.custom_values_changed` entry for each changed task.
- C (CF-17, AC-25 rule 23): a project move writes `task.custom_values_removed` with the keys and no values. The removed values go to the administrator audit only.
- C (KX-10): a reorder writes no activity.
- C (BK-02): each bulk change writes one entry for each changed task, with the same action as the single change.

**Access to old values.**

- C (AC-22, ACT-01): old project and team labels resolve against current access. Packet 019 already redacts them.
- C (AC-25 rule 22): a reader sees `before` and `after` only for a field that the reader can read now.
- New: each `task.custom_values_changed` entry records the scope of each key at write time: `scope_project_id` for a project custom field, or null for an organisation field. The key alone is not enough, because a promotion makes a project key organisation-wide.
- C (AC-25 rule 23, CF-17, CF-14, DEC-28.1): an entry hides its values and label from every reader when its `scope_project_id` differs from the current project. This holds after a promotion of that field.
- New: an entry with a recorded project scope that equals the current project shows its values only while the field is active and readable. After a move back to that project, CF-17 says the values do not return. New: the reading code also hides entries written before the last `task.custom_values_removed` entry for that key.
- New tests (I3-12): move from P1 to P2, then promote the P1 field, then move back to P1. No ordinary reader sees a pre-move value at any step (AT-82, AT-123).
- Decision 10: entries of a retired field show the field label and "changed", without values. Recommended option A.
- New: the API stores select values as option IDs and shows the current option label. A removed option shows "(removed option)". Person values show the current name, and "inactive" where it applies (C, CF-08).
- C (ACT-01): "Restrict full audit to administrators." New: `GET /api/v1/admin/audit` with `task_id` or `field_id` returns the matching `admin_audit` rows. Only an administrator can call it. It serves AT-70 and AT-82.
- P (migration `0005`): the runtime role has `INSERT` only on `admin_audit`. New: migration `0013` grants `SELECT` on `admin_audit` to the runtime role. Only the administrator route reads it. A test asserts the exact privileges as the runtime role.
- P (`write_audit()` in `api/src/pm/auth/bootstrap.py`): it inserts the row and logs the same entry with all its details. New: `write_audit()` gets a keyword `log_details` (default true). The CF-17 removal passes false, so the log line holds the action and the IDs only. The removed values stay in the database audit only (C, CF-17, OPS-04).
- New test (I3-12): after a move, the captured log lines of the request hold no removed value.

### e. Bulk actions, handover and team retirement

**Actions in Increment 3 (C, BK-01, Decision 5).**

- Assignee replacement (Decision 6): replace person X with person Y on each selected task, or remove X. The other assignees stay.
- New: one activity action `task.assignee_replaced` records both sides of a replacement: `details` `{removed_user_id, added_user_id}`. It is the one entry for each changed task that BK-02 asks for. It also anchors the assignment notification of Y (NT-02, `uq_notification_recipient_event`).
- New: a removal without a replacement writes the existing `task.assignee_removed`. When Y is already an assignee of a task, that task gets `task.assignee_removed` for X only, and Y gets no notification.
- New: migration `0012` (I3-09) adds `task.assignee_replaced` to `ck_activity_action`. The activity reader shows it as "replaced X with Y".
- Responsible-team change.
- Bulk archive of Done tasks: Increment 4 with the archive writes (C, DEC-46.4). Decision 5 asks to confirm.
- C (BK-01): no bulk project link and no bulk workflow move.

**Routes (New).**

- `POST /api/v1/tasks/bulk/preview` with `{action, task_ids, ...}`. The answer holds the selected count, the resulting team or assignees, and a `change_revision` for each task.
- New (snapshot rule): the preview reads the projected result, the revisions and the assignees of every task in one `REPEATABLE READ, READ ONLY` transaction through the POL-01 selectors. They therefore describe one committed state.
- C (DEC-45.9): every write that changes what the task page shows raises `change_revision` under the task row lock. Main does this for edits, moves and assignee changes. The bulk route does it for each changed task.
- `POST /api/v1/tasks/bulk` with the same body and the revisions of the preview (Decision 7).
- C (BK-01): at most 100 IDs. Duplicates and more than 100 IDs give `422`.
- C (BK-01): "Select all means only the explicitly selected set". The request holds IDs only, never a filter.

**Transaction (C, BK-02, AC-28).** One `run_protected_write()` transaction:

1. Lock `disclosure_revision` `FOR UPDATE` from the start when the action is a team change: `run_protected_write(..., access_change=True)`. Then lock the affected projects (existing lock order, ARCHITECTURE.md 4.5). An assignee replacement is no access change and takes the row `FOR SHARE`, as now.
2. For a team change, lock every affected board column, on both boards, in key order (P, ARCHITECTURE.md 5.3, lock order). New: one sorted list for all selected tasks, so two bulk requests cannot deadlock.
3. Lock the selected task rows in ID order (C, DEC-29.4), with `FOR NO KEY UPDATE`, before any `UPDATE`.
4. For each task, check visibility, the action rule, destination eligibility and the LIF-03 row. For a team change, also check AC-17 and the retired-team rule (DEC-43, `_task_create()` refuses a retired team).
5. Compare each `change_revision` with the preview (Decision 7). One difference rejects the batch with `409 bulk_stale` (New code).
6. Apply the changes, write one activity entry for each task, the notifications of new assignees and the outbox events.
7. A team change raises `scope_revision` of each task. It calls `bump_disclosure_revision()` once for the batch. C (AC-25 rule 20): "A change made by a bulk action counts the same as a single change". New (round 6): each changed task gets the revision updates of the single team write (`_apply()` in `edit.py`). `detail_revision`, `change_revision` and `scope_revision` rise by 1. A `PATCH` with an `If-Match` from before the batch then gets `409 revision_conflict`. I3-09 tests it.
8. New: the one `access.changed` event of the batch holds a scope record for each changed task: `task_id`, `from_team_id`, `to_team_id` and `project_id`. Today `inboxes_affected()` in `api/src/pm/live/affected.py` reads one task scope from each event. I3-09 extends it to read every record of the list, so the inbox purge accounts for every changed task.
9. New: the batch writes `task.left_board` and `column.changed` for each task, as a single team change does (section a).

- C (BK-02): one stale, denied or invalid item rejects the whole batch. New: the error names the position of the item in the request and a reason class (`not_found`, `denied`, `stale`, `invalid`). It never names a hidden task or project. A hidden task and a missing task get the same class (AC-27 rule 4 principle).
- C (KX-04, DEC-42.4): after a team change, each card goes to the bottom of its current column on the new team board.
- C (AC-28, AT-106): the bulk team change of three tasks runs against a concurrent revocation in both orders. The existing lock on `disclosure_revision` orders them.

**Where users select tasks (Decision 8, recommended option A).**

- New: a "Select" mode on the project board and the team board. Each card gets a checkbox. A bar shows the count and the actions. The preview opens in a dialog with Cancel and Confirm.
- New: the selection holds loaded cards only. It never selects cards that the user did not see (C, BK-01).
- New: a live refetch that removes a selected card removes it from the selection with a notice.
- New components: Checkbox (a native `<input type="checkbox">` with the packet 064 tokens) and Dialog. Decision 12 asks which dialog primitive.

**Team retirement checklist (C, DEC-41.1, BK-02).**

- New: the administration team page (`web/src/AdminTeamMembers.tsx`, route `/admin/teams/{id}`) gets a "Retire team" section.
- It lists the outstanding tasks of the team: not Done and not archived (00-overview, "Outstanding task"). An administrator can read every task.
- The administrator selects up to 100 tasks and runs the bulk team change to another active team. The checklist repeats until no task is outstanding.
- Then "Retire" calls the existing `POST /api/v1/teams/{team_id}/retire`. The `409 team_has_outstanding_work` rule stays (C, DEC-41.1).
- New: `GET /api/v1/teams/{team_id}/outstanding-tasks` (administrators only, paged) feeds the list.
- C (01 section 5.1): Done tasks and history stay readable under the visibility policy. DEC-43 keeps the Done-only rule after retirement.

**Owner and assignee handover (Decision 9, recommended option A).**

- C (TK-03.P, DEC-10): ineligible or inactive assignees stay stored. They never get access (00-overview, glossary).
- C (AC-04): an owner who is suspended or not a Contributor cannot use owner powers.
- P (ON-03): `needs_active_assignee` is "state not Done and no stored assignee currently eligible". Option A builds it as a card flag and a board filter value (`assignment=needs_active`).
- P (ON-02): an administrator list of projects owned by suspended or role-ineligible people. Option A builds it read-only. The owner transfer action stays in Increment 4 (owner management, AT-19).
- C (BK-01, Decision 6): the bulk assignee replacement is the assignee handover tool.

### f. Custom fields

**Scope in Increment 3 (C, Increment 3 row, AT-54 "3 (projects, risks in 4)").**

- Both tiers on tasks: organisation task fields and project custom fields on tasks.
- All nine types (CF-03).
- Organisation fields on projects and risks/issues, project custom fields on risks/issues and "required when created" (CF-05) wait for Increment 4. New: the API refuses `record_type` other than `task` until then, with `422 record_type_not_available`.

**Storage (P, ARCHITECTURE.md 5.2, with the C parts it marks).**

- `field_definition`: `id`, `key`, `tier`, `record_type`, `project_id`, `label`, `help_text`, `type`, `settings JSONB`, `display_order`, `state`, `revision`, `required_on_create`, `show_on_cards`, `contributors_only`, `show_in_summary`, and the metadata columns.
- C (CF-04, CF-14): the key is generated, immutable and unique across both tiers. New: the form is `f_` and 6 lower-case base-32 characters, as in ARCHITECTURE.md 5.2. A collision retries.
- P (ARCHITECTURE.md 5.2): a check constraint requires `project_id` for project custom fields and forbids it for organisation fields. It allows project custom fields only on tasks and risks/issues (CF-02).
- P: select options in `settings` have stable option IDs, a label, a colour and an order. C (CF-16, DEC-28.3): person fields hold `settings.cardinality`, `single` or `multiple`.
- P: `task.custom_values JSONB NOT NULL DEFAULT '{}'`, keyed by field key, with the encoding of ARCHITECTURE.md 5.2. An absent key means empty. P (ARCHITECTURE.md 5.2): a person value is an array of distinct user IDs, with one ID for a single-person field. Only the 20-person limit and the single or multiple setting are C (CF-16, DEC-28.3).
- P: a GIN index (`jsonb_path_ops`) on `task.custom_values`.
- P: `project.card_field_keys` (CF-06). New: type `text[]`, not null, default empty.
- Rejected alternative: one value row for each task and field (an entity-attribute-value table). ARCHITECTURE.md 5.2 rejects it implicitly. It makes board filters and sorts a join for each field.

**Field type registry (P, ARCHITECTURE.md 5.2).** New module `api/src/pm/modules/fields/`. Each type is one class with a Pydantic value schema, the CF-11 limits, normalisation, a sort-key SQL expression and its filter operators. The CSV and PDF formatters come in Increment 6. The web has one folder for each type with display, editor and filter components (`web/src/fields/`).

**Validation (C, CF-11, AC-25 rules 16–18, AT-55).**

- Text 500, long text 10,000, URL 2,000 characters with `http` or `https` only. Number within ±10^15 with at most 6 decimal places. A valid date.
- Single-select: one active option. Multi-select: active options of that field, no duplicates (New).
- Person: enabled users only for a new selection (CF-08). At most 20, no duplicates, and one for a single field (CF-16).
- Checkbox: true or false.
- C (CF-11): values are plain text. The web never renders them as HTML.
- C (AC-25 rules 16 and 17): a retired field, an unknown key and a key of another project get the same `422` answer. It names the key that the request sent and discloses nothing more.
- C (AC-25 rule 18): one invalid value rejects the whole update.
- P (01 section 12.1): no silent truncation. The error names the field. New: the error names the field by the key and by the label, when the actor can read the field.

**Writing values (C / P, ARCHITECTURE.md 5.2).**

- C (D-05, CON-01): a value edit is a detail edit. It goes through `PATCH /api/v1/tasks/{task_id}` with `If-Match`.
- New: the body gets `custom_values`, an object of keys and values. A `null` value clears the key. New (round 7): a `PATCH` that changes `project_id` and `custom_values` together gets `422 link_with_detail_change`, after the authority check. Thus a value of a source key never comes back after CF-17 removes it.
- P: the SQL changes only the named keys: `custom_values || :set` and `- :cleared`. Code never reads the whole object, changes it and writes it back.
- C (CF-05): task creation stays unchanged. Decision 11 asks whether the create form offers custom fields.
- C (LIF-03): value edits are allowed in the Open state only.
- New lock order: the write locks the named field definitions `FOR SHARE` after the projects and before the board columns and the task row. The CF-10 job locks its definition `FOR UPDATE` first. Thus a value edit never stores an option that a committed mapping removed. ARCHITECTURE.md 4.5 needs this addition (Follow-ups).

**Reading values.**

- C (CF-06, KX-07): task detail returns every readable active field of the task, in display order. Organisation task fields come first, then the project custom fields of the task's project.
- C (CF-06): board cards return only the fields shown on cards. On a project board these are the organisation fields with "show on cards" and the project fields in `card_field_keys`. On a team board these are the organisation fields only.
- C (AC-25 rule 10): a field that the actor cannot read is absent, never empty. New: on tasks, every reader of the task reads its fields, because viewers never read tasks (AC-25 rules 4 and 8).
- C (CF-09): a retired field is absent from forms, cards and filters. Its values stay stored.

**Definitions: routes and authority (New routes, C authority).**

- `GET /api/v1/fields?record_type=task&project_id=`: active definitions that the actor can read (C, AC-23 rule 9, AC-24 rules 4 and 6). P (01 section 6.2): retired definitions only for the defining authority, with `state=retired`.
- `POST /api/v1/fields`: create. Organisation fields need an administrator (AC-23 rule 1). Project custom fields need the owner or an administrator (AC-24 rule 1), with the owner enabled (AC-24 rule 3).
- `PATCH /api/v1/fields/{field_id}` with `If-Match` changes the label, help text, display order, flags and number settings. It also adds, renames, colours and orders options. C (CF-09): labels can change at any time.
- New: a change of `show_on_cards` or `card_field_keys` is no access change. It writes `column.changed` on the affected boards, so open boards refetch and show the new card fields.
- C (AC-25 rule 20): setting or clearing `contributors_only` bumps `disclosure_revision` and writes `access.changed` in the same transaction. This holds for task fields too, although the mark has no read effect on them (AC-25 rule 8). The rule 20 list is complete and binding.
- `POST /api/v1/fields/{field_id}/retire` and `.../restore` (C, CF-09, AC-23 rule 3, AC-24 rule 1).
- `POST /api/v1/fields/{field_id}/promote` (C, CF-14, AC-23 rule 4).
- `POST /api/v1/fields/{field_id}/convert` with the new type, and `POST /api/v1/fields/{field_id}/options/{option_id}/remove` with the target option or empty. Both create a job (section g).
- `PUT /api/v1/projects/{project_id}/card-fields` with the keys (C, CF-06, AC-24 rule 2).
- C (AC-24 rule 6, AT-72): a user who cannot read the project gets the answer of a missing record for its definitions. A known key and an unknown key get the same answer.
- C (LIF-03, AC-24 rule 9): project custom field definition changes are denied on an archived project and allowed on a Closed project.
- C (CF-12, AC-23 rule 7): every definition change writes an administrator audit row through `write_audit()`.

**Limits (C, CF-11, AT-59).**

- 50 active organisation fields for each record type, 30 active project custom fields for each project, 100 options for each select field.
- Retired fields do not count. A restore at the limit gets `409 field_limit_reached` (New code).
- New: the create and restore transactions lock the definition set of the tier, record type and project with an advisory lock. Two concurrent creates cannot both pass the limit.

**Retire and restore (C, CF-09, AC-25 rule 20).** Only `state` changes. Each one bumps `disclosure_revision` and writes `access.changed`. C (AC-25 rule 9): a retirement never widens access to values.

**Purges after a field or role change (C, AC-29, AC-27 rule 17).**

- P (packet 028, `AccessWatcher`): an examination after an access change closes unreadable subscriptions and sends `view.refetch` to affected inboxes only.
- New: I3-15 extends the examination, because the screens hold field data from I3-15 on. It applies the affected-view check of AC-29 rule 2: a control goes only to a view that showed the field.
  - A retired organisation task field affects every task subscription, because the task page shows every active field. It affects a board subscription only when the field was eligible there for cards, filters or Sort by. Eligibility follows the field type and flags: "show on cards", a filterable type (CF-13) or a sortable type (CF-15). A long-text field with "show on cards" off affects no board.
  - New (round 7): eligibility counts only the features that the board has at that deploy. Before I3-17, a board has no custom field filters or Sort by, so only card display counts. For project cards, the check reads `project.card_field_keys`. Test (I3-15 and I3-17): a sortable field with card display off sends no control before I3-17 and sends one after it.
  - A retired project custom field affects the task subscriptions of that project's tasks. It also affects that project's board, which offers the field for filters and sorting. It never affects a team board, because team boards never offer project fields (CF-06, AC-24 rule 7). The same eligibility rule applies to that board.
  - C (AC-29 rule 3): the client removes the field's values and filter options. It also removes a selected filter value of the field and a sort by the field. A removed sort returns the manual order with a notice (P, ARCHITECTURE.md 5.3).
  - A `contributors_only` change on a task field affects no view, because the mark has no read effect on task fields (AC-25 rule 8). The bump still happens.
- New: I3-06 extends it for comments. An administrator who loses the role can no longer read hidden comment bodies. Only the open task subscriptions of that user whose task has a hidden comment get `view.refetch` (AC-29 rule 2).
- C (AC-29 rules 3 to 5): the client drops the cached field values and comment bodies, open editor values of the field and queued refetches. Every tab of the session applies the same purge.
- New: each tab keeps a purge generation number. The client discards a response to a request that it sent before the purge. New (round 7): the tabs share purges over a separate channel, not over `SESSION_CHANNEL`. `openSessionSignal()` in `web/src/sessionSignal.ts` sends every message to the session check. A purge message names only the view and never ends a session. Test (I3-06): a sibling tab that the purge does not affect stays signed in, also when `/me` fails.
- New tests: a retired field leaves an open task page and a board card. A downgraded administrator's open task page loses a hidden body, in two tabs. An unaffected connection gets no control frame. The cases are a team board during a project field retirement and a task page during a `contributors_only` change. A task page with no hidden comment during a downgrade is the third case. A board that filters or sorts by a field that is not on its cards loses that filter and sort when the field retires. A retired long-text field with "show on cards" off sends no control frame to any board.

**Type change and option removal (C, CF-10).**

- Allowed conversions: text to long text, single-select to multi-select, number to text, date to text, single person to multiple people.
- Every other change gets `422 field_type_change_not_allowed` (New code) with the message that a new field is necessary (C, CF-10, AT-58, AT-122).
- Removing an option that has values needs a target option or empty. Renaming an option changes no stored value.
- C (CF-10): the change runs as one job in one transaction (section g).

**Promotion (C, CF-14, AC-24 rule 10, DEC-28.1).**

- An administrator promotes a project custom field on tasks. `tier` becomes `organisation` and `project_id` becomes null. The key and the stored values stay.
- C (AC-24 rule 10): the preview states that the label and the options become visible across the organisation.
- New: the promotion request sends the field `revision` of the preview in `If-Match`. A label or option change after the preview gives `409 revision_conflict`, and the administrator sees a new preview.
- C (CF-11): the server refuses the promotion when the organisation fields on tasks are at their limit.
- C (AC-25 rule 20): the promotion bumps `disclosure_revision`.
- C (CF-14, DEC-28.1): values that CF-17 removed never come back, because they are not on the task.
- New: the key leaves `card_field_keys`, and `show_on_cards` starts off. The administrator decides it for all boards.

**Person fields and the picker (C, CF-16, AC-26).**

- P (ARCHITECTURE.md 5.2): `GET /api/v1/people?q=`, 20 for each page. New: the request also names the field and the task, or the project and `record_type=task` for a new task.
- C (AC-26 rule 8): the server checks edit authority for that field on that record. Other requests get the answer of a missing record.
- C (CF-16, AC-26 rule 9): each result holds the user ID, the name and the team names only. No email, role, account state or project membership.
- C (CF-08, AC-26 rules 1 and 6): only enabled users. A stored inactive person shows as inactive. The server rejects a new selection of an inactive person.
- C (CF-16): searching by name, with pages. P (01 section 12.1): the page limits.
- C (AC-26 rule 3, AT-80): a selection grants no access, adds nothing to My tasks and sends no notification.

**Project move (C, CF-17, DEC-28.1, AT-123).**

- New: `link_values()` in `api/src/pm/modules/tasks/link.py` also removes the keys of the source project's custom fields: `custom_values - :keys` (P, DEC-37.5).
- C (CF-17): the same transaction writes the removed values to `admin_audit` and `task.custom_values_removed` without values to activity.
- C (AC-29, AC-25 rule 23): after a move, the task page stays readable but loses the source project's values and their history. New: I3-12 delivers the purge. The task topic event of the move makes the client clear those values, their activity entries and any draft of them before the refetch. It discards responses to earlier requests. A failed refetch shows the error state, never the old data.
- New (round 7): the `access.changed` payload of a link (`link_change()` in `api/src/pm/modules/tasks/link.py`) also carries `from_project_id`. `undo()` in `api/src/pm/live/affected.py` then restores the source project scope, so it detects an inbox that lost the task. That inbox gets `view.refetch`. Test (I3-08): an inbox with a status, a comment and an assignment notification of the task loses them after a move to an unreadable project.
- C (CF-17): a move to no project also removes them. A move back does not restore them.
- C (CF-17): the preview already states the removal (`TaskProjectLink.tsx`, packet 043).
- C (CF-17, DEC-28): organisation field values stay.

**Board filter and Sort by (C, CF-13, CF-15, KX-11, AT-61, AT-97, AT-99).**

- Filterable types: single-select, multi-select, person, checkbox, date range and number range. Not text, long text or URL.
- Forms: options with OR (C, KX-03). Multi-select and person match any selected value. Checkbox true or false. Ranges are inclusive. New: these board forms copy the report forms of RCF-01 and RCF-07.
- New parameters: `cf.<key>` holds option IDs, user IDs or `true`/`false`. `cf.<key>.from` and `cf.<key>.to` hold a date or number range. At most 10 custom field filters for each request (Decision 13).
- C (DEC-29.5, AC-29 rule 10): the page address holds keys and option or user IDs only. Date and number ranges stay in page memory, as the text filter does.
- C (KX-01, AT-61): filtered column counts come before pagination. `filter_digest()` covers the custom field filters.
- Sortable types: text, URL, number, date, checkbox, single-select (option order) and person (first display name alphabetically, DEC-27). Not long text or multi-select.
- C (CF-15, AT-97): empty values come last in both directions. Ties break on `id`. The keyset cursor handles the empty group explicitly (P, ARCHITECTURE.md 5.3).
- C (KX-11): a team board offers organisation task fields only. A project board also offers its project custom fields. It also offers fields that are not on cards (DEC-27).
- P (ARCHITECTURE.md 5.3): a retired or unreadable field in the address falls back to the manual order with a notice.
- C (CF-13, FND-01): search does not search custom field values. No change to `GET /api/v1/search`.
- P (ARCHITECTURE.md 5.3): no expression index up front. FIX-02 measurements decide (I3-20).

**Administration screens (C, 01 section 6.1, CF-01, DEC-15).**

- New: "Fields" in the administration navigation (`AdminNav.tsx`, route `/admin/fields`). It lists the organisation task fields with type, state and flags.
- New: "Project fields" on the project board, for the owner and administrators. It lists the project's custom fields and the "show on cards" choices.
- New: one field form for both tiers: label, type, help text, options with a colour, number settings, person cardinality and flags. Then retire, restore, promote, convert and remove option actions, each with a confirmation dialog.
- New: option colours come from a fixed palette of theme tokens. The API accepts a palette name only, never free CSS (CSP-01).
- New: a pending CF-10 job shows "Applying the change" on the field. Until the job ends, the API refuses other changes of the field with `409 field_change_pending`.
- New: the screens reuse Card, Button, Input, Textarea, NativeSelect, Label, Badge and Collapsible of packet 064, plus the new Checkbox and Dialog.

### g. The job worker (ADR-0008)

**Does Increment 3 need ADR-0008?** Yes, for CF-10.

- C (AT-58): "A background job must apply the mapping to all affected records in one database transaction (CF-10)."
- C / P (Increment 3 row): "the durable job worker (P: the proposed Procrastinate library ...) runs select-option removal mapping (CF-10)".
- C (DEC-45.4): "ADR-0008 stays Proposed until the first job needs it." The CF-10 job is that first job.
- Bulk actions do not need the worker. C (BK-01): at most 100 tasks, so one request transaction is short.
- New: the owner of a bulk action is the requesting actor. It has no attempts of its own. `run_protected_write()` retries a deadlock or a lock timeout at most 3 times (`MAX_RETRIES`), then answers `503`, and nothing commits. New: the bulk transaction passes the same `timeouts` argument to `run_protected_write()`, so `lock_timeout` 2 s and `statement_timeout` 30 s apply before the first lock. I3-09 and I3-19 test this with the disclosure lock held by another transaction.

**Recommendation (Decision 1, option A).** David accepts ADR-0008 and Procrastinate. The build follows ADR-0008 and ARCHITECTURE.md 7:

- New runtime dependency `procrastinate==3.12.0` (Decision 2). It moves from the `spike` group to `dependencies` in `pyproject.toml`. It brings `croniter`, `python-dateutil`, `asgiref` and `psycopg-pool`, which `uv.lock` already lists for the spike.
- P (ARCHITECTURE.md 12.1, `worker` row): a Compose service `worker` on the same image, with one Procrastinate worker process on the `default` queue.
- P (ADR-0008 item 3, ARCHITECTURE.md 6.2): the outbox relay with the jobs consumer only. Its cursor is in `outbox_relay_progress`. It creates the jobs and advances the cursor in one transaction on its own connection, with `outbox_job_effect` as the guard (spike validation 6: Pass).
- P (ARCHITECTURE.md 5.5, spec 025 section c): the outbox purge of the API keeps the rows after the jobs consumer cursor. New: `purge_outbox()` reads that cursor.
- C (DEC-45.17): the API process runs the outbox, notification and session purges until the worker exists. New: they stay in the API process after the worker exists, as a proposal. DEC-45.17 leaves their move to a later decision, and the DEC docs packet records this proposal.
- New: an Alembic migration applies the Procrastinate schema of the pinned version from the schema file of the package. A later Procrastinate upgrade needs its own Alembic migration.
- New: the worker uses the runtime role. The migration grants it the Procrastinate tables and functions. No new database role.

**The CF-10 job (C, CF-10, AT-58, AT-60, AT-120).**

1. The request transaction checks the authority (C, CF-10: administrator for organisation fields, owner or administrator for project fields). It writes a `field_change` row (`pending_dispatch`) and the outbox event `field.change_requested`.
   - New (admission): a partial unique index allows one `field_change` row in `pending_dispatch`, `dispatched` or `running` for each field. A second request gets `409 field_change_pending`.
2. New (states): a row starts `pending_dispatch`, with no job ID. The jobs consumer creates the Procrastinate job `apply_field_change` on the `default` queue. In the same transaction it locks the row and checks that it is still `pending_dispatch`. Then it stores the job ID and sets `dispatched` (spike validation 6). The relay is the only writer of a first job ID.
3. New (claim, job-ID fencing): Procrastinate 3.12.0 (`uv.lock`) stores `attempts` with the default 0. It raises it only when a `doing` job ends or is retried (`schema.sql`). The running execution number of a job is therefore `attempts + 1`, here `:run`.
   - The claim, in one short transaction with the row `FOR UPDATE`: `UPDATE field_change SET state = 'running', runs = runs + 1, job_attempt = :run WHERE id = :id AND procrastinate_job_id = :job_id AND job_attempt < :run AND runs < 3 AND state IN ('dispatched', 'running')`. No row: the execution stops at once.
   - `runs` is the run count of the row, kept in the application row itself. It only rises. A replacement job never resets it.
   - `job_attempt` fences the executions of one job. A late claim by an older execution of the same job changes nothing.
4. The job opens one transaction through `run_protected_write()`. New (timeouts): `run_protected_write()` locks `disclosure_revision` before the caller's work, so the settings must come first. A new `timeouts` argument of the helper runs `SET LOCAL lock_timeout = '2s'`, `SET LOCAL statement_timeout = '120s'` and `SET LOCAL idle_in_transaction_session_timeout = '5s'`. On main, `lock_timeout` is set only at outbox publication (`SET_LOCK_TIMEOUT` in `api/src/pm/live/outbox.py`, applied in `publish()`). The hand-off sets the idle backstop (`SET_BACKSTOP` in `api/src/pm/live/handoff.py`).
   - Then it locks `disclosure_revision`, the project of a project field, and the definition row `FOR UPDATE`.
5. C (CF-10, AC-23 rule 6, AC-28): it reloads the requesting actor and checks the authority again. C (LIF-03): for a project field it checks the project state. A denial rolls the transaction back. A second short transaction marks the row `failed` with the same fence as step 6, so a stale execution cannot mark it.
6. New (fencing check first): it checks that the row still has its `procrastinate_job_id`, `job_attempt` and `state = 'running'`, with `FOR UPDATE` on the `field_change` row. On a mismatch, it raises, and the transaction rolls back before any value or outbox row is written.
7. New (lock order, C DEC-29.4): it locks the affected task rows in ID order: `SELECT id FROM task WHERE custom_values ? :key ORDER BY id FOR NO KEY UPDATE`. Reorder and the bulk route lock task rows in the same order, so they cannot deadlock with the job.
8. It updates the affected key with one `UPDATE` on those rows. It raises `detail_revision` and `change_revision` of each changed task (P, ARCHITECTURE.md 5.2).
9. It writes one `task.custom_values_changed` entry for each changed task (C, CF-12) and changes the definition.
10. It marks the row `done` and adds the live events (below). `publish()` writes the outbox rows last, after the fencing check of step 6, just before the commit.

- C (CF-10): a reader sees all old values or all new values, never a mix. One transaction guarantees it.
- C (LIF-03 note): a change on an organisation field updates values on records in every state. It is a definition change.
- C (CF-10): "Mapping a value of a 'required when created' field to empty does not make the record invalid." This applies in Increment 4.
- P (ADR-0008 item 3): the job is idempotent. The claim and the compare-and-set decide which attempt acts.
- New (recovery, as DEC-34.1 for exports): an obsolete attempt can complete the shared Procrastinate job while a newer attempt runs (`docs/reviews/adr-0008-spike.md`, section 3.1, item 1). Procrastinate 3.12.0 retries only a job in `doing` or `failed` (`procrastinate_retry_job` in its `schema.sql`). A `succeeded` job cannot be retried.
- New (reconciliation): a periodic check on the `default` queue reads each `dispatched` or `running` row whose job has ended or is missing. Ended means `succeeded`, `failed`, `cancelled` or `aborted`. A job in `todo` or `doing` is left alone, because `todo` includes a normally scheduled retry.
- New: a `pending_dispatch` row is never replaced. Only the relay dispatches it. A row in `pending_dispatch` for more than 10 minutes raises an operator alert (New, for the monitoring of ARCHITECTURE.md 13).
- New (atomic replacement): in one transaction, the check locks the row `FOR UPDATE` and reads it again. It acts only when the state, the job ID and `job_attempt` still equal what it read, and the job has ended or is missing.
  - An ended job in `succeeded` or `failed`: the check adds 1 to `runs` only when its last execution did not complete its claim (`job_attempt < attempts`). A claimed execution counted its run at the claim. (revised 2026-12-25, packet 113) A job in `cancelled` or `aborted` is terminal. The row becomes `failed` and is never requeued.
  - A missing job: the execution count cannot be established. The row becomes `failed` with a safe reason, and the administrator can submit the change again.
  - Then, below the budget, it defers a new job on the same connection (`configure(connection=...)`, spike validation 6). It stores its ID and sets `job_attempt` to 0 and `dispatched`. At the budget, it sets `failed`.
- New: the nightly Procrastinate clean-up keeps every job row that an active `field_change` names. A missing job is therefore an operator action, and the row ends `failed` at the budget at the latest.
- New (budget): at most 3 runs for each row (`runs`), across all job IDs. The count only rises. The stalled-job task checks it. At the budget, or when the remaining budget cannot be established, the row becomes `failed`. The field then accepts changes again.
- New tests (I3-19): an attempt stopped with `SIGSTOP` while a second attempt runs, then resumed. Only one attempt changes values, and no outbox row comes from the obsolete one. An obsolete completion followed by the death of the newer attempt: the check replaces the job, and the field ends `done`. A worker killed on every claim ends `failed` after 3 claims on one job ID. A real job gets 3 executions: `RetryStrategy(max_attempts=2)` and the stalled-job rule. (revised 2026-12-25, packet 113) A scheduled retry in `todo` is not replaced. The first claim of a new job (`attempts` 0) succeeds. A death before the claim counts one run at reconciliation. A worker stops after the fencing check and the task locks. The database ends its session within the idle timeout, and a task edit then proceeds. A `pending_dispatch` row is not replaced. A missing job ends `failed`. A cancelled job ends `failed` and is not requeued. Three runs across two job IDs end `failed`.
- P (ARCHITECTURE.md 5.2): open editors with an old `detail_revision` get a conflict on save. They never overwrite the converted value.
- P (ARCHITECTURE.md 5.2): "At 50,000 tasks this takes seconds." C (CF-10): batching only if measurement shows a need.
- New (accepted by David on 2026-12-25, packet 117): the measured edit wait of a CF-10 job on 50,000 tasks stays.
  - Packet 112: the job ran 7,958 ms, and the longest edit probe waited 7,377 ms. Packet 114: 6,309 ms and 5,715 ms.
  - The target is 95% of edits within 1,000 ms (C, 04 section 5, "Write response"). A conversion is a rare administrator action.
  - Batching and a change of the GIN index `ix_task_custom_values` are not made.
  - The task page shows "Waiting for the worker" or "Applying the change" next to the field value and disables its Set control. The task page and the field list read again until the change ends.
  - The deviation from 04 section 5 needs a DEC entry. The approver is to record. The PR draft of packet 117 holds the draft text.

**Live events of the job (Decision 14, recommended option A).**

- New: the job writes one outbox event, `field.values_changed`, with the changed task IDs grouped by board column. The hub expands it into `column.changed` frames, one for each board column and recipient. `task.changed` frames go to open task pages of changed tasks.
- C (AC-27 entitlement rule, DEC-29.3): a column frame goes only to a recipient who can read at least one changed task of that column. The check runs at hand-off, under the `disclosure_revision` row lock.
- New: the screening of section a applies to these frames before they enter the queue.
- New: the check is one `EXISTS` query over the visible tasks of the recipient, with the column's task IDs as one array parameter. It never falls back to a board check (section a, "Frame checks through coalescing"). I3-20 measures it at 50,000 tasks.
- New (round 7): the grouped event keeps the originating scope of each change: the project and team of the task when the job changed it.
- New (round 8): at hand-off, a frame from a CF-10 change reaches a watcher only when the watcher passes both checks for the same task. These are current task access and access to the originating scope (`old_scope`).
- New (round 8): the OR rule of `_passes()` in `api/src/pm/live/checks.py` (current access or old-scope access) does not apply to these frames. A task that moved later therefore never carries an earlier restricted change to a watcher.
- New test (I3-19): a task moves from a restricted project to a project that the team board watcher can read. The earlier frame from the restricted project is absent for that watcher (AC-27 rules 7 and 14).
- Reason: one outbox row keeps the outbox lock short (C, DEC-37.10). One row for each task holds the lock for 50,000 inserts. Then other writers can reach `lock_timeout` and get `503`.
- Rejected alternative B: one outbox event for each changed task. It is simple, and `OutQueue` folds the frames. But it holds the commit lock for the whole insert.

**Effect on ADR-0008.** The DEC docs packet sets Status Accepted, if David chooses option A. The CF-10 job adds no new decision to ADR-0008. It is already in "Context" and in the `default` queue. The export items of the spike (validations 5, 8 and 10, DEC-34) stay for Increment 6. They do not block CF-10, because the CF-10 job renders nothing and stores no file.

**What the spike found (`docs/reviews/adr-0008-spike.md`).**

- Pass: points 1, 2, 3, 4, 6, 7 and 9. These cover the stack, the kill tests, the periodic tasks, the external connection and the start-up catch-up. CF-10 needs exactly these.
- Partial: point 5. Fail: points 8 and 10. All three are export cases. DEC-34 answers them for Increment 6.
- Observation 2: the stalled-job retry does not apply the retry strategy. New: the worker's stalled-job task checks the attempt budget itself (P, ARCHITECTURE.md 7.3). The CF-10 job uses at most 3 attempts (New).
- Observation 5: the outbox lock wait under a burst. Decision 14 keeps the job's insert small for this reason.

### h. KX-07 usable position (DEC-47.17)

- C (DEC-47.17): Back to board restores the scroll position and the loaded pages.
- C (DEC-29.5, AC-29 rule 10): the history state holds IDs, field keys, workflow states and sort direction only. No names, titles or typed values.
- C (KX-07, DEC-29.5): the history state of `BoardReturn` in `web/src/route.ts` keeps its present content: the project ID and the filter and sort keys. It gets no count and no scroll offset.
- New (Decision 15, option A): a session-bound memory store in the tab holds the position. For each board visit it keeps the number of loaded cards of each column, the ID of the first visible card and the scroll offset. The key is a random ID in the history state.
- New: the store lives in page memory only, never in browser storage. Sign-out, session expiry and an account switch clear it with the other caches (C, AC-29 rule 7). It holds at most 20 board visits.
- New: on Back to board, the client reads the store. When the entry is gone, for example after a reload, the board opens at the top with the restored filters and sort.
- New: the client requests each column with `limit` equal to the loaded count, at most 200 (`MAX_LIMIT`). Above 200, it loads further pages until it reaches the count. Then it scrolls the anchor card into view, or uses the stored offset when the anchor is gone. A saved count of 0 uses the default page size of 50 (`DEFAULT_LIMIT`), because the column route requires `limit >= 1` (`Limit` in `api/src/pm/modules/boards/router.py`). I3-04 tests this case.
- C (KX-04 paging guarantees): the server decides the order. The client never computes the window.
- C (AC-29 rule 7): sign-out and account switch clear the history state, as now (packet 034). `withAccount()` already binds the state to the account.
- New: the same return state serves the project board and the team board.

### i. Migrations

Main is at `0010`. The next free revisions, in build order:

| Revision | Packet | Content |
|---|---|---|
| `0011` | I3-06 | Table `task_comment` with `ck_task_comment_body` and `ix_task_comment_task`. Column `task.discussion_revision` (`bigint`, not null, default 1). `ck_activity_action` adds `task.comment_added`. Grants to the runtime role: `SELECT, INSERT, UPDATE` on `task_comment`. The new `task` column needs no grant, because `0004` grants `SELECT, INSERT, UPDATE` on `task` |
| `0012` | I3-09 | `ck_activity_action` adds `task.assignee_replaced`. No grant, because `0004` grants `SELECT, INSERT` on `activity` |
| `0013` | I3-11 | Table `field_definition` with its checks and the index on (`tier`, `record_type`, `project_id`, `state`, `display_order`). `task.custom_values` and its GIN index. `project.card_field_keys`. `ck_activity_action` adds `task.custom_values_changed` and `task.custom_values_removed`. Grants to the runtime role: `SELECT, INSERT, UPDATE` on `field_definition`, and `SELECT` on `admin_audit` (it has `INSERT` only since `0005`). The new `task` and `project` columns need no grant (`0003`, `0004`) |
| `0014` | I3-18 | The Procrastinate 3.12.0 schema: its `schema.sql`, frozen as a file next to the migration, run with `op.execute()` on Alembic's migration connection, in the migration transaction. It creates `procrastinate_workers`, `procrastinate_jobs`, `procrastinate_periodic_defers` and `procrastinate_events`. The spike's `apply_schema(dsn)` opened its own connection, so this migration does not use it. Tables `outbox_relay_progress` (`consumer` primary key, `last_pos`) and `outbox_job_effect` (`event_id`, `job_kind`, unique together). Grants to the runtime role: `SELECT, INSERT, UPDATE, DELETE` on the four `procrastinate_` tables, `USAGE` on their sequences and `EXECUTE` on the `procrastinate_` functions. `SELECT, INSERT, UPDATE` on `outbox_relay_progress`. `SELECT, INSERT` on `outbox_job_effect` |
| `0015` | I3-19 | Table `field_change` (`id`, `field_id`, `kind`, `request JSONB`, `state`, `runs`, `job_attempt`, `procrastinate_job_id`, `actor_id`, `created_at`, `finished_at`, `error`). Partial unique index `uq_field_change_active` on `field_id` where `state` is `pending_dispatch`, `dispatched` or `running`. Columns `runs` and `job_attempt` (integers, default 0). `ck_outbox_event_type` adds `field.change_requested` and `field.values_changed`. Grants to the runtime role: `SELECT, INSERT, UPDATE` on `field_change` |

- P (migration practice, `0006` and `0009`): a downgrade restores an older check constraint as `NOT VALID`, so a downgrade deletes no history.
- P (`0005` docstring): when two packets take the same revision number, the packet that merges second renumbers at rebase.
- New: each migration test asserts the exact runtime privileges, as `test_runtime_role_access_privileges` does now.
- New (I3-18 test): an injected failure after the schema statements and before the revision update. The whole migration rolls back, no `procrastinate_` object remains, and a second run succeeds.
- New (rollback limits): every migration adds tables, columns or check values. An older image ignores them, so an image rollback needs no downgrade. A downgrade of `0011`, `0013` or `0014` drops comments, definitions or queued jobs. The runbook therefore allows an image rollback, not a schema downgrade, once these tables hold data.
- New (rollback floors): an older image can lose data or skip a safeguard. Each floor applies from the moment its data first exists:
  - I3-06, once a comment or a notification of a new kind exists. Older images have no link check for comments and no tolerant inbox reader.
  - I3-12, once a custom field value exists. Older images move a task without the CF-17 removal, and a later promotion can show a retained value.
  - I3-19, once a `field_change` exists. The I3-18 relay has no handler for `field.change_requested`. Like the spike relay (`JOB_KINDS.get(event_type, ())` in `spikes/adr-0008/spike0008/relay.py`), it passes over the event, and the purge can then delete it.
- New: the floor is the highest floor whose data exists. A rollback below it needs a DEC and a data repair first.
- New test (I3-19): roll back to the I3-19 image with a request in `pending_dispatch`, then forward. The relay dispatches the request, and the field ends `done`.
- New: team boards, notifications and KX-07 need no migration. Bulk actions need `0012` for `task.assignee_replaced`, and that migration ships in I3-09 with its writer.
- Rejected alternative: one migration for all of Increment 3. It couples unrelated packets and their reviews.

### j. Limits, performance and failure modes

**Limits.**

| Limit | Value | Basis |
|---|---|---|
| Bulk selection | 100 task IDs | C (BK-01) |
| Comment body | 10,000 characters | P (01 section 12.1). Decision 13 |
| Comments page | 50, at most 200 | P (01 section 12.1) |
| Custom field definitions | 50 organisation, 30 for each project, 100 options | C (CF-11) |
| Custom field values | Text 500, long text 10,000, URL 2,000, number ±10^15 and 6 decimals, person 20 | C (CF-11, CF-16) |
| Field label, help text, option label | 100, 500 and 100 characters | New. Decision 13 |
| Custom field filters for each board request | 10 | New. Decision 13 |
| Values in one select or person filter | 50 | New, as the repeated `assignee` and `team` parameters of the project board now |
| Person picker page | 20 | P (ARCHITECTURE.md 5.2) |
| CF-10 job attempts | 3 | New |
| Board column page | 50, at most 200 | C (KX-04), P (12.1) |

**Performance.**

- C (04 section 5, page response): 95% of board, task-detail and My tasks loads within 2 seconds at the FIX-02 workload. The mix includes custom field sorts and range filters, deep pages, skewed data and dense custom fields.
- C (04, write response): 95% of edits, comments and moves acknowledged within 1 second. A bulk action is not an ordinary edit. New: the target for a 100-task bulk action is 3 seconds, as a measurement goal only.
- C (live update delivery, AT-130): the team board joins the AT-130 sample. Answered 2026-12-20, DEC-50.3 A: Increment 3 acceptance measures the team board and two-board samples.
- New: I3-20 extends the FIX-02 generator with the custom field data of FIX-02 (C, FIX-02, DEC-16). For Increment 3 these are 50 active organisation task fields, 30 project fields on the largest board and one select field with 100 options. It measures the team board and the custom field sorts and filters.
- P (ARCHITECTURE.md 5.2): the GIN index serves select, multi-select, person and checkbox filters. Range filters use the sort-key expression. Expression indexes come only after measurement.

**Failure modes.**

| Failure | Effect | Handling |
|---|---|---|
| Worker down | CF-10 changes wait in `pending_dispatch` or `dispatched` | New: the field shows "Waiting for the worker". The API refuses other changes of that field. `/readyz` stays PostgreSQL only (P, ARCHITECTURE.md 13) |
| CF-10 job fails or is denied | No value changes (one transaction) | New: `field_change` becomes `failed` with a safe reason. The administrator can retry or cancel |
| CF-10 job on a large field | Long transaction, row locks on many tasks | New: value edits of those tasks wait. A value edit sets `SET LOCAL lock_timeout = '2s'` before its task lock, so it gets a retryable `503` instead of a long wait. The job's own timeouts bound the wait |
| Bulk batch with one bad item | Nothing changes | C (BK-02). The preview shows the reason class and the position |
| Bulk team change against a revocation | Ordered by `disclosure_revision` | C (AC-28, AT-106) |
| Team board viewer loses one project | Cards of that project leave | C (AC-29): `view.refetch`, purge of cached cards and editor data |
| Concurrent comment edits | Second edit gets `409` | P (CON-01). The unsaved text stays |
| Option removed while an editor is open | Save gets `409 revision_conflict` | P (ARCHITECTURE.md 5.2) |
| Outbox lock wait | Writers wait at commit | C (DEC-37.10). Decision 14 keeps the job's insert to one row |
| Relay cursor behind | Jobs wait, live events do not | C (DEC-45.3): the live path does not use the relay |

## Build plan

The labels I3-01 to I3-23 are placeholders. Hermes gives each packet the next free prefix when it starts. Each packet is the size of packet 029 or smaller. The DEC docs packet with David's answers comes first.

"PR" says which packets can share one pull request. David's rule: small related packets can share one PR. Large or risky packets keep their own.

| Packet | Scope | Migration | AT-nn | Depends on | PR |
|---|---|---|---|---|---|
| I3-00 DEC docs packet | Records the answers as a DEC. Applies the follow-up document changes | None | None | David's answers | Own |
| I3-01 Team board read API | The five team board routes of section a. `_Scope` for both boards. Project and origin filters. Standard sort. Done window. DEC-40 check | None | AT-04, AT-06 (team), AT-11 (team), AT-16, AT-41 (team board) | I3-00 | Own |
| I3-02 Team board screen | Route `/teams/{id}`. Navigation. Filters, sort, Done window, phones. Task create from a team board (KX-06) | None | AT-04, AT-06, AT-09 (status), AT-10 | I3-01 | Own |
| I3-03 Team board drag and reorder | Drag, drop position and the reorder controls on the team board. Tests of the existing `board: team` paths, with and without an active sort | None | AT-95 (team), AT-139 (team), AT-92 (team, P part) | I3-02 | With I3-04 |
| I3-04 KX-07 usable position | Loaded pages and scroll on Back to board from the session-bound memory store, for both boards | None | KX-07 usable position (DEC-47.17). No AT-nn names it | I3-02 | With I3-03 |
| I3-05 Live team board | `team-board` topic, fan-out, `task.left_board` for team and project-link moves, task checks through coalescing, `AccessWatcher` and the web subscription | None | AT-62 (team), AT-83 (team board), AT-84, AT-86 (departure), AT-92 (team), AT-100 (team run), AT-104, AT-107 (team board) | I3-03 | Own (risky) |
| I3-06 Comments API | `task_comment`, revisions, comment routes, hide and unhide, activity, the `comments` change. Downgrade purge, tolerant inbox reader. Server link preview, token and both save checks. Client: token, preview and the hidden-comment purge | `0011` | AT-08, AT-10 (comments), AT-15 (comments), AT-18 (comments), AT-29, AT-38 (comments), AT-41 (discussion), AT-87 (comment part), AT-95 bullet 5 (regression), AT-105 (preview) | I3-00 | Own |
| I3-07 Comments screen | Discussion on the task page. Edit, hide, unhide. Comment screens on the task page | None | AT-08, AT-29, AT-31 (comment journey) | I3-06 | With I3-08 |
| I3-08 Status and comment notifications | `STATUS` and `COMMENT` kinds, `record_task_notifications()`, inbox labels | None | AT-64 (comment part), NT-01 status and comment parts, AT-84 (comment case on project and team boards) | I3-06, I3-05 | With I3-07 |
| I3-09 Bulk actions API | Preview and bulk routes, the transaction of section e with one bump and a scope record for each task, `task.assignee_replaced`, outstanding-tasks route | `0012` | AT-106 (bulk team change), BK-01, BK-02 cases | I3-06 (tolerant inbox reader), I3-05 (team board departure events) | Own (risky) |
| I3-10 Bulk selection and retirement checklist | Select mode on both boards, Checkbox, Dialog, the retirement checklist, the handover flags of Decision 9 | None | DEC-41.1 checklist, ON-02 and ON-03 P cases | I3-09, I3-03 | Own |
| I3-11 Field definitions API | `field_definition`, definition routes, limits, retire, restore, promotion, card fields, audit and the audit read route with its `SELECT` grant | `0013` | AT-54 (tasks), AT-57, AT-59, AT-60 (definition audit), AT-70, AT-71, AT-72 (definitions part), AT-78 (revision bump only) | I3-00 | Own |
| I3-12 Field values API | Type registry, validation, `custom_values` in `PATCH`, task detail fields, value activity with the key scope, CF-17 removal and its audit without logged values. Client purge of the removed values after a move. Answered 2026-12-20, DEC-52.11: task creation also accepts the optional custom field values | None | AT-55 (tasks), AT-56 (tasks, display), AT-60 (values), AT-73, AT-75, AT-79, AT-82, AT-123, AT-99 (no notifications) | I3-11 | Own |
| I3-13 Person fields and picker | Person type, `GET /api/v1/people`, inactive display, the 21-person fixture (FIX-01, N-021) | None | AT-55 (person), AT-80, AT-81, AT-122 | I3-12 | Own |
| I3-14 Field administration screens | `/admin/fields`, project fields, field form, options and colours, retire, restore, promote | None | AT-54, AT-57, AT-59 (screen cases), AT-61 (promotion preview) | I3-11 | Own |
| I3-15 Task page and card fields | Task page field section, editors for nine types, card display (CF-06). Field purges after a retirement or a `contributors_only` change. Answered 2026-12-20, DEC-52.11: the create form gets a "More fields" section, closed by default, with the task fields that the creator can write. Project custom fields appear after the project choice | None | AT-55, AT-56 (display), AT-122 (picker screen), AT-107 (field part, regression) | I3-12, I3-13, I3-05 | Own |
| I3-16 Board field filters and sort API | `cf.` parameters, digest, keyset with empty values, sort keys including the person sort, team board org-only | None | AT-61 (board filters), AT-72 (filter choices and team board part), AT-97 (custom fields), AT-99 (filter and sort) | I3-12, I3-13, I3-01 | Own |
| I3-17 Board field filters and sort screen | Filter controls for six types, Sort by entries, address rules | None | AT-61, AT-97, AT-99 (screen cases) | I3-16, I3-15 | Own |
| I3-18 Job worker foundation | Procrastinate dependency, `worker` service, relay jobs consumer, outbox purge cursor, stalled-job budget | `0014` | None. Worker tests: relay crash points, idempotent job, stalled-job budget | Decision 1, I3-11 | Own (risky) |
| I3-19 CF-10 job | `field_change`, convert and remove-option routes, admission, attempt ownership, recovery, `apply_field_change`, the grouped live event on project and team boards, the pending state on screen | `0015` | AT-58, AT-60 (mapping), AT-120 (worker job row), AT-122 (single to multiple) | I3-18, I3-12, I3-13, I3-14, I3-05 | Own (risky) |
| I3-20 FIX-01 and FIX-02 data and measurement | FIX-01 Increment 3 data (custom fields of all nine types, comments, team board tasks, the 21-person fixture of N-021). FIX-02 generator extension and a measurement of team boards, field sorts and filters and the CF-10 job lock time | None | AT-32 input data (Increment 7), the page target of 04 for the new reads | I3-17, I3-05, I3-19, I3-06 | Own |
| I3-21 Increment 3 atomic catalogue | Docs packet: the Increment 3 child cases from 06 and 03 (TEST-01), with the answers to Q3 and Q4 | None | All Increment 3 parents | I3-00, I3-20 (FIX-01 data) and the answers to Q3 and Q4 (packet 061) | Own |
| I3-22 AT-101 validation packet | AT-101 as written, with its project-link case and the N-005 reconnect case | None | AT-101 | I3-05 | Own |
| I3-23 Increment 3 acceptance run | Runs the catalogue and records the evidence | None | All | I3-01 to I3-22 | Own |

Notes:

- I3-01, I3-06 and I3-11 depend only on I3-00. They can run in parallel. I3-09 waits for I3-05 and I3-06.
- Every revision number in this spec is a proposal. Numbers follow the merge order (the `0005` rule). For example, if I3-11 merges before I3-06, I3-11 takes `0011`.
- I3-18 can start after Decision 1 and I3-11, in parallel with I3-12 to I3-17.
- I3-21 can start early, but it needs the answers to Q3 and Q4. Answered 2026-12-20, DEC-50.3 A and DEC-50.4 A. I3-23 runs after every feature and measurement packet.
- If David chooses Decision 1 B or C, I3-18 changes. "Decisions for David" gives the effect.

## Acceptance mapping

Rules:

| Rule | Packet | Note |
|---|---|---|
| SC-02, TK-01, KB-01, KB-02 | I3-01, I3-02 | |
| KX-01, KX-02, KX-04, KX-05, KX-09 (team board) | I3-01, I3-02, I3-03 | |
| KX-03 (team board filters, DEC-44.9) | I3-01, I3-02 | |
| KX-06 (team board context) | I3-02 | |
| KX-07 usable position (DEC-47.17) | I3-04 | |
| KX-07 discussion and custom field sections | I3-07, I3-15 | |
| KX-10, KX-11 (team board) | I3-03, I3-16, I3-17 | |
| CO-01, AC-09 | I3-06, I3-07 | |
| D-01, D-05 (comments append) | I3-06 | |
| NT-01 status and comment parts (DEC-42.3), NT-02 | I3-08 | Assignment part done in 019 |
| ACT-01, AC-22 (new actions) | I3-06, I3-12, I3-19 | |
| BK-01, BK-02, AC-28 rule 7 | I3-09, I3-10 | Bulk archive in Increment 4 (Decision 5) |
| Section 5.1 team retirement (DEC-41.1) | I3-09, I3-10 | |
| ON-02, ON-03 (P parts) | I3-10 | Only with Decision 9 A |
| CF-01–CF-04, CF-06–CF-09, CF-11–CF-14 (tasks) | I3-11, I3-12, I3-14, I3-15 | Projects and risks/issues in Increment 4 |
| CF-05 | none | Increment 4 ("required when created") |
| CF-10 | I3-19 | |
| CF-13, CF-15, KX-11 (custom fields) | I3-16, I3-17 | |
| CF-16, AC-26 | I3-13, I3-15 | |
| CF-17 | I3-12 | |
| AC-17, AC-18 (team board) | I3-01, I3-05 | |
| AC-19, LIF-03 rows for comments, reorder, bulk and custom fields | I3-03, I3-06, I3-09, I3-12, I3-19 | AT-120 runs in Increment 4 |
| AC-23, AC-24, AC-25 | I3-11, I3-12 | Viewer and project/risk parts in Increment 4 |
| AC-27 rules 7, 8, 10, 12 | I3-05, I3-06 | |
| AC-29 (team board) | I3-05 | |
| RT-01, RT-02 (team board) | I3-05 | Measured in AT-130. Answered 2026-12-20, DEC-50.3 A |
| RT-04 (comment notifications) | I3-08 | |
| JOB-01 durable job (CF-10) | I3-18, I3-19 | Export parts in Increment 6 |

Acceptance tests and the parts that Increment 3 owns:

| Test | Part | Packet |
|---|---|---|
| AT-04 | Whole test | I3-01, I3-02 |
| AT-06 | Team board (DEC-47.4) | I3-01, I3-02 |
| AT-08 | Whole test | I3-06, I3-07 |
| AT-09 (P) | Whole test | I3-02 (status), I3-07 (comment) |
| AT-10 | Team board part (I3-02). Comments unchanged after the team change (I3-06) | I3-02, I3-06 |
| AT-11 | Whole test | I3-01 |
| AT-15 (P) | Comments | I3-06 |
| AT-16 | Team board | I3-01 |
| AT-18 | Comments persist after a link change | I3-06 |
| AT-29 | Whole test | I3-06, I3-07 |
| AT-31 | Comment journey (DEC-47.7) | I3-07 |
| AT-38 | Comments | I3-06 |
| AT-41 | Team board and discussion | I3-01, I3-06 |
| AT-54 | Tasks | I3-11, I3-14 |
| AT-55 | Tasks | I3-12, I3-13, I3-15 |
| AT-56 | Tasks and display. Named check: a task can still be created with only the KX-06 inputs when both field tiers exist. "Required" in Increment 4. Answered 2026-12-20, DEC-52.11: the named check stays, with the optional "More fields" section in the form | I3-12, I3-15 |
| AT-57 | Forms, cards, values kept and restore (I3-11, I3-14, I3-15). Board filters (I3-16). New reports: Increment 5 | I3-11, I3-14, I3-15, I3-16 |
| AT-58 | Whole test | I3-19 |
| AT-59 | Whole test | I3-11 |
| AT-60 | Whole test (tasks) | I3-11, I3-12, I3-19 |
| AT-61 | Board filters (I3-16, I3-17). Search (I3-16, regression). Promotion and its preview (I3-11, I3-14). Promoted field in board filters (I3-16). Report filter and CSV: Increments 5 and 6 | I3-11, I3-14, I3-16, I3-17 |
| AT-62 | Team board | I3-05 |
| AT-64 | Comment notifications | I3-08 |
| AT-70, AT-71 | Whole tests | I3-11 |
| AT-72 | Definitions (I3-11). Filter choices and team board (I3-16). Search: regression, no change (I3-16). The report assertion waits for Increment 5 | I3-11, I3-16 |
| AT-73 | Whole test | I3-12 |
| AT-75 | Whole test | I3-12 |
| AT-78 | The revision bump of each trigger | I3-11 |
| AT-79 | Task, values and activity. The team CSV in Increment 6 | I3-12 |
| AT-80, AT-81 | Whole tests | I3-13 |
| AT-82 | Whole test | I3-12 |
| AT-83 | Team board subscription | I3-05 |
| AT-84 | Create, edit and move cases (I3-05). Comment case (I3-08) | I3-05, I3-08 |
| AT-86 | Team board departure | I3-05 |
| AT-87 | Hidden comment | I3-06 |
| AT-92 | Team board part and its P part | I3-03, I3-05 |
| AT-95 | Team board parts (bullets 1 to 3 and 7 on a team board) | I3-03 |
| AT-95 | Bullet 5 comments and bullet 6 team change: regression tests in I3-06 and I3-09. Answered 2026-12-20, DEC-50.4 A: the acceptance cases AT-95.12 and AT-95.13 are Increment 3 cases, and AT-95.14 (restore) is an Increment 4 case | I3-06, I3-09 |
| AT-28 | Regression: a stale comment edit is rejected with the current comment | I3-06 |
| AT-37 (P) | Regression: the comment body and field value boundaries, with no silent truncation | I3-06, I3-12 |
| AT-65, AT-66 | Regression: reconnect refetch and the idle clock on a team board | I3-05 |
| AT-97 | Custom fields and team board options (I3-16, I3-17). My tasks and search offer no custom field sort: the API refuses it (I3-16) and the screens show none (I3-17). Reports and dashboards: Increment 5 | I3-16, I3-17 |
| AT-99 | Whole test, except flags (Increment 5). Filter and sort controls on screen (I3-17) | I3-12, I3-16, I3-17 |
| AT-100 | Team board run | I3-05 |
| AT-101 | Whole test (DEC-45, condition 3) | I3-22 |
| AT-104 | Whole test | I3-05 |
| AT-105 | Comments in the confirmation | I3-06 |
| AT-106 | Bulk team change (DEC-47.2) | I3-09 |
| AT-107 | Team board part | I3-05 |
| AT-122 | Whole test | I3-13, I3-15, I3-19 |
| AT-123 | Move, preview, activity and audit, and the refused combined `PATCH` (I3-12). Board filters (I3-16). Promotion after the move (I3-12 with I3-11). CSV and PDF: Increment 6 | I3-11, I3-12, I3-16 |
| AT-139 | Team board | I3-03 |

Cases with no packet in Increment 3:

- AT-74, AT-76 and AT-77: project and risk/issue values and reports. Increments 4 and 5.
- AT-72: the report assertion (no label or option in reports). Increment 5, with the reports. I3-21 records the deferred case.
- AT-57: the new-report part. Increment 5.
- AT-54, AT-55 and AT-60: the project and risk/issue parts. Increment 4.
- AT-56: the "required when created" part (CF-05). Increment 4.
- AT-99: the attention flag part. Increment 5.
- AT-97: the check that report tables and dashboards offer no custom field sort. Increment 5.
- AT-61: the report filter (Increment 5) and the CSV column (Increment 6).
- AT-123: the CSV and PDF parts. Increment 6.
- AT-78: the export downloads. Increment 6. I3-11 tests only the revision bump.
- AT-85: the project page. Increment 4.
- AT-120: the planned increment is 4 (06 index). The Increment 3 packets enforce their LIF-03 rows, and I3-21 records the cases.
- AT-123 and AT-79: the CSV and PDF parts. Increment 6.
- AT-95.14 and AT-130.12: Increment 4. Answered 2026-12-20, DEC-50.4 A and DEC-50.3 A. AT-95.12, AT-95.13, AT-130.11 and AT-130.13 are Increment 3 cases. The Increment 3 catalogue (I3-21) records them.

## Decisions for David

Each answer is one letter. The recommended option is first.

1. **ADR-0008 and the job worker.**
   - A. Accept ADR-0008 and build the `worker` service with Procrastinate and the relay jobs consumer (recommended). AT-58 needs a background job, and the spike passed every point that CF-10 uses.
   - B. Run Procrastinate inside the API process, with no `worker` service. Less deployment work now, but ARCHITECTURE.md 12.1 and Increment 6 need the worker anyway.
   - C. Write a small job runner on `SELECT ... FOR UPDATE SKIP LOCKED`. ADR-0008 rejects it: own retries and periodic tasks.
   - Changes: ADR-0008 status, ARCHITECTURE.md 7 and 12.1, packet I3-18.
2. **New runtime dependency.**
   - A. `procrastinate==3.12.0`, pinned exactly (recommended). It is the version that the spike validated and the latest release on 2026-12-20.
   - B. No new dependency. Only with Decision 1 C.
   - Changes: `pyproject.toml`, `uv.lock`, the stack list in ARCHITECTURE.md 3.2. Dependabot covers it.
3. **Comment edit and delete rules.**
   - A. The author edits without a time limit. No delete. Administrators hide and unhide. An edit keeps no old body (recommended). It is the smallest model that meets CO-01 and AC-09.
   - B. As A, plus an administrator-only history of earlier bodies (a `task_comment_revision` table). It keeps evidence when an author edits a comment before a hide.
   - C. As A, plus an author "withdraw", shown as a placeholder.
   - Changes: CO-01 P parts, ARCHITECTURE.md 5.1 `task_comment` row, packets I3-06 and I3-07.
4. **Order of the discussion.**
   - A. Oldest first, with Load more at the end (recommended). A discussion reads from top to bottom.
   - B. Newest first, as the activity list (KX-07, P).
   - Changes: CO-01 P parts, packets I3-06 and I3-07.
5. **Bulk action scope in Increment 3.**
   - A. Assignee replacement and team change now. Bulk archive of Done tasks in Increment 4 with the archive writes (recommended). DEC-46.4 places the archive writes in Increment 4.
   - B. All three bulk actions now. Increment 3 then also builds the single archive and restore writes. This needs a DEC first, because DEC-46.4 (C) places the archive writes in Increment 4.
   - Changes: BK-01 plan, packets I3-09 and I3-10, the Increment 4 row.
6. **Meaning of "bulk assignee replacement" (BK-01).**
   - A. Replace person X with person Y on each selected task, or remove X. The other assignees stay (recommended). It is the handover case of the Increment 3 row.
   - B. Set the same complete assignee list on every selected task.
   - C. Add a list and remove a list.
   - Changes: BK-01 detail, packets I3-09 and I3-10.
7. **Bulk revision check (BK-02 "revision for every selected task").**
   - A. The `change_revision` of each task, read in the preview (recommended). Any change since the preview stops the batch, including a comment (DEC-45.9).
   - B. Every revision of each task and its assignees: the preview returns `detail_revision`, `workflow_revision`, `scope_revision` and the assignee IDs of each task. The save compares all of them for every task. A concurrent assignee change therefore also stops the batch.
   - Changes: packet I3-09.
8. **Where users select tasks for a bulk action.**
   - A. A select mode on project and team boards, plus the team retirement checklist (recommended). Users act where they see the tasks.
   - B. Checkboxes on My tasks and search results.
   - C. A separate bulk screen with its own task list.
   - Changes: packet I3-10.
9. **Owner and assignee handover support (ON-02, ON-03, P parts).**
   - A. Build the `needs_active_assignee` card flag and board filter, and a read-only administrator list of projects with an inactive owner. Owner transfer stays in Increment 4 (recommended).
   - B. Only the bulk assignee replacement. The P parts of ON-02 and ON-03 wait.
   - C. As A, plus the owner transfer action in Increment 3 (AT-19). This needs a DEC first, because the C Increment 4 row places owner management there.
   - Changes: ON-02 and ON-03 markers, packet I3-10.
10. **Activity entries of a retired field.**
    - A. Show the label and "changed", with no values (recommended). AC-25 rule 22 allows values only for a field that the reader can read now.
    - B. Show the values as before. The field is retired, not unreadable.
    - Changes: packet I3-12.
11. **Custom fields at task creation.**
    - A. Not in the create form. Values are set on the task page (recommended). CF-05 keeps quick creation unchanged.
    - B. Optional fields in the create form. This changes the confirmed KX-06 form, so it needs a DEC first.
    - Changes: packets I3-12 and I3-15.
12. **Dialog for confirmations (bulk preview, field changes).**
    - A. The Base UI Dialog through `shadcn add dialog`, after a CSP check that it injects no `<style>` element (recommended). `@base-ui/react` is already a dependency.
    - B. The native `<dialog>` element with the packet 064 tokens.
    - Changes: `web/src/components/ui/`, packets I3-10 and I3-14.
13. **Limits that the documents leave open.**
    - A. Adopt the P comment limit of 10,000 characters. Field label 100, help text 500, option label 100. At most 10 custom field filters for each board request (recommended).
    - B. Other values that David names.
    - Changes: 01 section 12.1 and CF-11 notes in the DEC docs packet.
14. **Live events of the CF-10 job.**
    - A. One grouped outbox event, expanded by the hub for each board column and recipient (recommended). The outbox commit lock stays short (DEC-37.10).
    - B. One outbox event for each changed task. Simpler, but the commit lock grows with the field size.
    - Changes: ADR-0009 event list, ARCHITECTURE.md 6.1 and 6.2, packet I3-19.
15. **KX-07 return state.**
    - A. A session-bound memory store in the tab holds the loaded counts, anchor card IDs and the scroll offset (recommended). It keeps the confirmed rule of KX-07 and DEC-29.5. A reload loses the position.
    - B. The history state holds the counts and the scroll offset. It survives a reload. It needs a DEC that revises the C history-state rule of DEC-29.5 and AC-29 rule 10 before any build.
    - Changes: ARCHITECTURE.md 6.6 "Browser state", packet I3-04.

## Risks and open items

The live-event and client-purge rules of this design are best effort at design level. The binding control is the AC-27 and AC-29 tests of each build packet. A build packet that finds a further edge case fixes it in that packet and records it in its own spec.

Open items for the build packets (round 6). The design states the obligation. The build packet closes it with code and tests:

- I3-05: screen and fold under the committed revision lock, and choose the outgoing frame at hand-off from authorised changes only.
- I3-06 and I3-12: the client purges for a hidden comment and for values that a move removes. They also apply on reconnect, in every tab and to late responses.
- I3-09 and I3-19: the `timeouts` argument of `run_protected_write()`, tested with the disclosure lock held.
- I3-18: the frozen 3.12.0 schema file and the injected-failure test.
- I3-19: the run count that only rises, and the terminal states for cancelled, aborted and missing jobs.


- Increment 2 acceptance is open. Packet 061 answers its items. A DEC-50 answer that changes a cited rule needs a change of this design in I3-00.
- `docs/reviews/increment-2-acceptance.md`, section 8, items that this design touches. This packet does not answer them:
  - item 1, catalogue Q3 (AT-130 samples on team boards) and Q4 (AT-95 comments and team change). Answered 2026-12-20, DEC-50.3 A and DEC-50.4 A
  - item 6, `run_notification_purge()`: I3-08 changes the notification module next to it
  - item 7, the session reconciliation cadence: I3-05 adds a topic to the same hub
  - item 12, the outbox lock wait on the central instance: the CF-10 job and bulk actions add writers
  - item 13, the AT-130 tail: the team board adds live traffic.
- The CF-10 job holds row locks on every affected task for its transaction. A field on 50,000 tasks blocks edits of those tasks for seconds. I3-20 measures it.
- Procrastinate schema migrations live outside Alembic in the library. A library upgrade needs a matching Alembic migration (New rule in I3-18).
- The team board adds a second board topic to every task event. The fan-out cost per event rises. I3-05 measures it with the AT-130 tool.
- AC-27 rule 18 keeps its P 5-second value.
- The grouped job event checks a recipient with one `EXISTS` query over up to 50,000 IDs at hand-off. A slow query can reach the 1-second send deadline and close the connection as a slow client. I3-20 measures it.
- Rollback: the rollback floors of section i apply. They are I3-06 once comments or new notification kinds exist, I3-12 once custom field values exist, and I3-19 once a `field_change` exists. A schema downgrade of `0011`, `0013`, `0014` or `0015` deletes data, so the runbook allows image rollbacks only.
- The screening of team board items runs one set query for each outbox read batch. I3-05 measures its cost with the AT-130 tool.
- OI-12 and OI-13 stay open. The Alembic migration role creates the Procrastinate schema (migration `0014`). The worker needs connections and its runtime grants on the central instance.

## Follow-ups

The later docs packet (I3-00) makes these document changes after David answers:

- 07-decision-register: a new DEC with the answers, and the status of ADR-0008.
- ADR-0008: Status Accepted (Decision 1 A). "Validation result" names CF-10 as the first job.
- ADR-0009: the built `team-board` topic, the `comments` change and the grouped `field.values_changed` event (Decision 14).
- ARCHITECTURE.md:
  - 3.2: Procrastinate as a runtime dependency with its pin.
  - 4.5: the field definition lock in the lock order.
  - 5.1: the `task_comment`, `field_definition`, `field_change`, `outbox_relay_progress` and `outbox_job_effect` rows, the new activity actions and the comment audit.
  - 5.2: the `card_field_keys` type, the key form, the option palette and the `field_change` state.
  - 5.5: the outbox purge keeps rows after the jobs consumer cursor.
  - 6.1: the team board topic and the `comments` change.
  - 6.6: the KX-07 session-bound position store (Decision 15).
  - 7.2: the CF-10 job row with its attempts.
  - 12.1: the `worker` row as built.
- 01-work-management:
  - the CO-01 P parts after Decisions 3 and 4
  - the section 12.1 limits after Decision 13
  - the BK-01 detail after Decisions 5 and 6
  - the ON-02 and ON-03 markers after Decision 9.
- 06-delivery-and-acceptance: the Increment 4 row names bulk archive, if Decision 5 A.
- `docs/acceptance/`: the Increment 3 catalogue (I3-21).

## Acceptance criteria

- AC1: The spec gives one recommended option and at least one rejected alternative for each real design choice. The choices include those that "Decisions for David" lists.
- AC2: Every design statement has a basis: a C rule or DEC with its ID, P text with its source, or the mark New.
- AC3: Every file, function, route, table, column, constant and setting that the spec names as existing is present on main at `2ac535e`.
- AC4: The "Readiness" section states, for each rule of 06 section 2.2 that names Increment 3, whether it is met and by which DEC.
- AC5: The build plan lists ordered packets, each the size of packet 029 or smaller, with scope, migrations, AT-nn, dependencies and the PR grouping.
- AC6: The acceptance mapping covers every rule and AT part of the Increment 3 row and of the DECs that moved work into Increment 3. It lists the cases with no packet.
- AC7: "Decisions for David" covers at least the ADR-0008 dependency and the new runtime dependency with its pin. It also covers the comment edit and delete rules and the bulk-action scope and limits. Each decision has 2-4 options, a recommendation and its effect.
- AC8: The spec states whether the design needs a new ADR, with the reason.
- AC9: The packet changes no code, test, dependency, requirement document, ARCHITECTURE.md or ADR. It adds only the spec, the test plan `docs/test-plans/065-increment-3-design.md`, the PR draft, the changelog fragment and the log file. David allows the test plan as a scope exception (PM-189 A), because `validate_pr.py` requires it.

## Security considerations

- This packet changes no code. It has no direct security impact.
- The design has security content. Reviewers must examine it:
  - Authorisation: team board entry (AC-18), comment authority (AC-09) and bulk checks inside one transaction (BK-02, AC-28). Also the field definition authority (AC-23, AC-24), the picker authority (AC-26 rule 8) and the job's actor check (AC-23 rule 6).
  - Non-disclosure: hidden project tasks on team boards, hidden comment bodies, field keys of other projects, bulk error reasons and the job's grouped live event (AC-27).
  - Input handling: comment and field values are plain text with length limits. URL fields accept `http` and `https` only. Option colours are palette names, never CSS (CSP-01).
  - Data exposure: CF-17 removed values go to the administrator audit only. The new audit read route is for administrators only.
  - Secrets: none. The worker uses the runtime role and the same configuration as the API.
  - Dependency: one new pinned runtime package (Decision 2).
  - Denial of service: bulk at most 100 tasks, filter counts bounded, the CF-10 job bounded to one field at a time.

## Edge cases

- A task on a team board belongs to a restricted project that one member can read and another cannot. Each member sees a different column total. Neither sees the other's count.
- A team change moves a task while a user drags it on the old team board. The client cancels the drag on refetch (RT-02).
- An assignee leaves the team of an operational task. The status notification skips them (AC-17), and the stored assignment stays.
- An administrator downgrades a comment author to Portfolio viewer. The author can no longer edit or read the comment (AC-09).
- A bulk team change selects a task that another user moved to Done after the preview. The task's revisions differ, so the batch is stale under Decision 7 A or B. Nothing changes, and the user reloads the preview.
- An administrator removes an option while a board filter in an open tab names it. The next request ignores the unknown option ID and shows a notice.
- An administrator promotes a project custom field while a team board is open. The field becomes available in its filters after the next load.
- A person field holds a user who is later suspended. The card shows the name with "inactive". The sort still uses the name (CF-15).

## Test guidance

- AC1, AC2, AC7 -> review of this spec and the PR draft.
- AC3 -> a search for each name on main. The test plan lists the method.
- AC4 -> review of "Readiness" against 06 section 2.2.
- AC5, AC6 -> review of the build plan and the acceptance mapping tables against the Increment 3 row, the 06 index and the catalogue, section 10.
- AC8 -> review of "Summary" and "Decision log".
- AC9 -> `git diff --name-only origin/main...HEAD`.

Cases for the build packets (New), at least three adversarial cases beyond the edge cases:

- I3-01: a crafted `project` value names a restricted project that the actor cannot read. The answer is the same as for an unknown project. A readable `project` value narrows the result, so the test shows that the parameter is read.
- I3-05: a team member without a grant to R watches the team board. 50 changes to R tasks send no frame (AT-84, AT-100).
- I3-06: a Portfolio viewer posts a comment to a known task ID. The answer is the answer of a missing task.
- I3-09: a bulk request with 100 IDs where the last one is hidden. Nothing changes, and the error class is `not_found`.
- I3-12: a `PATCH` holds a valid key and a key of another project. Nothing changes, and the error does not name the other project's field (AT-75).
- I3-19: an administrator loses the administrator role while the CF-10 job waits in the queue. The job fails with no change (AC-28).

## Decision log

- 2026-12-20: No new ADR. ARCHITECTURE.md 5.2 already holds the custom field storage model (`field_definition`, `custom_values JSONB`, the type registry). ADR-0008 covers the job worker and ADR-0009 the live path. The new choices (the grouped job event, the field definition lock) extend these and go into the DEC docs packet.
- 2026-12-20: The validator counts `log/` as code. This packet adds a log file (packet 067 rule), so it also adds a test plan. Then `.github/scripts/validate_pr.py` passes.
- 2026-12-20: The recommendation places bulk archive in Increment 4, because DEC-46.4 places the archive writes there. Decision 5 asks David.
- 2026-12-20: The build packets have placeholder labels. Hermes numbers them when each starts, as DEC-47.18 did.
- 2026-12-20 (round 2, PM-189 A): the Codex review gave 14 findings. The design now binds the link save to the previewed discussion and audience. It records the scope of each history key, grants `SELECT` on `admin_audit` and keeps removed values out of the logs. It adds the team-board departure of a project-link move and keeps task checks through coalescing. It adds the field and role purges and the eligibility join for notifications. It adds one bump with scope records for a bulk change, and attempt ownership for the CF-10 job.
- 2026-12-20 (round 2): Decision 15 A now keeps the C history-state rule. The history-state option is B and needs a DEC. Decision 7 B checks every revision of every task. Decisions 5 B and 9 C name the DEC that they need.
- 2026-12-20 (round 2): `field_change` moves to migration `0015` in I3-19, so that `0014` holds the worker only. The field purges move to I3-15, where the screens first hold field data.
- 2026-12-20 (round 3): the second Codex review gave 14 findings. The link `PATCH` cannot change the description or the title, and the token comes from one snapshot. Team board items are screened before they count in `OutQueue`. Purges reach only affected views. Team board closure re-checks `TEAM_BOARD_READ`.
- 2026-12-20 (round 3): a comment writes a board `column.changed` (AT-84). The CF-10 job fences by job ID, budgets across job IDs, replaces a `succeeded` job atomically and locks task rows in ID order. The queue schema runs on Alembic's connection.
- 2026-12-20 (round 3): a new action `task.assignee_replaced` and migration `0012`. The later migrations move up by one: fields `0013`, worker `0014`, `field_change` `0015`. Decision 7 B also compares the assignees. The inbox reader becomes tolerant in I3-06.
- 2026-12-20 (round 4): the third Codex review gave 15 findings. The link token binds the task, the destination scope and its effective audience. I3-06 ships the server link checks with comments. A hide purges the discussion in every tab. Retirement purges also reach filter and sort state.
- 2026-12-20 (round 4): stale queue screens are screened again before any fold or closure. One supported-kind selector serves the whole inbox. The bulk preview reads one snapshot. Comments raise `change_revision` (DEC-45.9).
- 2026-12-20 (round 4): the CF-10 job counts runs from `attempts + 1` and across job IDs, separates `pending_dispatch` from `dispatched`, and sets lock, statement and idle timeouts. The I3-18 image is the rollback floor once a `field_change` exists.
- 2026-12-20 (round 5): the fourth Codex review gave 8 findings. Queue decisions now read the committed `disclosure_revision` under its row lock. I3-06 deploys the token in two steps, so Change project never breaks.
- 2026-12-20 (round 5): three rollback floors: I3-06 for comments and new notification kinds, I3-12 for custom field values and I3-19 for `field_change`. The run count lives in `field_change.runs` and survives a lost job.
- 2026-12-20 (round 5): a saved count of 0 uses the default page size. I3-20 depends on I3-06. The AT-97 checks for My tasks and search map to I3-16 and I3-17.
- 2026-12-20 (round 6): the last Codex review gave 11 findings. A link `PATCH` cannot change the team. I3-06 ships the hidden-comment purge. Folds count only screened candidates. Retirement purges follow card, filter and sort eligibility.
- 2026-12-20 (round 6): a move purges removed values (I3-12). A bulk team change raises `detail_revision`. The CF-10 run count only rises, and cancelled or missing jobs end `failed`. Timeouts come before the helper's first lock. The queue schema is frozen with its migration.
- 2026-12-20 (round 7, PM-194 A): the hand-off recomputes a fold, and grouped events keep the originating scope. Purge eligibility follows the deployed board features. Purges use their own channel.
- 2026-12-20 (round 7): the link payload carries the source project. Combined link and value `PATCH` requests are refused.
- 2026-12-20 (round 8, PM-195 A): a CF-10 frame needs both current task access and access to the originating scope at hand-off. The OR rule of `_passes()` does not apply to it.
- 2026-12-23 (DEC-53.1): the retirement checklist of section e lists only the tasks that block retirement. A task of a Completed, Cancelled or archived project does not block it. Refer to 07-decision-register, section 5.32.
- 2026-12-25 (packet 113): section g and its tests list now state the run-count rule as packet 110 built it, approved by David on 2026-12-25.
  - The reconciliation adds one run only when the last execution of the ended job did not claim (`job_attempt < attempts`). The test "obsolete completion then death of the newer attempt" then ends `done`.
  - A real job gets 3 executions on one job ID. So a worker killed on every claim ends `failed` after 3 claims on one job ID, not across two job IDs.
- 2026-12-25 (packet 115): the statements that called catalogue Q3 and Q4 open now give the answers DEC-50.3 A and DEC-50.4 A (2026-12-20). They are in "Readiness", section j, the build plan notes, "Acceptance mapping" and "Risks and open items".
- 2026-12-25 (packet 117): section g records the CF-10 edit wait on large fields, accepted by David on 2026-12-25. The task read gives the active change state of each field, and the screens show it.
