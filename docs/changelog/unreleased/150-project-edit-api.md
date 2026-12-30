### Added

- `PATCH /api/v1/projects/{project_id}` with `If-Match`: the owner and administrators edit the name, description, dates, priority and manual status of a project that is not archived (packet `150-project-edit-api`).
  - Each edit with a change raises the project revision and writes one project history entry, `project.edited` or `project.lifecycle_changed`.
  - Each edit with a change writes the outbox event `project.changed`. It gives no live frame until the project page topic exists.
- Migration `0016`: the two project history actions, the check `ck_activity_project`, the index `ix_activity_project` and the outbox event type `project.changed` (packet `150-project-edit-api`).
