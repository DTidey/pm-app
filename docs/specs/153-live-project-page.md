# Add the live project page topic

**Spec file:** `docs/specs/153-live-project-page.md`  
**Spec slug:** live-project-page  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- Packet 152 added the project page at `/projects/{project_id}/overview`. The page reads the project once. A change of another user shows only after a manual Refresh (RT-01).
- Packet 150 writes the outbox event `project.changed {change: detail}` for each project edit. The hub admits it, but `event_frames()` gives no frame, because no `project:` topic exists.
- A task change on the project board changes the task counts of the page. Nothing tells an open page.
- This packet is build packet I4-03 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan. The build plan marks I4-03 as risky, so it has its own PR.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-27 rule 2 | C | 03-access-control | The `project:` subscription has the check of `GET /api/v1/projects/{project_id}`: `visible_projects()` and `project.read` |
| AC-27 rule 3 | C | 03-access-control | A Portfolio viewer subscribes to a readable project page (AT-83, project page part) |
| AC-27 rule 4 | C | 03-access-control | A denied subscription gets `error {sub, code: not_found}`, the answer of a missing project |
| AC-27 rule 6 | C | 03-access-control | A `project.changed` frame holds the project ID and the change type only. No field key, value, title, name or count |
| AC-27 rule 9 | C | 03-access-control | A viewer gets a frame only when viewer-readable data changes. A counts frame carries no task data (AT-85, counts part) |
| AC-27 rule 11 | C | 03-access-control | No frame carries text. The `withdrawn` writer comes with I4-05 |
| AC-27 rule 14 | C | 03-access-control | No frame carries a sequence, a count or the disclosure revision |
| AC-27 rules 17 and 18 | C (5-second value P) | 03-access-control | `AccessWatcher` re-checks `project:` subscriptions and closes an unreadable one with `subscription.closed {reason: access}` |
| AC-25 rule 10 | C | 03-access-control | No frame to any recipient holds a field key, so no frame discloses that a "Contributors only" field exists |
| AC-29 | C | 03-access-control | The web client purges the project page data in every tab after an access closure, a denial or a refetch |
| DEC-29.3 | C | 07-decision-register | Each frame of the new topic has its check before send in the hand-off transaction |
| DEC-37.10 | C | 07-decision-register | No new outbox writer. The counts frames come from the existing board events |
| DEC-45.15, DEC-55.4 | C | 07-decision-register | The re-check runs in the existing access examination, with its bounds |
| RT-01, RT-07 | C | 01-work-management | The page reloads after a change and after each `subscribed` |
| ARCHITECTURE.md 6.1, 6.3 | P | ARCHITECTURE.md | The topic `project:{id}`, the frame `project.changed`, and the viewer skip for "Contributors only" keys |
| DEC-62.18 | C | 07-decision-register | Builds I4-03 as spec 147 designs it |

## Scope

In scope:

- `TopicKind.PROJECT = "project"` and the topic `project:{project_id}` in `api/src/pm/live/topics.py`.
- The subscribe check and the re-check: `topic_check()` gives `Check(project=...)`. `permitted()` and `permitted_many()` check it with `visible_projects()` and `authorize(project.read)`.
- The `project.changed` branch of `event_frames()`: one frame `project.changed {sub, project_id, change}` on the project topic.
- The viewer skip: the frame check holds the changed keys. A Portfolio viewer fails the check when every key is a "Contributors only" field key.
- The counts mapping: the hub maps the project board events that change column totals to `project.changed {change: counts}` on the page of their project.
- `AccessWatcher`: the re-check, the closure and the drain of `project:` subscriptions.
- Web: the new hook `web/src/useLiveProject.ts` and the purge module `web/src/projectPurge.ts` on the existing `pm-purge` channel. The project page and the project board header subscribe.

Out of scope / non-goals:

- `project.archive_changed` and its frames (I4-12b). The archive change of the counts mapping comes with I4-12a.
- The `change` values `updates`, `risks_issues`, `fields`, `archive` and `withdrawn`. Their packets add their writers.
- The `view.refetch` cases of grant, visibility and owner changes for project pages (I4-09a, I4-09b, I4-10).
- The `TopicKind.PROJECT` branch of `_shows()` in `api/src/pm/live/field_affected.py` (I4-16a).
- The AT-130.12 tool run (I4-17).
- Any migration, new dependency, or change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main is at `b802d38`, with packets 150 and 152 merged.
- `project.read` allows every reader of a visible project (`pm.policy.actions`). So the page check is `visible_projects()` alone, as in `get_project()`.
- On main, no write names a custom field key in `changed_keys`. Packet 150 writes the standard field keys only. Organisation project fields with values come with I4-15. The viewer skip is therefore tested with `project.changed` rows that the test writes through `publish()`.
- A field key always has the form `f_` and six characters (CF-04). A standard field key never names a field definition.

## Proposed behavior / API

### Topic and subscribe check

- `project:{project_id}` parses only with a canonical lower-case UUID, as the other topics.
- The subscribe check passes when `visible_projects(actor)` holds the project and `authorize(actor, project.read, record)` passes. This is the check of `GET /api/v1/projects/{project_id}`.
- The owner, a Contributor with a route, an administrator and a Portfolio viewer with a route subscribe (AC-27 rule 3).
- A hidden project, a missing project and a project that the viewer cannot read give `error {sub, code: not_found}` (AC-27 rule 4).

### Frames

- A `project.changed` row gives one frame on `project:{project_id}`:

```json
{"type": "project.changed", "sub": "p1", "project_id": "0190f0a4-0000-7000-8000-000000000201", "change": "detail"}
```

- `change` must be a known `Change` value. The hub drops a row with an unknown value, with `changed_keys` that are not a list of strings, or with any other key. `safe_event_frames()` logs the error.
- The check of the frame is `Check(project=project_id, keys=changed_keys)`. The keys stay in the server.
- Viewer skip (AC-27 rule 9, ARCHITECTURE.md 6.3): a Portfolio viewer fails the check in one case. The keys are not empty, and every key is a "Contributors only" field key. The check reads the flags in the hand-off transaction. A Contributor or administrator never skips.
- Counts mapping (AT-85): the hub adds one `project.changed {change: counts}` frame to the page of the project for these events. The event must name the project and the project board:
  - `column.changed` with `created`, `workflow` or `scope`
  - `task.left_board`.
- `order`, `comments`, `detail`, `fields`, a CF-10 `field.values_changed` and every team board only event map to nothing.
- A link move gives counts to the page of the old project (`task.left_board`) and of the new project (`column.changed {scope}`).
- The counts frame check is the page read alone. The project page shows the counts of every task of the project to every reader (D-03.C). So the frame tells nothing that the reader cannot read.

### Access changes

- `AccessWatcher` re-checks `project:` subscriptions with `topic_check()` in its set-based examination. An unreadable one gets `subscription.closed {sub, reason: access}` after its queued frames drain.
- The drain query reads `project.changed` rows too, by `payload.project_id`.
- A project page that stays readable gets no `view.refetch` in this packet. It is not one of the views of the field retirement rule.

### Web client

- `useLiveProject(client, projectId, actions, loaded)` subscribes to `project:{project_id}`.
  - A `project.changed` frame of this project with a change type in `actions.changes` opens the 300 ms window. When it ends, the view reloads once (C, DEC-31.4).
  - `subscribed` calls `actions.subscribed`, when given.
  - `subscription.closed {access}`, `error {not_found}` and `view.refetch` purge. After a closure, the view subscribes again after its next ok load.
- `projectPurge.ts`: a view that holds project page data purges in every tab. The message `{view: "project-page", project_id}` goes over the `pm-purge` channel. The discussion purges ignore it.
- The project page reloads on `detail` and `counts` and after each `subscribed`. A purge drops the shown project, closes the form and reads again. An answer to a request from before the purge never shows.
- The project board header reloads the board on `detail`. It holds no project page data, so it opens no purge channel. A closure or a refetch reloads the board, and the board read decides the access.

## Acceptance criteria

- AC1: `project:{project_id}` is a topic. Its subscribe check and re-check are the check of `GET /api/v1/projects/{project_id}`. The owner, a Contributor with a route and a Portfolio viewer with a route subscribe (AT-83, project page part). A hidden, missing or unreadable project gets `error {sub, code: not_found}` (AC-27 rule 4).
- AC2: A `project.changed` row gives one frame `project.changed {sub, project_id, change}` on the project topic. No frame holds `changed_keys`, a field key, a value, a sequence, a count or the disclosure revision. A Portfolio viewer gets no frame when every changed key is "Contributors only". A Contributor still gets it. A bad row gives no frame and logs the error.
- AC3: Each project board event of these types gives one `project.changed {change: counts}` frame to the page of its project. The types are `column.changed` with `created`, `workflow` or `scope`, and `task.left_board`. The frame names no task. `order`, `comments`, `detail`, `fields`, `field.values_changed` and team board only events give no counts frame.
- AC4: `AccessWatcher` re-checks `project:` subscriptions. A subscription that its user can no longer read gets `subscription.closed {sub, reason: access}`. A subscription that stays readable stays open. `permitted_many()` gives the result of `permitted()` for the project page checks and the viewer key rule.
- AC5: The project page subscribes to its topic and reloads on `detail` and `counts`. The project board header subscribes too and reloads the board on `detail`. An access closure, a denial and a refetch purge the shown project in every tab over the `pm-purge` channel before the reload answers.
- AC6: In two browsers, an edit of the owner updates the open project page of a Portfolio viewer with no reload. A new task and a move update the viewer's counts (AT-62 and AT-85, project page parts).

## Security considerations

- Auth/authz impact: a new subscription topic. Its check is the REST read check (AC-27 rule 2) in the snapshot of `subscribe_allowed()`. A denial has the answer of a missing project. The hand-off check runs again for each frame (DEC-29.3). `AccessWatcher` closes a subscription after access loss (AC-27 rules 17 and 18).
- Data exposure: a frame holds the project ID, which the subscriber already reads, and a coarse change type. The changed keys stay in the server check. A counts frame names no task, so a task change of a task that the reader cannot read discloses only that the counts changed. The counts on the page include that task for every reader (D-03.C).
- "Contributors only": no frame holds a field key, so no frame discloses that a hidden field exists (AC-25 rule 10). The viewer skip reads the flags at hand-off, so a flag change before the hand-off applies.
- Timing: a viewer can observe that a counts frame arrives. The page shows the counts that change, so the timing discloses nothing new (AC-27 rule 14).
- Input handling: the hub validates the row. An unknown change type or a bad key list gives no frame.
- Client: the purge message names only the view and the project. A message of another shape changes nothing. A purge discards every answer to a request from before it.
- Denial of service: the counts mapping adds at most one frame for each project board event. `OutQueue` folds identical queued frames.
- Secrets, file system and dependencies: none.

## Edge cases

- A workflow move writes two `column.changed` rows. The page gets two counts frames, and the 300 ms window gives one reload.
- A team change writes `column.changed {scope}` on the same project. The page gets a counts frame, although the counts do not change. The reload shows the same counts.
- An operational task has no project. Its events give no counts frame.
- A project edit with keys of standard fields and of a "Contributors only" field reaches a viewer, because a standard field is readable.
- A changed key that names no field definition is not "Contributors only".
- A role downgrade to Portfolio viewer keeps a page that the user still reads open.
- A purge in one tab reaches the page of the same project in another tab. A purge message of another project changes nothing.
- A queued frame collects more than 64 checks. The queue replaces them with one check (`collapsed_check()`). For a project page, that check keeps the project and the union of the changed keys. So a viewer still skips a frame of hidden keys alone.
- The board header loses its project subscription, and the board stays shown. The header subscribes again after the next ok board read.

## Test guidance

- AC1 -> `api/tests/test_live_project_page.py`: the subscribe and denial cases. `api/tests/test_live_topics.py` and `api/tests/test_live_subscribe.py`: the parse and denial tables.
- AC2 -> `api/tests/test_live_project_frames.py`: the frame, the key, the bad row and the queue bound cases. `test_live_project_page.py`: the viewer skip through the hub and after the queue bound. `api/tests/test_project_edit_api.py`: the frame of a real edit.
- AC3 -> `test_live_project_frames.py`: each mapped and unmapped case. `test_live_project_page.py`: the counts of a create and a move reach a viewer, and a reorder does not.
- AC4 -> `test_live_project_page.py`: the membership removal and the role downgrade. `api/tests/test_live_set_checks.py`: the equivalence test.
- AC5 -> `web/src/ProjectLive.test.tsx`. The updated subscribe counts in `web/src/BoardLive.test.tsx` and `web/src/LiveGap.test.tsx`.
- AC6 -> `e2e/tests/live-project-page.spec.ts`.
- Adversarial cases:
  - an unknown change type, a key list of objects and an extra payload key
  - a purge message of another project and an `error {limit}`
  - a key that names no field
  - a queued frame with more than 64 checks of hidden keys.

## Decision log

- 2026-12-30: The viewer skip lives in the frame check, not in the fan-out. The fan-out has no database access. The check runs in the hand-off transaction, so it reads the current "Contributors only" flags.
- 2026-12-30: P statement of spec 147 changed (DEC-62.18): the counts mapping applies to `column.changed {created, workflow, scope}` and `task.left_board` now. The archive change joins with I4-12a, which adds the `Change` value `archive`. A mapping of a value that no code writes is not testable here.
- 2026-12-30: New (P): the counts mapping applies only to events that name the project board in `boards`. A team board only event does not change the project counts.
- 2026-12-30: New (P): a project page subscription is not one of the views of the packet 100 field refetch rule. `_shows()` gives "shown" for every organisation field and every topic kind that it does not know. I4-16a adds the project page branch.
- 2026-12-30: New (P): the board header has no purge channel. It holds no project page data. Its closure reloads the board, and the board subscription keeps its own AC-29 purge.
- 2026-12-30: New (P): `Change.COUNTS = "counts"` joins `api/src/pm/live/enums.py`. No write uses it.
- 2026-12-30 (round 2): the queue bound kept only the topic check, so it dropped `Check.keys`. A viewer then got a frame of hidden keys alone. This was latent, because no write names a custom field key yet.
  - Chosen fix: `collapsed_check()` keeps the project and the union of the keys for a project page. A frame leaves when one check passes. For a viewer, that is exactly when the union holds a readable key.
  - Rejected: a fixed "viewer-readable" flag at fan-out. The flags can change between the fan-out and the hand-off, and the hand-off must use the committed flags.
- 2026-12-30 (round 2): the hook argument `loaded` is the data of the newest ok answer, not a flag. The board stays shown after a header closure, so a flag never changes, and the header never subscribed again.
