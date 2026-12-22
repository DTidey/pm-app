# Add the comments API and the project-link preview check

**Spec file:** `docs/specs/077-comments-api.md`  
**Spec slug:** comments-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-21

## Problem statement

- Increment 3 adds a discussion to each task (CO-01, AC-09). Main has no comment table, route or screen.
- A move to another project publishes the task text and its comments to new readers. The confirmation must show them, and the save must refuse a changed preview (01 section 6.4, AT-105).
- This packet is the build packet I3-06 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan.
- Goal: the comment API, the server link preview with its token and both save checks, the downgrade purge, the tolerant inbox reader and the client parts of the I3-06 row. Comments never exist without the link check.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CO-01 | C / P | `docs/requirements/01-work-management.md` | Add, read, edit and hide comments. C parts of DEC-52.3 and DEC-52.4 |
| AC-09 | C | `docs/requirements/03-access-control.md` | Add needs a Contributor or administrator with task access. Edit needs the author with that role and access. Administrators hide and keep the record |
| AC-02 | C | `docs/requirements/03-access-control.md` | A Portfolio viewer gets the answer of a missing task on every comment route |
| AC-27 | C / P | `docs/requirements/03-access-control.md` | Rule 10: a comment event names only the task. A hidden comment is a placeholder |
| AC-28 | C | `docs/requirements/03-access-control.md` | Every comment write checks its authority in its transaction (`run_protected_write()`) |
| AC-29 | C | `docs/requirements/03-access-control.md` | Rules 2 to 5: a downgrade refetches only affected task pages. The client purges the discussion in every tab |
| LIF-03 | C | `docs/requirements/01-work-management.md` | Add and edit in the Open state only. Hide in every state |
| NT-02 | C | `docs/requirements/01-work-management.md` | The activity entry holds no comment text. The inbox reader rechecks each row |
| FND-01 | C | `docs/requirements/01-work-management.md` | Search does not read comments. No search change |
| KX-07 | C | `docs/requirements/01-work-management.md` | The discussion is on the task page, so a comment raises `change_revision` |
| RT-03 | C | `docs/requirements/01-work-management.md` | A stale comment edit gets `409` with the current comment |
| CON-01 | P | `docs/ARCHITECTURE.md` | The comment `revision` and `If-Match` (the CON-01 implementation of spec 065) |
| DEC-45.9 | C | `docs/requirements/07-decision-register.md` | Every comment change raises `change_revision` under the task row lock |
| DEC-52.3 | C | `docs/requirements/07-decision-register.md` | The author edits with no time limit. No delete. Administrators hide and unhide. Only the latest body is kept |
| DEC-52.4 | C | `docs/requirements/07-decision-register.md` | Oldest first, with Load more at the end |
| DEC-52.13 | C | `docs/requirements/07-decision-register.md` | A comment body has at most 10,000 characters |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-06 of the approved plan. Its "New" statements are P, and this spec makes them exact |

Acceptance tests: AT-08, AT-10 (comments), AT-15 (comments), AT-18 (comments), AT-29, AT-38 (comments), AT-41 (discussion), AT-87 (comment part), AT-95 bullet 5 (regression), AT-105 (preview). Also the regressions AT-28 and AT-37 of the spec 065 mapping.

## Scope

In scope:

- Migration `0011`, exactly as the row of spec 065, section i.
- The comment model, the five comment routes, the authority, the hidden placeholder, edit, hide and unhide.
- The activity entry `task.comment_added` and the administrator audit of hide and unhide.
- `change_revision` and `discussion_revision` under the task row lock. The `comments` change on the task topic and on the boards of the task.
- The project-link preview: the description, the comments and one token for each choice. Both save paths check the token.
- `422 link_with_detail_change`, `409 link_preview_changed` and `428 preview_token_required`.
- The two deploy steps of spec 065, section b, with one setting.
- The downgrade purge of `AccessWatcher` and the tolerant inbox reader of spec 065, section c.
- Client: the token in `web/src/taskApi.ts` and `TaskProjectLink.tsx`, the comment list of the preview and the hidden-comment purge in every tab.

Out of scope / non-goals:

- I3-07: the Discussion section of the task page, with its add, edit, hide and unhide controls.
- I3-08: the notification kinds `STATUS` and `COMMENT`.
- I3-05: the team board live topic. The board event of a comment names the team board too, and the hub sends no team board frame yet.
- Bulk actions, custom fields and the job worker.
- Any other migration and any new dependency.
- Changes to the requirement documents, the register and spec 065.
- Applying the migration to `pm_app_dev` or `pm_app_demo`.

## Assumptions

- Spec 065, section f, names a cross-tab purge channel. Main has none yet. This packet builds the smallest channel for the discussion only (`web/src/discussionPurge.ts`). I3-15 can extend it for field purges.
- The web client has no Discussion section before I3-07. So the cached discussion of I3-06 is the comment list of the link preview. I3-07 adds its comment pages to the same purge.
- Spec 065 does not name the deploy switch. This packet adds one setting with a safe default (refer to "Deploy order").

## Proposed behavior / API

### Data (migration `0011`)

- Table `task_comment`: `id` (UUIDv7), `task_id`, `body`, `revision` (integer, starts at 1), `created_at`, `created_by` (the author), `edited_at`, `hidden`, `hidden_at`, `hidden_by`, `updated_at` and `updated_by`.
- Check `ck_task_comment_body`: not blank and at most 10,000 characters. A body of only spaces, tabs, line breaks, form feeds or vertical tabs is blank (round 2). The check writes the vertical tab as the octal escape `\013` (round 3).
- Index `ix_task_comment_task` on (`task_id`, `created_at`, `id`).
- Column `task.discussion_revision`: `bigint`, not null, default 1.
- `ck_activity_action` adds `task.comment_added`.
- Runtime grants: `SELECT, INSERT, UPDATE` on `task_comment`. No `DELETE`.
- Downgrade: drops the table and the column. It restores the old action check as `NOT VALID`, so the activity rows stay.

### Routes

| Route | Answer |
|---|---|
| `GET /api/v1/tasks/{task_id}/comments` | Oldest first. `limit` 50 by default, at most 200. `cursor`. `total` counts every comment of the task |
| `POST /api/v1/tasks/{task_id}/comments` with `{body}` | `201` with the comment and its `ETag` |
| `PATCH /api/v1/comments/{comment_id}` with `If-Match` and `{body}` | The comment. `409 revision_conflict` with `current`, `409 comment_hidden`, `428 if_match_required` |
| `POST /api/v1/comments/{comment_id}/hide` | Administrators only. The comment |
| `POST /api/v1/comments/{comment_id}/unhide` | Administrators only. The comment |

A comment holds `id`, `task_id`, `author`, `created_at`, `edited_at`, `hidden`, `body`, `revision` and `moderation`.

- An ordinary reader of a hidden comment gets `body: null` and `moderation: null`.
- An administrator gets the retained body. `moderation` holds `hidden_at` and `hidden_by` after a hide.

### Authority

- Every comment route reads the task through `visible_tasks()`. A Portfolio viewer, an unreadable task, a missing task and a missing comment get the same `404`.
- Add (`comment.add`): a Contributor or administrator, the Open state (LIF-03). Otherwise `403`.
- Edit (`comment.edit`): the author, with the current role and task access, the Open state. Otherwise `403`. A hidden comment gives `409 comment_hidden`.
- Hide and unhide (`comment.hide`): an administrator, in every state. Otherwise `403`.
- Every write runs in `run_protected_write()`. Lock order: `disclosure_revision` FOR SHARE, the project FOR SHARE, the task row, the comment row.

### Effects of each comment change

- The task gets `change_revision + 1` and `discussion_revision + 1`, and `updated_at` and `updated_by`. No rank changes.
- Outbox: `column.changed {change: comments}` with the boards of the task, then `task.changed {change: comments}`. No body and no comment ID.
- Add: one activity row `task.comment_added` with `details` `{comment_id}`. The activity route shows it with no text.
- Edit: no activity row.
- Hide and unhide: one `admin_audit` row, `comment.hidden` or `comment.unhidden`, with `comment_id` and `task_id`.
- A request that changes nothing (the same body, a repeated hide) writes nothing.

### Project-link preview (AT-105)

- `GET /api/v1/tasks/{id}/project-link-options` adds `detach_preview_token`, `detail_revision`, `description`, `comments`, `comment_total` and `comments_next_cursor`. Each destination adds `preview_token`.
- `comments` is the first page of at most 200 comments, oldest first. `comments_next_cursor` is null when the page holds every comment.
- `GET /api/v1/tasks/{id}/project-link-comments?cursor=...&limit=...` gives the next page (round 2). `limit` is 200 by default and at most 200.
  - The cursor binds the last comment and the `detail_revision` and `discussion_revision` of the tokens.
  - A different revision gives `409 link_preview_changed`. The client then reads the preview again.
  - The task read comes first. An actor who cannot read the task gets `404` before the cursor is read.
- The client allows the move only after it loads every page.
- The preview never holds a hidden body, also for an administrator.
- The token is the SHA-256 hex digest of the task ID, `detail_revision`, `discussion_revision`, the scope and its audience.
- The scope is the destination project, or the responsible team for a detachment.
- The audience is the sorted list of users who can read the task in that scope:
  - a project: the enabled Contributors and administrators who can read the project now (`project_audiences()`)
  - a detachment: the enabled Contributor members of the team, which is not retired, and the administrators (`team_audience()`).
- Both save paths send `preview_token`: `POST /api/v1/tasks/{id}/project-link` and a `PATCH /api/v1/tasks/{id}` that changes the project.
- The save computes the token again in its write transaction, after every authority check and the `If-Match` check. A different token gives `409 link_preview_changed`, and nothing changes.
- A `PATCH` body with `project_id` and also `title`, `description` or `team_id` gives `422 link_with_detail_change`. The body alone decides it, so the answer does not depend on the task.
- A `PATCH` body with `preview_token` and no `project_id` gives `422`.

### Deploy order

| Step | `PM_COMMENTS_ENABLED` | Comment routes | Link save without a token | Link save with a token |
|---|---|---|---|---|
| 1 | `false` (default) | `404` | Allowed while no comment exists. `428` once a comment exists | Checked |
| 2 | `true` | On | `428 preview_token_required` | Checked |

- Step 1 deploys this server and the client that sends the token and shows the comment list.
- Step 2 sets `PM_COMMENTS_ENABLED=true` in one deploy. Comments then never exist without the mandatory check.
- A client from before step 1 gets `428` after step 2. The user reloads.
- In step 1, the save checks a token that the client sends. A stale token gives `409 link_preview_changed` also in step 1.
- Round 2: the save also requires the token when at least one `task_comment` row exists. A plain `EXISTS` read in the write transaction decides it. So a return to step 1 after comments exist keeps the mandatory check.

### Downgrade purge (spec 065, section f)

- `AccessWatcher` reads the `access.changed` rows after the position up to which each open task subscription was examined.
- A role change from the administrator role to another role ends the read of hidden bodies.
- An open task subscription of that user that stays readable gets `view.refetch` only when its task has a hidden comment.

### Dropped task frames (round 5)

- The check before send drops a frame of a reader who cannot read the task at that moment.
- A dropped frame of a task subscription closes that subscription with `subscription.closed {reason: access}`. The rule lives in one place, `LiveConnection._denied()`.
- Both screens report their denied frames: the check of a hand-off batch and the screen of an over-limit queue.
- A frame that leaves for its binding, for example a duplicate, does not close the subscription.
- Any dropped task frame closes it, not only a `comments` frame. A frame names a change type, never its content.
- The client then holds and purges the discussion, reloads the task and subscribes again. So the page never keeps a body that a missed hide changed.
- A board subscription stays open after a drop. A board frame names only a column, and no board shows a comment.

### Tolerant inbox reader (spec 065, section c)

- `own_supported()` keeps only the user's readable rows whose activity action is in `KINDS`.
- The list, the unread count, the cursor anchor, Mark read and Mark all read use it.
- A row of another action shows nothing, counts nothing and stays unread.

### Client

- `linkProject()` sends `preview_token`. `TaskProjectLink.tsx` sends the token of the chosen preview.
- The preview shows the description of the options snapshot and its comments. A hidden comment is "Hidden comment.", never a body.
- `409 link_preview_changed` shows its own message. The choices load again, and the user confirms again.
- `web/src/discussionPurge.ts`: the purge of the discussion of one task.
  - It raises the purge generation of the task and runs every listener of the tab.
  - It posts `{view: "task-discussion", task_id}` on the BroadcastChannel `pm-purge`. Other tabs apply the same purge.
  - A message of another shape changes nothing. A purge never uses `SESSION_CHANNEL` and never reads `/me`.
- One rule (round 4): the task page loads and shows discussion data only after a `subscribed` for that task. The socket must still be open.
  - `DiscussionPurges.canShowDiscussion(taskId)` is the one check. The preview loader reads it before each request and after each answer.
  - A newly opened task starts held.
  - Only a `subscribed` of that task ends the hold. It also purges in every tab, because a change before the subscribe snapshot sends no frame.
  - These events hold the task again and purge in this tab:
    - every close of the connection
    - every `subscription.closed` and every `error` frame of the subscription
    - the end of the page and a change of its task.
  - The closes include an error, a refused handshake, 1006, 1011, 4001, 4003 and a client close. So the wait for a retry or for the tab to wake is held too.
  - `task.changed {change: comments}` and `view.refetch` purge in every tab. The subscription stays confirmed.
  - A purge message of another tab purges in this tab. It never ends the hold.
  - A `task.changed` frame of another change type does not purge.
- Round 2: each tab has its own `DiscussionPurges` object, from a React context. The app uses one object for the browser tab.
- The move sends the `detail_revision` of the options snapshot in `If-Match`, the revision that its token binds (round 2).
- `TaskProjectLink.tsx` drops its cached preview on a purge of its task. An answer to an earlier request changes nothing. A new load follows.
- A `404` of a preview request purges the page only when the answer is current (round 5). A late `404` of an older request changes nothing.
- `TaskActivity.tsx` shows "Added a comment." for the new activity entry.

### Errors

| Problem type | Status | When |
|---|---|---|
| `comment_hidden` | 409 | An edit of a hidden comment |
| `link_preview_changed` | 409 | The token of a link save does not match |
| `link_with_detail_change` | 422 | A `PATCH` with `project_id` and another field |
| `preview_token_required` | 428 | Step 2, a link save without a token |

## Acceptance criteria

- AC1: Migration `0011` creates `task_comment` with its check and index, `task.discussion_revision` and the new action. The runtime role has exactly `SELECT, INSERT, UPDATE` on `task_comment`. The downgrade keeps the activity rows of the new action and refuses new ones.
- AC2: The comment routes answer `404` in step 1. In step 2, a Contributor or administrator who reads the task adds and lists comments, oldest first, 50 for each page. A Portfolio viewer and an unreadable task get the missing-task answer. Add is refused outside the Open state. A body over 10,000 characters or blank is refused, with no truncation.
- AC3: Only the author edits, with `If-Match`, in the Open state. A stale edit gets `409` with the current comment. A hidden comment gets `409 comment_hidden`. The writes take their locks in the DEC-29.4 order.
- AC4: Only administrators hide and unhide, in every state. An ordinary reader gets a placeholder with the author and the times and no body. An administrator gets the body and the moderation actor and time. An unhide keeps the moderation fields. Each change writes one audit row.
- AC5: An add writes `task.comment_added` with the comment ID only. Every change raises `change_revision` and `discussion_revision` once, changes no rank and writes `column.changed` and `task.changed` with `change: comments` and no text.
- AC6: The link options hold the description, the comments without hidden bodies, the detail revision and one token for each choice.
- AC7: Step 1 accepts a link save without a token on both paths while no comment exists, and checks a sent token. Step 2, and step 1 after a comment exists, refuse a save without a token with `428`. Both accept the token of the preview.
- AC8: After the preview, a comment add, edit or unhide, a new grant, a new member of a granted team, a new member of the detachment team or a description change make both save paths refuse the save. A link `PATCH` with another field gets `422 link_with_detail_change`. A refused save changes nothing.
- AC9: The inbox list, the unread count, the cursor anchor, Mark read and Mark all read ignore a row whose action is not in `KINDS`. The row stays unread.
- AC10: After a downgrade of an administrator, only the open task pages whose task has a hidden comment get `view.refetch`. A task frame that the check before send drops closes its task subscription with `subscription.closed {access}`.
- AC11: The client sends the token of the chosen preview and shows the comment list without hidden bodies. A changed preview gets its own message and a fresh confirmation.
- AC12: The page shows the preview only while a `subscribed` of the task confirms its subscription. A new page starts held. A close, a subscription error or closure, the end of the page and a task change hold it again. These events also drop the cached preview at once. A `comments` frame, a `view.refetch` and a purge message drop it too. A `comments` frame, a `view.refetch` and a `subscribed` reach every tab. A late answer to an earlier request shows no hidden body. A purge never touches the session channel.
- AC13: The preview shows every comment that becomes visible. With more than 200 comments, the client loads the later pages before it allows the move. A change between pages makes the client read the preview again.

## Security considerations

- Auth/authz impact: new routes and actions (`comment.add`, `comment.edit`, `comment.hide`) on the existing task read rules. Every write checks its authority inside its transaction (AC-28). Every denial of a task that the actor cannot read gives the missing-task `404`.
- Input handling or injection risk: the comment body is plain text, at most 10,000 characters, through `StorableText`. The client renders it as text, never as HTML. The token is compared as bytes, so a token with any characters gives `409`, never `500`.
- Secrets or credential handling: none. The token is not a secret. It binds the preview to the save.
- Data exposure or privacy impact:
  - a hidden body goes only to administrators. No preview holds a hidden body.
  - no event, frame, activity row or audit row holds comment text.
  - the token is a digest of user IDs. It tells only an actor who manages the destination that its audience changed.
- File system access impact: none.
- Network or external service impact: none. The purge channel is a same-origin browser API.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - the `PATCH` with `project_id` and another field is refused from the body alone, before any task read, so it discloses nothing
  - a purge message names only a view and a task ID, and a receiver never trusts more than its shape.

## Edge cases

- An administrator downgrades a comment author to Portfolio viewer. The author can no longer read or edit the comment (AC-09).
- An administrator hides a comment while a reader has the link preview open in two tabs. Both tabs drop the preview.
- An edit with the same body writes nothing. A repeated hide writes nothing.
- A preview with more than 200 comments loads in pages. Move task stays off until the last page arrives.
- A return to step 1 after comments exist keeps the token required.
- A team change keeps the comments (AT-10). A project-link change keeps them, and the destination visibility applies (AT-18).

## Test guidance

- AC1 -> `api/tests/test_comment_migration.py`: every test. `test_runtime_role_privileges` asserts the exact grants.
- AC2 -> `api/tests/test_comments_api.py`: `test_routes_off_in_step_one`, `test_at08_contributor_adds`, `test_at38_at41_viewer_gets_missing_task`, `test_at15_unreadable_task_is_missing`, `test_at15_author_loses_access`, `test_at37_body_limits`, `test_extra_fields_refused`, `test_lifecycle`, `test_oldest_first_paging`.
- AC3 -> `test_author_edits`, `test_only_author_edits`, `test_at28_stale_edit`, `test_hidden_not_editable`, `api/tests/test_lock_order_comments.py`.
- AC4 -> `test_at29_hidden_placeholder`, `test_at29_hide_and_unhide`, `test_lifecycle`.
- AC5 -> `test_activity`, `test_at95_revisions_and_ranks`, `test_at87_live_events`, `test_at10_comments_kept_after_team_change`, `test_live_comment_purge.py::test_at87_hide_frame_and_placeholder`.
- AC6 to AC8 -> `api/tests/test_link_preview_api.py`: every test. Also `test_project_link_api.py::test_text_and_link_in_one_update`.
- AC9 -> `api/tests/test_inbox_tolerant.py`, also `test_inbox_rows_match_own_supported`.
- AC10 -> `api/tests/test_live_comment_purge.py` and `api/tests/test_live_dropped_frame.py`.
- AC11 and AC12 -> `web/src/DiscussionPurge.test.tsx`, and the updated `web/src/TaskProjectLink.test.tsx`.
- AC13 -> `test_at105_every_comment_in_paged_preview`, `test_at105_comment_between_pages_restarts`, `test_preview_page_cursor_rules`, and the Vitest tests "AT-105: Move task waits until every preview comment is loaded" and "a changed discussion between pages restarts the preview".

## Decision log

- 2026-12-21: One setting, `PM_COMMENTS_ENABLED`, is the deploy switch. Spec 065 does not name one. The default `false` keeps step 1. Two settings would allow a state with comments and an optional token, which spec 065 forbids.
- 2026-12-21: The `PATCH` rule refuses `project_id` with `title`, `description` or `team_id` from the body alone. Spec 065 says "changes". A check after the task read would disclose the task state to a denied actor.
- 2026-12-21: `created_at` of a comment is `clock_timestamp()` after the task row lock. Two comments of one task then sort in lock order, and a late commit never sorts above a loaded page.
- 2026-12-21: The project audience of the token includes administrators and, for an organisation project, every enabled Contributor. It is the rule of `eligible_project_people()`, so a reader that the selectors add always changes the token.
- 2026-12-21: The client purge channel is new and serves the discussion only. Main has no channel of spec 065, section f, yet.
- 2026-12-21 (round 2): the preview comments come in pages, each bound to the revisions of the token. A single answer with every comment has no bound. A token over a partial list publishes comments that the user did not see.
- 2026-12-21 (round 2): the token stays required once any comment exists. The setting alone let a return to step 1 accept tokenless moves.
- 2026-12-21 (round 2): every `subscribed` purges the discussion in this tab only. Other tabs confirm their own subscriptions.
- 2026-12-21 (round 3): this replaces the round 2 rule. Every `subscribed` purges in every tab, because a sibling tab can lose its connection and miss the same change. Every close of the connection purges this tab and holds its preview until the next `subscribed`.
- 2026-12-21 (round 5): the server closes a task subscription after it drops one of its frames. This matches the client rule of round 4 on the server side.
- 2026-12-21 (round 4): one rule replaces the list of purge paths. A page shows discussion data only after a `subscribed` of its task. Each earlier round found one more path without a subscription.
