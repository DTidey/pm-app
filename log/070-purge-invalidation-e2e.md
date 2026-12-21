# Packet 070: browser end-to-end case of the purge invalidation

## 2026-12-20: first version

The blocker:
- The packet 032 test plan names it. The Playwright runner is a separate container with no database client, no `pg` dependency and no Docker. The API runs the purge only at start-up and every hour.
- The test must age a notification of B and start the purge while the inbox of B stays connected. A restart of the API to run the start-up purge closes the WebSocket. The reconnect refetch then removes the row without a frame, so that test proves nothing about the invalidation.

Options:
- A test-only API route: an application change. The brief forbids it.
- A PostgreSQL client in the runner: a new dependency. The brief forbids it. The purge also needs the Python function, not only SQL.
- A host-side channel in the harness: chosen. It is harness code only. `run_e2e.py` already runs psql in the database container (`create_runtime_role()`) and the operator service (`dev-seed`).

Channel design:
- A file channel in a new subfolder of the private run folder. The runner already runs as the host user, so both sides can write there. The run folder itself holds the env file and the CA key, so only the subfolder is mounted.
- Not in `e2e/test-results/<run id>`: that folder stays after the run, and Playwright owns the `playwright` subfolder.
- The request carries only a task title. The host runs two fixed steps: the ageing SQL with the title as a psql variable (`:'title'`), and `notifications-purge`. A strict title pattern and a size limit refuse any other request before any command runs.
- 2184 hours (91 days) is the same age as the packet 028 server test (`OLD = "91 days"`). The retention of `purge.py` is exactly 2160 hours.
- `runner_command()` gets the mount only with `channel=True`. `run_measure.py` calls it without the option, so the measurement runner does not change.
- The thread checks every 0.2 seconds and answers through a temporary file and a rename, so the runner never reads a half-written answer.

Test design:
- AT-64.10 needs a notification of B on a task that B cannot read. A assigns B in an organisation project, then moves the task to a restricted project of A (packet 043 project link). The move needs `If-Match` with `detail_revision`.
- The hidden purge runs first, then the readable purge. The outbox position follows the commit order (`live/models.py`), and the hub reads by position (`live/hub.py:201`). So a frame of the hidden purge would come before the frame of the readable purge. Exactly one frame on the inbox socket after both purges proves that the hidden purge sent none. This avoids a fixed wait, which the harness tests forbid.
- The operator summary also proves the server side: "deleted 1 notifications, published 0 inbox events" for the hidden purge.
- B reads its own user ID in a separate context that closes before the setup. So the live watch of B starts after all assignment events, and no late assignment frame reaches the inbox socket.
- The test checks one socket and one user subscription. A reconnect would refetch the inbox and remove the row without a frame, which is a false pass of AT-64.8.

First e2e run:
- The setup and the ageing worked. `notifications-purge` exited with status 2 (invalid settings). `OperatorSettings` refuses the Dex issuer outside development, and the Compose default of `PM_ENVIRONMENT` is `production`.
- Fix: the purge step passes `PM_ENVIRONMENT=development` and the Dex issuer of the run, as `migrate_and_seed()` does for `dev-seed`. The second run passed.

Risk:
- The hourly API purge can run between the ageing and the operator purge only if the run lasts more than one hour after the API start. Then the summary shows "deleted 0" and the test fails visibly. It cannot pass falsely.

## 2026-12-20: batch review round 1 (Codex), symbolic links in the channel

Finding:
- The host wrote each answer to `<name>.partial` in the channel and then renamed it. The runner can write the channel folder. `write_text()` follows a symbolic link, so a link at that name made the host overwrite a file outside the channel. The finding is valid.

Fix:
- The host never follows a name in the channel folder.
- `read_request()` opens a request with `O_NOFOLLOW` and `O_NONBLOCK`, then checks `fstat`. It reads only a regular file. A symbolic link fails the open, and a FIFO or a folder fails the check, so they are skipped. `O_NONBLOCK` stops a FIFO from blocking the thread.
- `write_response()` writes the answer with `tempfile.mkstemp()` in a new host-only folder, `<run folder>/channel-host`. It is not mounted, and it is on the same file system as the channel, so `os.replace()` is a rename. A rename replaces a symbolic link at the response name and never writes through it.
- The host now deletes the request before the purge runs. A failed answer write then raises in the thread, which logs it, and the purge never runs twice for one request.
- A skipped request stays in the folder. The thread checks it again every 0.2 seconds, but it runs no command for it.

Mutation run:
- With the old `.partial` write, `test_adversarial_planted_response_link[purge-7.partial]` fails. The response-name case passes with both versions, because a rename never follows a link.

## 2026-12-20: batch review round 2 (Codex), subscription recorder and unread baseline

Finding 1 (AC5):
- The recorder kept only the last user `sub`. With two subscribe requests before the first answer, it could miss the first confirmation and its frames.
- Fix: one set of user `sub` values for each socket. The recorder notes every user subscribe request, every `subscribed` answer to any of them and every `notifications.changed` frame on the socket. The test asserts one subscribe request and one confirmation on the inbox socket.
- The web client makes one `user:` subscription for each page (`web/src/useNotificationFeed.ts`), so the assertion matches the real client.

Finding 2 (AC3, AC4):
- The label "Inbox" means 0, a count that still loads or a failed count read. A baseline read too early could be 0, and a failed refresh could show the expected label.
- Fix: the test waits for the count answer of the inbox load. It must be 200 and above 0. It then polls the label until it is above 0 and takes the baseline from it.
- Before the readable purge, the test starts to wait for the next count answer. That answer must be 200 with the baseline minus 1. Then the test checks the label.

Not done now (non-blocking): the `TimeoutExpired` message of a channel step names the Docker command. It is a follow-up in the PR draft.

## 2026-12-20: batch review round 3 (Codex), read selection and socket scope

Finding 1 (AC4):
- `nextCount()` waited for the next count answer. It could take a late answer to a read of the inbox load. A failed list read could also remove the row, because the page then shows an error instead of the rows.
- Fix: a feed recorder on the inbox page keeps every count and list request in start order. The AT-64.8 step sets a mark before the purge and uses only the reads after it. Every count read and every list read must answer 200. The last count must be the baseline minus 1. Then the page must show no alert, must show the inbox list and must not show the readable row.
- The mark is set before the purge, not after it. The frame and its refresh can come before the channel answer reaches the runner. No other read runs between the mark and the purge, because the socket is open and no frame came. The hidden purge step checks that no read started after its mark.

Finding 2 (AC5):
- The test took the latest socket of the context after the inbox loaded. An earlier socket of the same document escaped the checks.
- Fix: B signs in on a separate page, which then closes. The live watch (`page.routeWebSocket`) and the feed recorder are armed on a new page before it opens the inbox. So they see the inbox document from its start. The test asserts one socket, one user subscribe request, one confirmation and one frame for that document at the end.

Not done now (non-blocking): the teardown waits for the channel thread, and each Docker step allows 600 seconds. It is a follow-up in the PR draft.

## 2026-12-21: batch review round 5 (Codex), every server frame

Finding (AC3, AC5, AT-64.10):
- The recorder counted only `notifications.changed`. A frame of another type from the hidden purge, for example `task.changed`, would pass. The inbox ignores it and starts no feed read.
- Fix: the recorder keeps every server frame after the user subscription is confirmed, apart from heartbeats (`HEARTBEAT` in `api/src/pm/live/protocol.py`). Each entry holds the type and the `sub`. The list must be empty before the purges and after the hidden purge. After both purges, it must be exactly one `notifications.changed` for the confirmed `sub`.

Round 4 note (optional, fixed):
- The recorder raised `confirmed` before it forwarded the answer. So the reload that the client runs after `subscribed` could start after the mark of the hidden purge step, and that step counted it as a purge read.
- Fix: the recorder notes the read index when the confirmation arrives. The open step waits for a count read and a list read after that index and for every read of the load to answer 200. The baseline is the count of that reload.
- The hidden purge step no longer checks feed reads. The all-frame check proves directly that the hidden purge sent B nothing.

Not done now (non-blocking): a deeply nested request can raise `RecursionError` in `channel_title()`, which stops the channel thread. It is a follow-up in the PR draft.
