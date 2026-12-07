# Test Plan: admin-screens

Path: `docs/test-plans/018-admin-screens.md`

Spec: `docs/specs/018-admin-screens.md`

## What changed
- `api/`: the user, team and membership write routes, the access-change mode of the protected-write helper, `reactivate_user()`, the new problem bodies and Alembic revision `0005`.
- `web/src`: the Administration link, the screens `/admin/users`, `/admin/teams` and `/admin/teams/<team_id>`, and the API calls.
- `e2e/tests/sign-in.spec.ts`: one step for the Administration link, because the link is in the shared user bar.
- README: the "Administration" section and the new runtime grants.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). They use the access fixture of packet 008 and the test users of `access_support.py`. Every API test runs as the runtime role through the application.
- `admin_support.py` sends unsafe requests with the CSRF headers of packet 007 and reads the database on the owner role.
- The concurrency tests hold an access change open on the owner role. They start the API write, wait until a backend of the test database waits for a lock, then commit the change.
- The web tests run in Vitest with jsdom and Testing Library (`npm --prefix web test`). `testSupport.stubApi()` answers each request by "METHOD path" and fails the test on any other request.
- The browser smoke test runs with `make e2e-dev` on its own port and Compose project. It is not part of `make test` or CI.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_admin_migration.py` (unique names, distinct names, runtime limits, downgrade and upgrade). `api/tests/test_access_migration.py::test_runtime_role_access_privileges`, `api/tests/test_identity_migration.py::test_runtime_role_privileges`, `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`, `api/tests/test_migration_metadata.py::test_autogenerate_finds_no_difference`, `tests/test_workflow_docs.py::test_readme_grants_match_migrations` |
| AC2 | `api/tests/test_protected_write.py`: `test_access_change_lock`, `test_bump_commits_or_rolls_back`, `test_access_changes_are_ordered`, and the packet 008 tests for the shared mode |
| AC3 | `api/tests/test_users_api.py`: `test_user_list`, `test_user_list_pages`, `test_user_list_bad_cursor`. `api/tests/test_cursor_keys.py`: the worst cases of the `users` and `memberships:<team>` contexts |
| AC4 | `api/tests/test_users_api.py`: `test_role_change`, `test_role_change_grants_contributor`, `test_same_role_changes_nothing`, `test_last_administrator`, `test_self_downgrade_with_other_administrator`, `test_suspended_administrator_does_not_count`, `test_role_change_errors` |
| AC5 | `api/tests/test_users_api.py`: `test_suspend`, `test_suspend_administrators`, `test_reactivate`, `test_suspension_requests_that_change_nothing`, `test_suspension_unknown_user` |
| AC6 | `api/tests/test_team_writes_api.py`: `test_create_team`, `test_create_minimal_and_longest`, `test_create_duplicate_name`, `test_create_validation` |
| AC7 | `api/tests/test_team_writes_api.py`: `test_update_team`, `test_update_own_name`, `test_update_errors`, `test_rename_retired_team` |
| AC8 | `api/tests/test_team_writes_api.py`: `test_retire_team`, `test_retire_twice`, `test_retire_with_outstanding_work`, `test_retire_unknown` |
| AC9 | `api/tests/test_memberships_api.py`: `test_member_list`, `test_member_list_pages` |
| AC10 | `api/tests/test_memberships_api.py`: `test_add_member`, `test_member_viewer_stays_viewer`, `test_add_refused`, `test_add_validation`, `test_remove_member`, `test_remove_last_membership`, `test_remove_cases` |
| AC11 | `api/tests/test_admin_denials.py` (every caller, the user ID check and CSRF). `api/tests/test_route_protection.py::test_every_api_route_is_protected`. `api/tests/test_viewer_team_exposure.py` (`test_route_inventory`, `test_viewer_route_walk`). `api/tests/test_write_inventory.py` |
| AC12 | `api/tests/test_admin_concurrency.py` |
| AC13 | `web/src/route.test.ts` (the admin paths and the not-found paths). `web/src/App.test.tsx`: the Administration link, the page load on a team path, and the four non-administrator cases. Round 2: the own demotion, the `403` on the list load and the own suspension. `AdminUsers.test.tsx`, `AdminTeams.test.tsx` and `AdminTeamMembers.test.tsx`: the session refresh after an own change and after a `403`. `e2e/tests/sign-in.spec.ts`, the Administration step | Round 3: `adminRequests.test.tsx` checks a 401 and a 403 on every admin request site. `adminSession.test.ts` checks the shared rule. `App.test.tsx` checks a 403 on the team create and edit. Round 4: `adminAccess.test.tsx` (slow, failed and 401 `/me` after a 403 and after an own demotion, a stale `/me`, a pending save). `adminRequests.test.tsx` now runs at App level over every admin request site, with the own role change and the own suspension. Round 5: the request gate tests in `adminSession.test.ts`, three gate tests in `adminAccess.test.tsx`, and exact request counts in `adminRequests.test.tsx`. Round 6: two `adminAccess.test.tsx` tests for a second loss and for an account switch.
| AC14 | `web/src/AdminUsers.test.tsx` |
| AC15 | `web/src/AdminTeams.test.tsx`. Round 2: the pending save and the pending retirement with deferred answers |
| AC16 | `web/src/AdminTeamMembers.test.tsx` |
| AC17 | The HTML tests of `AdminUsers.test.tsx`, `AdminTeams.test.tsx` and `AdminTeamMembers.test.tsx`. "nothing changes on screen before the server answers" in `AdminUsers.test.tsx`. `tests/test_web_config.py::test_web_source_renders_text_only`. `make test` runs `check:no-eval` on the build |
| AC18 | `tests/test_workflow_docs.py::test_readme_admin_routes` |

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_concurrent_self_downgrades`: the last two enabled administrators downgrade themselves at the same time, three times. Exactly one passes, and one enabled administrator remains.
2. `test_role_change_after_actor_downgrade` and `test_suspension_after_actor_suspension`: the actor loses the role or is suspended while the write waits for the lock. The write gets 403 or 404 and commits nothing.
3. `test_add_member_after_retirement`: a membership add waits while another transaction retires the team. The add gets `team_retired`.
4. `test_user_ids_not_disclosed`: a Contributor gets byte-identical 403 answers for a real user and a missing user on every user route.
5. `test_suspended_administrator_does_not_count`: a suspended administrator does not keep the last-administrator rule satisfied.
6. `test_adversarial_write_without_helper_detected`: a new unsafe route that skips the helper fails the inventory.
7. `test_administrator_needs_csrf`: an administrator without a token, with a wrong token or with another origin changes nothing.
8. `test_create_validation`: a NUL character and an unpaired surrogate in a team name give 422, not a database error.
9. Web: a refused role change (`last_administrator`) shows its message, and the reload puts the select back to the server's role.
10. Web: a team retired after the member screen loaded. The add gets `team_retired`, and the reload shows the retired team without an add form.
11. Web: removing the only member needs no confirmation, and the reload shows "No members.".
12. Web: names and descriptions with HTML render as text on all three screens and in the picker.
13. Web: a Contributor or a Portfolio viewer on four admin paths sees "Page not found." and sends only `GET /api/v1/me`.
14. A mutation check (not committed): with `FOR SHARE` in the access-change mode, `test_access_change_lock` and `test_access_changes_are_ordered` fail.
15. Round 2: an administrator makes themselves a Contributor. The Administration link goes, an admin address shows "Page not found.", and a focus refresh and a new admin address send no admin request.
16. Round 2: `/me` says administrator, but the user list answers `403`. The App reads `/me` again and ends the admin screens.
17. Round 2: an administrator suspends themselves. The page shows the sign-in link and sends no further admin request.
18. Round 2: a team save and a retirement held open with deferred answers. No other panel opens, and the answer closes only its own panel.
19. Round 2: the role selects are disabled while a user write is pending, so a late refusal cannot overwrite a newer choice.
20. Round 2 mutation checks (not committed): without the own-role refresh, the `AdminUsers.test.tsx` session test fails. Without the disabled switches, both team race tests fail.
21. Round 3: a 403 on the team create and on the team edit ends the admin screens at App level. The team list stays readable in these tests.
22. Round 3: the member screen loads answer 404, 404 and 403. The 403 wins and refreshes the session. With a 401 among them, the 401 wins.
23. Round 3: a table over the 13 admin request sites, each with a 401 and a 403. A new site belongs in the table.
24. Round 3 mutation checks (not committed): without the 403 rule in `TeamForm`, the create and edit rows and both App tests fail. With the old first-failure order in the member loader, the 404, 404, 403 and the 404, 403, 401 cases fail.
25. Round 3: the screen focus listener goes away in the unmount commit. The App tests passed 30 repeated runs. Before the change, 1 of 6 runs sent a request after the screens ended.
26. Round 4: after a 403, a slow `/me` keeps the link, the routes, the forms and the buttons closed, and no admin request goes out. Only an administrator answer reopens them.
27. Round 4: after a 403 or an own demotion, a failed `/me` (500, 503 or a network error) keeps the screens closed. "Check again" reads `/me` again.
28. Round 4: a `/me` read sent before the loss answers "administrator" after the loss. The screens stay closed until the re-check answers.
29. Round 4: a team save that was pending at the loss does not come back. The reopened screen has no form, and the late answer changes nothing.
30. Round 4: the new tests ran against `d56fa95`. 22 failed: every 403 row, both own-change rows and 7 of the 8 access tests. The 13 rows with a 401 and the `/me` 401 test passed, because the signed-out path already worked.
31. Round 5: one of the three member screen requests stalls, and another answers 403. The screens close when the 403 arrives.
32. Round 5: an outdated list answer (a newer reload already answered) comes back with 403. The screens still close.
33. Round 5: the cases are a 403 on a write, an own demotion and an own suspension. In each, the count of admin requests from the start stays fixed until an administrator `/me` answers.
34. Round 5: while the screens are closed, the request gate sends no admin request, also when code calls the API functions directly.
35. Round 5: the new tests ran against `e0c511d`. 11 failed: the six write rows with a 403, both own-change rows and the three new gate tests. All pass with the fix.
36. Round 6: two losses in a row. The `/me` of the first loss answers "administrator" late. The screens stay closed until the `/me` of the second loss answers.
37. Round 6: an account switch waits on `clearBrowserState()`, and a loss happens meanwhile. The switch does not reopen the screens. The `/me` of the loss decides.
38. Round 6: both tests failed on the merge commit before the fix (`49d58a2`, same web tree as `32134e5`), and they pass with the fix.

## Acceptance tests (06 and 03-access-control)
- AT-24 (C part): a membership change, a role change and a suspension apply at the next request. A suspended user cannot use an open session (`test_add_member`, `test_remove_member`, `test_role_change`, `test_suspend`, `test_retire_team`).
- AT-39 (C part): a team membership does not confer Contributor rights (`test_member_viewer_stays_viewer`). P part: a downgrade removes write access at the next request (`test_role_change`).
- AT-111 (C part): administrator A suspends administrator B at once, without any transfer step (`test_suspend_administrators`). P part: the audit records the suspension (`test_suspend`). The P downgrade after a warning waits for a decision.
- AT-106 (C), part: the concurrency mechanism of these writes (`test_admin_concurrency.py`). The AT-106 writes (project-link move, bulk team change, RAG change) come with later packets.
- AT-110 (C): the bootstrap command does not change. The packet 007 operator tests still pass.

These wait for later increments or a decision:
- AT-111, the P part "A then downgrades their own role after a warning": a decision for David. This packet refuses the downgrade.
- AT-88 and AT-89 (live subscription closure after a membership removal, downgrade or suspension): the live hub.
- AT-15 (P): removing one route keeps access. Packet 008 covers it at the selector level.

## Not covered by automated tests
- A manual walk through the screens on David's development stack. `make e2e-dev` covers sign-in, the Administration link and the user screen in a real browser on a throwaway stack.
- The visual layout of the tables. jsdom does not apply CSS.
- The CSP with the admin screens in a real browser. The development proxy sends no CSP. The source checks and `check:no-eval` hold this.
