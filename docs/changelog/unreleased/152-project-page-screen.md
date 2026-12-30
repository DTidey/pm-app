### Added

- The project page at `/projects/{id}/overview`: the project information, the read-only owner, the manual status and the task counts under Unarchived only. Every reader of the project reads it (packet `152-project-page-screen`).
  - The owner and administrators edit the name, description, dates, priority and status. The form sends `If-Match`, shows the limits at input and keeps the draft after a stale revision.
  - The project list links Portfolio viewers to the project page. The project board header links to the project page.

### Changed

- `GET /api/v1/projects/{project_id}` gives zero in each count column for an archived project, the Unarchived only default (packet `152-project-page-screen`).
