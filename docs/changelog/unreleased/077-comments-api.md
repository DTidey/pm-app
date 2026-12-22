### Added
- Task comments, build packet I3-06 of spec 065 (packet `077-comments-api`):
  - migration `0011`: the table `task_comment`, the column `task.discussion_revision` and the activity action `task.comment_added`
  - `GET` and `POST /api/v1/tasks/{task_id}/comments`, `PATCH /api/v1/comments/{comment_id}`, and `POST /api/v1/comments/{comment_id}/hide` and `.../unhide`
  - oldest first, at most 10,000 characters for each body, edit by the author with `If-Match`, hide and unhide by administrators with an audit row
  - an ordinary reader gets a placeholder for a hidden comment. An administrator gets the retained body and the moderation actor and time
  - each comment change raises `change_revision` and `discussion_revision` and sends the live change `comments`. No event holds comment text.
- The project-link preview holds the description, the comments and a preview token for each choice. Both save paths check the token, and a changed preview gets `409 link_preview_changed` (packet `077-comments-api`).
- `GET /api/v1/tasks/{task_id}/project-link-comments` gives the later pages of the preview comments. The client allows the move only after it loads every comment (packet `077-comments-api`).
- The setting `PM_COMMENTS_ENABLED` for the two deploy steps of spec 065. The default `false` keeps the comment routes off and the token optional while no comment exists. Once a comment exists, every project-link save needs the token (packet `077-comments-api`).
- The web client sends the preview token with the revision of the preview. It lists the comments of the preview without hidden bodies (packet `077-comments-api`).
- The web client shows the preview of a task only while a live subscription of that task is confirmed. A closed connection, a subscription error and a task change hold the preview until the next confirmation (packet `077-comments-api`).
- The web client purges a cached preview after a comment change, a refetch and a subscription confirmation. The purge reaches the other tabs of the browser (packet `077-comments-api`).

### Changed
- A task `PATCH` with `project_id` and also `title`, `description` or `team_id` gets `422 link_with_detail_change`. Before, one request saved a text change and a link change together (packet `077-comments-api`).
- The inbox list, the unread count, the cursor anchor, Mark read and Mark all read ignore a notification whose kind the image does not know. Such a row stays unread (packet `077-comments-api`).
- After a downgrade of an administrator, the open task pages whose task has a hidden comment get `view.refetch` (packet `077-comments-api`).
- A task frame that the check before send drops closes its task subscription with `subscription.closed {access}`. The client then reloads the task and subscribes again (packet `077-comments-api`).
