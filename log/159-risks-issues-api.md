# Packet 159: risks and issues API

## 2026-12-30: migration number

- Spec 147, section i, lists the I4-07 content as row `0019`. Packets 157 and 158 hold `0019` and `0020` and are not merged at the base of this packet.
- So the migration is `0021` with `down_revision` `0018`, the head at the base. Several heads exist until the merge-main round. Hermes then re-points the `down_revision` of the packet that merges later.
- `test_database.py` pins `0021` as the head. `test_progress_update_migration.py` no longer pins `0018` as the head.

## 2026-12-30: downgrade and history entries

- The first downgrade kept the `risk_issue.*` history entries, as the earlier downgrades keep their rows with a `NOT VALID` check.
- The test found that a second upgrade then fails: the re-added column is null on the kept rows, so `ck_activity_risk_issue` refuses them.
- The downgrade drops the risks/issues anyway, so it now deletes their history entries too. Spec 147, section i, already says that this downgrade deletes data. The older action check still returns as `NOT VALID`.

## 2026-12-30: correction and managed edit in one PATCH

- Decision 2 (DEC-62.2) splits a `PATCH` into a correction (text fields with a reason) and a managed edit (kind, status, responsible person without a reason).
- The schema validates the fields and the reason rules. It lets a body with both kinds of field pass. The route then answers `422 correction_with_managed_edit` before `If-Match`, so the mixed body gets its own problem type with or without a reason.
- A managed edit with a reason gets the validation `422`. Otherwise the server stores no reason, and the caller does not know it.
- A correction runs in the access-change mode with the DEC-62.15 timeouts. A managed edit runs in the shared mode. `test_write_modes` proves both.

## 2026-12-30: disclosure bump payload

- `bump_disclosure_revision()` gets `{kind, project_id}`, as in packet 155. The kinds are `risk_issue.corrected`, `risk_issue.withdrawn` and `risk_issue.restored`.
- These kinds change no access route, so `_Before.undo()` and the affected modules need no branch.

## 2026-12-30: history content

- The history entries hold field names, kinds, statuses and user IDs. They hold no text and no reason.
- The owner reads the history (CF-12). Only administrators read the text and the reasons, in the revisions (AC-20). A reason in the history gives the owner the reason of an administrator withdrawal.
- The project history keeps its `project.*` filter, so it shows no risk/issue entry.

## 2026-12-30: counts on archived projects

- The project task counts of an archived project are zero by default (D-06, DEC-62.7).
- `risk_count` and `issue_count` count the risks/issues of an archived project. The register lists them on an archived project, so the counts and the rows use the same set.

## 2026-12-30: candidate cursor

- The candidate cursor holds the user ID under a context with the project only, as the people search of packet 094.
- The anchor must be in the filtered set of the same request. So a cursor of another name text gets `400`, and the context needs no text.

## 2026-12-30: test sub-IDs

- The first draft of the tests named catalogue cases that do not exist. The tests now name the I4-07 cases of `docs/acceptance/increment-4-catalogue.md`.
- Missing cases were added: a responsible Contributor, an administrator on a restricted project, 60 records with 5 withdrawn, and the `RI-` ID after an edit.

## 2026-12-31: review round 2, register cursor

- The register cursor required its row to be in the current filtered set. A row closed or withdrawn between two pages then gave `400 invalid_cursor` on the next page.
- The cursor context already binds the project and the filters, and the display number is unique. So the anchor check now asks only that the row belongs to the project, as `_update_anchor()` of packet 155 does.
- Other cursors of the module:
  - History: the entries are append-only. An entry never leaves the set of its risk/issue, so the cursor cannot break this way.
  - Revisions: the same, append-only rows of one risk/issue.
  - Candidates: a user suspended or without access between two pages leaves the set, and the next page gets `400`. The cursor keeps the packet 094 rule, as the review asked.

## 2026-12-31: review round 2, administrator list

- With `include_withdrawn=true`, the register kept the unresolved default. An administrator then did not see a withdrawn Closed record without `status=closed`.
- Without `status`, the administrator list now holds every status. The ordinary register keeps the unresolved default.

## 2026-12-31: merge notes

- `test_database.py` pins `0021` as the head, and `test_single_head` of `test_progress_update_migration.py` checks one head.
- Once packet 157 or 158 merges, the merge-main round re-points `0021` and retunes these pins.
- A no-op correction keeps the `FOR UPDATE` of `disclosure_revision`, as packet 155 and the spec 147 cost note do.

## 2026-12-31: test gaps

- `test_revisions_pages` pages the revisions by one, and a cursor of another risk/issue gets `400`.
- `test_counts` archives the project and checks that the counts stay. The register of the archived project holds the same set.
- `test_candidate_sets` checks Finance review. The viewer with a user grant is a candidate. The contributor, whose only route is a retired team, is not.
- The test comments describe the behaviour only.

## 2026-12-31: refused writes and concurrent restorations

- Every test that expects a `4xx` from a write route checks that no outbox row is written and that the disclosure revision stays.
- A stale `If-Match` and the `409 risk_issue_withdrawn` come after the `disclosure_revision` lock. The transaction rolls back, so the bump and the events never commit.
- `test_concurrent_restorations` holds `disclosure_revision` `FOR UPDATE` in a test transaction until both restorations wait, then releases it.
- The second restoration waits behind the first in the row lock queue. So the wait counts every blocked backend, not only the backends blocked by the holder.
- The `correction_with_managed_edit` answer uses `ConflictError`. Its handler answers with the status of the problem body, 422 here, as `rag_unchanged` does.

## 2026-12-31: merge main after packet 157

- Packet 157 merged first with `0019_task_archive.py` on `0018`. So `0021` now has `down_revision` `0019`, and one head exists.
- `OLD_ACTIONS` of `0021` is now the `NEW_ACTIONS` of `0019`, with `task.archived` and `task.restored`. The downgrade restores this list as `NOT VALID`.
- The head pins in `test_database.py`, `test_progress_update_migration.py`, `test_task_archive_migration.py` and `test_risk_issue_migration.py` name `0021`. The action-list tests of `0016`, `0017` and `0019` leave out the later actions.
- Every conflict kept both sides, main first: problem types, `Change`, `ActivityAction`, the lock, write and viewer inventories.
- No interaction: the task archive writes only the `task` row and its `task_readers` history entry. The risk/issue service reads no task. `Action.TASK_ARCHIVE` has no lifecycle check (LIF-03), and the risk/issue actions keep their own project state rules.
