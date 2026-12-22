# Packet 078: Increment 2 Gap tests, part A (API and access)

## 2026-12-21: AT-106.7 and AT-106.12 with the paired write

- DEC-50.6 B pairs the grant removal with a write that depends on the grant. The test uses a title edit by `contributor`, whose only route to Research is the Platform team grant.
- The removal runs as an access change on the owner role, because no grant route exists yet. It is the `_revoke` helper of packet 043.
- The removal holds after its revision increment. The edit then waits for `disclosure_revision`. The test asserts the lock wait before it releases the removal.
- A control edit before the removal succeeds, so the later 404 comes from the removal and not from the setup.
- `test_at106_grant_removal` stays unchanged for AT-106.8 and AT-106.9.

## 2026-12-21: controlled order for AT-96.11 and AT-96.5

- `test_concurrent_reorders_both_succeed` accepts either final order, because a barrier does not fix which reorder commits last.
- The new test holds the first reorder after its task row locks. The second reorder has read the column and waits for the column lock. So the second write commits last. Both orders run.
- AT-96.5 uses the same holds with a detail edit. The edit and the reorder lock the same task row, so the second write waits for the first in both orders.

## 2026-12-21: the one-hour period of AT-133.2 and AT-133.6

- A wall-clock hour is not possible in a unit test. The test replaces `asyncio.sleep` of the purge loop with a fake that records each wait.
- The constant `PURGE_INTERVAL_SECONDS` stays at its value. The fake proves that the loop asks for 3,600 seconds after each run.
- During the first fake wait, a session ends and an outbox row becomes overdue. The next run deletes both, so each hourly run repeats both purges.

## 2026-12-21: AT-137.12 and AT-96.1

- AT-137.12 needs a risk/issue record to leave out. Risks and issues come in Increment 4. DEC-50.7 does not select a partial test, so the PR lists the case for a deferral.
- AT-96.1 says "keys alone". jsdom does not run the native key activation of a button, so the test is a Playwright test.
- The file name `manual-m1-keyboard-reorder.spec.ts` puts it in the existing `manual-sessions` project. A new project needs a change of `e2e/playwright.config.ts`.
- A keyboard reorder loses the focus in Chromium. `manual-m4-reorder-focus.spec.ts` holds that gap as `test.fixme`. The new test names the gap as a Tab boundary and does not check the focus.
