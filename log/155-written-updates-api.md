# Packet 155: written updates API

## 2026-12-30: migration number

- Spec 147, section i, lists the I4-05 tables as `0018`. Numbers follow the merge order (the `0005` rule).
- Spec 147, section i, numbers this content `0018`. Packet 154 (I4-04, RAG) merged first with `0017`.
- Round 3 renumbers this migration to `0018` on `0017`. The round 3 entry gives the detail.

## 2026-12-30: migration content

- The migration holds exactly the `0018` row: two tables, `ck_progress_update_body`, `ix_progress_update_project` and the grants.
- It has no check on `progress_update_revision.kind` and no index on `progress_update_id`. The service writes only the four kinds, and revisions are read for one update at a time by administrators.
- The last withdrawal reason comes from a correlated subquery on `progress_update_revision`. Without an index on `progress_update_id`, that subquery scans the revision table.
- Round 2: only the administrator list with `include_withdrawn=true` runs the subquery. The ordinary list and every write answer select a null reason in its place, so they never scan the revision table.
- Follow-up: a later migration can add the index and the kind check.

## 2026-12-30: withdrawn updates and ordinary readers

- Spec 147 "Test guidance": "A request for a withdrawn update by an ordinary reader gets 404." AC-20: only administrators read withdrawn updates.
- So the service treats a withdrawn update as missing for every reader who is not an administrator, on every update route. This includes the owner who withdrew it.
- The restore route therefore gives `404` to the owner for a withdrawn update, and `403` for a published one. Both are denials (AT-12.23).
- The withdrawal answers `204` with no body, so the owner never receives withdrawn content.

## 2026-12-30: disclosure bump payload

- `bump_disclosure_revision()` gets `{kind, project_id}`. The kinds are `progress_update.corrected`, `progress_update.withdrawn` and `progress_update.restored`.
- `_Before.undo()` and `team_boards_affected()` ignore a payload with only `project_id` besides `kind`. That matches spec 147, section d: these kinds change no access route.

## 2026-12-30: same-body correction

- A correction with the stored body changes nothing, as the comment edit and the project edit do on main. No revision, no disclosure bump and no event. The reason is not stored, because nothing was corrected.

## 2026-12-30: publication time

- `progress_published_at` uses `clock_timestamp()` after the project lock, as comments do. Two publications on one project hold the project row `FOR SHARE` together, so their order is not lock-ordered. A late commit can sort below a newer update. The list is newest first, so the effect is limited to a reader who is already paging deep.

## 2026-12-30: e2e result

- The full `make e2e-dev` run gave 145 passed and 1 failed: `field-admin.spec.ts:86` (AT-54, AT-61).
- The full pytest suite ran on the same host at that time. The test promotes a field and touches no update code.
- A rerun of the `field-admin` project alone passed: 6 passed.

## 2026-12-30: round 2

- The withdrawal reason subquery runs only in the administrator list. `update_statement(with_reason=True)` adds it. Every other read selects a null `withdrawal_reason`, so the response schema stays the same.
- Each change reads `clock_timestamp()` once, after its locks. The row times and the `occurred_at` of its revision row use that one value:
  - `progress_published_at` and `updated_at` of a publication
  - `edited_at` of a correction and `withdrawn_at` of a withdrawal
  - `updated_at` of every change.
- So `edited_at` equals the `occurred_at` of its `corrected` revision, and a lock wait never moves a time back. Before round 2, these columns used `now()`, the start time of the transaction.
- New tests: the ungranted administrator on the restricted project for correct, withdraw and restore (AT-02.47, AT-02.48), the restoration by a non-reader, the time equality and two paged walks.
- Coverage check for each write. Each row names the owner case, the ungranted administrator case, the 403 case and the 404 case:
  - Publish: `test_at02_managers_publish` (owner and administrator), `test_at38_publish_denials` (403 and 404).
  - Correct and withdraw: `test_correction_does_not_refresh_progress_age`, `test_at12_withdrawal`, `test_at02_47_ungranted_admin_on_restricted`, `test_at38_correct_withdraw_denials`.
  - Restore: the owner is denied (`test_at12_23_restore_denials`, 403 for a published update and 404 for a withdrawn one), `test_at02_47_ungranted_admin_on_restricted`, `test_restore_non_reader_not_found` (404).

## 2026-12-30: round 2 checks

- All checks ran once on the round 2 code, after the fixes:
  - `make lint`, `make security` and `make changelog-check` passed.
  - `make test` passed: pytest 5718 passed, Vitest 1630 passed, and the build and the no-eval check passed.
  - `make e2e-dev` passed: 146 passed. The round 1 failure of `field-admin.spec.ts:86` did not occur again.
- The last amend changes only the PR draft and this log. `validate_pr.py` passed on the final tip.

## 2026-12-30: round 3, merge of main and migration `0018`

- Packet 154 merged with `0017_project_rag.py`, so the branch had two Alembic heads.
- The branch merges `origin/main` at `0acfb4c`. It does not rebase.
- The migration is now `0018_progress_update.py`, with `down_revision` `0017`. Its content does not change.
- The shared inventories keep both packets' entries, main first. These had conflicts: `problems.py`, the cursor keys, the read snapshot, write, session binding and viewer exposure inventories, and two head tests.
- The cursor caller list stays sorted, so `progress_updates/reading.py` comes before `projects/history.py`.
- `test_project_rag_migration.py::test_single_head` of packet 154 checks one head, without the number, as packet 150 did for `0016`.

## 2026-12-30: round 3 checks

- All checks ran once on the round 3 merge commit:
  - `make lint`, `make security` and `make changelog-check` passed.
  - `make test` passed: pytest 5821 passed, Vitest 1647 passed, and the build and the no-eval check passed.
  - `make e2e-dev`: 147 passed, 1 failed. The failure is `at108-back-forward.spec.ts:44`, a 240-second timeout while the test waited for the Sign in link.
  - A rerun of the `at108` project alone passed: 52 passed. The test touches no update code.
- `alembic heads` shows one head, `0018`.
- The last amend changes only the PR draft and this log. `validate_pr.py` passed on the final tip with base `0acfb4c`.
