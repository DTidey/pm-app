### Fixed
- The Playwright test of AT-64.1 and AT-64.2 reads the unread count before the assignment from the server. It counts only the subscriptions of open sockets. It no longer fails when the first count load is late (packet `143-e2e-live-flakes`).
- The Playwright test of M4 (AT-31.7, AT-136.9) clicks Move to for user A only on a quiet board. It confirms that the click sent the move. It no longer fails when a background reload ignores the click (packet `143-e2e-live-flakes`).
