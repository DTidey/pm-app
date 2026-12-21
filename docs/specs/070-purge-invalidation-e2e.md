# Browser end-to-end case of the purge invalidation

**Spec file:** `docs/specs/070-purge-invalidation-e2e.md`  
**Spec slug:** purge-invalidation-e2e  
**Status:** Done  
**Owner:** Hermes  
**Date:** 2026-12-20

## Problem statement
- DEC-45 build-plan condition 2 is C. The 90-day notification purge publishes access-filtered invalidations, and a test proves them on a connected client.
- Packets 028 and 032 proved two parts only (DEC-47.15):
  - the server test `api/tests/test_live_purge_invalidation.py::test_purge_reaches_connected_inbox`
  - the Vitest case "the purge invalidation removes the purged row from the open inbox", with an injected frame.
- No browser end-to-end case runs the purge. So AT-64.8 and AT-64.10 are Gap (`docs/reviews/increment-2-acceptance.md`, section 8, item 14).
- DEC-50.19 (answer A) and DEC-50.21 row 4: a test-harness packet adds the browser end-to-end case before Increment 2 acceptance.
- The blocker that the packet 032 test plan names: the Playwright runner is a separate container. It has no database client and no Docker. It cannot age a notification or start the purge.

## Requirements covered
| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-64.8 | C (DEC-45 condition 2, DEC-47.15) | `docs/acceptance/increment-2-catalogue.md` | A browser test: the purge of a notification of B reaches the connected inbox of B, and the row goes without a reload |
| AT-64.10 | C (DEC-45 condition 2, DEC-47.15) | `docs/acceptance/increment-2-catalogue.md` | A browser test: the purge of a row of a task that B cannot read sends no frame to B |
| AT-64 | C | `docs/requirements/06-delivery-and-acceptance.md`, section 5.11 | Only the purge parts AT-64.8 and AT-64.10 |
| NT-03 | C | `docs/requirements/01-work-management.md` | The test runs the real 90-day purge through the `notifications-purge` operator command. No rule changes |
| DEC-45 build-plan condition 2 | C | `docs/requirements/07-decision-register.md`, section 5.24 | The connected-client test in a browser |
| DEC-50.19, DEC-50.21 row 4 | C | `docs/requirements/07-decision-register.md` | This packet is the test-harness packet that these parts name |

This packet changes no application code, no requirement and no C rule.

## Scope
In scope:
- `e2e/run_e2e.py`: a host thread, the purge channel, that runs while Playwright runs. It answers requests that the runner writes into a channel folder.
- `e2e/tests/purge-channel.ts`: the runner side of the channel.
- `e2e/tests/purge-invalidation.spec.ts`: the browser case of AT-64.8 and AT-64.10.
- `e2e/playwright.config.ts`: the project `purge-invalidation`.
- `tests/test_e2e_runner.py`: unit tests of the channel.

Out of scope / non-goals:
- Any change to `api/`, `web/`, the seed, the migrations or the Compose files.
- A test-only API route. A new dependency in the runner.
- The other AT-64 parts. They already pass (packet 032).
- The removal of the unused purge function (packet 069).
- Updates of the review records and the catalogue run. Refer to "Follow-ups".

## Assumptions
- The `notifications-purge` operator command runs the same function as the hourly purge of the API (`purge_notifications()` in `api/src/pm/modules/notifications/purge.py`).
- The outbox position `pos` follows the commit order (`api/src/pm/live/models.py`). The hub delivers events in `pos` order (`api/src/pm/live/hub.py`).
- A contributor cannot read a task in a restricted project that the contributor does not own and has no grant for (AC-04).
- The API runs its own purge at start-up and then every hour. The test run is shorter than one hour after the start, so no API purge runs between the ageing and the operator purge.

## Proposed behavior / API
### Public interface
- `e2e/run_e2e.py`:
  - `Run.channel`: the folder `<run folder>/channel`. The run folder is private (mode 0700) and the cleanup removes it.
  - `Run.channel_host`: the folder `<run folder>/channel-host`. The runner never sees it. It holds the answers until their rename into the channel.
  - `runner_command(run, uid, gid, *, channel=False)`: with `channel=True`, it mounts the folder at `/run/pm-e2e/channel` and sets `PM_E2E_CHANNEL`. `run_measure.py` does not set it, so the measurement runner is unchanged.
  - `PurgeChannel`: a context manager around the Playwright run. Its thread checks the folder every 0.2 seconds.
  - `channel_title()`, `age_notifications()`, `purge_notifications()`, `read_request()`, `answer_request()`, `write_response()` and `answer_requests()`.
- `e2e/tests/purge-channel.ts`: `ageAndPurge(title)` and `purgeLine(events)`.

### Inputs / outputs
- Input: a file `<name>.request` with the JSON object `{"title": "<task title>"}`. The name matches `[a-z0-9-]{1,40}\.request`.
- The host does two fixed steps:
  1. psql, as `postgres` in the database container of the run, sets `created_at` of the notifications of the tasks with this title to 2184 hours (91 days) ago. psql quotes the title (`:'title'`).
  2. `docker compose run --rm operator notifications-purge`, the operator command of packet 031. It gets `PM_ENVIRONMENT=development` and the Dex issuer of the run, as `dev-seed` does.
- Output: a file `<name>.response` with `{"aged": <rows>, "purge": "<last output line>"}`. The host deletes the request before the purge runs. It writes the answer to a new temporary file in the host-only folder and renames it into the channel.
- Error handling: a refused request or a failed step gives `{"error": "<class>: <first line>"}`. The runner test then fails with this text. The message holds no command line and no password.

### Examples
```text
runner: purge-k1-1.request  {"title": "Purged readable k1"}
host:   purge-k1-1.response {"aged": 1, "purge": "notifications-purge: deleted 1 notifications, published 1 inbox events"}
```

## Acceptance criteria
- AC1: The spec, the test plan and the PR draft exist with the prefix 070. The packet adds the changelog fragment `docs/changelog/unreleased/070-purge-invalidation-e2e.md` and the log file `log/070-purge-invalidation-e2e.md`. It changes no file under `api/`, `web/`, `deploy/` or `docs/requirements/`.
- AC2: `make e2e-dev` runs the purge channel while Playwright runs. A request ages only the notifications of its task title and runs the `notifications-purge` operator command. The answer holds the aged row count and the purge summary. The channel refuses any other request body and any other file name, and it runs no command for them. The measurement runner gets no channel mount.
- AC3: AT-64.10. B has the inbox open with a confirmed live user subscription. The purge of the one notification of B on a task that B cannot read deletes 1 row and publishes 0 inbox events. B receives no `notifications.changed` frame for it. The readable row and the unread count stay.
- AC4: AT-64.8. Next, the purge of the one notification of B on a readable task deletes 1 row and publishes 1 inbox event. B receives `notifications.changed` on the same socket. The row goes from the open inbox and the unread count falls by 1, with no reload.
- AC5: AT-64.10. After both purges, the inbox socket of B carries exactly one `notifications.changed` frame. The page opened no other socket and made no second user subscription. The page did not reload.

## Security considerations
- Auth/authz impact: none. The application code does not change. The test proves the C access filter of the purge (AC-27 rules 13 and 14, NT-02).
- Input handling or injection risk:
  - The channel accepts only a JSON object with one `title` key. The title matches `[A-Za-z0-9][A-Za-z0-9 .-]{0,119}`, and a request file holds at most 1024 bytes.
  - psql quotes the title as a literal (`:'title'`). The SQL text is fixed. A title cannot hold a quote, a backslash or a newline.
  - The host runs fixed argument lists with no shell, through the existing `execute()`.
- Secrets or credential handling: none added. psql runs as `postgres` inside the database container of the run, as `create_runtime_role()` already does. No password passes through the channel.
- Data exposure or privacy impact: none. The answer holds a row count and the one summary line of the operator command.
- File system access impact: the runner gets one more writable mount, the channel folder. It is a new subfolder of the private run folder, not the run folder itself. The run folder with the env file and the CA key is not mounted. The cleanup removes it.
  - The runner can write the channel folder. So the host never follows a name in it.
  - The host opens a request with `O_NOFOLLOW` and reads it only when `fstat` shows a regular file. It skips a symbolic link, a FIFO and every other file type.
  - The host writes an answer only in the host-only folder, with `tempfile.mkstemp()`. A rename then replaces the response name. A rename replaces a symbolic link at that name and never writes through it.
- Network or external service impact: none. Only the throwaway stack of the run.
- Dependency or supply-chain impact: none. The runner side uses only `node:fs/promises`. The host side uses only the Python standard library.
- Security notes for reviewers/testers: the channel exists only in `make e2e-dev`. It has no effect on the application images, on CI or on production.

## Edge cases
- The API purge at start-up ran before Playwright. It deleted no row of this test, because the test creates its rows later.
- A purge of 0 rows publishes 0 events. So the AT-64.10 step also checks "deleted 1 notifications".
- A frame of the hidden purge can come late. The readable purge commits later, so its frame comes after any frame of the hidden purge. So exactly one frame after both purges proves that the hidden purge sent none.
- A failed answer write does not repeat the purge, because the request is already gone.
- A reconnect refetch would also remove the row without a frame. AC5 rules it out: one socket, one user subscribe request and one confirmation on it.
- The live watch is armed on the inbox page before its document loads. It counts every socket, every user subscribe request, every confirmation and every `notifications.changed` frame of that document. So an earlier socket or a second subscription cannot escape the checks.
- A frame of another type, for example `task.changed`, starts no feed read in the inbox. So the recorder keeps every server frame after the confirmation, apart from heartbeats. The only such frame across both purges must be `notifications.changed` for the confirmed subscription of B.
- The client reloads the count and the list once after the confirmation. The baseline comes from this reload, so the reload is over before the purges.
- The plain "Inbox" label also shows while the count loads or after a failed count read. So the baseline count comes from the first count read of the inbox document. It must answer 200 and be above 0.
- An answer to an earlier request must not count as the refresh. So after the readable purge, the test uses only feed reads that start after a mark set before the purge. Every count and list read must answer 200.
- A failed list read can replace the rows with an error. So the test also checks that no alert shows and that the inbox list shows.
- The live watch starts after the setup, so no assignment frame reaches a socket of B.

## Test guidance
- AC1 -> review of the packet files and `.github/scripts/validate_pr.py`.
- AC2 -> `tests/test_e2e_runner.py`: `test_runner_command_mounts_the_purge_channel`, `test_purge_channel_answers_a_request`, `test_age_is_older_than_the_retention`, `test_adversarial_purge_request_refused`, `test_adversarial_purge_channel_files`, `test_purge_channel_thread`, `test_adversarial_symlinked_request_skipped`, `test_adversarial_planted_response_link`, `test_adversarial_response_folder_runs_the_purge_once`.
- AC3, AC4, AC5 -> `e2e/tests/purge-invalidation.spec.ts` "the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)".

## Follow-ups
- `docs/reviews/increment-2-acceptance.md` (sections 4.2, 6.1, 7.2 and 8, item 14) and `docs/reviews/increment-2-catalogue-run.md` (AT-64.8, AT-64.10) still show Gap. They change to Pass after a recorded `E2E` run on the acceptance commit (DEC-47.11). This packet does not edit them.
- `docs/test-plans/032-live-notifications.md` names the browser case as a gap. It is a record of packet 032 and stays unchanged.

## Decision log
- 2026-12-20: a host-side purge channel in the harness, not a test-only route or a runner dependency. Reason: the brief allows only test code and harness helpers. Refer to `log/070-purge-invalidation-e2e.md`.
