# Packet 166: project archive and restore

## 2026-12-31: base and migration chain

- The branch starts from main at `0f1142a`. `alembic heads` gives `0020`, and the chain is `0019`, `0021`, `0020`. So `0022` is on `0020`.
- The old action list of `0022` is `NEW_ACTIONS` of `0020`. The old event type list is `NEW_EVENT_TYPES` of `0016`, because no later revision changed `ck_outbox_event_type`.
- Seven earlier migration tests pin the head or subtract the later actions. Each gets the new head and the two new actions.

## 2026-12-31: the check order

- The action rules `project.archive` and `project.restore` already hold the flag condition. A plain `authorize()` call then answers `403` to an unchanged request.
- The write checks the manager rule first (`403`), then the revision (`409`), then the flag (`422`). The action rule runs last as a guard. This is the order of the task archive of packet 157.

## 2026-12-31: one transaction for the restore

- Decision 13 A. The restore reads the returning tasks once without a lock to find their columns. It takes the column locks in key order, then locks the same rows in ID order with FOR NO KEY UPDATE.
- The exclusive `disclosure_revision` lock orders every other protected write after the restore, so the locked read finds the same tasks. A defensive check raises an error if a locked row is in a column without a lock.
- Each column gets `generate_n_keys_between(last, None, n)`. The last key comes from the whole column, so the order is the same for every reader.
- One executemany UPDATE writes both ranks of each task. The test database restores 5,000 tasks in about 0.3 seconds. I4-17 measures the hold under load.
- No rank repair runs. The task restore of packet 157 has none either, and a repair needs more row locks in the same section.

## 2026-12-31: the hub resolver

- Spec 147 asks for one outbox row with the project ID, and for the hub to find the open views by query.
- The fan-out is synchronous, so the query runs in a hub batch hook. `LiveRegistry.prepare()` runs the resolver first, then the team board screen on the expanded events.
- The resolver expands the row into ordinary `task.left_board`, `column.changed` and `task.changed` events. They reuse the frames, the screen and the check before send of those types. No new frame type reaches a client.
- The row also holds `archived`. Without it, two rows in one outbox read expand in the direction of the current flag. The first row then expands in the wrong direction.
- The query reads tasks without an actor, and only for the open views. The team board screen and the check before send filter each frame for its recipient. This gives the AC-27 rule 7 outcome with one query for each row.
- `test_ac27_rule7_unreadable_project_gives_no_team_frame` proves the filter. The first frame of the watcher is the sentinel, not a frame of the hidden task.

## 2026-12-31: the AT-106 pairs

- The owner transfer route is not on main. The pairs use `OWNER_TRANSFER` and `DOWNGRADE` of the earlier RAG and link tests.
- "Restore first" holds the restore after its history entry, with the ranks moved and every lock held. The revocation then waits on `disclosure_revision`.
- The grant removal pair uses the Platform team grant to Research, as the RAG pair of packet 154.

## 2026-12-31: web

- The control shows only with the manager view, which holds `revision`. The server checks every request again.
- The project page and the board header reload on the `archive` change. The board header change keeps an open board current after an archive.

## 2026-12-31: the route inventory

- The first full `make test` failed one test: `test_viewer_team_exposure.py::test_route_inventory`. It lists every route, and the two new routes were missing.
- The fix appends them to `API_WRITE_ROUTES`. The test file then passes alone.

## 2026-12-31: review round 2

- The full `make test` runs again on the final tip. The first run had only the route inventory file after its fix.
- `test_timeouts_with_disclosure_lock_held` removes its statement listener in a `finally` block. A failed request then leaves no listener on the shared engine.
- `test_project_restore_lock_order` now restores tasks of two teams in two states. It checks the four column locks in sorted key order.
- The spec names the resolver cost of a large restore as an I4-17 measurement.

## 2027-01-01: review round 3

- The round 2 edge case of the spec was wrong. The drain query of `access.py` reads only the types of `FRAME_EVENTS`, so it sends no frame for a `project.archive_changed` row. The spec now says so. `access.py` does not change, because packet 164 changes that file.
- The resolver turned a flag such as `"no"` into `True`, and a malformed project ID raised out of the batch hook. `_parse()` now checks each field. `prepare()` skips a bad row with one log line and resolves the other rows.
- The new test `test_adversarial_bad_rows_beside_a_valid_row` also found a defect in the fan-out. `uuid.UUID(7)` raises `AttributeError`, which `safe_event_frames()` does not catch, so the hub task stopped. `_archive_page()` now checks that the project ID is text first.
