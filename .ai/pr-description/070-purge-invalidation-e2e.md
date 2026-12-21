## Summary
- Packet 070 adds the browser end-to-end case of the 90-day notification purge on a connected inbox. It closes AT-64.8 and AT-64.10 and DEC-45 build-plan condition 2 (DEC-50.19, DEC-50.21 row 4).
- The Playwright runner has no database client and no Docker. A new purge channel in `e2e/run_e2e.py` lets the runner ask the host to age the notifications of one task title and run the `notifications-purge` operator command.
- No application code, seed, migration, Compose file or dependency changes.

## Spec
- Spec: `docs/specs/070-purge-invalidation-e2e.md`
- Test plan: `docs/test-plans/070-purge-invalidation-e2e.md`
- PR draft path: `.ai/pr-description/070-purge-invalidation-e2e.md`
- Requirements covered: AT-64.8 and AT-64.10 (C), DEC-45 build-plan condition 2 (C), NT-03 (C, unchanged).

## Changes
- `e2e/run_e2e.py`: `Run.channel`, the `channel` option of `runner_command()`, and `PurgeChannel` with its functions. Only `make e2e-dev` mounts the channel. `run_measure.py` does not change.
  - Review round 1: the host opens a request without following a symbolic link and reads only a regular file. It writes each answer in a host-only folder and renames it into the channel.
- `e2e/tests/purge-channel.ts` (new): `ageAndPurge()` and `purgeLine()`.
- `e2e/tests/purge-invalidation.spec.ts` (new): the browser case.
- `e2e/playwright.config.ts`: the project `purge-invalidation`.
- `tests/test_e2e_runner.py`: nine channel tests. Five are adversarial. They cover nine refused inputs, a symbolic link and a FIFO as requests, a symbolic link at the response path and a folder at the response path.
- The spec, the test plan, this draft, the changelog fragment and `log/070-purge-invalidation-e2e.md`.

## Acceptance Criteria
- [x] AC1: The spec, the test plan and the PR draft exist with the prefix 070. The packet adds the changelog fragment `docs/changelog/unreleased/070-purge-invalidation-e2e.md` and the log file `log/070-purge-invalidation-e2e.md`. It changes no file under `api/`, `web/`, `deploy/` or `docs/requirements/`.
- [x] AC2: `make e2e-dev` runs the purge channel while Playwright runs. A request ages only the notifications of its task title and runs the `notifications-purge` operator command. The answer holds the aged row count and the purge summary. The channel refuses any other request body and any other file name, and it runs no command for them. The measurement runner gets no channel mount.
- [x] AC3: AT-64.10. B has the inbox open with a confirmed live user subscription. The purge of the one notification of B on a task that B cannot read deletes 1 row and publishes 0 inbox events. B receives no `notifications.changed` frame for it. The readable row and the unread count stay.
- [x] AC4: AT-64.8. Next, the purge of the one notification of B on a readable task deletes 1 row and publishes 1 inbox event. B receives `notifications.changed` on the same socket. The row goes from the open inbox and the unread count falls by 1, with no reload.
- [x] AC5: AT-64.10. After both purges, the inbox socket of B carries exactly one `notifications.changed` frame. The page opened no other socket and made no second user subscription. The page did not reload.

## Tests
- AT-64.8 and AT-64.10: `e2e/tests/purge-invalidation.spec.ts` "the purge reaches the open inbox of B live, and a hidden row sends B no frame (AT-64.8, AT-64.10)".
  - B signs in on a separate page. The live watch and the feed recorder are armed on the inbox page before its document loads.
  - The test asserts one live connection, one user subscribe request and one confirmation for the inbox document.
  - The recorder keeps every server frame after the confirmation, apart from heartbeats. Across both purges, the only such frame is `notifications.changed` for the confirmed subscription of B.
  - The baseline unread count comes from the reload that follows the confirmation. Every read of the load must answer 200, and the count must be above 0.
  - After the readable purge, the test uses only feed reads that started after a mark set before the purge. Every count read and every list read must answer 200. The last count is the baseline minus 1.
  - Then the test checks the page: the readable row is gone, no alert shows, the inbox list shows, and the label shows the new count.
- The channel: `tests/test_e2e_runner.py`, the nine packet 070 tests.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [x] No meaningful security impact
- [ ] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The channel is test harness code only. It accepts only `{"title": "<title>"}` with a strict title pattern and a size limit. psql quotes the title as a literal. The commands are fixed argument lists with no shell.
  - The runner gets one more writable mount, a new subfolder of the private run folder. The env file and the CA key stay unmounted.
  - The host follows no name in the channel folder. It opens requests with `O_NOFOLLOW` and writes answers through a host-only temporary file and a rename.

## Not in this PR (Follow-ups)
- `docs/reviews/increment-2-acceptance.md` and `docs/reviews/increment-2-catalogue-run.md` still show AT-64.8 and AT-64.10 as Gap. They change to Pass after a recorded `E2E` run on the acceptance commit (DEC-47.11).
- The teardown of `run_e2e.py` waits for the channel thread. Each Docker step of a request allows 600 seconds. A later change can give the requests one shared deadline and stop new work when the teardown starts.
- A `subprocess.TimeoutExpired` error of a channel step names the Docker command in its message (`e2e/run_e2e.py`, `answer_request()`). A later change can reduce it to the step name.
- A deeply nested request can raise `RecursionError` in the JSON decoder of the channel (`channel_title()` in `e2e/run_e2e.py`). The error escapes the request handler and stops the channel thread. A later change can refuse it as a bad request and test that the next valid request still gets an answer.
- Packet 069 removes an unused purge function. The channel calls only the `notifications-purge` operator command. The batch e2e run checks that the two packets work together.

## Checks
- [x] `make lint`
- [x] `make test`
- [x] `make security`
- [x] `make changelog-check`
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`)

## Open Risks
- The hourly API purge can run between the ageing and the operator purge only if a run lasts more than one hour after the API start. The purge summary then shows "deleted 0", and the test fails visibly.
