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
- `GET /api/v1/tasks/{task_id}/project-link-comments` (round 2): the later pages of the preview comments, bound to the revisions of the token.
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

- New, with the cases after round 6: `test_comment_migration.py` (22), `test_comments_api.py` (26), `test_link_preview_api.py` (37), `test_inbox_tolerant.py` (5), `test_live_comment_purge.py` (4), `test_live_dropped_frame.py` (10), `test_lock_order_comments.py` (3) and `web/src/DiscussionPurge.test.tsx` (32).
- AT cases by name:
  - `test_at08_contributor_adds`, `test_at10_comments_kept_after_team_change`, `test_at15_unreadable_task_is_missing`, `test_at15_author_loses_access`, `test_at18_comments_persist_after_link`
  - `test_at28_stale_edit`, `test_at29_hidden_placeholder`, `test_at29_hide_and_unhide`, `test_at37_body_limits`, `test_at38_at41_viewer_gets_missing_task`
  - `test_at87_live_events`, `test_at87_downgrade_refetches_hidden_only`, `test_at95_revisions_and_ranks`
  - `test_at105_preview_content`, `test_at105_deploy_steps`, `test_at105_stale_preview_refused`, `test_at105_description_change_refused`
  - Vitest: "AT-105: the preview lists the comments without a hidden body", "AT-87: two tabs drop a hidden body, and a sibling tab stays signed in".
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
- [x] AC12: The client purge on every path (comments frame, refetch, every `subscribed`, access closure, purge message), against a late answer, without the session channel.
- [x] AC13: The preview shows every comment. Later pages load before the move is allowed. A change between pages reads the preview again.

## Items for the approver

- Migration `0011`: applying it to `pm_app_demo` needs David's OK.
- Deploy switch (spec 065 names none): one setting, `PM_COMMENTS_ENABLED`, default `false` (step 1). Step 2 sets it to `true` in one deploy, after the client of step 1 is out. It turns on the comment routes and the mandatory token together.
- Round 3: a page that subscribes makes the other open tabs of the same task load their preview once more.
- Round 5: a short loss of access closes an open task page subscription when a frame drops. The page then reloads the task and subscribes again.
- Round 4: a task page shows no link control until its live subscription is confirmed. A closed connection or a subscription error hides it until the next `subscribed`. A page without a live client never shows it.
- Round 2: the token is also required whenever at least one comment exists, whatever the setting. So a return to `false` after comments exist keeps the mandatory check (spec 065: comments never exist without it). The README and `.env.example` say so.
- `422 link_with_detail_change` comes from the body alone: `project_id` with `title`, `description` or `team_id`. Spec 065 says "changes". A body with the current project and a new title is therefore refused too. The reason: a check after the task read gives a denied actor another answer than a missing task.
- The token audience of a project includes administrators, and for an organisation project every enabled Contributor. So a new Contributor or a role change makes an open preview stale. This is stricter than spec 065 lists, never weaker.
- Round 2: the preview comments come in pages of at most 200. The new route `GET /api/v1/tasks/{task_id}/project-link-comments` gives the later pages. Its cursor binds the two revisions of the token, and a change gives `409 link_preview_changed`. The client allows the move only after the last page.
- Round 2: the move sends the `detail_revision` of the options snapshot in `If-Match`, not the revision of the separately loaded task.
- Round 2: `ck_task_comment_body` treats tabs, line breaks, form feeds and vertical tabs as blank, as the API does. `0011` is still applied nowhere.
- The comment routes in step 1 answer `404` after the session check.
- The client purge channel is new (`pm-purge`) and serves the discussion only. Main has no channel of spec 065, section f, yet.
- A comment change sets `task.updated_at` and `updated_by`, so "Changed by" names the commenter or the moderator.
- The inbox page now filters the activity action. Its plan keeps `ix_notification_recipient` when `activity` has statistics (autovacuum). `test_page_uses_the_recipient_index` now seeds five times more rows of other actions and still sees the index scan.
- Security review: done in the spec. Auth/authz is affected (new routes and actions). Data exposure: no hidden body outside administrators, no text in events or audit. No secrets, dependency, file or network change.

## Round 2 (Codex review of `111efd9`)

- Finding 1: every `subscribed` purges the discussion. The purge paths are listed in `useLiveTask.ts`. Tests: "AT-87: a task page loads no preview before its subscribed", "every live state change purges the discussion".
- Finding 2: one `DiscussionPurges` object for each tab (React context). Test: "AT-87: two tabs drop a hidden body, and a sibling tab stays signed in".
- Finding 3: paged preview comments. Tests: `test_at105_every_comment_in_paged_preview`, `test_at105_comment_between_pages_restarts`, `test_preview_page_cursor_rules`, Vitest "AT-105: Move task waits until every preview comment is loaded" and "a changed discussion between pages restarts the preview".
- Finding 4: the token is required once a comment exists. Test: `test_token_required_once_comments_exist` (both paths).
- Finding 5: `test_at15_one_route_keeps_access` (both orders).
- Finding 6: `If-Match` from the options snapshot. Test: "the move sends the revision of the preview".
- Finding 7: the blank-body check. Tests: `test_body_check` (6 cases), `test_body_with_whitespace_around_text`.
- Mutation checks: without the purge on `subscribed`, two tests fail. Without sharing the purge of a `comments` frame, the two-tab test fails.

## Round 3 (Codex review of `8889d3d`)

- Finding 1: every close of the connection purges this tab and holds its preview until the next `subscribed`. Every `subscribed` purge reaches the other tabs. An `error` frame of the subscription purges this tab. Tests: "every live state change purges the discussion", "a socket close drops the cached preview before any reconnect", "AT-87: a tab that stays disconnected drops the hidden body".
- Finding 2: the vertical tab of `ck_task_comment_body` is the octal escape `\013`. Tests: `test_body_check` (8 cases), `test_body_of_letter_v` (migration, 4 cases, and API). A probe shows that PostgreSQL 17 reads `E'\v'` as a vertical tab, so the round 2 check already worked on this server. The octal form follows the PostgreSQL manual.
- Finding 3: `test_step_one_fresh_and_stale_token` (both paths). In step 1 a fresh token saves and a stale token gets `409 link_preview_changed`.
- STE fixes in the spec and the changelog fragment.
- `e2e/tests/first-frame.ts`: the AT-108 recorder took a message on any BroadcastChannel as the session end. The new `subscribed` purge on `pm-purge` then started its watch too early, and three AT-108 tests failed. The recorder now listens on `pm-session` only.
- Mutation checks: without the purge on a close, three tests fail. With a `subscribed` purge that stays in its tab, two tests fail.

## Round 4 (Codex review of `43c5371`)

- Item 1: one rule for every live state. The page loads and shows discussion data only while a `subscribed` of its task confirms the subscription. A new page starts held. A close of any code, a subscription error or closure, the end of the page and a task change hold it again. `DiscussionPurges.canShowDiscussion()` is the one check.
- Item 1 tests: "AT-87: a task page loads no preview before its subscribed", "AT-87: a task opened while the socket waits after 4003 loads no preview", "AT-87: after a limit error the preview does not load again", and "the preview follows the subscription: $name" (16 live states).
- Item 1 mutation checks: with no initial hold, 17 tests fail. With a purge that also ends the hold, 14 tests fail.
- Item 2: `test_at87_hide_frame_and_placeholder`. A reader on the real hub gets one `task.changed {comments}` frame with no text, and the refetch gives the placeholder.
- STE fixes in spec 077.

## Round 5 (Codex review of `e011ae2`)

- Item 1: a task subscription never stays open after the check before send drops one of its frames. `LiveConnection._denied()` closes it with the existing `subscription.closed {access}`. Both screens feed it. Any dropped task frame closes the subscription, because a frame names only a change type. No new message kind.
- Item 1 tests: `test_at87_dropped_hide_frame_closes_the_subscription` (the exact order on the real hub), `test_dropped_task_frame_closes_the_subscription` (every task frame kind), `test_queue_screen_drop_closes_the_subscription`, `test_dropped_board_frame_keeps_the_subscription`, `test_binding_drop_is_not_a_denial`. The 337 existing live tests pass.
- Item 1 mutation check: without the close, 8 tests fail.
- Item 2: the `404` purge of a preview request runs after the freshness check. Test: "a late 404 of an older preview request changes nothing". Its mutation check fails it.
- Item 3: `test_at29_hidden_comment_on_a_later_page` (owner and administrator).

## Round 6 (Claude review of `99488ca`)

- Item 1: every test name and Vitest title that the spec, the test plan and this description cite exists. A script checks 154 name citations (75 distinct names) and 37 title citations. Its first run found 5 old names in the spec and 2 old titles in 4 places. The test counts above are current.
- Item 2: `TaskProjectLink.tsx` splits into `usePreviewLoad.ts` (the options and pages loader), `LinkPreview.tsx` (the preview) and a `LinkForm` component. No function has more than 44 lines, and the deepest nesting is 2. The Vitest files of the link form are unchanged and pass.
- Item 3: `inbox_rows()` keeps its own action filter, because an `IN` over `own_supported()` changes the page plan of `test_page_uses_the_recipient_index`. A comment names the rule. `test_inbox_rows_match_own_supported` fails when the two rules differ (mutation checked).
- Item 4: `pm.live.checks.batches()` and `pm.modules.tasks.router.expected_revision()` are public. All callers use the new names.
- Item 5: `test_lifecycle` also unhides in each closed or archived state.
- No behaviour changes in this round.

## Not in this PR (Follow-ups)

- I3-07: the Discussion section of the task page. Its comment pages join the purge of `discussionPurge.ts`.
- I3-08: the notification kinds `STATUS` and `COMMENT`, and the AT-84 comment case.
- I3-05: the team board live topic. A comment event already names the team board.
- I3-15: field purges can reuse the `pm-purge` channel.
- The docs packet of spec 065 (I3-00 follow-ups): ARCHITECTURE.md 5.1 (`task_comment`), 6.1 (the `comments` change) and 12.3 (`PM_COMMENTS_ENABLED`). No requirement document change is needed.
- Round 6 review, item 1: the Change project control waits for a live `subscribed` of the task. David decides whether this stays.
- Round 6 review, item 2: hide and unhide set `task.updated_by` and `updated_at`, so "Changed by" shows the moderator. David decides whether this stays.
- Round 6 review, item 3: `422 link_with_detail_change` also comes when `project_id` names the current project. A later packet can narrow it to a real link change.
- Round 6 review, item 4: `project_audiences()` reads the audience of every shown destination. Add a timing check of the options route to I3-20.

## Checks

Round 7 (the docs commit on top of `62ba0b4`, no code change, nothing else running):

- [x] `UV_NO_SYNC=1 make test`: pass. 4479 pytest, 1046 Vitest (1 expected fail), the build and the no-eval check. `web/scripts/eslint-config.test.mjs` passed in the full run.
- [x] `make lint`: pass.
- [x] `make changelog-check`: pass.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).

Round 6 (`62ba0b4` and `43aa4d8`, on top of `99488ca`):

- [x] `make lint`: pass.
- [x] `make test`: pytest pass (4479). Vitest 1045 passed and 1 expected fail, but `web/scripts/eslint-config.test.mjs` timed out at 5 seconds under host load. The packet does not change that test.
- [x] The same suite alone: three passes in a row at a load of about 7. The build and the no-eval check pass.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 105 passed, 11 skipped.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).

Round 5 (`99488ca`, on top of `e011ae2`):

- [x] `make lint`: pass.
- [x] `make test`: pytest pass (4478). Vitest 1045 passed and 1 expected fail, but `web/scripts/eslint-config.test.mjs` timed out at 5 seconds under a host load of 13. The packet does not change that test.
- [x] The same suite alone: two more timeouts at load 13 and 7, then three passes in a row at load 6. ESLint over `src` and `scripts` takes 3.7 to 5.4 seconds with or without the new web files. The build and the no-eval check pass.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 105 passed, 11 skipped.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).

Round 4 (`e011ae2`, on top of `43c5371`):

- [x] `make lint`: pass.
- [x] `make test`: pass. 4465 pytest, 1045 Vitest (1 expected fail), the build and the no-eval check.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 105 passed, 11 skipped.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).

Round 3 (`43c5371`, on top of `8889d3d`):

- [x] `make lint`: pass.
- [x] `make test`: pass. 4464 pytest, 1028 Vitest (1 expected fail), the build and the no-eval check.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 105 passed, 11 skipped. The first run failed 3 AT-108 tests (refer to "Round 3"). The run after the recorder change passed.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).

Round 2 (`8889d3d`, on top of `111efd9`):

- [x] `make lint`: pass.
- [x] `make test`: pass. 4455 pytest, 1026 Vitest (1 expected fail), the build and the no-eval check.
- [x] `make security`: pass. No known vulnerabilities.
- [x] `make changelog-check`: pass.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass. 105 passed, 11 skipped.
- [x] `.github/scripts/validate_pr.py`: pass, with a fake event (base `origin/main`, head `HEAD`).

Round 1 (`111efd9`): the same checks passed. In an earlier round 1 run under a host load of 12, `web/scripts/eslint-config.test.mjs` timed out at 5 seconds. ESLint alone took 11 seconds and exited 0. It passed in the final run.
