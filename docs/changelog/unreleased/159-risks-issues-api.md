### Added

- Risks and issues API (packet `159-risks-issues-api`):
  - `GET` and `POST /api/v1/projects/{project_id}/risks-issues`: every reader of the project reads the register, unresolved by default. The owner and administrators create on a project that is not archived.
  - `GET` and `PATCH /api/v1/risks-issues/{risk_issue_id}`: a kind, status or responsible person change is a managed edit. A text change is a correction with a reason, in every project state.
  - `POST /api/v1/risks-issues/{risk_issue_id}/withdraw` and `.../restore`, `GET .../revisions` and `GET .../history`: withdrawal by the owner and administrators, restoration and revisions for administrators, the history for the owner and administrators.
  - `GET /api/v1/projects/{project_id}/responsible-candidates`: the unsuspended users who can read the project, for its managers.
  - A correction, a withdrawal and a restoration bump the disclosure revision. Each change writes `project.changed` with no text.
- `risk_count` and `issue_count` on the project read and the project list (packet `159-risks-issues-api`).
- Migration `0021`: the tables `risk_issue` and `risk_issue_revision`, the `RI-` sequence and `activity.risk_issue_id`, with their runtime grants (packet `159-risks-issues-api`).
