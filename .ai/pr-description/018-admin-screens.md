## Summary
- Implements David's decision 2026-12-06: the Increment 2 administration screens for user roles, suspension, teams and memberships (06-delivery-and-acceptance, section 2.3, Increment 2 row, DEC-15). Service administrators only (AC-16).
- API routes, all `interactive`, all through `run_protected_write()`:

| Method and path | Success | Errors |
|---|---|---|
| `GET /api/v1/users` | 200 `UserPage` | 400 `invalid_cursor`, 401, 403 |
| `PATCH /api/v1/users/{user_id}` | 200 `UserView` | 401, 403, 404, 409 `last_administrator`, 422, 503 |
| `POST /api/v1/users/{user_id}/suspend` | 200 `UserView` | 401, 403, 404, 503 |
| `POST /api/v1/users/{user_id}/reactivate` | 200 `UserView` | 401, 403, 404, 503 |
| `POST /api/v1/teams` | 201 `TeamView` and `Location` | 401, 403, 409 `team_name_taken`, 422, 503 |
| `PATCH /api/v1/teams/{team_id}` | 200 `TeamView` | 401, 403, 404, 409 `team_name_taken`, 422, 503 |
| `POST /api/v1/teams/{team_id}/retire` | 200 `TeamView` | 401, 403, 404, 409 `team_retired` or `team_has_outstanding_work`, 503 |
| `GET /api/v1/teams/{team_id}/memberships` | 200 `UserPage` | 400 `invalid_cursor`, 401, 403, 404 |
| `POST /api/v1/teams/{team_id}/memberships` | 201 `UserView` | 401, 403, 404, 409 `team_retired` or `membership_exists`, 422 `invalid_reference`, 503 |
| `DELETE /api/v1/teams/{team_id}/memberships/{user_id}` | 204 | 401, 403, 404, 503 |

- The 403 of an unsafe route is `forbidden`, or `csrf_rejected` without a valid CSRF token. Non-administrators get 403 on every user route before any read of the target. On team routes they get 404 for a team that they cannot see.
- Access changes take `disclosure_revision` `FOR UPDATE` first and increment it in the same transaction (AC-25 rule 20, DEC-33). They are the role change, suspension, reactivation, retirement and the membership changes. Team create and update take it `FOR SHARE`. Every change writes one `admin_audit` row. A request that changes nothing writes nothing.
- The last enabled administrator cannot downgrade themselves (`409 last_administrator`). Nothing blocks a suspension, also of the last enabled administrator (section 2.7 rule 9). `admin-bootstrap` stays the recovery path.
- Retirement is refused while the team has an outstanding task (01-work-management 5.1, C sentence "Reassign its outstanding work before final retirement"). Refer to "Open Risks".
- Alembic revision `0005` (`down_revision = "0004"`): the unique index `uq_team_name` on `lower(btrim(name))` and the runtime privileges `INSERT, UPDATE` on `team`, `INSERT, DELETE` on `team_membership` and `INSERT` on `admin_audit`. Packet 017 can also add a revision `0005`. The pull request that merges second renumbers its revision at rebase.
- Web screens, in plain React without a new dependency:
  - `/admin` and `/admin/users`: role, Suspend and Reactivate.
  - `/admin/teams`: Create team, Edit, and Retire with a confirmation.
  - `/admin/teams/<team_id>`: the members, Add member and Remove.
- An Administration link in the user bar for administrators only. Every write reloads from the server. A non-administrator on an admin path sees "Page not found." and sends no admin request.
- Navigation: the Administration link is in the shared user bar, so `e2e/tests/sign-in.spec.ts` gets one step. `make e2e-dev` ran on port 28418 with its own Compose project.
- No change to `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, `.github/`, the `e2e/` configuration, board or rank code, `bootstrap_administrator()`, `suspend_user()` or `dev-seed`.

## Spec
- Spec: `docs/specs/018-admin-screens.md`
- Test plan: `docs/test-plans/018-admin-screens.md`
- PR draft path: `.ai/pr-description/018-admin-screens.md`
- Requirements covered:
  - David's decision 2026-12-06, 06 section 2.3 Increment 2 row (C), DEC-15
  - AC-16, AC-01, AC-04 (C part), AC-28 (C), AC-25 rule 20, DEC-29.4, DEC-37.9, DEC-32.1, DEC-33
  - 03-access-control section 2.7 rules 9 and 10 (C), rule 7 (P, part)
  - 01-work-management section 5.1 (C / P) and section 12.1 (P)
  - OPS-02, SES-01 item 8, POL-01, POL-02, DEC-19, CSP-01
  - AT-24 and AT-39 (C parts, P downgrade part), AT-111 (C part, P audit part), AT-106 (C, the mechanism part).

## Acceptance Criteria
- [x] AC1: Alembic revision `0005` adds the unique team-name index and exactly the listed runtime privileges. Upgrade, downgrade and the README grants pass.
- [x] AC2: The access-change mode takes `disclosure_revision` `FOR UPDATE` first, then re-reads the actor. `bump_disclosure_revision()` increments once and rolls back with a failed write.
- [x] AC3: `GET /api/v1/users` lists every user with exactly the `UserView` keys, the total and a working cursor. Bad cursors give 400.
- [x] AC4: The role change increments the revision and writes one audit row. The next request uses the new role. The same role changes nothing. The last enabled administrator gets `409 last_administrator`.
- [x] AC5: Suspension revokes every session, increments the revision and writes one audit row, also for the last enabled administrator and the actor. Reactivation clears it. Requests that change nothing write nothing.
- [x] AC6: Team create gives 201 with `Location` and one audit row. Bad input gives 422. A duplicate name gives `409 team_name_taken`. No revision change.
- [x] AC7: Team update changes the name, the description or both, with one audit row. An empty body gives 422. No revision change.
- [x] AC8: Retirement increments the revision, writes one audit row and removes access at the next request. A second retire and outstanding work give 409.
- [x] AC9: The member list gives the members as `UserView` items with the total and a working cursor.
- [x] AC10: Add gives 201 and remove gives 204. Each increments the revision and writes one audit row. No role changes. Retired team, suspended or missing user, existing member and non-member give 409, 422, 409 and 404.
- [x] AC11: Every new route denies Contributors, Portfolio viewers, suspended users and anonymous callers, and nothing changes. CSRF is required. The route inventories, OpenAPI and the protected-write inventory include every route.
- [x] AC12: Concurrent access changes are ordered. A demoted or suspended actor gets 403 or 404, an add that waits for a retirement gets `team_retired`, and one of two concurrent self-downgrades fails.
- [x] AC13: Only administrators see the Administration link. The admin paths open their screens on a page load. A non-administrator sees "Page not found." and sends no admin request, also at once after an own demotion, an own suspension or a `403`.
- [x] AC14: The user screen sends the role change, Suspend and Reactivate with the CSRF token and reloads. It shows each server error in an alert.
- [x] AC15: The team screen creates, edits and retires with a confirmation step, reloads, and shows field errors and 409 messages. No restore control. One team write at a time, and an answer closes only its own panel.
- [x] AC16: The member screen adds enabled non-members and removes members with the CSRF token, then reloads. A retired team has no add form. Errors show.
- [x] AC17: Names and descriptions render as text. Labelled fields and real buttons. Nothing changes on screen before the server answers. The CSP does not change.
- [x] AC18: README "Administration", `CHANGELOG.md` and `log/changelog-2026-12-06.md`.

## Review round 2
- AC13: an own role change, an own suspension and any `403` on an admin request make the App read `/api/v1/me` again. It uses its existing read path. The admin screens end without further admin requests.
- AC15: Create team, Edit and Retire are disabled while a team write is pending. Each completion closes only the panel that started it.
- Generalising check: the role selects are disabled while a user write is pending. A membership change of the own user needs no refresh, because administrator access does not depend on teams.
- Round 2 changes only `web/src`. The user bar markup is unchanged, so `make e2e-dev` did not run again.

## Review round 3
- AC13: a 403 on the team create or edit now refreshes the session. The member screen loader reports a 401 first, then a 403, then the first other failure. So a 404 on the team never hides a 403.
- One module, `web/src/adminSession.ts`, holds the rule for every admin answer. A table-driven test covers each of the 13 admin request sites with a 401 and a 403.
- `useApiData` removes its focus listener in the unmount commit (a layout effect). Before the change, a focus event right after the admin screens ended sent one more admin request in 1 of 6 runs.
- Round 3 changes only `web/src`. The user bar markup is unchanged, so `make e2e-dev` did not run again.

## Review round 4
- AC13 fails closed now. The triggers are a 401 or 403 on an admin request, an own role change and an own suspension. Then the admin link, routes, forms and buttons close at once.
- They reopen only when a `/me` read sent after the loss says administrator. A failed `/me` shows "Check again". A `/me` 401 signs out.
- One rule (`adminAvailable()` in `web/src/adminSession.ts`) decides this. The site table runs at App level for every admin request site.
- No server change.

## Review round 5
- Every admin request goes through `adminRequest()` in `web/src/adminSession.ts`. It sends nothing while the admin screens are closed. It reports each 401 and 403 the moment the answer arrives.
- A stalled or outdated request can no longer hold back a 403. After a loss, a write sends no reload.
- No server change.

## Review round 6
- The branch merges `origin/main` (packets 016, 017, 020 and 021, DEC-39). Every conflict kept both sides. The write inventory now also covers the packet 017 reorder.
- Every access loss cancels each pending `/me` read and starts a fresh one. Only the `/me` started after the latest loss can reopen the admin screens, also after an account switch.
- No server change.

## Validation
- `make lint`: ruff, ruff format, mypy (strict), import-linter (4 contracts kept), `tsc` and ESLint pass.
- `make test` (round 6, after the merge): 2154 pytest tests pass. The Docker tests ran on PostgreSQL 17 testcontainers, and none skipped. 381 Vitest tests pass. `vite build` and `check:no-eval` pass.
- `make security` and `make precommit` pass.
- `make e2e-dev` with `PM_E2E_HTTPS_PORT=28418` (round 1): 10 passed. The run removed every container, network, volume and image tag. Round 2 did not change the user bar, so it did not run again.
- `.github/scripts/validate_pr.py` passes with this draft as the PR body.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Notes:
  - New privileged writes, administrators only, with deny by default and negative direct-request tests for every other caller.
  - The user list and the member list expose names and emails to administrators only.
  - The runtime role gets `DELETE` on `team_membership` (membership removal) and `INSERT` only on `admin_audit`.

## GitHub Checks
- Required checks for `main`:
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Client-side closing of the admin screens is fail-closed but best-effort. The server's admin check (403) is the control.
- Team retirement with outstanding work: the brief called the 01-work-management 5.1 sentence P. The document marks it C. This packet refuses retirement while the team has a task that is not Done and not archived. David must confirm this reading.
- Downgrading the last enabled administrator (section 2.7 rule 9, P) is refused. The P proposal allows it after a warning. A decision for David.
- Restoring a retired team is not defined anywhere. No route and no control exist.
- Revision `0005`: packet 017 merged without a migration, so no collision remains. A later migration packet takes `0006`.
- `admin-bootstrap` and `dev-seed` change roles without an increment of `disclosure_revision` (AC-25 rule 20). This is older behaviour, listed as a follow-up.
- Profiles that `dev-seed` or `admin-bootstrap` created show as "Unnamed user" until the first sign-in.
- No live update: open live connections are not re-checked after an access change (AC-27 waits for the live hub). The next request uses the new state.
- ARCHITECTURE.md 4.5, 5.1 and 10.2 do not yet describe the routes, the lock steps, the `DELETE` grant and the problem types. The spec lists each line under "Follow-ups".
