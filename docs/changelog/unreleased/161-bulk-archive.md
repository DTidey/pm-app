### Added

- The bulk action `archive` for `POST /api/v1/tasks/bulk/preview` and `POST /api/v1/tasks/bulk` (packet `161-bulk-archive`).
  - At most 100 task IDs, Done tasks only. A task that is not Done stops the whole batch.
  - A Done task that is already archived stays as it is, with no activity entry and no live event.
  - Each changed task gets one `task.archived` activity entry and the live events of the single archive.
  - The batch bumps the disclosure revision once, and not at all when no task changes.
  - The write sets a lock timeout of 2 seconds and a statement timeout of 10 seconds.
- The board selection bar offers "Archive Done tasks", with a preview of the changed and unchanged tasks (packet `161-bulk-archive`).
