### Added

- Automated tests run AT-101 as written on the live team board, with its project-link case and the N-005 reconnect case (packet `095-at101-validation`). A pytest live test and a Playwright test check every expected result of the AT text.

### Fixed

- A board column now reloads when a task leaves from a page that the board did not load (packet `095-at101-validation`, AT-101). Before, the column total still counted the task.
