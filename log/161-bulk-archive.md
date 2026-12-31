# Packet 161: bulk archive

## 2026-12-31: build choices

- Action: `Archive` in `bulk_schemas.py`, with `ArchiveWrite` for the write. It has no value besides the IDs. `extra="forbid"` refuses a `team_id` or a person ID.
- Checks: `_archive_plan()` in `bulk_checks.py`. The order is the order of the other actions: visibility (`card_statement()`), the action rule, then the action check. The rule is `task.archive` of packet 157, so the bulk and the single archive cannot differ.
- No test reaches `denied` for an archive. The archive rule adds only the Contributor role and AC-17. The route checks the role first (`403`), and the read applies AC-17. The branch stays, so a later change of the rule refuses the batch.
- An archived task that is not Done: `invalid`. BK-01 (C) names Done tasks only. Spec 147 makes a no-op item only of "a selected Done task that is already archived".
- Mode and timeouts: `run_protected_write(access_change=True, timeouts=ARCHIVE_TIMEOUTS)`. `ARCHIVE_TIMEOUTS` of `archive.py` is the DEC-62.15 value. Spec 147 Decision 15 says the bulk archive uses it, not `BULK_TIMEOUTS`.
- A batch with no changed task still runs in the access-change mode. It holds the exclusive lock for one short transaction and writes nothing. A shared mode first and an upgrade later breaks the DEC-29.4 lock order.
- Lock order: no column lock. An archive writes no rank (packet 157).
- Payload of the bump: `{"kind": "task.archived", "tasks": [...]}` with the scope records of the bulk team change (`TASK_SCOPE_KEYS`), `from_team_id` equal to `to_team_id`.
  - `admissible()` accepts it with no change to `pm.live.outbox`.
  - `_Before.undo()` of `pm.live.affected` restores the same scope, so the examination sees no readability change. That is the answer of the single archive payload, whose keys match no undo branch.
  - `team_boards_affected()` does not treat it as a whole-state change, because it has keys besides `kind`.
  - A new key list (for example `archived_tasks`) needs a change to `pm.live.outbox` and to `pm.live.affected`, which another packet changes now.
- Live events: `_live_events()` of `archive.py` for each changed task, imported as `_archive_events`, because `bulk.py` already imports `_live_events` of `edit.py`.
- Revisions: DEC-52.7 `change_revisions` as for the other actions. The single archive uses `If-Match` on the scope revision. A bulk request has no `If-Match`, so AT-78 for the bulk archive is the `409 bulk_stale` answer.
- `test_bulk_api.py`, case `unknown-action`: it sent `"action": "archive"`, which is now known. It still gave `422` because of the extra `team_id`, but for another reason. The case now sends `restore`, which also shows that there is no bulk restore.
- Web: the action shows for every writer, as the other bulk actions. The board shows Done cards, so a writer can select them. A selection with a card that is not Done gets the refusal from the preview. Spec 147 asks for this: "The preview shows the reason class and the position".
- `refusalMessage()` gets an optional action. The `invalid` text of the other actions is "The chosen person or team cannot take". That text is wrong for an archive.
- Lock inventory: the first full `make test` failed in `test_lock_inventory.py`. The spec 035 list did not hold the new `_apply_archive` UPDATE site. The list now has the path "bulk archive" with a recorder test of the DEC-29.4 order (`test_bulk_archive_lock_order`) and the move race test.
- Shared `.venv`: every Python run used `UV_NO_SYNC=1`, `uv run --no-sync` and `PYTHONPATH=api/src`.
