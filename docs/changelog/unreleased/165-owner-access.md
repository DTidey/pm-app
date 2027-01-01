### Added

- `PUT /api/v1/projects/{project_id}/owner` with `If-Match`: the owner or an administrator transfers the project to an enabled Contributor or administrator, in every project state (packet `165-owner-access`).
  - A missing, suspended or Portfolio viewer target gets `422 invalid_reference`. The current owner gets `422 owner_unchanged`.
  - The transfer adds no grant for the former owner (DEC-62.3). The former owner keeps only the access of other routes.
  - The transfer is an access change. It bumps the disclosure revision, writes `access.changed` with `from_user_id` and `to_user_id`, one audit row and one `project.owner_changed` history entry.
- `GET /api/v1/projects/{project_id}/owner-candidates`: 20 enabled Contributors and administrators for each page, without the current owner, for managers only (packet `165-owner-access`).
- The access section of the project page, for the owner and administrators (packet `165-owner-access`).
  - The grant list with add and remove, the visibility change and the owner transfer.
  - Each change has a confirmation.
- The list of projects with an inactive owner has the action "Transfer owner". It opens the access section of the project (packet `165-owner-access`).
- The project history shows the owner transfer with the names of both owners (packet `165-owner-access`).

### Changed

- The live watcher re-checks open project pages (packet `165-owner-access`).
  - A role change or an owner transfer can change whether the user manages the project. The page then gets `view.refetch`.
  - The RAG history and the grant list then leave the page.
- The live watcher undoes an owner transfer. A team board or an inbox of a former owner with partial loss gets `view.refetch` (packet `165-owner-access`).
