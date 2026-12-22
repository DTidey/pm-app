### Added
- Bulk actions on selected tasks, build packet I3-09 of spec 065 (packet `087-bulk-actions-api`):
  - `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk` for at most 100 explicit task IDs
  - the assignee replacement (replace X with Y, or remove X) and the responsible-team change
  - one transaction for each batch. One stale, denied or invalid task changes nothing, and the refusal names positions and reason classes only
  - the write compares the `change_revision` of each task with the preview
  - a team change raises the revisions of each task, increments the disclosure revision once and sends the team board departures of each task
  - migration `0013`: the activity action `task.assignee_replaced`, shown as "Replaced X with Y as an assignee". The added person gets an assignment notification.
- `GET /api/v1/teams/{team_id}/outstanding-tasks` lists the tasks that block a team retirement, for administrators (packet `087-bulk-actions-api`).
