### Added

- `POST /api/v1/projects/{project_id}/archive` and `POST /api/v1/projects/{project_id}/restore` with `If-Match` on the project revision (packet `166-project-archive`).
  - The owner with the Contributor role and administrators archive and restore a project, in every lifecycle state. A Portfolio viewer gets `403`.
  - An archive changes the project row only. No task flag, workflow state or rank changes.
  - A restore runs in one transaction. It returns only the tasks whose own flag is clear. They go to the bottom of their columns on both boards, in their old order.
  - Each write bumps the disclosure revision, writes one project history entry and one `project.archive_changed` outbox row. It sets a lock timeout of 2 seconds and a statement timeout of 10 seconds.
- The live hub expands `project.archive_changed` into the board, task page and project page frames of the open views (packet `166-project-archive`).
- The project page offers Archive or Restore to the owner and administrators, with a confirmation, a conflict message and a retry message. The project history shows the archive and restore entries (packet `166-project-archive`).
- Migration `0022`: the activity actions `project.archived` and `project.restored`, and the outbox event type `project.archive_changed` (packet `166-project-archive`).
