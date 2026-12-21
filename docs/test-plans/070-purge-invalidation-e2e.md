# Test Plan: purge-invalidation-e2e

Path: `docs/test-plans/070-purge-invalidation-e2e.md`

## What changed
- `e2e/run_e2e.py`: the purge channel (`PurgeChannel` and its functions) and the `channel` option of `runner_command()`.
- `e2e/tests/purge-channel.ts` (new): the runner side of the channel.
- `e2e/tests/purge-invalidation.spec.ts` (new): the browser case.
- `e2e/playwright.config.ts`: the project `purge-invalidation`.
- `tests/test_e2e_runner.py`: nine new tests of the channel.

## Acceptance tests (06)
| AT case | Test | What it proves |
|---|---|---|
| AT-64.8 | `e2e/tests/purge-invalidation.spec.ts`, step "AT-64.8: the purge of the readable row removes it from the open inbox live" | The purge deletes the row of B and publishes one inbox event. B receives `notifications.changed` on the open inbox socket. The row goes, and the unread count falls by 1, with no reload |
| AT-64.10 | The same test, steps "AT-64.10: the purge of the hidden row publishes no inbox event" and "AT-64.10: B got exactly one frame for both purges, with no reconnect and no reload" | The purge of a row of a task that B cannot read deletes 1 row and publishes 0 events. The inbox socket of B carries no frame for it |
| DEC-45 build-plan condition 2 | The same test | The purge invalidation on a connected client, in a browser, through the real purge, outbox, hub, Nginx and WebSocket |

The test closes AT-64.8 and AT-64.10. It proves exactly the two catalogue cases. The other AT-64 parts keep their packet 032 tests.

## Acceptance criteria coverage
- AC1: review of the packet files. `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`).
- AC2: `tests/test_e2e_runner.py`:
  - `test_runner_command_mounts_the_purge_channel`: the mount and `PM_E2E_CHANNEL` only with `channel=True`. `run_measure.py` never sets it.
  - `test_purge_channel_answers_a_request`: the psql step with the title as a psql variable and the fixed SQL, then the operator command. The answer file, and the request file goes.
  - `test_age_is_older_than_the_retention`: the retention of `purge.py` is 2160 hours, and the ageing is 2184 hours.
  - `test_purge_channel_thread`: the thread answers while it runs and stops at the end.
  - The real `make e2e-dev` run uses the channel twice.
- AC3, AC4, AC5: `e2e/tests/purge-invalidation.spec.ts` "the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)".

## Test setup
1. B signs in once in its own browser context, which only reads the user ID of B. The context then closes.
2. A (owner) creates an organisation project and a restricted project, with one task for each title in the organisation project.
3. A assigns B to both tasks. B gets two notifications.
4. A moves the hidden task to the restricted project (`POST /api/v1/tasks/{id}/project-link` with `If-Match`). B cannot read it now.
5. B signs in on a separate page, checks the 404 and closes that page.
6. The live watch and the feed recorder start on a new page. That page opens the inbox. The readable row shows, and the hidden row does not. The test waits for the confirmed user subscription.

## Adversarial cases (beyond the spec edge cases)
- `test_adversarial_purge_request_refused` (8 cases): SQL text with a quote, a psql meta-command (`\!`), a newline, an extra key, a 121-character title, a number, a JSON list and text that is not JSON. Each gets an error answer, and no command runs.
- `test_adversarial_purge_channel_files`:
  - a request over 1024 bytes is refused
  - a file name outside `[a-z0-9-]{1,40}\.request` is never read or answered
  - a failed psql step answers with its step name only, without the error details, and the purge does not run.
- Review round 1: `test_adversarial_symlinked_request_skipped`. A symbolic link to a host file and a FIFO as requests are skipped. No command runs, and the host file is not read.
- Review round 1: `test_adversarial_planted_response_link` (2 cases). A symbolic link at the response path or at the old temporary path never makes the host write a host file. The response is a regular file.
- Review round 1: `test_adversarial_response_folder_runs_the_purge_once`. A folder at the response path fails the write. The purge runs once, and no temporary file stays.
- The browser case checks the purge summary "deleted 1 notifications". A purge of 0 rows would also publish 0 events, so this check stops a false pass of AT-64.10.
- The browser case rules out a reconnect refetch: one socket and one user subscription. A reconnect would also remove the row without a frame.
- Review round 2: the recorder keeps every user subscribe request of the inbox socket and counts every `notifications.changed` frame on it. The test asserts one subscribe request and one confirmation.
- Review round 2: the baseline unread count comes from a successful count read and is above 0. After the readable purge, a successful count read returns the baseline minus 1 before the test checks the label.
- Review round 3: the live watch is on the inbox page from the start of its document. The test asserts one socket, one user subscribe request, one confirmation and one frame for that document.
- Review round 3: after the readable purge, only feed reads that start after a mark count. Every count and list read must answer 200. The page must show no alert and must show the inbox list.
- Review round 5: the recorder keeps every server frame after the confirmation, apart from heartbeats. No such frame comes before the purges or after the hidden purge. After both purges, the only one is `notifications.changed` for the confirmed subscription of B.
- Review round 5: the baseline comes from the reload after the confirmation, and every read of the load answers 200. The hidden purge step no longer checks feed reads. The all-frame check proves the same thing directly, and the reload of the subscription could fall into that check.

## Commands
- `UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest tests/test_e2e_runner.py -q`
- `flock /dev/shm/pm-e2e.lock make e2e-dev` (all projects, with `purge-invalidation`)
- `make lint`, `make test`, `make security`, `make changelog-check`
