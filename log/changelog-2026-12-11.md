# Packet 027: merge of main after #75 (packet 031)

## Why the notification purge is a `_run_purge` step
- Main ran the notification purge through `run_notification_purge()`, with its own transaction and log lines. Packet 027 runs each purge through `_run_purge()`, which also records the run in `LiveStats`.
- A separate call keeps the notification purge out of the summary line. So the purge is one more step, with the key `notification_purge`.
- `purge_notifications()` returns the deleted rows and the inbox events. `_run_purge()` accepts this pair and logs main's exact INFO line.
- The failure line is the same as main's line, because `_run_purge()` uses the step name.

## Why the notification purge runs second
- Main's timer test reads the first two log lines that contain "purge". It expects the outbox line first and the notification line second.
- Each purge has its own transaction, so the order does not change what each purge deletes.
- The ended-session purge therefore runs third. Its tests count its lines and do not read their position.

## What stays from main
- `run_notification_purge()` stays in `pm.modules.notifications.purge`. The timer no longer calls it, but a main test calls it directly.
