# Add the administration screens for user roles, suspension, teams and memberships

**Spec file:** `docs/specs/018-admin-screens.md`  
**Spec slug:** admin-screens  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-06

## Problem statement
- Problem:
  - 06-delivery-and-acceptance, section 2.3, Increment 2 row (C) adds the administration screens. The quoted text is "administration screens for user roles, suspension, teams and memberships, because there is no generated administration site (DEC-15)".
  - Packet 008 built the actions `user.manage`, `team.manage` and `team.membership.manage`. It built no write endpoint and no screen for them (packet 008, "Follow-ups").
  - Today an administrator can change a role, a suspension, a team or a membership only with SQL.
- David's decision 2026-12-06: build the Increment 2 administration screens next, as packet 018. The scope is exactly these four areas:
  1. User roles: change the application role of a user.
  2. User suspension and reactivation.
  3. Teams: create, rename and retire.
  4. Team memberships: add a user to a team and remove a user from a team.
- GATE-I2 passed (DEC-37, `docs/reviews/gate-i2-evidence.md`). Ordinary Increment 2 work is open.
- Goal: the API write endpoints for the four areas, and plain web screens for administrators. Every write goes through the protected-write helper (AC-28, DEC-29.4, DEC-37.9).
- Affected area:
  - `api/src/pm`: the modules `users`, `teams` and a new module `memberships`, the protected-write helper, `reactivate_user()`, `write_audit()`, the problem bodies and Alembic revision `0005`
  - `web/src`: the Administration link, three screens, the URL scheme and the API calls
  - the tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-06.md`.
- Expected outcome: an administrator signs in, opens Administration and manages roles, suspensions, teams and memberships in the browser. Every other role gets no link, no screen and a denial on every direct request.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| David's decision 2026-12-06 | Decision of the product owner | This spec | Packet 018 builds the administration screens next, with exactly the four areas above |
| 06, section 2.3, Increment 2 row | C | 06-delivery-and-acceptance.md | Part: the administration screens for user roles, suspension, teams and memberships (DEC-15) |
| DEC-15 | C | 07-decision-register.md, ARCHITECTURE.md section 3 | The accepted cost: hand-built administration screens, because the stack has no generated administration site |
| AC-16 | C | 03-access-control.md, section 2 | Part: service administrators manage local user roles, suspension, teams and memberships. No Okta synchronisation |
| AC-01 | C | 03-access-control.md, section 2 | Membership never gives a higher role. Only an administrator role change does. Removing the last membership changes no role |
| AC-04 | C / P | 03-access-control.md, section 2 | C part: the next protected request uses the new role, suspension and membership state |
| Section 2.7, rules 9 and 10 | C | 03-access-control.md | An administrator can suspend any administrator, also the last enabled one. The operator command stays the recovery path |
| Section 2.7, rule 7 (P) | P | 03-access-control.md | Part, as far as a C rule needs it: lifting a suspension is a separate, audited administrator action. The bootstrap command does not change |
| AC-28 | C (DEC-37.3) | 03-access-control.md, section 2.8 | Every write of this packet checks authority inside its transaction and is ordered with concurrent access changes |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | One lock order, no lock upgrades. This packet uses steps 1 and 5 of the order |
| DEC-37.9 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | Every protected write uses the protected-write helper. An inventory test fails when one does not |
| AC-25 rule 20 | C (DEC-31.4) | 03-access-control.md, section 2.4 | Role changes, suspension, reactivation, membership changes and team retirement increment `disclosure_revision` in the same transaction |
| DEC-32.1 | C | 07-decision-register.md | A retired team gives no access. Retiring a team removes this access at the next request |
| DEC-33 | C | 07-decision-register.md | Retiring a team is an access change |
| 01, section 5.1, team retirement | C / P | 01-work-management.md | C (BK-02, DEC-05): reassign outstanding work before final retirement. P: retiring blocks new assignments. Refer to "Assumptions" |
| 01, section 12.1 | P | 01-work-management.md | Team name: at most 100 characters. Description: at most 20,000 characters |
| OPS-02, SES-01 item 8 | C | 04-non-functional-and-operations.md | Suspension revokes every open session in the same transaction, through `suspend_user()` |
| POL-01, POL-02 | C | ARCHITECTURE.md 4.5 | Deny by default, the import-linter boundary, 404 for an invisible record, 403 for a denied visible record, negative direct-request tests |
| DEC-19 | C | 07-decision-register.md, ARCHITECTURE.md 10.2 | The web UI uses only the documented `/api/v1` routes. OpenAPI lists the new routes |
| CSP-01 | C | ARCHITECTURE.md | The screens render text only. The CSP does not change |
| AT-24 | C / P | 03-access-control.md, section 5.1 | C part: a membership or role change applies at the next check. A suspended user cannot use an existing session |
| AT-39 | C / P | 03-access-control.md, section 5.1 | C part: membership does not confer Contributor rights. P part: a downgrade removes write access at the next request |
| AT-111 | C / P | 03-access-control.md, section 5.1 | C part: administrator A suspends administrator B at once. P part: the audit records the suspension |
| AT-106 | C | 03-access-control.md, section 5.1 | Part: the concurrency mechanism for the writes of this packet. The AT-106 writes (project-link move, bulk team change, RAG) come later |

This packet does not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`. "Follow-ups" lists the document changes.

## Scope
In scope:
- Alembic revision `0005`: the unique team-name index and the runtime write privileges.
- The protected-write helper: an access-change mode that takes the `disclosure_revision` row exclusively.
- The user routes: list, role change, suspend and reactivate.
- The team routes: create, rename or change the description, and retire.
- The membership routes: list, add and remove.
- One audit row in `admin_audit` for each write that changes state.
- The web screens for administrators, the Administration link and the URL scheme.
- The tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-06.md`.

Out of scope / non-goals:
- Live updates, `RT-*`, the live re-check of open connections and the `access.changed` event (AC-27). They wait for ADR-0008 and the live hub. This packet only increments `disclosure_revision` and gives the correct state at the next request.
- Notifications (`NT-*`).
- Board ordering, "Load more" on boards and board "Sort by" (packet 017). This packet does not touch board or rank code.
- Task detail, task edit and assignees (packet 019).
- Filters, search and My tasks.
- Project grant management (AC-12). It belongs to project oversight in Increment 4, not to this Increment 2 line.
- Okta, SCIM or any automatic user provisioning. AC-16 does not select Okta group-to-team synchronisation.
- Custom fields and their administration screens (Increment 3).
- Team reactivation ("un-retire"). No C or P rule in the document set defines how to restore a retired team. Refer to "Questions for David".
- The downgrade of the last enabled administrator and its UI warning (section 2.7 rule 9, P part). Refer to "Questions for David".
- The reassignment of a team's outstanding work before retirement, with the BK-02 team-retirement checklist. Bulk actions and task edit come later. Refer to "Assumptions".
- Any edit under `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`.
- `.github/`, the `e2e/` configuration files, Dependabot files, and Python, Node or TypeScript versions. No new dependency.
- Changes to `bootstrap_administrator()`, `suspend_user()`, `dev-seed` or the sign-in flow.

## Assumptions
- Team retirement and outstanding work. 01-work-management, section 5.1 holds the C sentence "Reassign its outstanding work before final retirement" (BK-02, DEC-05).
  - The brief for this packet calls the sentence P. The document marks it C.
  - A retire endpoint that retires a team with outstanding work contradicts the C sentence.
  - This packet therefore refuses to retire a team that has an outstanding task. An outstanding task is a task of the team that is not archived and not Done (00-overview, glossary).
  - The answer is `409` with `team_has_outstanding_work`. The administrator first finishes the tasks, or a later packet reassigns them (BK-02).
  - "Questions for David" asks whether this is the intended reading.
- A new membership on a retired team. 01-work-management, section 5.1 (P) says that retirement blocks new assignments. No rule allows new members on a retired team. This packet refuses the add with `409` and `team_retired`. This resolves a P rule. It does not invent a new rule.
- A new membership needs an enabled user. The server refuses a suspended user. The web picker lists enabled users only. The server gives `422` with `invalid_reference` for a missing or suspended user.
- Removing a membership deletes the `team_membership` row. The `admin_audit` row keeps the history. A soft delete changes the actor and every selector, and no rule asks for it.
- Team names are unique among all teams, also retired teams. The comparison ignores letter case and leading or trailing spaces. No C rule states a uniqueness rule. Two teams with the same name confuse pickers and lists.
- A request that changes nothing gives `200` with the current record. It writes no audit row and does not increment `disclosure_revision`. The cases are: the same role, the suspension of a suspended user and the reactivation of an enabled user.
- Retiring a retired team gives `409` with `team_retired`.
- An administrator can rename a retired team and change its description. Retirement keeps the record (01-work-management, section 5.1).
- An administrator can change their own role and suspend themselves. The last-administrator rule below applies to the own role too.
- The membership list is part of membership management, so it uses `team.membership.manage` (administrators only). No other role sees members today, and this packet does not widen that.
- `admin_audit.operator_account` holds `api:<user id of the administrator>` for an API write. The operator command keeps the host account.

## Proposed behavior / API

### Public interface
- `pm.policy.write`:
  - `protected_write()` and `run_protected_write()` get the keyword `access_change` (default `False`).
  - `bump_disclosure_revision(connection)` increments the value by 1.
- `pm.auth.sessions.reactivate_user(connection, user_id)`: clears `suspended`. Sessions stay revoked, so the user signs in again.
- `pm.auth.bootstrap.write_audit()`: `target_user_id` can be `None`. The operator command passes a user ID as before.
- `pm.common.problems`: the new problem bodies and `ConflictError`. The application answers `ConflictError` with its fixed body.
- `pm.modules.users`: `service.py` (new), `schemas.py` and `router.py`.
- `pm.modules.teams`: `service.py`, `schemas.py` and `router.py`.
- `pm.modules.memberships` (new): `service.py`, `schemas.py` and `router.py`.
- No new `Action`. The routes use `user.manage`, `team.manage` and `team.membership.manage` of packet 008.

### Data model (Alembic revision `0005`)
- `down_revision = "0004"`. Packet 017 runs at the same time and can also add a revision `0005`. The pull request that merges second renumbers its revision at rebase.
- New index `uq_team_name`: unique on `lower(btrim(name))` of `team`.
- New runtime privileges with `PM_RUNTIME_DATABASE_ROLE`:
  - `team`: `INSERT` and `UPDATE`. `UPDATE` also serves `SELECT ... FOR SHARE`.
  - `team_membership`: `INSERT` and `DELETE`. Removing a membership deletes its row.
  - `admin_audit`: `INSERT` only, so the audit stays append-only.
- No new column. `user` already has `role` and `suspended`, and the runtime role already has `UPDATE` on `user` and `session`.
- The downgrade revokes the privileges and drops the index.

### Lock order and the protected-write helper (AC-28, DEC-29.4)
Every write of this packet runs in `run_protected_write()`. The transaction takes locks in these steps of the ARCHITECTURE.md 4.5 order:
1. Step 1, the `disclosure_revision` row:
   - An access change (`access_change=True`) takes it `FOR UPDATE`. It increments the value with `bump_disclosure_revision()` only when the state changes. The row lock covers the update, so there is no lock upgrade.
   - A team create or a team rename takes it `FOR SHARE`, as every other protected write does.
2. The helper re-reads the actor after step 1. A missing or suspended actor gives the 404 of packet 008.
3. Step 5, other rows, in this order: `team` rows, then `user` rows, then `session` and `team_membership` rows. The write locks a row that it changes `FOR NO KEY UPDATE` the first time. It locks a row that it only reads `FOR SHARE`.

Effects:
- Two access changes never run at the same time. The second waits and then sees the committed result of the first.
- A protected write of another packet waits for an access change, and is then checked under the new state.
- The last-administrator count, the retired check and the outstanding-work count run while the transaction holds the exclusive row. A concurrent access change cannot change them.

The service checks the request actor before the transaction, with the same rules. A non-administrator therefore never takes the exclusive lock.

### Routes
All routes are `interactive` and need a valid session. Every unsafe method needs the CSRF token of packet 007. OpenAPI lists every route with its answers.

| Route | Action | Request and answer |
|---|---|---|
| `GET /api/v1/users?limit=&cursor=` | `user.manage` | The page of all users, ordered by name and ID. Each item is `UserView`. `total` counts all users |
| `PATCH /api/v1/users/{user_id}` | `user.manage` | Body `{"role": "<role>"}`. `200` with `UserView` |
| `POST /api/v1/users/{user_id}/suspend` | `user.manage` | No body. `200` with `UserView` |
| `POST /api/v1/users/{user_id}/reactivate` | `user.manage` | No body. `200` with `UserView` |
| `POST /api/v1/teams` | `team.manage` (no record) | Body `{"name": "...", "description": "..." or null}`. `201` with `TeamView` and `Location` |
| `PATCH /api/v1/teams/{team_id}` | `team.manage` | Body with `name`, `description` or both. `200` with `TeamView` |
| `POST /api/v1/teams/{team_id}/retire` | `team.manage` | No body. `200` with `TeamView` |
| `GET /api/v1/teams/{team_id}/memberships?limit=&cursor=` | `team.membership.manage` | The page of the members, ordered by name and ID. Each item is `UserView` |
| `POST /api/v1/teams/{team_id}/memberships` | `team.membership.manage` | Body `{"user_id": "..."}`. `201` with the member as `UserView` |
| `DELETE /api/v1/teams/{team_id}/memberships/{user_id}` | `team.membership.manage` | No body. `204` |

Schemas (extra fields are refused):
- `UserView`: `id`, `name`, `email`, `role`, `suspended`.
- `UserPage`: `items`, `total`, `next_cursor`.
- `RoleChange`: `role`, one of `portfolio_viewer`, `contributor` and `service_administrator`.
- `TeamCreate`: `name` (not blank, 1 to 100 characters, storable text) and `description` (optional, at most 20,000 characters, storable text).
- `TeamUpdate`: `name` and `description` with the same rules. At least one of them. `description: null` clears the description.
- `MembershipCreate`: `user_id`.

Pagination of the user list and the member list:
- `limit` is 1 to 200, default 50. The total and the page come from one `REPEATABLE READ` snapshot.
- The cursor holds only the ID of the last user, bound to its list (`users`, or `memberships:<team id>`).
- The service reads the name of that user in the same snapshot and continues after (name, ID). User names have no length limit, so the cursor does not hold the name.
- A cursor that does not decode, belongs to another list or names no user gives the 400 `invalid_cursor` body.

### Rules of each write
- Role change:
  - A missing user gives 404.
  - The same role gives `200` and changes nothing.
  - The last-administrator rule applies when the user is an enabled administrator and the new role is not administrator. Then at least one other enabled administrator must remain. Otherwise `409` with `last_administrator`.
  - Else the role changes, `disclosure_revision` increments and one audit row `user.role_changed` records the old and the new role.
- Suspend:
  - A missing user gives 404. A suspended user gives `200` and changes nothing.
  - Else `suspend_user()` suspends the user and revokes every open session. `disclosure_revision` increments. The audit row `user.suspended` records the number of revoked sessions.
  - No rule blocks a suspension. This includes the last enabled administrator and the actor (section 2.7 rule 9).
- Reactivate:
  - A missing user gives 404. An enabled user gives `200` and changes nothing.
  - Else `reactivate_user()` clears `suspended`, `disclosure_revision` increments and the service writes the audit row `user.reactivated`.
  - This route is the only path that clears a suspension. Sign-in never clears it.
- Team create: the name must be unique (`409` with `team_name_taken`). The audit row is `team.created`. No `disclosure_revision` change.
- Team update: the name rules of create. The audit row `team.updated` records the old and new values of the changed fields. No `disclosure_revision` change. A body with no field gives 422.
- Team retire:
  - A retired team gives `409` with `team_retired`.
  - A team with an outstanding task gives `409` with `team_has_outstanding_work`.
  - Else `retired` becomes true, `disclosure_revision` increments and the service writes the audit row `team.retired`.
- Membership add:
  - A retired team gives `409` with `team_retired`.
  - A missing or suspended user gives `422` with `invalid_reference`.
  - An existing membership gives `409` with `membership_exists`.
  - Else the service inserts the row, increments `disclosure_revision` and writes the audit row `team.membership_added`. No role changes (AC-01).
- Membership remove:
  - A user who is not a member gives 404.
  - Else the service deletes the row, increments `disclosure_revision` and writes the audit row `team.membership_removed`. No role changes (AC-01). A retired team also allows the removal.
- A team audit row has `target_user_id` null, except a membership row, which names the member. `details` holds the team ID.

### Denials
- No session: `401` with `unauthenticated`. A missing or wrong CSRF token on an unsafe method: `403` with `csrf_rejected`.
- User routes: every non-administrator gets `403` with `forbidden`, before the service reads the target user. The answer therefore does not show whether the user exists.
- Team routes with a team ID: the service reads the team with `visible_teams()` first.
  - A team that the actor cannot see, or a missing team, gives `404` with `not_found`. This is a retired team for a Contributor or a Portfolio viewer.
  - A visible team gives `403` with `forbidden` to every non-administrator.
- `POST /api/v1/teams`: `403` with `forbidden` to every non-administrator.
- Retry exhaustion: `503` with `write_conflict_retry` and `Retry-After: 1`.

New problem bodies (fixed, `application/problem+json`):

| `type` | Status | `title` |
|---|---|---|
| `last_administrator` | 409 | At least one enabled service administrator must remain. |
| `team_name_taken` | 409 | A team with this name exists. |
| `team_retired` | 409 | The team is retired. |
| `team_has_outstanding_work` | 409 | The team has outstanding tasks. |
| `membership_exists` | 409 | The user is already a member of the team. |

### Web screens
- The user bar shows an "Administration" link only when `/api/v1/me` gives the role `service_administrator`. The server stays the authority. The hidden link is not a control.
- URL scheme (IDs only, DEC-29.5):
  - `/admin` and `/admin/users`: the user screen.
  - `/admin/teams`: the team screen.
  - `/admin/teams/<team id>`: the member screen of one team.
- A user who is not an administrator and opens an admin path gets the "Page not found." screen. The page sends no admin request.
- Each admin screen has links to "Users", "Teams" and "All projects".
- User screen:
  - A table with name, email, role and status (Active or Suspended).
  - Each row has a role select with "Save role", and "Suspend" or "Reactivate".
- Team screen:
  - "Create team" opens a form with a required name and an optional description.
  - A table with name (a link to the member screen), description and status (Active or Retired).
  - Each team that is not retired has "Edit" and "Retire". "Edit" opens a form for the name and the description.
  - "Retire" asks for confirmation first: retiring removes access through the team at once.
  - There is no control to restore a retired team.
- Member screen:
  - The team name and status, and a table of the members with name, email and status.
  - Each row has "Remove". An "Add member" form has a select of the enabled users who are not members yet.
  - A retired team shows no add form.
- After every successful write, the screen reloads its data from the server. The screen does not change its data before the server answers.
- Round 2: a write that changes the signed-in user's own role, or suspends the user, makes the App read `/api/v1/me` again. A `403` on any admin request does the same. The App uses its existing read path for this.
- Round 2: one team write at a time. "Create team", "Edit" and "Retire" are disabled while a team write is pending. A completion closes only the form or confirmation that started it.
- Each error shows in an element with `role="alert"`. A `409` shows the message of its problem type. A 401 shows the sign-in link (packet 013).
- The screens load all pages of a list (limit 200 each), so an administrator sees every user, team and member.
- Real buttons, labelled fields and keyboard use, as in packet 013. No inline script, no `dangerouslySetInnerHTML`. The CSP does not change.
- The production proxy (`try_files $uri /index.html`) and the Vite development server (`appType: "spa"`) already serve `index.html` for `/admin/...`.

### Examples
```text
PATCH /api/v1/users/<id> {"role": "contributor"}   (last enabled administrator) -> 409 {"type": "last_administrator", ...}
POST /api/v1/users/<id>/suspend                    (last enabled administrator) -> 200 {"id": "...", "suspended": true, ...}
POST /api/v1/teams {"name": " platform "}                                       -> 409 {"type": "team_name_taken", ...}
POST /api/v1/teams/<Data id>/retire                (Contributor)                -> 403 {"type": "forbidden", ...}
POST /api/v1/teams/<Legacy id>/memberships         (administrator)              -> 409 {"type": "team_retired", ...}
GET  /api/v1/users                                 (Portfolio viewer)           -> 403 {"type": "forbidden", ...}
```

## Acceptance criteria
- AC1: Alembic revision `0005` (down revision `0004`) adds the unique index on `lower(btrim(name))` of `team` and grants the runtime role exactly the listed privileges. `upgrade head` and `downgrade base` pass, and the downgrade revokes the privileges. `README.md` lists the manual grants of every revision.
- AC2: `run_protected_write(..., access_change=True)` takes `disclosure_revision` `FOR UPDATE` as its first statement and then re-reads the actor. Without `access_change`, the helper takes the row `FOR SHARE` as before. `bump_disclosure_revision()` increments the value by 1, and a rolled-back write leaves the value unchanged.
- AC3: `GET /api/v1/users` gives an administrator every user, ordered by name and ID, with `total` before pagination. Each item has exactly `id`, `name`, `email`, `role` and `suspended`. The cursor pages through all users. A bad cursor gives the 400 `invalid_cursor` body.
- AC4: `PATCH /api/v1/users/{user_id}` changes the role, increments `disclosure_revision` and writes one `user.role_changed` audit row in one transaction. The next request of that user uses the new role. The same role changes nothing. A change that leaves no enabled administrator gives `409` with `last_administrator` and changes nothing.
- AC5: `POST /api/v1/users/{user_id}/suspend` uses `suspend_user()`, revokes every open session, increments `disclosure_revision` and writes one `user.suspended` audit row. It also suspends the last enabled administrator and the actor. `POST /api/v1/users/{user_id}/reactivate` clears the suspension, increments `disclosure_revision` and writes one `user.reactivated` audit row. Requests that change nothing give `200` and write nothing.
- AC6: `POST /api/v1/teams` creates a team with `201`, `TeamView` and `Location`, and writes one `team.created` audit row. A blank, too long or not storable name, a too long description and an extra field give 422. A name that matches another team, ignoring case and outer spaces, gives `409` with `team_name_taken`. `disclosure_revision` does not change.
- AC7: `PATCH /api/v1/teams/{team_id}` changes the name, the description or both, and writes one `team.updated` audit row. It follows the name rules of AC6. An empty body gives 422. `disclosure_revision` does not change.
- AC8: `POST /api/v1/teams/{team_id}/retire` retires the team, increments `disclosure_revision` and writes one `team.retired` audit row. The next request of a member no longer has access through the team. A retired team gives `409` with `team_retired`. A team with an outstanding task gives `409` with `team_has_outstanding_work` and stays active.
- AC9: `GET /api/v1/teams/{team_id}/memberships` gives an administrator the members of the team as `UserView` items, ordered by name and ID. `total` comes before pagination, and the cursor works.
- AC10: `POST /api/v1/teams/{team_id}/memberships` adds the member with `201`, and `DELETE /api/v1/teams/{team_id}/memberships/{user_id}` removes the member with `204`. Each increments `disclosure_revision` and writes one audit row. The next request of that user has the new team set. No role changes. A retired team gives `409` with `team_retired` on add. A missing or suspended user gives `422` with `invalid_reference`. An existing membership gives `409` with `membership_exists`. A removal of a non-member gives 404.
- AC11: Every new route denies a Contributor, a Portfolio viewer, a suspended user and an anonymous caller who send the request directly. The answers are 401, 403 or 404 as in "Denials", and nothing changes. Every unsafe route refuses a missing CSRF token. Every new route is in the route inventories of packets 008 and 009 and in OpenAPI. An inventory test lists every unsafe API route and fails when its service does not use `run_protected_write()`.
- AC12: Concurrent changes are ordered (AC-28). A write that waits for a concurrent access change is checked under the committed new state. Cases: an actor demoted or suspended while the write waits gets 403 or 404 and nothing commits. A membership add that waits for the retirement of its team gets `team_retired`. Two concurrent demotions of the last two enabled administrators leave one enabled administrator.
- AC13: The web app shows the Administration link only to an administrator. `/admin`, `/admin/users`, `/admin/teams` and `/admin/teams/<id>` open the matching screen, also on a page load. A non-administrator on an admin path sees "Page not found." and the app sends no admin request. This also holds at once after the user loses the administrator role (round 2). An own role change, an own suspension or a `403` on an admin request makes the app read `/api/v1/me` again.
- AC14: The user screen shows every user with name, email, role and status. "Save role", "Suspend" and "Reactivate" send the right method, path, body and CSRF token as a user action, then reload the list. Each server error shows in an alert, and a `409 last_administrator` shows its own message.
- AC15: The team screen shows every team. "Create team", "Edit" and "Retire" send the right requests with the CSRF token and then reload the list. "Retire" sends nothing before the confirmation. Field errors and `409` messages show at the form or in an alert. No control restores a retired team. While a team write is pending, no other form or confirmation opens, and the answer closes only its own panel (round 2).
- AC16: The member screen shows the team and its members. "Add member" offers only enabled users who are not members, and "Remove" removes one member. Both send the CSRF token and then reload the members. A retired team shows no add form. Errors show in an alert.
- AC17: The screens render names and descriptions as text. They have no inline style or HTML injection, and they use labelled fields and real buttons. They change no data on screen before the server answers. The CSP does not change.
- AC18: `README.md` describes the new routes and the administration walk-through. `CHANGELOG.md` and `log/changelog-2026-12-06.md` record the packet.

## Security considerations
- Auth/authz impact:
  - The packet adds writes that change roles, suspension and team access. Only an enabled service administrator can call them (AC-16).
  - Every write re-reads the actor inside its transaction, after the exclusive or shared `disclosure_revision` lock (AC-28).
  - Non-administrators get 403 before the service reads a user, so the user routes disclose nothing about user IDs. Team routes keep the 404-for-invisible rule.
  - The last-administrator rule blocks only a role change. It never blocks a suspension (section 2.7 rule 9). The operator bootstrap command stays the recovery path (rule 10).
  - Reactivation is a separate, audited administrator action. The bootstrap command still refuses a suspended profile.
- Input handling or injection risk:
  - All SQL uses bound parameters. Path IDs are UUIDs. Names and descriptions go through `StorableText` and length limits.
  - The cursor holds a user ID only. A changed cursor can only move the start of a page in a list that the administrator can read in full.
- Secrets or credential handling: no new secret. CSRF tokens come from `/api/v1/me` as before.
- Data exposure or privacy impact:
  - The user list holds names and emails. Only administrators get it.
  - The member list goes only to administrators. Contributors and Portfolio viewers still see no members (DEC-32.2).
  - The audit rows and the `pm.audit` log hold the actor ID, the target user ID, team IDs and names. They also hold the old and new roles. They hold no token.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers:
  - Check that every write uses `run_protected_write()` and calls `authorize()` with the fresh actor.
  - Check that access changes use `access_change=True` and that no transaction takes `disclosure_revision` `FOR SHARE` and later `FOR UPDATE`.
  - Check that the runtime role has no `DELETE` beyond `team_membership` and `session` and `login_request`, and only `INSERT` on `admin_audit`.
  - Check that the web screens never decide access. The server answers decide.

## Edge cases
- An administrator changes their own role while another enabled administrator exists, and while none exists.
- The last enabled administrator suspends themselves. The suspension commits and the session is revoked.
- A suspended administrator is downgraded. This does not remove an enabled administrator, so it passes.
- A team name with a different letter case or outer spaces, and the same name as a retired team.
- A rename to the current name of the same team.
- A team update body with only `description: null`.
- A retire of a team with only Done or archived tasks. It passes.
- A membership add for a user ID that does not exist, for a suspended user and for an existing member.
- Removing the last membership of a user. The role stays.
- A cursor that names a user who is not in the list, and a cursor of the user list on the member list.
- A name with HTML characters on every screen.
- An administrator whose session ends while a screen is open.

## Test guidance
- AC1 -> `api/tests/test_admin_migration.py`, `tests/test_workflow_docs.py::test_readme_grants_match_migrations`, `api/tests/test_migration_metadata.py`
- AC2 -> `api/tests/test_protected_write.py` (the access-change tests)
- AC3 -> `api/tests/test_users_api.py` (the list tests)
- AC4 -> `api/tests/test_users_api.py` (the role tests)
- AC5 -> `api/tests/test_users_api.py` (the suspension tests)
- AC6 -> `api/tests/test_team_writes_api.py` (the create tests)
- AC7 -> `api/tests/test_team_writes_api.py` (the update tests)
- AC8 -> `api/tests/test_team_writes_api.py` (the retire tests)
- AC9 -> `api/tests/test_memberships_api.py` (the list tests)
- AC10 -> `api/tests/test_memberships_api.py` (the add and remove tests)
- AC11 -> `api/tests/test_admin_denials.py`, `api/tests/test_route_protection.py`, `api/tests/test_viewer_team_exposure.py`, `api/tests/test_write_inventory.py`
- AC12 -> `api/tests/test_admin_concurrency.py`
- AC13 -> `web/src/route.test.ts`, `web/src/App.test.tsx`
- AC14 -> `web/src/AdminUsers.test.tsx`
- AC15 -> `web/src/AdminTeams.test.tsx`
- AC16 -> `web/src/AdminTeamMembers.test.tsx`
- AC17 -> the HTML tests of the three screen test files, `tests/test_web_config.py::test_web_source_renders_text_only`
- AC18 -> `tests/test_workflow_docs.py::test_readme_admin_routes`

## Questions for David
- Restoring a retired team: no C or P rule defines it. Is a "restore team" action wanted? If yes, does a restore bring back the old memberships and grants at once?
- Downgrading the last enabled administrator (section 2.7 rule 9, P part) and its UI warning: this packet refuses the downgrade with `last_administrator`. Is the P proposal (allow it after a warning) wanted instead?
- Team retirement with outstanding work: this packet reads the C sentence "Reassign its outstanding work before final retirement" (01-work-management, section 5.1) as a precondition. The service refuses retirement while the team has a task that is not Done and not archived. Is that the intended reading, or is the reassignment a manual step only?

## Follow-ups
- ARCHITECTURE.md 4.5, lock order: record that step 5 for administration writes is `team` rows, then `user` rows, then `session` and `team_membership` rows. Record that an access change takes `disclosure_revision` `FOR UPDATE` first and updates the value only when the state changes.
- ARCHITECTURE.md 4.5, runtime privileges: record the revision `0005` privileges. The `DELETE` on `team_membership` is an exception to "No grant includes `DELETE`".
- ARCHITECTURE.md 5.1: record the unique team-name rule and that removing a membership deletes its row.
- ARCHITECTURE.md 10.2: record the routes of this packet and the problem types `last_administrator`, `team_name_taken`, `team_retired`, `team_has_outstanding_work` and `membership_exists`.
- 03-access-control or 01-work-management: record the rules that this packet chose for team names, retired teams and suspended users in memberships.
- AC-25 rule 20: the operator commands `admin-bootstrap` and `dev-seed` change roles without an increment of `disclosure_revision`. A later packet adds the increment, so the operator path also follows the trigger list.
- The reassignment of outstanding work before retirement (BK-02 team-retirement checklist), with the bulk team change of Increment 3.
- A task move does not check whether the team is retired. A Done task of a retired team can therefore move back to an outstanding state. Decide this with task edit (packet 019) or BK-02.
- The live `access.changed` event and the re-check of open connections (AC-27) for every access change of this packet.
- `If-Match` for the team update. Teams have no revision column, so the last write wins today.
- A profile that the operator command or `dev-seed` created has no name and no email until the first sign-in. The user screen shows it as "Unnamed user", so two such profiles look the same. A later packet can show another identifying value. Okta subjects are not shown today.
- The two open questions in "Questions for David".

## Decision log
- 2026-12-07 (review round 2): an own role change, an own suspension and every `403` on an admin request make the App read `/api/v1/me` again. The App keeps one `/me` client. A `403` covers a demotion in another tab or by another administrator.
- 2026-12-07 (review round 2): the team screen allows one team write at a time and binds each completion to its own panel. Disabled switches keep a draft from being lost. The panel number is a second guard.
- 2026-12-07 (review round 2): no refresh after a membership change of the own user. Administrator access does not depend on team membership, and the App session holds no teams.
- 2026-12-07 (review round 3): one module, `adminSession.ts`, holds the rule for every admin answer. A 401 calls `onSignedOut`, and a 403 calls `onSessionChanged`. A combined load reports a 401 first, then a 403, then the first other failure. So a 404 never hides a 403.
- 2026-12-07 (review round 4, David's decision to run one more round): the admin screens fail closed. One rule decides availability. The last applied `/me` must say administrator. No re-check can be pending or failed since a 401, a 403, an own role change or an own suspension. A `/me` read sent before the loss does not count.
- 2026-12-07 (review round 5, David's decision PM-2 A): every admin request goes through one request gate. The gate refuses to send while the admin screens are closed. It reports a 401 or a 403 the moment that answer arrives, before any combining or stale-answer check. After a loss, a write sends no reload.
- 2026-12-07 (review round 6, David's decision PM-4 A): every loss cancels each pending `/me` read and starts a fresh one. Only the newest `/me`, started after the latest loss, can reopen the admin screens. One generation check guards every `/me` path.
- 2026-12-06: David's decision of 2026-12-06 chooses packet 018 and its four areas.
- 2026-12-06: an access change takes `disclosure_revision` `FOR UPDATE` first. The helper cannot take it `FOR SHARE` and update it later, because that is a lock upgrade (DEC-29.4). The value changes only when the state changes, so a request that changes nothing does not invalidate reports (JOB-04).
- 2026-12-06: the service checks the request actor before the transaction. A non-administrator then never holds the exclusive row, and the transaction checks the fresh actor again.
- 2026-12-06: refuse retirement while the team has outstanding tasks. The C sentence in 01-work-management, section 5.1 requires the reassignment first, and no reassignment tool exists yet.
- 2026-12-06: add a unique index on `lower(btrim(name))` of `team`. No C rule states uniqueness. Duplicate names make pickers ambiguous.
- 2026-12-06: `409` with `team_retired` for a second retire and for a new member on a retired team. A conflict with the current state is a `409` in ARCHITECTURE.md 10.2.
- 2026-12-06: removing a membership deletes the row. The audit row keeps the history, and every selector stays unchanged.
- 2026-12-06: the user list cursor holds the user ID only. User names come from Okta without a length limit, so a name in the cursor can exceed the cursor limit.
- 2026-12-06: the member list uses `team.membership.manage`. No new action, and no role other than administrator sees members.
- 2026-12-06: the role change is `PATCH /api/v1/users/{user_id}`, as the "Partial updates" row of ARCHITECTURE.md 10.2 gives. Suspension and reactivation are action routes, like the task move.
- 2026-12-06: a new module `pm.modules.memberships` holds the membership routes, so each module keeps one purpose.
