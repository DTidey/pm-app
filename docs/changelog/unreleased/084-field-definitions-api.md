### Added
- Custom field definitions on tasks, build packet I3-11 of spec 065 (packet `084-field-definitions-api`):
  - migration `0012`: the table `field_definition`, the column `task.custom_values` with a GIN index, the column `project.card_field_keys` and the activity actions `task.custom_values_changed` and `task.custom_values_removed`
  - `GET` and `POST /api/v1/fields`, `GET` and `PATCH /api/v1/fields/{field_id}`, `POST /api/v1/fields/{field_id}/retire`, `.../restore` and `.../promote`, `GET /api/v1/fields/{field_id}/promotion` and `PUT /api/v1/projects/{project_id}/card-fields`
  - organisation fields for administrators, and project custom fields for the project owner or an administrator
  - all nine types, with a generated key that never changes. An edit of `settings` changes only the named keys
  - the limits of 50 organisation fields, 30 project custom fields and 100 options, with an advisory lock against concurrent creates
  - a `contributors_only` change, a retirement, a restoration and a promotion bump the disclosure revision. Every definition change writes an administrator audit row.
- `GET /api/v1/admin/audit` with `task_id` or `field_id` gives administrators the matching audit rows, newest first (packet `084-field-definitions-api`).

### Security
- The runtime database role can read `admin_audit`. Only the administrator audit route reads it (packet `084-field-definitions-api`).
