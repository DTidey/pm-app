# Packet 154: RAG rating

## 2026-12-30: build choices

- Migration number: main ends at `0016_project_edit.py` at `5768f7f`. So the migration is `0017`, as spec 147, section i, proposes.
- Downgrade: it restores `ck_activity_action` as `NOT VALID`, so every `project.rag_changed` entry stays. It drops the four RAG columns and their checks. Keeping the columns leaves a schema that is not the `0016` schema, and the next upgrade then fails on `add_column`. The newest history entry still holds the current rating. The spec records this as a P change of spec 147.
- Actions: ARCHITECTURE.md 4.5 leaves the action names to the build packet. `project.set_rag` has the rule of `project.update`. A separate action keeps the RAG rules apart from the edit. Spec 147, section g, rejects the rating as a field of the project `PATCH`. `project.history.read` is `is_manager()` in every state.
- Check order: lock and read with the fresh actor (`404`), then `project.set_rag` (`403`), then the revision (`409`), then `rag_unchanged` (`422`). This is the order of packet 150. A denied user never reads the `409` body with the manager view.
- `rag_unchanged` comes after the revision check. A stale client then gets the current project first, and its next read shows whether the project is Not rated.
- `not_rated` at creation: refused with `422`. A new project is Not rated already, so it is the creation form of `rag_unchanged`.
- History details: `{"rating", "reason"}`. PR-05 says that the entry holds the reason. The actor and the time are columns of `activity`. `rag_set_at` and `occurred_at` both come from `now()`, so they are equal in one transaction.
- `changed_keys` of the event: `["rag"]`. It is a standard key, so `hidden_keys()` of packet 153 never hides it from a viewer.
- `Timeouts`: none. DEC-62.15 applies to access-change writes. The RAG write is a shared write (note 8).
- Setter name: `_with_owner()` outer-joins `user` a second time as `rag_setter`. Each project read and list row then has the name without another query.
- History route: in the projects module, because the audience check needs the project row and `project.history.read`. It reads `activity` directly, as `activity/reading.py` does for tasks.
- Web: the RAG Badge uses the option palette variants of packet 099 (`option-red`, `option-orange`, `option-green`, `team` for Not rated). Each has 4.5:1 text contrast. No new component.
- Web history: it reads again when the page receives a new project answer (a save, a live `detail` frame or Refresh). The first read is a user action, the later reads are background reads (SES-01 item 3).
- AT-106 pairs: the downgrade uses SQL through `_revoke()`, as the catalogue rows say ("with SQL (packet 120)"). The RAG-first order holds the RAG transaction after `record_project_activity()`, with its locks taken.
- Inventories: the four route inventories get the two routes at their end. `test_database.py` pins `0017`. `test_project_edit_migration.py` no longer pins `0016` as the head.
- Shared `.venv`: the editable install points at the main checkout. Every Python run here used `PYTHONPATH=api/src` and `UV_NO_SYNC=1`.

## 2026-12-30: check results

- The full `make test` run gave 5,728 passed and 2 failed. Both were inventories:
  - `test_cursor_keys.py` lists every module that makes a cursor. The history route makes one, so the test now lists it and its worst case.
  - `tests/test_design_tokens.py` asks for `role="list"` and a known class on each list with a class. The history list had the utility class `grid gap-2`. It now has no class.
- Both tests pass after the fix. The full pytest run did not repeat, because the fix changes one test file and one class attribute.
- `make test` stops at the first failed step, so the web steps ran after the fix: Vitest, the build and the no-eval check pass.
- `make e2e-dev`: 148 passed. It ran before the class removal.

## 2026-12-30: review round 2

- The history section read page one again on each new project object. Every reload made a new object, also a `counts` reload and a background reread. So a `counts` frame dropped the pages of Load more.
- Fix: the effect depends on `project.revision` and on a Refresh counter of the page. A save and a `detail` change raise the revision. A `counts` change does not.
- The RAG Dialog compared project objects to find the reread after a `409` without a project record. It now compares revisions, so a reread of the same revision is no new base.
- The other effects of `ProjectRag.tsx` and `ProjectHistory.tsx` have no object dependency.

## 2026-12-30: round 2 check results

- The full check set ran once on the round 2 code. Only this paragraph and the PR draft boxes changed after the run.
- `make lint` passes. `make changelog-check` passes. `make security` reports no finding.
- `make test`: pytest 5,731 passed with no failure. Vitest 1,647 tests in 84 files, the web build and the no-eval check pass.
- `make e2e-dev`: 148 passed. The cleanup left nothing of the run.
- `validate_pr.py` with a fake event passes on the final commit.
