## Summary

- Spec: `docs/specs/077-comments-api.md`
- Test plan: `docs/test-plans/077-comments-api.md`
- PR draft: `.ai/pr-description/077-comments-api.md`
- Build packet I3-06 of spec 065, "Increment 3 design" (DEC-52.16): the comments API, the server link preview with its token and both save checks, the downgrade purge, the tolerant inbox reader, and the client token, preview and hidden-comment purge.
- A Contributor or administrator who reads a task adds comments. The author edits them with no time limit. Administrators hide and unhide them. Nothing is deleted (CO-01, AC-09, DEC-52.3).
- The move confirmation shows the description and the comments that become visible. The save refuses a changed preview on both write paths (AT-105).
- Comments never exist without the link check: the comment routes and the mandatory token turn on together in deploy step 2.
- Migration `0011`. No new dependency.

## Changes

- Migration `0011` (refer to "Migration").
- `api/src/pm/modules/comments/` (new): model, schemas, reads, writes and routes.
  - `GET` and `POST /api/v1/tasks/{task_id}/comments`: oldest first, 50 for each page, at most 200.
  - `PATCH /api/v1/comments/{comment_id}` with `If-Match`: `409 revision_conflict` with `current`, `409 comment_hidden`.
  - `POST /api/v1/comments/{comment_id}/hide` and `/unhide`: administrators only, every lifecycle state, one `admin_audit` row each.
  - A hidden comment is a placeholder for an ordinary reader. An administrator gets the body and `moderation`.
  - Each change raises `change_revision` and `discussion_revision` under the task row lock and writes `column.changed` and `task.changed` with `change: comments`. No text in any event.
  - An add writes the activity entry `task.comment_added` with the comment ID only.
- `api/src/pm/policy/`: actions `comment.add`, `comment.edit`, `comment.hide`. Selectors `project_audiences()` and `team_audience()`.
- `api/src/pm/modules/tasks/preview.py` (new): the preview token and the save check. `link_options.py`: the description, the comments (no hidden body) and one token for each choice. `edit.py`: the token check after every authority check, and `422 link_with_detail_change` from the body alone.
- `api/src/pm/live/access.py`: the downgrade purge. `api/src/pm/live/enums.py`: the change `comments`.
- `api/src/pm/modules/notifications/`: `own_supported()` for the list, the count, the cursor anchor, Mark read and Mark all read.
- `PM_COMMENTS_ENABLED` in `RuntimeSettings`, `main.py`, `compose.yaml` (`api` and `api-dev`), `.env.example` and the README settings table.
- Web:
  - `taskApi.ts`: the token, the preview fields, the comment type and the new activity entry.
  - `TaskProjectLink.tsx`: the comment list of the preview, the token of the chosen preview, a message for `link_preview_changed`.
  - `discussionPurge.ts` (new): the purge generation of a task discussion and the BroadcastChannel `pm-purge`.
  - `useLiveTask.ts`: a purge on `task.changed {comments}`, `view.refetch` and the first `subscribed` after a reconnect.
  - `TaskActivity.tsx`: "Added a comment.".
- Existing tests updated: the per-user reference examination (`examination_reference.py`) learns the downgrade rule, the inbox plan test seeds a realistic action mix, and the inventories (write, read snapshot, session binding, lock sites, cursor contexts, viewer route walk, migration metadata, Alembic head, Compose environment), the link option keys, and `test_text_and_link_in_one_update` for the new `422`.

## Migration

- `0011_task_comment.py`, on `0010`:
  - table `task_comment` with `ck_task_comment_body` (not blank, at most 10,000 characters) and `ix_task_comment_task` on (`task_id`, `created_at`, `id`)
  - column `task.discussion_revision` (`bigint`, not null, default 1, no table rewrite)
  - `ck_activity_action` adds `task.comment_added`
  - runtime grants: exactly `SELECT, INSERT, UPDATE` on `task_comment`. No `DELETE`. The `task` column needs no grant.
- Downgrade: drops the table and the column, and restores the old action check as `NOT VALID`. A downgrade deletes the comments, so the runbook allows an image rollback only once a comment exists (spec 065, section i).
- Rollback floor: from the first comment on, the floor is the image of this packet (spec 065, section i).
- Applying `0011` to `pm_app_demo` needs David's OK. This packet did not apply it to `pm_app_dev` or `pm_app_demo`.

## Tests

- New: `test_comment_migration.py` (12), `test_comments_api.py`, `test_link_preview_api.py`, `test_inbox_tolerant.py` (4), `test_live_comment_purge.py` (2), `test_lock_order_comments.py` (3) and `web/src/DiscussionPurge.test.tsx` (8).
- AT cases by name:
  - `test_at08_contributor_adds`, `test_at10_comments_kept_after_team_change`, `test_at15_unreadable_task_is_missing`, `test_at15_author_loses_access`, `test_at18_comments_persist_after_link`
  - `test_at28_stale_edit`, `test_at29_hidden_placeholder`, `test_at29_hide_and_unhide`, `test_at37_body_limits`, `test_at38_at41_viewer_gets_missing_task`
  - `test_at87_live_events`, `test_at87_downgrade_refetches_hidden_only`, `test_at95_revisions_and_ranks`
  - `test_at105_preview_content`, `test_at105_deploy_steps`, `test_at105_stale_preview_refused`, `test_at105_description_change_refused`
  - Vitest: "AT-105: the preview lists the comments without a hidden body", "AT-87: a comments frame purges the preview in this tab and the other, also against a late answer".
- The spec 065 "New test (I3-06)" items:
  - a stale preview after a comment add, edit or unhide, a grant, a member of a granted team and a member of the detachment team, on both paths (`test_at105_stale_preview_refused`, 12 cases)
  - a link `PATCH` with a new description gets `422` and changes nothing (`test_link_patch_with_detail`)
  - a normal move right after step 1 and right after step 2, on both paths (`test_at105_deploy_steps`)
  - a row of an unknown kind is ignored by the list, the count and Mark all read and stays unread (`test_unknown_kind_ignored`)
  - two tabs, a hide and a late earlier answer (Vitest "AT-87: ...")
  - a sibling tab stays signed in, also when `/me` fails (Vitest "a purge leaves the session channel and /me alone")
  - a Portfolio viewer posts to a known task ID and gets the missing-task answer (`test_at38_at41_viewer_gets_missing_task`).
- Adversarial cases: extra body fields, the runtime role cannot delete, forged tokens (other destination, outside ASCII, too long, without `project_id`), an unrelated change keeps the token, a cursor anchored on an unknown kind, no refetch without an own downgrade, malformed purge messages.
- Mutation check: with the downgrade purge switched off, `test_at87_downgrade_refetches_hidden_only` fails.

## Acceptance criteria

- [x] AC1: Migration `0011` with the exact runtime grants. The downgrade keeps the activity rows of the new action.
- [x] AC2: Routes off in step 1. Add and list for task readers, oldest first. Viewers and unreadable tasks get `404`. LIF-03 and the body limits apply.
- [x] AC3: Only the author edits, with `If-Match`. Stale edit `409` with `current`. Hidden `409 comment_hidden`. DEC-29.4 lock order.
- [x] AC4: Only administrators hide and unhide, in every state. Placeholder for readers, body and moderation for administrators. Audit rows.
- [x] AC5: The activity entry without text. Both revisions rise once. No rank changes. `comments` events without text.
- [x] AC6: The link options hold the description, the comments without hidden bodies, the detail revision and the tokens.
- [x] AC7: Step 1 accepts a save without a token and checks a sent token. Step 2 requires the token.
- [x] AC8: Every listed change after the preview refuses the save on both paths. `422 link_with_detail_change`. A refused save changes nothing.
- [x] AC9: The tolerant inbox reader.
- [x] AC10: The downgrade purge reaches only task pages with a hidden comment.
- [x] AC11: The client sends the token and lists the comments without hidden bodies. A changed preview asks for a fresh confirmation.
- [x] AC12: The client purge in every tab, against a late answer, without the session channel.

## Items for the approver

- Migration `0011`: applying it to `pm_app_demo` needs David's OK.
- Deploy switch (spec 065 names none): one setting, `PM_COMMENTS_ENABLED`, default `false` (step 1). Step 2 sets it to `true` in one deploy, after the client of step 1 is out. It turns on the comment routes and the mandatory token together.
- `422 link_with_detail_change` comes from the body alone: `project_id` with `title`, `description` or `team_id`. Spec 065 says "changes". A body with the current project and a new title is therefore refused too. The reason: a check after the task read gives a denied actor another answer than a missing task.
- The token audience of a project includes administrators, and for an organisation project every enabled Contributor. So a new Contributor or a role change makes an open preview stale. This is stricter than spec 065 lists, never weaker.
- The preview lists at most 200 comments, oldest first, with the total. The token still covers every comment.
- The comment routes in step 1 answer `404` after the session check.
- The client purge channel is new (`pm-purge`) and serves the discussion only. Main has no channel of spec 065, section f, yet.
- A comment change sets `task.updated_at` and `updated_by`, so "Changed by" names the commenter or the moderator.
- The inbox page now filters the activity action. Its plan keeps `ix_notification_recipient` when `activity` has statistics (autovacuum). `test_page_uses_the_recipient_index` now seeds five times more rows of other actions and still sees the index scan.
- Security review: done in the spec. Auth/authz is affected (new routes and actions). Data exposure: no hidden body outside administrators, no text in events or audit. No secrets, dependency, file or network change.

## Not in this PR (Follow-ups)

- I3-07: the Discussion section of the task page. Its comment pages join the purge of `discussionPurge.ts`.
- I3-08: the notification kinds `STATUS` and `COMMENT`, and the AT-84 comment case.
- I3-05: the team board live topic. A comment event already names the team board.
- I3-15: field purges can reuse the `pm-purge` channel.
- The docs packet of spec 065 (I3-00 follow-ups): ARCHITECTURE.md 5.1 (`task_comment`), 6.1 (the `comments` change) and 12.3 (`PM_COMMENTS_ENABLED`). No requirement document change is needed.

## Checks

- [x] `make lint`: pass.
- [x] `make test`: pass. 4443 pytest, 1022 Vitest (1 expected fail), the build and the no-eval check. In an earlier run under a host load of 12, `web/scripts/eslint-config.test.mjs` timed out at 5 seconds twice (ESLint alone took 11 seconds and exited 0). It passed in the final run.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 105 passed, 11 skipped.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).
