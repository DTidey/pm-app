### Added
- Custom field values on tasks, build packet I3-12 of spec 065 (packet `086-field-values-api`):
  - `custom_values` in `PATCH /api/v1/tasks/{task_id}` and, as an option, in `POST /api/v1/tasks`
  - value checks for eight types with the CF-11 limits and no truncation. Person values wait for I3-13
  - `custom_fields` in the task detail, and `removed_fields` in the project-link options
  - the activity actions `task.custom_values_changed` and `task.custom_values_removed`
  - a project move removes the values of the source project's fields. The administrator audit keeps them
  - the task page clears the values and their activity entries after a move, in every tab.

### Security
- The audit log lines of the field definition changes and of the move removal hold identifiers only, no labels, help texts or values (packet `086-field-values-api`).
