### Added
- The CF-10 field change job (packet `110-cf10-field-change-job`):
  - `POST /api/v1/fields/{field_id}/convert` for text to long text, single-select to multi-select, number to text, date to text and single to multiple people. Every other type change gets `422 field_type_change_not_allowed`
  - `POST /api/v1/fields/{field_id}/options/{option_id}/remove` with a target option or empty
  - the worker job `apply_field_change`, which changes every stored value, the definition and one activity entry for each changed task in one transaction
  - a reconciliation task every minute and a nightly job clean-up that keeps the jobs of active changes
  - one `field.values_changed` live event for each job, with frames for project boards, team boards and task pages
- Migration `0015`: the table `field_change`, the index `uq_field_change_active`, and the two new outbox event types (packet `110-cf10-field-change-job`).
- The field lists show "Waiting for the worker", "Applying the change" or the failure of a change (packet `110-cf10-field-change-job`).

### Changed
- While a field change is active, other changes of that field get `409 field_change_pending` (packet `110-cf10-field-change-job`).
- The field definition answers hold `change`, the active or failed change of the field (packet `110-cf10-field-change-job`).
- A task create or update with custom field values waits at most 2 seconds for each lock, then gets the retryable `503` (packet `110-cf10-field-change-job`).

### Fixed
- The team board screen keeps one result for each frame check, so each group of one field change event gets its own access result (packet `110-cf10-field-change-job`).
