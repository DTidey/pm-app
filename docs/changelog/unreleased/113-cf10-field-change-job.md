### Fixed
- The outbox purge keeps the `field.change_requested` event of every field change that waits for dispatch. A worker that starts more than 24 hours after the request now still creates the job. The field no longer stays blocked with `409 field_change_pending` (packet `113-cf10-field-change-job`).

### Changed
- Spec 065 section g states the run-count rule of the CF-10 job as packet 110 built it (packet `113-cf10-field-change-job`).
