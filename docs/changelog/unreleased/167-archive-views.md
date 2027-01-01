### Added

- `GET /api/v1/projects/{project_id}/archived-tasks` and `GET /api/v1/teams/{team_id}/archived-tasks`: the archived view with the effectively archived tasks, their labels and a restore permission (packet `167-archive-views`).
- `archive_scope` on search, My tasks and the My tasks filter options. `include_archived` adds the permitted archived records, and the order does not change (packet `167-archive-views`).
- The archived task lists in the web, with a Restore control on each row that the reader can restore (packet `167-archive-views`).
- The "Include archived" checkbox on search and My tasks. The address holds the value only (packet `167-archive-views`).
- A scope choice for the task counts on the project list and the project page (packet `167-archive-views`).

### Changed

- The task counts of the project list follow its archive scope. `GET /api/v1/projects/{project_id}` takes `archive_scope` for its counts (packet `167-archive-views`).
- The board of an archived project shows a notice with a link to the project page (packet `167-archive-views`).
