### Added
- Card field values on the project board and team board API, for the I3-15 screens (packet `102-card-field-api`):
  - `card_fields` on the four board answers: the organisation fields with "show on cards", and on a project board also the project fields in `card_field_keys`
  - `card_values` on each board card, with the current name and state of each stored person
  - a team board never shows a project field
- `column.changed` without a task for a change of the fields shown on cards (packet `102-card-field-api`):
  - a change of "show on cards", or a new organisation field with it on
  - a change of `card_field_keys`
  - one frame for each column of each affected open board.
- The people search of a new operational task: `GET /api/v1/people` with `record_type=task` alone (packet `102-card-field-api`).
