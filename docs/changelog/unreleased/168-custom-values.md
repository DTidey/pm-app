### Added

- Custom values on projects and risks/issues: organisation project fields on projects, and organisation risk/issue fields and project custom fields on risks/issues. The project and risk/issue create and edit routes take `custom_values`, and every read returns the readable values (packet `168-custom-values`).
- "Required when created" (CF-05) applies to project and risk/issue creation and to the next ordinary edit. Archive, restore, access, ownership, RAG and PUB-01 routes are never blocked (packet `168-custom-values`).
- One history entry for each changed custom value in the project history and the risk/issue history (packet `168-custom-values`).
- The project page and the risk/issue detail show the field values and let the owner and administrators edit them (packet `168-custom-values`).
- Migration `0023`: `project.custom_values` and `risk_issue.custom_values` with GIN indexes, and two new history actions (packet `168-custom-values`).

### Changed

- The CF-10 job maps the values of project and risk/issue fields. A type conversion or an option removal of these fields is accepted instead of `record_type_not_available` (packet `168-custom-values`).

### Security

- A Portfolio viewer receives no "Contributors only" field value in any project or risk/issue read. The field is absent, never empty (packet `168-custom-values`).
