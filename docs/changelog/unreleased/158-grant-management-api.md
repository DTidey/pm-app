### Added

- `POST /api/v1/projects/{project_id}/grants` and `DELETE /api/v1/projects/{project_id}/grants/{grant_id}`: the owner and administrators add and remove user and team grants in every project state (packet `158-grant-management-api`).
  - A suspended or missing user and a missing team get `422 invalid_reference`. A retired team gets `409 team_retired`. A duplicate gets `409 grant_exists`.
  - A grant never confers a role. A Portfolio viewer with a grant reads the project only.
- `PUT /api/v1/projects/{project_id}/visibility` with `If-Match`: the owner and administrators change the project visibility, also on an archived project (packet `158-grant-management-api`).
- `GET /api/v1/projects/{project_id}/grants` and `GET /api/v1/projects/{project_id}/grant-candidates`: the grant list and 20 candidates for each page, for managers only (packet `158-grant-management-api`).
- Each grant and visibility change is an access change. It bumps the disclosure revision, writes `access.changed`, one audit row and one project history entry (packet `158-grant-management-api`).
- The live watcher undoes grant and visibility changes. A team board or an inbox that loses part of its data gets `view.refetch` (packet `158-grant-management-api`).
- Migration `0020`: `INSERT` and `DELETE` on `project_access_grant` for the runtime role, and the history actions `project.grant_added`, `project.grant_removed`, `project.visibility_changed` and `project.owner_changed` (packet `158-grant-management-api`).
- The project history panel shows the grant and visibility entries with a short neutral text. An entry of an unknown action shows a neutral text (packet `158-grant-management-api`).
