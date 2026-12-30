### Added

- `POST /api/v1/tasks/{task_id}/archive` and `POST /api/v1/tasks/{task_id}/restore` with `If-Match` on the scope revision (packet `157-task-archive-writes`).
  - A Contributor or administrator who reads the task archives and restores it, in every lifecycle state. A Portfolio viewer gets the answer for a missing task.
  - Each write bumps the disclosure revision, writes `access.changed`, one `task.archived` or `task.restored` activity entry and the live events of the boards, the task page and the project page counts.
  - Each write sets a lock timeout of 2 seconds and a statement timeout of 10 seconds.
  - A restore puts the task at the bottom of its column on each board where it returns. Inside an archived project the task flag clears and the ranks stay.
- Task answers, My tasks rows and search task rows hold `archive_labels`: `archived`, `project_archived` or both (packet `157-task-archive-writes`).
- The task page offers Archive or Restore with a confirmation, a conflict message and a retry message (packet `157-task-archive-writes`).
- Migration `0019`: the activity actions `task.archived` and `task.restored` (packet `157-task-archive-writes`).

### Changed

- The task page shows "Archived", "Project archived" or both in place of "(archived)". The page of an effectively archived task offers no other write control (packet `157-task-archive-writes`).
- The project board of an archived project holds no task (packet `157-task-archive-writes`).

### Fixed

- The live departure frame of an archived task now reaches the team board: an archived task counts as off its team board (packet `157-task-archive-writes`).
