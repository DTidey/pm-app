### Added
- The task read gives `change_state` on each custom field: the state of an active CF-10 change, else `null`. One query reads it for all fields of the task (packet `117-cf10-field-change-job`).
- The task page shows "Waiting for the worker" or "Applying the change" next to a field that a CF-10 change converts. Its Set and Save controls are inactive with a reason until the change ends (packet `117-cf10-field-change-job`).

### Changed
- The task page and the field list read again every 3 to 12 seconds while a CF-10 change is active. The reads stop when the change ends, while the page is hidden and when the page closes (packet `117-cf10-field-change-job`).
- A field edit, retirement, restoration or promotion refused with `409 field_change_pending` shows "This field is being changed. Try again when the change ends." (packet `117-cf10-field-change-job`).
