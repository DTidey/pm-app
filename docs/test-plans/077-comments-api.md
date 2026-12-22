# Test Plan: comments-api

Path: `docs/test-plans/077-comments-api.md`

## What changed

- `api/src/pm/db/migrations/versions/0011_task_comment.py` (new): `task_comment`, `task.discussion_revision` and the action `task.comment_added`.
- `api/src/pm/modules/comments/` (new): the model, the schemas, the reads, the writes and the five routes.
- `api/src/pm/modules/tasks/preview.py` and `preview_schemas.py` (new): the preview token and the options with the discussion.
- `api/src/pm/modules/tasks/link_options.py`, `edit.py`, `router.py` and `schemas.py`: the preview, the tokens, both save checks and `link_with_detail_change`.
- `api/src/pm/policy/actions.py` and `selectors.py`: the comment actions and the audience selectors.
- `api/src/pm/live/access.py`: the downgrade purge. `api/src/pm/live/enums.py`: the change `comments`.
- `api/src/pm/modules/notifications/inbox.py` and `marks.py`: `own_supported()`.
- `api/src/pm/modules/activity/`: the new action and its entry.
- `api/src/pm/config.py`, `main.py`, `deploy/compose/compose.yaml`, `.env.example` and `README.md`: the setting `PM_COMMENTS_ENABLED`.
- `web/src/discussionPurge.ts` (new), `TaskProjectLink.tsx`, `useLiveTask.ts`, `taskApi.ts` and `TaskActivity.tsx`.
- Inventory tests: write, read snapshot, session binding, lock sites, migration metadata, Alembic head and Compose environment.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-08 | A Contributor with task access adds a comment. The author edits it | API | `test_at08_contributor_adds`, `test_author_edits` |
| AT-10 | Comments are unchanged after a team change | API | `test_at10_comments_kept_after_team_change` |
| AT-15 (P) | Removing one of two routes keeps access. After the last route goes, the direct comment requests are denied | API | `test_at15_one_route_keeps_access` (2 orders), `test_at15_unreadable_task_is_missing`, `test_at15_author_loses_access` |
| AT-18 | Comments persist after a link change, and the destination visibility applies | API | `test_at18_comments_persist_after_link` |
| AT-28 | Regression: a stale comment edit gets `409` with the current comment | API | `test_at28_stale_edit` |
| AT-29 | An ordinary reader gets a placeholder. An administrator gets the body, the actor and the time | API | `test_at29_hidden_placeholder`, `test_at29_hide_and_unhide` |
| AT-37 (P) | Regression: the comment body boundary, with no silent truncation | API, database | `test_at37_body_limits`, `test_comment_migration.py::test_body_check`, `test_body_at_limit` |
| AT-38 | A Portfolio viewer cannot comment, also by a direct request | API | `test_at38_at41_viewer_gets_missing_task` |
| AT-41 | The discussion is denied to a viewer with the answer of a missing task | API | `test_at38_at41_viewer_gets_missing_task` |
| AT-87 | A hidden comment: watchers get an event that names only the task, and the refetch gives a placeholder | API, live, web | `test_at87_live_events`, `test_at29_hidden_placeholder`, `test_at87_downgrade_refetches_hidden_only`, `DiscussionPurge.test.tsx` "AT-87: two tabs drop a hidden body, and a sibling tab stays signed in" and "AT-87: a task page loads no preview before its subscribed" |
| AT-95 bullet 5 | Regression: a comment keeps the card position | API | `test_at95_revisions_and_ranks` |
| AT-105 | The confirmation shows the description and every comment. A changed preview is refused on both paths | API, web | `test_link_preview_api.py` (every test), `DiscussionPurge.test.tsx` "AT-105: the preview lists the comments" and "AT-105: Move task waits until every preview comment is loaded" |

## Acceptance criteria coverage

- AC1: `api/tests/test_comment_migration.py`: `test_discussion_revision_shape`, `test_comment_defaults`, `test_body_check` (8 cases: empty, spaces, tabs, line breaks, vertical tabs, form feed, mixed whitespace, too long), `test_body_of_letter_v` (4 cases), `test_body_with_whitespace_around_text`, `test_body_at_limit`, `test_index`, `test_runtime_role_privileges`, `test_runtime_role_cannot_delete`, `test_comment_action`, `test_single_head`, `test_upgrade_and_downgrade`.
- AC2: `api/tests/test_comments_api.py`: `test_routes_off_in_step_one`, `test_at08_contributor_adds`, `test_at38_at41_viewer_gets_missing_task` (2 users), `test_at15_unreadable_task_is_missing`, `test_at15_author_loses_access`, `test_at15_one_route_keeps_access` (2 orders), `test_at37_body_limits`, `test_body_of_letter_v`, `test_extra_fields_refused`, `test_lifecycle` (3 states), `test_oldest_first_paging`.
- AC3: `test_author_edits`, `test_only_author_edits` (2 users), `test_at28_stale_edit`, `test_hidden_not_editable`, and `api/tests/test_lock_order_comments.py`: `test_comment_add`, `test_comment_edit`, `test_comment_hide`.
- AC4: `test_at29_hidden_placeholder`, `test_at29_hide_and_unhide`, `test_lifecycle` (round 6: hide and unhide in each closed or archived state).
- AC5: `test_activity`, `test_at95_revisions_and_ranks`, `test_at87_live_events`, `test_at10_comments_kept_after_team_change`, `test_at87_hide_frame_and_placeholder` (round 4: the real hub, the frame and the placeholder).
- AC6: `api/tests/test_link_preview_api.py`: `test_at105_preview_content` (2 users), `test_no_detach_token`.
- AC7: `test_at105_deploy_steps` (2 paths), `test_step_one_checks_a_sent_token` (2 paths), `test_token_required_once_comments_exist` (2 paths), `test_step_one_fresh_and_stale_token` (2 paths).
- AC8: `test_at105_stale_preview_refused` (6 changes, 2 paths), `test_at105_description_change_refused` (2 paths), `test_link_patch_with_detail` (3 fields), `test_forged_tokens` (2 paths), `test_unrelated_change_keeps_token`, `test_at18_comments_persist_after_link`, and `test_project_link_api.py`: `test_text_and_link_in_one_update`, `test_link_with_team_change_refused`.
- AC9: `api/tests/test_inbox_tolerant.py`: `test_unknown_kind_ignored`, `test_mark_read_of_unknown_kind`, `test_cursor_anchor_of_unknown_kind`, `test_roll_forward_keeps_unread`, `test_inbox_rows_match_own_supported` (round 6: the page rule and `own_supported()` give the same rows).
- AC10: `api/tests/test_live_comment_purge.py`: `test_at87_downgrade_refetches_hidden_only`, `test_no_refetch_without_own_downgrade`, `test_at87_dropped_hide_frame_closes_the_subscription` (round 5: the reader loses access, the hide frame drops, the access comes back before any examination). `api/tests/test_live_dropped_frame.py` (round 5): `test_dropped_task_frame_closes_the_subscription` (every `task.changed` change type and `view.refetch`), `test_queue_screen_drop_closes_the_subscription`, `test_dropped_board_frame_keeps_the_subscription`, `test_binding_drop_is_not_a_denial`.
- AC11: `web/src/DiscussionPurge.test.tsx`: "AT-105: the preview lists the comments without a hidden body", "the preview says when there are no comments", "a changed preview asks for a fresh confirmation", "the move sends the revision of the preview". `web/src/TaskProjectLink.test.tsx`: "Move task saves the destination" and "Move task to operational work" assert the token in the body.
- AC12: `web/src/DiscussionPurge.test.tsx`:
  - "every live state change purges the discussion" (comments frame, view.refetch, first subscribed, access closure, subscribed after the renew, a `limit` error, a close with its hold, subscribed after a reconnect, purge message of another tab, and no purge on a detail change)
  - round 3: "a socket close drops the cached preview before any reconnect" (a late options answer is ignored)
  - round 3: "AT-87: a tab that stays disconnected drops the hidden body" (both sockets close, tab 1 reconnects, tab 2 gets 4003 and waits)
  - round 4: "AT-87: a task page loads no preview before its subscribed"
  - round 5: "a late 404 of an older preview request changes nothing"
  - round 4: "AT-87: a task opened while the socket waits after 4003 loads no preview"
  - round 4: "AT-87: after a limit error the preview does not load again" (a late options answer is ignored)
  - round 4: "the preview follows the subscription: $name", one case for each live state. The states are subscribed, close 1006, 1011, 4001 and 4003, and client close. They are also the errors limit, not_found and internal, access closure, renew, task switch, comments frame, view.refetch and purge message
  - "AT-87: two tabs drop a hidden body, and a sibling tab stays signed in" (two tabs with their own live client and purges on one channel bus, a late options answer and a late preview comment page, a sibling tab on another task with `/me` failing)
  - "a purge leaves the session channel and /me alone", "only a purge message of this task purges", "the purge message shape".
- AC13: `test_at105_every_comment_in_paged_preview`, `test_at29_hidden_comment_on_a_later_page` (round 5, 2 users), `test_at105_comment_between_pages_restarts`, `test_preview_page_cursor_rules`. Vitest: "AT-105: Move task waits until every preview comment is loaded", "a changed discussion between pages restarts the preview".

## Adversarial cases (beyond the spec edge cases)

- A Portfolio viewer posts a comment to a known task ID and to an unknown one. Both get the same `404` (spec 065 test guidance, I3-06).
- Extra body fields cannot set the author, the revision or the hidden flag (`test_extra_fields_refused`).
- The runtime role cannot delete a comment or alter the table (`test_runtime_role_cannot_delete`).
- A token of another destination, a token with characters outside ASCII and a token over 64 characters never move the task. A token alone in a `PATCH` is refused (`test_forged_tokens`).
- A change outside the destination scope keeps the token valid (`test_unrelated_change_keeps_token`).
- A cursor anchored on a row of an unknown notification kind gets `400` (`test_cursor_anchor_of_unknown_kind`).
- Another user's downgrade and an administrator who stays an administrator send no control frame (`test_no_refetch_without_own_downgrade`).
- A purge message for another task, a malformed message and a session message change nothing (web).

## Mutation checks run during the build

- The downgrade purge switched off: `test_at87_downgrade_refetches_hidden_only` fails.
- Round 2: no purge on `subscribed`: two tests fail. Round 4 replaces one of them with "AT-87: a task page loads no preview before its subscribed".
- Round 2: the purge of a `comments` frame not sent to other tabs: "AT-87: two tabs drop a hidden body, and a sibling tab stays signed in" fails.
- Round 3: no purge on a close: three tests fail, also "a socket close drops the cached preview before any reconnect". A `subscribed` purge that stays in its tab: "AT-87: a tab that stays disconnected drops the hidden body" fails.
- Round 6: no action filter in `inbox_rows()`: `test_inbox_rows_match_own_supported` fails.
- Round 5: no close after a dropped task frame: 8 tests fail. The `404` purge before the freshness check: "a late 404 of an older preview request changes nothing" fails.
- Round 4: no initial hold: 17 tests fail. A purge that also ends the hold: 14 tests fail.
- Round 3: the check with `\v` in place of `\013` passes the same tests. PostgreSQL 17 reads `E'\v'` as a vertical tab, although its manual does not list that escape.

## Browser smoke test

- Round 3: `e2e/tests/first-frame.ts` records a session end only from the session channel `pm-session`. A purge message on `pm-purge` is not a session end.

## How to run

```bash
uv run pytest api/tests/test_comment_migration.py api/tests/test_comments_api.py \
  api/tests/test_link_preview_api.py api/tests/test_inbox_tolerant.py \
  api/tests/test_live_comment_purge.py api/tests/test_lock_order_comments.py -q
npm --prefix web test -- src/DiscussionPurge.test.tsx src/TaskProjectLink.test.tsx
```

`make test` runs all of them.
