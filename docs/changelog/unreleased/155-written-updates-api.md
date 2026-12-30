### Added

- Written progress updates API (packet `155-written-updates-api`):
  - `GET` and `POST /api/v1/projects/{project_id}/updates`: every reader of the project lists the published updates, newest first. The owner and administrators publish on a project that is not archived.
  - `POST /api/v1/progress-updates/{update_id}/correct` and `.../withdraw` with `If-Match` and a reason: the owner and administrators correct or withdraw in every project state. A correction keeps the publication time.
  - `POST /api/v1/progress-updates/{update_id}/restore` and `GET .../revisions`: administrators restore a withdrawn update and read every revision.
  - A correction, a withdrawal and a restoration bump the disclosure revision. Each change writes `project.changed` with no text.
- Migration `0017`: the tables `progress_update` and `progress_update_revision` with their runtime grants (packet `155-written-updates-api`).
