### Added
- The browser end-to-end case of the 90-day notification purge on a connected inbox, AT-64.8 and AT-64.10 (packet `070-purge-invalidation-e2e`):
  - a purge channel in `e2e/run_e2e.py`, so the Playwright runner can ask the host to age the notifications of one task title and run `notifications-purge`
  - the Playwright project `purge-invalidation`, which checks the live removal of a readable row and no frame for a row of a task that B cannot read.
