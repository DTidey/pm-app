### Added

- The live topic `project:{project_id}` for the project page, with the check of `GET /api/v1/projects/{project_id}`. A Portfolio viewer subscribes to a readable project (packet `153-live-project-page`).
  - A project edit gives `project.changed {change: detail}`, and a task create, move, scope change or departure on the project board gives `project.changed {change: counts}`. No frame holds a field key, a value, a task or a count.
  - A Portfolio viewer gets no frame for a change of "Contributors only" fields alone.
  - The access re-check closes a project page subscription that its user can no longer read.
- The project page reloads after a change of another user, and the project board header reloads after a project edit. An access closure or a refetch purges the project page in every tab.
