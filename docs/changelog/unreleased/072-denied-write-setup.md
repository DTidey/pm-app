### Added
- `dev-seed` writes a third demo project, Kiosk rollout, in the Completed state with three tasks. A rerun on an existing database adds only this project and its tasks (packet `072-denied-write-setup`).
- The Playwright spec `e2e/tests/manual-m5-real-denied.spec.ts` reaches each denied task write of M5 with the real 403 of the server, and checks the real 403 of "Create project" after a role change (AT-136.1, DEC-50.20) (packet `072-denied-write-setup`).
