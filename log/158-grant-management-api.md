# Packet 158: grant management API

## 2026-12-30: build choices

- Migration number: spec 147, section i, gives I4-09b `0020`. Packets 155 and 157 hold `0018` and `0019` on parallel branches. So `0020` is on `0017`, the head at `fc78745`. Hermes re-points the packet that merges later.
- Migration content: the `0005` pattern for the grants (`_runtime_role()`, revoke on downgrade). The `0017` pattern for `ck_activity_action` (`NOT VALID` on downgrade).
- `project.owner_changed` joins the enum, because the migration test compares the action list with the enum. The history reader leaves it out until I4-10 adds the entry schema.
- Undo dispatch: by `kind`. A team grant payload `{kind, project_id, team_id}` matches no key-based branch on main. Without the `kind` branch, the undo did nothing for it.
- Grant undo: a dictionary from `ProjectGrant` to "present before". The undo runs newest first, so the oldest change of one grant writes last and decides. The before-state actor then gets `restored_grants` and `hidden_grants`, which never overlap.
- Visibility undo: the payload holds `project_id` only (spec 147). `_starts()` reads the snapshot visibility of each named project. Each payload swaps the value. This is exact only if every payload changes the value, so the route writes nothing for an unchanged visibility.
- `team_boards_affected()` needs no own code change. It calls `_starts()` and `_Before.undo()`, so the new branches apply. A `{kind, project_id}` payload is not kind-only, so `_whole_state()` stays false.
- `views_affected()` needs no branch. A grant or visibility change hides no field from a view that stays readable.
- Project page: a visibility change writes `project.changed {change: detail}` with `changed_keys` `["visibility"]`. A grant change writes no `project.changed`. Viewers then get no event for a manager-only change (AC-27 rule 9).
- Lock modes: the project row `FOR SHARE` for a grant change, because no project column changes. `FOR NO KEY UPDATE` for the visibility change. The grantee row `FOR SHARE` at step 5, so a suspension or a retirement is ordered with the add.
- Check order: lock and read (`404`), then `project.manage_access` (`403`), then the body checks (`422`, `409`). A denied user learns nothing about the grantee.
- Grant removal: the `DELETE` also matches `project_id`, so a grant of another project gets `404` and stays.
- Inventory tests: the new routes are appended to the dictionaries and sets. The cursor caller list is sorted, so `grant_reads.py` takes its sorted place. The write inventory uses `outsider` as the grantee, because earlier entries retire Data and suspend `stranger`.
- AT-102: `test_project_grants_handoff.py` reruns the packet 080 cases with `_remove` patched to the grant route. Its commit clock follows `DELETE FROM project_access_grant`.
- Shared `.venv`: the editable install points at the main checkout. Every Python run used `PYTHONPATH=api/src` and `UV_NO_SYNC=1`.

## 2026-12-30: fixes after the first full test run

- The first full `make test` found 3 failures from this packet. All three are fixed.
- `test_change_scan_yields_every_budget`: the first visibility scan of `_starts()` read every change in one event-loop turn. The scan is now one paced pass, shared by every case. The test counts one more pass over the changes.
- `test_every_lock_site_is_listed`: the grantee row locks of the grant add join `SITES` as "other table" sites. Spec 035 is a merged packet, so this packet does not edit it.
- `test_readme_grants_match_migrations`: the README grant list now gives `SELECT, INSERT, DELETE` on `project_access_grant`.
- `bandit` flagged an `assert` in `grants.py`. A null team now gets `422 invalid_reference` instead.

## 2026-12-30: review round 2

- The task page joins the closure test of the grant route. A parametrised test covers both purge paths, the grant removal and the change to restricted. The loser's project board, project page and task page close, and its inbox gets `view.refetch`. The keeper gets no closure and no refetch. A visibility change gives the keeper's project page its `detail` frame.
- A non-manager who names a missing user, a suspended user or a retired team gets `403`. The authority check runs before the grantee checks.
- The granted Portfolio viewer gets `404` on the task read and the task edit, and `403` on the task create. Each test now pins one status.
- Mixed undo: a visibility change and a grant removal of one project in one examination. The test evaluates `project_visible()` on the database for the before-state actors.
- The candidate text limit: 200 characters pass, 201 get `422`.
- Mutation check. The three `kind` branches of `_Before.undo()` were removed from a copy, the tests ran, and the file was restored from `/dev/shm/p158-affected.py`. `git diff --quiet HEAD -- api/src/pm/live/affected.py` then reported no difference. Command:
  `UV_NO_SYNC=1 PYTHONPATH=$PWD/api/src uv run --no-sync pytest api/tests/test_project_grants_access.py -q -k "refetch or at107 or purge_paths or mixed"`
  Output, the failed tests (round 3 rerun, without the second `-q` so that pytest prints the count):
  - `test_undo_mixed_visibility_and_grant`
  - `test_purge_paths_close_every_lost_view[grant-removal]`
  - `test_purge_paths_close_every_lost_view[visibility-restrict]`
  - `test_at107_removal_refetches_team_board`
  - `test_visibility_restricted_refetches_team_board`
  - `test_removal_refetches_inbox_only_when_affected`
  - `test_grant_added_refetches_inbox`
  - `test_mixed_restrict_then_removal_refetches_once`

## 2026-12-30: merge of main and re-point

- Main is at `df5bd5b` with packet 155 (`0018_progress_update.py`). The merge keeps both sides in nine files. Shared inventories keep the lines of main first, then the lines of this packet.
- Re-point: `0020` now has `down_revision` `0018`. `0018` does not change `ck_activity_action`, so `OLD_ACTIONS` stays the `0017` list. `alembic heads` shows one head, `0020`.
- Written updates: the list and the writes read the project through `visible_projects()` and `lock_projects()`. So a grantee who loses the project gets `404` on both. The live path of updates is `project.changed` on the project page topic, which the purge closes. The `progress_update.*` payloads are `{kind, project_id}`. The undo dispatch by `kind` leaves them alone.
- AT-45.2 is now testable, because written updates exist. It moves from the follow-ups to the tests.
- `ACCESS_TIMEOUTS` exists in this packet and in packet 155 with the same value. This packet does not move it, to keep the merge small.

## 2026-12-31: review round 3

- Option A: a minimal web guard. `EntryText` in `web/src/ProjectHistory.tsx` now shows the grant and visibility entries with a neutral text. Any other action shows "changed the project." and reads no field. Without the guard, the panel read `entry.fields` of a grant entry and failed.
- The grantee text uses the name. An empty name shows "a user" or "a team", never the ID.
- The entry types of `projectsApi.ts` get the two new shapes. No new component.
- Mutation check, round 3. The summary lines of the pytest runs of the command above, without the second `-q`:
  - with the three branches removed: `8 failed, 1 passed, 18 deselected in 43.37s`
  - after the restore: `9 passed, 18 deselected in 21.22s`
  - `git diff --quiet HEAD -- api/src/pm/live/affected.py` reported no difference after the restore.

## 2026-12-31: merge of main at `05593f0` and re-point onto `0019`

- Main holds packets 157 (`0019_task_archive.py`) and 160. The merge keeps both sides in nine files. Shared inventories keep the lines of main first.
- `activity/enums.py` keeps the task archive actions of packet 157, then the four project actions of this packet.
- Re-point: `0020` now has `down_revision` `0019`. `0019` adds `task.archived` and `task.restored`. So `OLD_ACTIONS` of `0020` is the `NEW_ACTIONS` list of `0019`. The upgrade and the `NOT VALID` downgrade keep the two task actions.
- The archive writes of packet 157 bump with `{kind, task_id, project_id, team_id}`. The undo dispatch by `kind` gives them no grant or visibility branch, and the key branches of main stay as they were.
- `test_task_archive_migration.py` no longer pins `0019` as the head. Its action list check excludes the four project actions of `0020`.
- Review nit: `test_add_unknown_key_refused` sends a valid grantee with a `role` key. The answer is `422`, no grant row is added, and the role stays.
- E2E on `95f6a14`: 151 passed, 1 failed (`at108-two-tabs`, the sign-in of the second user). The `at108` project alone gave 51 passed and 1 failed on this branch (`at108-restored-tab`). On an export of `origin/main` it gave 51 passed and 1 failed (`at108-back-forward`). A different AT-108 sign-in step fails in each run, on main too. This packet changes no sign-in code.

## 2026-12-31: merge of main at `e9de931` and re-point onto `0021`

- Main holds packet 159 (`0021_risk_issue.py` on `0019`). Without a re-point, main plus this branch has two Alembic heads.
- The merge keeps both sides in twelve files. Shared inventories keep the lines of main first, then the lines of this packet.
  - `common/problems.py`: the risk/issue problem types, then `GRANT_EXISTS` and the grant and visibility responses.
  - `activity/enums.py`: the five `risk_issue.*` actions, then the four project actions.
  - The lock, read snapshot, session binding, viewer and write inventories: the packet 159 rows, then the packet 158 rows.
  - `test_write_inventory.py` imports `risk_support` and `value`. The risk/issue writes use Intranet refresh. So no earlier entry raises the revision of Private budget, as the grant entries expect.
- Re-point: `0020` keeps its number and now has `down_revision` `0021`. `OLD_ACTIONS` of `0020` is the `NEW_ACTIONS` list of `0021`. The upgrade and the `NOT VALID` downgrade keep the task archive and risk/issue actions.
- The migration chain tests pin head `0020`, and the action list checks exclude the later actions of each revision.
- Packet 159 reads its risks and issues only through `visible_projects()` (`readable_project()`, `read_risk_issue()`, `risk_issue_project()`). Candidates and history use the same check. The live `project.changed {change: risks_issues}` frames use the project topic check. So a grant removal or a visibility change hides the risks and issues of the project too. No packet 159 code changes.

## 2026-12-31: merge of main at `07b41fc`

- Main holds packet 161 (bulk archive). It has no migration, so main still has head `0021`. No re-point: `0020` already has `down_revision` `0021`.
- One conflict, in `api/tests/test_lock_inventory.py`. Both sides added rows at the end of the inventory. The merge keeps the packet 161 row `_apply_archive` first, then the two grantee FOR SHARE rows of this packet.
- Bulk archive reads its tasks with `read_rows()`. That function uses `card_statement()`, so `visible_tasks()` and `project_visible()`. `project_visible()` holds the named grant and team grant routes of this packet.
  - A task in a project that the actor cannot read gets no row. So `plan_batch()` gives it `not_found` and archives nothing.
  - `lock_projects()` refuses a project that the actor cannot see.
  - The tests `test_at141_62_63_restricted_task_as_missing` and `test_ac28_hidden_task_not_found` of packet 161 cover this.
- Both a bulk archive and a grant change are access changes. Each takes the `disclosure_revision` row FOR UPDATE first. So the two writes run one after the other. No interaction needs a change, and no packet 161 code changes.
- E2E on `6eed306`: 152 passed, 1 failed (`at108-restored-tab`, the sign-in of the viewer). The `at108` project alone then gave 52 passed. This is the same AT-108 sign-in failure as in the round before, which also failed on `origin/main`.
