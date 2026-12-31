### Added

- Field definitions on projects and risks/issues (packet `163-field-definitions`):
  - Administrators manage organisation fields on projects and on risks/issues. The owner and administrators manage project custom fields on risks/issues.
  - "Required when created" is available on organisation fields of projects and risks/issues. "Show on cards" stays for organisation task fields only.
  - A Portfolio viewer reads the organisation fields of projects and risks/issues that are not "Contributors only". Viewers read no project custom field definition.
  - The 30 project custom fields of a project count tasks and risks/issues together. Each record type has its own 50 organisation fields.
  - `GET /api/v1/people` serves the person fields of a project, a new project, a risk/issue and a new risk/issue.

### Changed

- A CF-10 type change or option removal of a project or risk/issue field gets `422 record_type_not_available` until values on these records exist (packet `163-field-definitions`).
