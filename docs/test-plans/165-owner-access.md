# Test Plan: owner-access

Path: `docs/test-plans/165-owner-access.md`

## What changed

- New route `PUT /api/v1/projects/{project_id}/owner`: the owner transfer, an access change with a bump, an audit row and a history entry.
- New route `GET /api/v1/projects/{project_id}/owner-candidates`: the owner picker.
- `_Before.undo()` undoes an owner transfer. The access watcher refetches a project page whose user gains or loses the manager status.
- The project page has the access section. The ON-02 list links to it. The project history shows the owner entry.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", gives I4-10 and I4-11 these parts:
  - AT-14 (screen), AT-19 and AT-39 (ownership transfer part)
  - AT-103 (transfer), AT-106 (owner transfer) and AT-143 (owner transfer).
- The test names hold the child case IDs of `docs/acceptance/increment-4-catalogue.md`.
- Child cases and their tests:
  - AT-14.18, AT-14.19: Vitest "AT-14.18, AT-14.19: the owner and an administrator see the access section". Playwright "AT-14.18, AT-14.19: the owner manages the grants and the visibility".
  - AT-14.20: Vitest "AT-14.20: viewers and other Contributors see no access controls". Playwright "AT-14.20: a Portfolio viewer sees no access control".
  - AT-19.1, AT-19.8, AT-19.18, AT-19.19: `test_at19_1_8_18_19_owner_transfer`.
  - AT-19.2 to AT-19.5, AT-39.7, AT-39.9: `test_at19_1_5_39_7_9_owner_powers_move`.
  - AT-19.6: `test_at19_6_restricted_former_owner_loses_access`.
  - AT-19.7, AT-39.6: `test_at19_7_39_6_former_owner_keeps_other_route`.
  - AT-19.9: `test_at19_9_admin_transfers_inactive_owner`.
  - AT-19.10 to AT-19.13: `test_at19_10_13_target_refusals`.
  - AT-19.14, AT-19.15, AT-38.44, AT-38.45: `test_at19_14_15_38_44_45_owner_non_manager_forbidden`.
  - AT-19.16, AT-19.17: `test_at19_16_17_owner_unchanged`.
  - AT-19.20, AT-19.21: Vitest "AT-19.20, AT-19.21: the owner transfers a restricted project after the confirmation". Playwright "AT-19.20, AT-19.21, AT-143: the owner transfers a restricted project".
  - AT-19.22 to AT-19.24: `test_at19_22_24_transfer_to_and_from_administrator`.
  - AT-19.25, AT-19.26, AT-39.8, AT-39.10: `test_at19_25_26_39_8_10_former_owner_records`.
  - AT-88.17: `test_at88_17_transfer_closes_former_owner_page`.
  - AT-103.13 to AT-103.15: `test_at103_13_15_rag_history_follows_owner`.
  - AT-103.16, AT-103.17, AT-103.20, AT-103.21: `test_at103_16_17_20_21_former_owner_page_refetches`.
  - AT-106.45, AT-106.46: `test_at106_45_46_route_transfer_first_rejects_rag`.
  - AT-106.47, AT-106.48: `test_at106_47_48_route_rag_first_stays`.
  - AT-107.36 to AT-107.38: `test_at107_36_38_downgrade_refetches_both_project_tabs`.
  - AT-143.20, AT-143.21, AT-143.23, AT-143.24: `test_at143_20_21_23_24_suspended_owner`.
  - AT-143.22: `test_at143_22_viewer_owner`.
  - AT-143.25, AT-143.26: Vitest "AT-143.25, AT-143.26: Transfer owner of the administrator list opens the access section". `web/src/AdminRetireTeam.test.tsx` (the list links).
- AT-143.12 and AT-143.13 (Increment 3 catalogue) change their tests. The list now has one navigation link in each row. The link changes no project and no owner, so the expected results of both cases still hold. Refer to the PR draft, "Items for the approver".

## Acceptance criteria coverage

The API tests are in `api/tests/`. The web tests are in `web/src/`. The browser test is in `e2e/tests/`.

- AC1: `test_project_owner_api.py`: `test_at19_1_8_18_19_owner_transfer`, `test_at19_6_restricted_former_owner_loses_access`.
- AC2: `test_project_owner_api.py`: `test_at19_10_13_target_refusals`, `test_at19_16_17_owner_unchanged`, `test_owner_unchanged_for_ineligible_owner`, `test_owner_revision_rules`, `test_owner_body_refused`.
- AC3: `test_project_owner_api.py`: `test_at19_9_admin_transfers_inactive_owner`, `test_at19_14_15_38_44_45_owner_non_manager_forbidden`, `test_owner_unreadable_not_found`, `test_archived_project_accepts_transfer`. `test_viewer_team_exposure.py` (the route set).
- AC4: `test_project_owner_api.py`: `test_owner_access_change_mode`, `test_at19_1_8_18_19_owner_transfer`, `test_blocked_transfer_gives_retryable_503`. `test_write_inventory.py::test_every_write_uses_the_helper`.
- AC5: `test_project_owner_api.py::test_at103_13_15_rag_history_follows_owner`. `test_project_owner_catalogue.py`: `test_at19_1_5_39_7_9_owner_powers_move`, `test_at19_7_39_6_former_owner_keeps_other_route`, `test_at19_22_24_transfer_to_and_from_administrator`, `test_at19_25_26_39_8_10_former_owner_records`, `test_at143_20_21_23_24_suspended_owner`, `test_at143_22_viewer_owner`.
- AC6: `test_project_owner_access.py`: `test_at106_45_46_route_transfer_first_rejects_rag`, `test_at106_47_48_route_rag_first_stays`. Both use controlled pauses (`_hold_after()`, `_revoke_first()`, `_ordered()`), not fixed sleeps.
- AC7: `test_project_owner_api.py`: `test_owner_candidates`, `test_owner_candidate_pages`. `test_read_snapshot_inventory.py`, `test_viewer_team_exposure.py` and `test_session_binding_inventory.py` (appended).
- AC8: `test_project_owner_access.py`: `test_undo_owner_branch`, `test_undo_owner_branch_in_selectors`, `test_transfer_refetches_former_owner_team_board`, `test_transfer_refetches_former_owner_inbox`.
- AC9: `test_project_owner_access.py`: `test_project_pages_affected_cases`, `test_at107_36_38_downgrade_refetches_both_project_tabs`, `test_transfer_refetches_former_and_new_owner`, `test_at88_17_transfer_closes_former_owner_page`, `test_grant_removal_no_owner_refetch`. `test_project_owner_catalogue.py::test_at103_16_17_20_21_former_owner_page_refetches`.
- AC10: `ProjectAccess.test.tsx`: "AT-14.20", "AT-14.18, AT-14.19", "AT-14.18 to AT-14.20: the access section of a restricted project", "LIF-03: an archived project keeps the access controls". Playwright "AT-14.20".
- AC11: `ProjectAccess.test.tsx`: the user grant, the team grant with its refusals, the removal, the 503 retry, the visibility confirmation and the visibility conflict. Playwright "AT-14.18, AT-14.19".
  - "the visibility answer shows at once, and a second change sends its revision".
  - "the focus after a removal goes to the Grants heading, after a cancel to the row".
- AC12: `ProjectAccess.test.tsx`: "AT-19.20, AT-19.21", "AT-19: the transfer refusals show their cause". Playwright "AT-19.20, AT-19.21, AT-143".
  - The table test "the %s write answers %s with its message" covers each write against each refusal. Refer to "Writes and refusals".
- AC13: `ProjectAccess.test.tsx` and `AdminRetireTeam.test.tsx`:
  - "ON-02: a remount after a purge does not take the focus again"
  - "a detail change refreshes the access section"
  - "view.refetch closes the section and its open dialog"
  - "subscription.closed closes the section"
  - "ON-02: the access address focuses the access section"
  - "AT-143.25, AT-143.26".
- AC14: `ProjectHistory.test.tsx`: "the owner entry names the former and the new owner, never an ID".
- The axe-core scan runs in each Playwright test. It covers the access section, the three Dialogs and the page of a viewer.

## Writes and refusals

Each cell names the Vitest test in `web/src/ProjectAccess.test.tsx`. "Table" is "the %s write answers %s with its message". "n/a" means that the route has no such answer.

| Write | 409 | 422 | 503 | 403 and 404 |
|---|---|---|---|---|
| Add grant | "a team grant, a duplicate and a retired team" (`grant_exists`, `team_retired`). No `If-Match`, so no `revision_conflict` | Table (`invalid_reference`) | Table | Table |
| Remove grant | n/a | n/a | "a 503 retry keeps the removal dialog, and a retry succeeds" | Table |
| Visibility | "a visibility conflict keeps the dialog and reads the project again" | n/a (the body has one fixed value) | Table | Table |
| Transfer | Table (`revision_conflict`) | "AT-19: the transfer refusals show their cause" | Table, with a retry that succeeds | Table |

## Adversarial cases

- A Portfolio viewer who reads the project through a grant is never a valid owner (`test_at19_10_13_target_refusals[viewer]`).
- A non-manager sends a missing or suspended target: the answer is `403`, not `422`, so the target state does not leak (`test_at19_14_15_38_44_45_owner_non_manager_forbidden`).
- A stale `If-Match` with a bad target gets `409`, because the revision check comes first (`test_owner_revision_rules`).
- A body with an extra key, for example `keep_grant`, gets `422`. No grant for the former owner can be asked for (`test_owner_body_refused[extra-key]`).
- A role-ineligible owner cannot transfer and gets `403`. A transfer to that owner gets `owner_unchanged` (`test_at19_9_admin_transfers_inactive_owner`, `test_owner_unchanged_for_ineligible_owner`).
- A grant candidate cursor is refused by the owner candidates (`test_owner_candidate_pages`).
- A grant removal leaves the owner's project page silent (`test_grant_removal_no_owner_refetch`).
- The confirm button of the transfer dialog sends nothing before a choice (Vitest "AT-19.20, AT-19.21").

## Checks without the new code

- With the project page rule and the `replaced_owners` line removed, four tests fail: `test_undo_owner_branch_in_selectors`, `test_at107_36_38_downgrade_refetches_both_project_tabs`, `test_transfer_refetches_former_and_new_owner` and `test_transfer_refetches_former_owner_team_board`. The log records the run.

## Commands

```bash
UV_NO_SYNC=1 PYTHONPATH=api/src uv run --no-sync pytest api/tests/test_project_owner_api.py api/tests/test_project_owner_access.py api/tests/test_project_owner_catalogue.py -q
npm --prefix web test -- src/ProjectAccess.test.tsx src/ProjectHistory.test.tsx src/AdminRetireTeam.test.tsx
UV_NO_SYNC=1 make lint
UV_NO_SYNC=1 make test
UV_NO_SYNC=1 make security
flock /dev/shm/pm-e2e.lock make e2e-dev
```
