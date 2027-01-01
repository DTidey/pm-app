# Packet 165: owner transfer and the access screen

## 2026-12-31: build choices

- Migration: none. `0020` of packet 158 already holds `project.owner_changed` in `ck_activity_action`. `test_project_grants_migration.py` checks the list.
- Route answer: `204` with `ETag`. After a transfer the former owner reads no manager view, and on a restricted project with no other route not even the project. `manager_view()` then fails with no row. The client reads the project again.
- Check order: lock and read (`404`), `project.manage_access` (`403`), `If-Match` (`409`), `owner_unchanged`, then the target row `FOR SHARE` (`422 invalid_reference`). The revision check comes first, as in the visibility change. `owner_unchanged` comes before the target checks, so a role-ineligible owner gets the real cause.
- Target rule: enabled, and the role in `CONTRIBUTOR_ROLES`. The row lock at DEC-29.4 step 5 orders a concurrent suspension or role change with the transfer.
- `project.changed {detail}` with the key `owner`: spec 147 section h lists `owner` under `detail`. Viewers get the frame, because the owner name is on `ProjectView`.
- Owner candidates: a new route. The grant candidates hold Portfolio viewers. The candidates leave out the current owner, so each one is a valid target at the read. The paging code moved into `_page()` in `grant_reads.py`, shared by both candidate reads.
- History: `NOT_YET_READABLE` of packet 158 goes. Every `project.*` action of the enum is now readable. The entry shows `from_owner` and `to_owner` with the current names.
- Undo branch: by `kind`, as the grant branches. The branch writes `owners[project_id] = from_user_id`. The undo runs newest first, so the oldest transfer writes last and decides. `_Before.actor()` passes `replaced_owners`, which `project_visible()` of packet 156 already reads. `team_boards_affected()` and `inboxes_affected()` need no own change.
- Project page rule: a new module `pm.live.project_affected` and a new step `_project_refetches()` in `pm.live.access`. A project page subscription now advances `seen`, as a team board does. Before, the project branch did `continue`.
  - The rule builds a small `_Before` with no membership query. Only the role and the owner decide `is_manager()`.
  - It reuses `is_manager()` of the policy with the replaced owner, so the rule and the routes use one definition.
  - A page that gains the manager values also gets `view.refetch`. Spec 147 says "compares the manager view before and after".
  - No edit of `connection.py`, `outqueue.py`, `screen.py` or `team_affected.py`.
- Web: the section reads the project of the page. The manager view holds `grants`.
  - A page reload refreshes the section. A page purge closes it and its dialogs.
  - The section has no own subscription.
- Web: a grant change writes no `project.changed` (packet 158), so another manager tab shows a new grant only at its next read. Such an event reaches viewers too (AC-27 rule 9). Listed as a follow-up.
- Web: `owner_unchanged` maps to a new `ApiResult` kind `owner-unchanged` in `api.ts`.
- ON-02: a link with the fragment `#project-access`. `parseRoute()` reads the path only, so the route stays the project page. The section focuses its heading when the fragment is present.
- AT-143.12 and AT-143.13 (Increment 3 catalogue, C, DEC-52.9): the tests asserted no link on the list. Spec 147 (C, ON-02, DEC-52.9) adds the "Transfer owner" action. The link changes nothing by itself, so the catalogue result "offers no control that changes a project or its owner" still holds. The test now allows exactly one navigation link for each row and still refuses every other control. Listed for the approver.
- Shared `.venv`: the editable install points at the main checkout. Every Python run used `PYTHONPATH=api/src` and `UV_NO_SYNC=1`. The first test run without `PYTHONPATH` imported the main checkout and gave `404` for the new route.

## 2026-12-31: tests without the new code

- With the `_project_refetches()` call and the `replaced_owners` line removed, these tests fail: `test_undo_owner_branch_in_selectors`, `test_at107_36_38_downgrade_refetches_both_project_tabs`, `test_transfer_refetches_former_and_new_owner` and `test_transfer_refetches_former_owner_team_board` (then named without the case IDs). With the code back, all pass.
- The fixture gives the owner a Platform membership. A first version of two catalogue tests inserted it again and failed on the primary key.

## 2026-12-31: final checks

- `make test` found two inventory checks. A list with a class name needs an entry in `test_design_tokens.py`. Every lock site needs an entry in `SITES`. The lists lost their class names. The lock site joined `SITES` at the end.
- `playwright.config.ts` lists each spec in its own project, so a new spec does not run without a project. The project `project-access` went at the end.
- `getByRole` matches a name as a substring by default. The viewer check needs `exact: true`, because another region name holds "access".
- `at108-restored-tab.spec.ts` failed once in the full e2e run, while `make test` ran in parallel. It passed alone.

## 2026-12-31: review round 2

- The `#project-access` focus runs once for each navigation. After the focus, `history.replaceState` drops the fragment and keeps the history state. A remount after a purge then leaves the focus where it is.
- After a saved removal the focus returns to the "Grants" heading. After a cancel it returns to the Remove button of that row, found by `data-grant`.
- `ACCESS_HASH` moved to `route.ts`, beside `projectOverviewPath()`.
- The visibility answer is the manager view. `useAccessWrite().run()` takes a `toView` reader, and `onChanged` passes the view to the page. The page shows it at once, as `onSaved` does for the edit form.
- One table test drives each write against each refusal that its route can give. The test plan lists the table.
- The removal focus test passes also without the `removed` flag, because the heading fallback covers an empty list. It fails against the first version, which focused the first row or the default.

## 2026-12-31: review round 3

- Function length (AGENTS.md): `GrantsPart` splits into `GrantList` (the list and the removal) and `GrantAdd` (the kind choice and the search). `CandidateSearch` gives its list to `CandidateResults`. `OwnerTransfer` gives its dialog to `OwnerDialog`.
- `examine()` of `pm.live.access` was 56 lines on main. Its head moves to `_checks()` and its refetch rules to `_refetch_rules()`, in the same order.
- `otherFailureOf()` of `api.ts` was 49 lines on main. Its 422 branch moves to `unprocessableOf()`.
- `ProjectOverview` stays over 50 lines. It was 146 lines on main. The access render moves to `PageAccess`, so the packet adds 4 lines. A split of the page component is outside this packet.
- AC8 had no inbox test. `test_transfer_refetches_former_owner_inbox` fails without the `replaced_owners` line and passes with it.
- `test_blocked_transfer_gives_retryable_503` follows the holder pattern of the task archive test: a holder takes `disclosure_revision` FOR UPDATE, and the transfer gets 4 lock timeouts.
- `origin/main` moved during this round, because another worktree fetched. The function check and `validate_pr.py` use the merge base `2fa5515` as the base.
- `test_live_examine_pacing.py` pins the function of each pacer step. The first full run failed on the step at 25,000, which moved from `examine()` to `_checks()` with the same steps. The table entry now names `_checks`.

## 2027-01-01: merge of main (packets 164 and 166)

- `origin/main` at `40b63a6c` holds packets 164 and 166. The merge commit `91dc88c9` keeps both sides in each of the 9 conflicts. The commit body lists each resolution.
- `api.ts`: this branch moved the 422 branch to `unprocessableOf()`. Main added the `ARCHIVE_UNCHANGED` set to the old inline branch. The helper stays, and it now reads the set. So `project_already_archived` and `project_not_archived` give `archive-unchanged` as on main.
- The write inventory keeps the owner transfer on Private budget and the archive and restore on Finance review and Old pilot. The entries touch different projects, so the revision values stay correct.
- Migration `0022` keeps `project.owner_changed` in `ck_activity_action`. `alembic heads` gives one head, `0022`.
- Spec 147, "Concurrency with owner-only actions": the transfer and the archive or restore each take `disclosure_revision` FOR UPDATE, then the project row. The archive and the restore check the manager rule on the fresh actor before the revision check.
- Packet 166 tested the restore against a SQL owner transfer, because the route was not on main. `test_at106_restore_against_route_owner_transfer` sends the transfer through `PUT .../owner`, in both orders. Transfer first: the restore gets 403, and the project stays archived at revision 3 with no rank change. Restore first: the transfer commits at revision 4, and the next archive or restore of the former owner gets 403.
- The full e2e run failed once on `at108-account-switch.spec.ts:54`, the same test as on 2026-12-31. The `at108` project alone gave 52 passed.

## 2027-01-01: merge of main (packet 162)

- `origin/main` at `1a806300` holds packet 162. The merge commit `195fe880` keeps both sides in each of the 5 conflicts. The commit body lists each resolution.
- `ProjectHistory.tsx`: main now checks each entry against the contract of its action in `historyContract.ts`. This branch adds the `project.owner_changed` contract. `from_owner` and `to_owner` are `NamedRef` values, as `OwnerChangedEntry` and `_entry` in `projects/history.py` build them.
- Main imports `personText` from `riskIssuesApi.ts`. That function names a responsible person. So the owner helper of this branch is now `ownerText`. It keeps the text "a user" for an empty name.
- `historyContract.test.tsx` gets the owner entry in its valid project fixtures. So each key of the entry gets a missing case and a wrong-type case. Four review cases check a bad ID or name inside an owner.
- `api.ts`: the `mixed-edit` check of main goes into `unprocessableOf()`, after the `owner_unchanged` check.
- Concurrency: packet 162 adds no owner-only action and no lock on `disclosure_revision`. The lock order of spec 147, "Concurrency with owner-only actions", stays as the earlier merge round records it.
- `docs/test-plans/166-project-archive.md` now maps `test_at106_restore_against_route_owner_transfer` to AT-106.54 to AT-106.58.
- The full e2e run failed once on `field-admin.spec.ts:86`. The test timed out on the "Project fields" button after the administrator sign-in. The owner found the same button earlier in that test. The `field-admin` project alone gave 6 passed.
