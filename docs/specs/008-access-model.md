# Add the local access model and the central permission layer

**Spec file:** `docs/specs/008-access-model.md`  
**Spec slug:** access-model  
**Status:** Done  
**Owner:** DTidey  
**Date:** 2026-12-04

## Problem statement
- Problem: packet 007 added sign-in, the user profile and sessions. The database has no teams, team memberships, projects or project access grants. The API has no permission layer. Only `GET /api/v1/me` is protected, and it returns the caller's own profile.
- Goal: one policy module decides what each actor can see and do. Every protected read goes through its selectors. An unknown action denies. Later increments build their writes on the same module.
- Affected area:
  - the `pm` package: a new `policy/` package, the modules `teams` and `projects`, a pagination helper, fixed error bodies and Alembic revision `0003`
  - the `dev-seed` operator command and a new fixture module
  - `pyproject.toml`, `uv.lock` and the `Makefile` (import-linter)
  - the tests, `README.md`, `CHANGELOG.md` and `log/changelog-2026-12-04.md`.
- Expected outcome:
  - This is the "persistent model, canonical authorization selectors and small fixture" part of Increment 1 (06-delivery-and-acceptance, section 2.3, row 1).
  - The "basic role/project deny cases" of GATE-I2 pass for projects and teams.
  - A developer signs in as each synthetic user and sees a different project list.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-01 | C | 03-access-control.md, section 2 | Membership and grants never give a higher role. A team member or a grantee who is a Portfolio viewer stays a viewer |
| AC-02 | C | 03-access-control.md, section 2 | Part: a Portfolio viewer reads permitted projects. Project boards, team boards, teams and every business write are denied. The viewer project schema has no task fields |
| AC-03 | C | 03-access-control.md, section 2 | Organisation-visible by default. A restricted project is visible through named people and selected teams. Administrators see every project |
| AC-04 | C / P | 03-access-control.md, section 2 | C: current suspension, role, grant and membership state at each request. Suspension and role limits take precedence. An owner needs the Contributor or administrator role for owner powers. P: owner, named grants and team grants are additive |
| AC-05 | C | 03-access-control.md, section 2 | Part: the `project.create` decision. There is no create endpoint |
| AC-10 | C | 03-access-control.md, section 2 | Part: the `project.update` decision (owner or administrator). There is no update endpoint |
| AC-12 | C | 03-access-control.md, section 2 | Part: the `project.manage_access` decision. Only the owner and administrators read the grant list |
| AC-13 | C | 03-access-control.md, section 2 | Part: the `project.archive` and `project.restore` decisions |
| AC-16 | C | 03-access-control.md, section 2 | Part: the `team.manage`, `team.membership.manage` and `user.manage` decisions (administrators only) |
| AC-18 | C (DEC-01) | 03-access-control.md, section 2 | Part: the `team.board.read` decision. Team membership never opens a restricted project |
| AC-19 | C / P | 03-access-control.md, section 2 | C part: archived projects are read-only for `project.update` (LIF-02). Access, ownership, archive and restore stay allowed |
| AC-28 | P | 03-access-control.md, section 2.8 | Rules 1-5 and 8: the write-transaction helper. No write endpoint uses it yet |
| VS-01 | C | 03-access-control.md, section 3 | Person and team grants |
| VS-02 | C | 03-access-control.md, section 3 | Part: the viewer boundary also applies to direct requests |
| D-02 | C / P | 03-access-control.md, section 3 | C: all reads and counts pass through POL-01. Changes apply at the next permission check. P: one route removed leaves the other routes |
| D-03.P | C / P | 03-access-control.md, section 3 | Part: totals never count records that the actor cannot see |
| PR-01 | C | 01-work-management.md, section 2 | The combined list of all projects the current user can view |
| PR-02 | C / P | 01-work-management.md, section 2 | Part: name, accountable owner, manual status with default Planned, and visibility. Refer to "Follow-ups" for the other fields |
| D-04 | C / P | 01-work-management.md, section 4.1 | Part: the archive flag is separate from the lifecycle status |
| D-06 | C / P | 01-work-management.md, section 4.1 | P part: the three archive scopes on the project list |
| LIF-02 | C / P | 01-work-management.md, section 11.1 | C part: refer to AC-19 |
| POL-01 | C | ARCHITECTURE.md 4.5 | One explicit-actor policy module. Selectors return only authorised records. Counts before pagination. Missing actor or unknown action denies. Routes do not query protected tables |
| POL-02 | C | ARCHITECTURE.md 4.5 | Part: negative direct-request tests. The import-linter contract is the check for unscoped ORM use |
| POL-03 | C | ARCHITECTURE.md 4.5 | Part: no count of inaccessible records |
| ARCHITECTURE.md 4.5 "Implementation" | P | docs/ARCHITECTURE.md | The `Actor`, `Select` selectors, `authorize()`, field-level response models, the import-linter boundary, 404 and 403 |
| DEC-29.4 | C | 07-decision-register.md, ARCHITECTURE.md 4.5 | The lock order: `disclosure_revision`, then project rows in ID order. No lock upgrades. Up to 3 retries, then 503 |
| ARCHITECTURE.md 5.1 | C / P | docs/ARCHITECTURE.md | The rows `team`, `team_membership`, `project` (access columns), `project_access_grant` and `disclosure_revision` |
| DEC-26 | C | 07-decision-register.md, ARCHITECTURE.md 5.4 | The project display number: its own sequence, a unique `bigint`, the `P-` prefix for display |
| DEC-01 | C | 07-decision-register.md | AC-17 and AC-18 team rules, as far as this packet needs them (refer to AC-18) |
| DEC-07 | C | 07-decision-register.md | POL-01, POL-02 and POL-03 as above |
| DEC-19 | C | 07-decision-register.md, ARCHITECTURE.md 10.2 | The read API is documented in the versioned OpenAPI description |
| AT-14 | C | 03-access-control.md, section 5.1 | Person and team grants on a restricted project. An administrator sees it without a grant. The "manage" part is the decision only |
| AT-15 | P | 03-access-control.md, section 5.1 | Part: removing one route keeps access. Removing the last route denies the next read |
| AT-16 | P | 03-access-control.md, section 5.1 | Part: team membership does not give project access. Tasks wait for Increment 2 |
| AT-24 | P | 03-access-control.md, section 5.1 | Part: grant, membership and role changes apply at the next check |
| AT-38 | C | 03-access-control.md, section 5.1 | Part: a viewer reads the project overview and details. Every business write decision is denied |
| AT-39 | C / P | 03-access-control.md, section 5.1 | C: grants do not confer Contributor rights. P part: a downgrade removes owner write authority at the next check |
| AT-41 | C | 03-access-control.md, section 5.1 | Part: restricted projects without a grant are absent from lists, details and totals. Project and team boards are denied |

AC-28 is P. It is a scope-note ID of DEC-31.4. The helper follows section 4.5 of ARCHITECTURE.md, and only DEC-29.4 (the lock order) is C. AT-106 (P) needs write endpoints and waits for Increment 2.

## Scope
In scope:
- Alembic revision `0003`: `team`, `team_membership`, `project` (access columns only), `project_access_grant`, the single-row `disclosure_revision` table and the sequence `project_display_number_seq`.
- The policy package `pm.policy`:
  - the `Actor` and its FastAPI dependency
  - the selectors for projects and teams
  - `authorize()` with an explicit action list
  - the write-transaction helper.
- The read API, with the packet 007 session dependency and OpenAPI:
  - `GET /api/v1/projects` and `GET /api/v1/projects/{project_id}`
  - `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}`.
- Field-level response models for projects: the general project schema and the manager schema with the revision and the grant list.
- The access fixture: the `dev-seed` command also writes teams, memberships, projects and grants. The tests use the same fixture.
- The import-linter contracts, run by `make lint` and therefore by CI, and a test that a forbidden import fails.
- Tests on PostgreSQL 17 in testcontainers. Documentation: README, CHANGELOG and the log.

Out of scope / non-goals:
- Changes to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. "Follow-ups" lists the document changes.
- Create, update and delete endpoints, and the administration screens (Increment 2). The action decisions for these writes exist and are tested through the policy module.
- Tasks, boards, comments, progress updates, risks and issues, custom fields, RAG, activity, notifications, search, reports and exports.
- The live hub, the outbox, the `access.changed` event and workers.
- Changes to the sign-in, session or CSRF code of packet 007.
- The hourly high-water mark of the display-number sequence (DEC-29.6, OPS-03). It belongs to the backup and operations work.
- Python, Node or TypeScript version changes.

## Assumptions
- A retired team gives no access. Its memberships are not in `Actor.team_ids`, and its project grants open nothing. The documents say only that retirement blocks new assignments and keeps the records (01-work-management, section 5.1). We chose the deny side. "Follow-ups" asks for a decision.
- Ownership is a visibility route for every enabled role (AC-04 P, additive routes). A downgraded owner can still read the project. The owner write powers need the Contributor or administrator role (AC-04 C).
- Portfolio viewers cannot list or read teams. AC-02 does not list teams in the viewer read scope, and the policy denies by default. `GET /api/v1/teams` gives 403 to a viewer. `GET /api/v1/teams/{team_id}` gives 404, because no team is visible to a viewer.
- Contributors see the teams that are not retired. They need the team names to choose a responsible team (AC-07, PR-04). Administrators also see retired teams.
- "Access-management data requires owner/administrator authority" (01-work-management, section 6.2) means the grant list. Only an actor with `project.manage_access` gets it.
- "Retries the transaction up to 3 times" (ARCHITECTURE.md 4.5) means the first attempt and up to 3 more attempts.
- The fixture keeps the four Dex users of packet 007. The tests add more users, for example a suspended user and a user with no relation, in the test database only.
- The cursor is not signed. It holds only the sort key of the last returned row and the archive scope. The actor already saw that row.

## Proposed behavior / API
### Public interface
- Modules (ARCHITECTURE.md 10.1):
  - `pm.policy.models`: the `disclosure_revision` table.
  - `pm.policy.actor`: `Actor` and `load_actor()`.
  - `pm.policy.dependencies`: the FastAPI dependencies `InteractiveActor` and `BackgroundActor`.
  - `pm.policy.selectors`: `visible_projects(actor)`, `visible_teams(actor)` and `project_grants(actor, project_id)`. Each returns a SQLAlchemy `Select`.
  - `pm.policy.actions`: `Action`, `authorize(actor, action, record)` and the record types `ProjectRecord` and `TeamRecord`.
  - `pm.policy.write`: `protected_write()` and `run_protected_write()`.
  - `pm.policy.errors`: `NotFoundError`, `ForbiddenError` and `WriteRetryExhaustedError`.
  - `pm.modules.teams` and `pm.modules.projects`: `models.py`, `schemas.py`, `service.py` and `router.py`.
  - `pm.common.pagination`: the opaque keyset cursor.
  - `pm.operator.access_fixture`: the fixture data and `seed_access_fixture()`.
- `dev-seed` also writes the fixture after the roles.

### Data model (Alembic revision `0003`)

| Table | Columns | Rules |
|---|---|---|
| `team` | `id`, `name`, `description`, `retired`, `created_at`, `created_by`, `updated_at`, `updated_by` | `name` is not blank and has at most 100 characters (01-work-management, section 12.1). `retired` defaults to false. No row is deleted |
| `team_membership` | `team_id`, `user_id`, `created_at`, `created_by` | Primary key (`team_id`, `user_id`), so one row for each pair. Index on `user_id` |
| `project` | `id`, `display_number`, `name`, `owner_id`, `visibility`, `lifecycle_status`, `archived`, `revision`, `created_at`, `created_by`, `updated_at`, `updated_by` | `display_number` is a unique `bigint` from `project_display_number_seq`. `name` is not blank and has at most 200 characters. `visibility` is `organisation` (default) or `restricted`. `lifecycle_status` is `planned` (default), `active`, `on_hold`, `completed` or `cancelled`. `archived` defaults to false. `revision` starts at 1. Index on `owner_id` |
| `project_access_grant` | `id`, `project_id`, `user_id`, `team_id`, `created_at`, `created_by` | Check: exactly one of `user_id` and `team_id`. Partial unique indexes on (`project_id`, `user_id`) and (`project_id`, `team_id`). Indexes on `user_id` and `team_id` |
| `disclosure_revision` | `id`, `value` | Exactly one row: `id` is 1 by a check. `value` is a `bigint` and starts at 0. The migration inserts the row |

- Every ID is a UUIDv7 that Python makes (DEC-31.5). `created_by` and `updated_by` refer to `user`.
- With `PM_RUNTIME_DATABASE_ROLE` set, the migration grants the runtime role these privileges, and no others:
  - `team`, `team_membership`, `project_access_grant`: `SELECT`
  - `project` and `disclosure_revision`: `SELECT`, `UPDATE`. `SELECT ... FOR SHARE` needs `UPDATE` in PostgreSQL.
- Increment 2 adds the write privileges with the write endpoints.
- The downgrade drops the five tables and the sequence.
- `pm.db.tables` imports every table module. `env.py` takes `target_metadata` from it, so a fresh Alembic process sees all nine tables (review round 2).
- The README lists the manual grants of every revision. A test compares them with `RUNTIME_GRANTS` of each revision.

### The actor (POL-01)
- `Actor` holds `user_id`, `role`, `enabled`, `team_ids` and `disclosure_revision`. It is a frozen dataclass.
- `load_actor(connection, user_id)` reads the profile, the memberships of teams that are not retired and the current disclosure revision in one statement. It returns `None` for an unknown user.
- The dependency builds the actor once per request, after the session check. It passes the actor explicitly. There is no context variable.
- `InteractiveActor` builds on `InteractiveSession`, and `BackgroundActor` on `BackgroundSession`. The packet 007 route check therefore still finds one activity class.

### Selectors (POL-01)
- `visible_projects(actor)` returns `select(project)` with the visibility condition:
  - no actor or a disabled actor: no row
  - a service administrator: every project
  - another role: a project on one of these routes:
    - the project is organisation-visible
    - the actor owns the project
    - the project has a grant to the actor
    - the project has a grant to a team in `actor.team_ids` that is not retired.
- The selector does not filter the archive flag. The service adds the archive scope (D-06).
- `visible_teams(actor)`:
  - no actor, a disabled actor or a Portfolio viewer: no row
  - a Contributor: the teams that are not retired
  - a service administrator: every team.
- `project_grants(actor, project_id)` returns the grants of a project, with the user or team names. It returns rows only when the actor is an enabled administrator, or the owner with the Contributor role. The service calls it only after `authorize(..., "project.manage_access", ...)`.

### Action checks (POL-01, POL-02)
`authorize(actor, action, record)` returns `True` or `False`. It denies when:
- the actor is `None` or disabled
- the action is not in the list below
- the record type is not the type of the action.

The record of a project action comes from `visible_projects(actor)`, so the actor can see it. "Manager" means an enabled service administrator, or the owner of the project when the owner has the Contributor role.

| Action | Record | Allowed for | Source |
|---|---|---|---|
| `project.read` | project | every enabled actor | AC-02, AC-03 |
| `project.create` | none | Contributor, administrator | AC-05 |
| `project.update` | project | manager, and the project is not archived | AC-10, AC-19, LIF-02 |
| `project.manage_access` | project | manager | AC-12, LIF-02 exception |
| `project.archive` | project | manager, and the project is not archived | AC-13 |
| `project.restore` | project | manager, and the project is archived | AC-13 |
| `project.board.read` | project | Contributor, administrator | AC-02, AC-18 |
| `team.list` | none | Contributor, administrator | AC-02, AC-16 |
| `team.read` | team | Contributor, administrator | AC-16 |
| `team.manage` | team or none | administrator | AC-16 |
| `team.membership.manage` | team | administrator | AC-16 |
| `team.board.read` | team | administrator, or a Contributor member of the team | AC-18 |
| `user.manage` | none | administrator | AC-16 |

### Write-transaction helper (AC-28 P, DEC-29.4 C)
`protected_write(connection, user_id, projects)` runs inside the caller's transaction:
1. `SELECT value FROM disclosure_revision FOR SHARE`.
2. Re-reads the actor with `load_actor()`. A missing or disabled actor raises `NotFoundError`.
3. Locks each named project row in ID order. Each lock uses the visibility condition of the fresh actor. The caller gives the lock mode for each project: `share` (`FOR SHARE`) or `update` (`FOR NO KEY UPDATE`). A row is locked once, in the strongest mode that the caller names. A project that the fresh actor cannot see raises `NotFoundError`.
4. Returns the fresh actor and the locked project records. The caller then calls `authorize()` and writes.

`run_protected_write(engine, user_id, projects, work)` opens the transaction and calls `protected_write()` and then `work`. A deadlock (`40P01`) or a lock timeout (`55P03`) rolls back the transaction. The helper then tries again, up to 3 more times. After that it raises `WriteRetryExhaustedError`, and the application answers `503` with `{"type": "write_conflict_retry", "title": "Try the request again.", "status": 503}` and `Retry-After: 1`.

### Read API (DEC-19)
All four routes are interactive (SES-01 item 4) and need a valid session. OpenAPI lists the 200, 401, 403 and 404 responses that apply.

- `GET /api/v1/projects?archive_scope=&limit=&cursor=`:
  - `archive_scope`: `unarchived_only` (default), `include_archived` or `archived_only` (D-06).
  - `limit`: 1 to 200, default 50.
  - Order: `display_number` ascending.
  - Response: `{"items": [...], "total": n, "next_cursor": "..." or null}`. Each item uses the general project schema.
  - `total` counts the same selector and the same archive scope, before the cursor and the limit. Count and page run in one `REPEATABLE READ` read-only transaction.
  - These cursors give 400 with `{"type": "invalid_cursor", "title": "The cursor is not valid.", "status": 400}`:
    - a cursor from another list or archive scope, or a cursor that does not decode
    - a key with the wrong number of parts
    - a key that PostgreSQL cannot compare with the column. Refer to "Cursor keys".
- `GET /api/v1/projects/{project_id}`:
  - A project that the actor can see: 200. The manager schema when `authorize(actor, "project.manage_access", project)` is true, else the general schema.
  - A missing project or a project that the actor cannot see: 404 with `{"type": "not_found", "title": "The record was not found.", "status": 404}`.
- `GET /api/v1/teams?limit=&cursor=`:
  - `team.list` denied (Portfolio viewer): 403 with `{"type": "forbidden", "title": "The action is not allowed.", "status": 403}`.
  - Else a page of teams from `visible_teams(actor)`, ordered by name and ID, with `total` from the same selector.
- `GET /api/v1/teams/{team_id}`: 200 for a visible team, else the same 404 as above.

Cursor keys (review round 2). `pm.common.pagination` holds one typed helper for each key type. Both list services use them:
- `bigint_key`: an `int` in the signed BIGINT range. A display number is at least 1. A float or a bool is refused.
- `text_key`: a `str` with no NUL, that encodes as UTF-8, and with at most the column limit (100 for a team name).
- `uuid_key`: a `str` that parses as a UUID.

Cursor encoding (review round 3):
- `encode_cursor()` writes compact JSON as UTF-8, without ASCII escapes. With ASCII escapes, a non-BMP character takes 12 characters.
- `MAX_CURSOR_LENGTH` stays 1024. The largest valid cursor has 882 characters: a team name of 100 control characters, which JSON escapes as 6 bytes each.
- A test builds the largest valid key of every list context and checks the limit.

Schemas:
- General project schema (`ProjectView`, the viewer schema of AC-02): `id`, `display_id` (`P-` and the number), `name`, `owner` (`id`, `name`), `visibility`, `lifecycle_status`, `archived`. It has no task field.
- Manager schema (`ProjectManagerView`): the general fields, `revision` and `grants`. Each grant has `id`, `grantee_type` (`user` or `team`) and `grantee` (`id`, `name`).
- `TeamView`: `id`, `name`, `description`, `retired`.
- The schemas forbid extra fields.

### Import-linter contracts (ARCHITECTURE.md 4.5, "Boundary enforcement")
`pyproject.toml` holds three `forbidden` contracts. `make lint` runs `uv run lint-imports`:
1. The module route files (`pm.modules.*.router`) do not import the table modules (`pm.modules.*.models`, `pm.policy.models`, `pm.auth.models`) or `sqlalchemy`.
   - `pm.auth.router` and `pm.health` are outside this contract. They are packet 007 code and import SQLAlchemy today.
   - They query no protected table, and contract 2 still covers them. "Follow-ups" moves their SQL into a service.
2. Only `pm.policy` and the module `service.py` files import the protected table modules (`pm.modules.*.models`, `pm.policy.models`). The other packages are `pm.auth`, `pm.common`, `pm.db`, `pm.main`, `pm.operator` and the module routers and schemas. The reviewed exceptions are these two modules:
   - `pm.operator.access_fixture` writes the development fixture.
   - `pm.db.tables` imports every table module for the migration environment. It builds no query.
3. The policy package does not import the module services or routers, so the policy stays the lowest layer.

The contracts check direct imports. A route that calls a service, which uses a selector, is the intended path.

### Access fixture
`dev-seed` writes this fixture after the roles. The users are the four Dex users, keyed by (issuer, subject). Each row has a fixed UUIDv7 ID, so a rerun changes nothing and uses no sequence number.

| Team | Retired | Members |
|---|---|---|
| Platform | no | owner, contributor |
| Data | no | viewer |
| Legacy | yes | contributor |

| Project | Visibility | Owner | Status | Archived | Grants |
|---|---|---|---|---|---|
| Intranet refresh | organisation | owner | active | no | none |
| Research pipeline | restricted | owner | active | no | team Platform |
| Finance review | restricted | admin | planned | no | user viewer, team Legacy |
| Board pack | restricted | admin | on_hold | no | team Data |
| Old pilot | organisation | contributor | completed | yes | none |
| Private budget | restricted | owner | planned | no | none |

What each user sees with the default archive scope:
- admin: all five unarchived projects.
- owner: Intranet refresh, Research pipeline and Private budget.
- contributor: Intranet refresh and Research pipeline. The Legacy grant on Finance review opens nothing, because Legacy is retired.
- viewer: Intranet refresh, Finance review (named grant) and Board pack (team Data).

### Examples
```text
GET /api/v1/projects                    -> 200 {"items": [...], "total": 3, "next_cursor": null}
GET /api/v1/projects/<invisible id>     -> 404 {"type": "not_found", "title": "The record was not found.", "status": 404}
GET /api/v1/teams   (Portfolio viewer)  -> 403 {"type": "forbidden", "title": "The action is not allowed.", "status": 403}
```

```python
async with engine.begin() as connection:
    authority = await protected_write(connection, user_id, {project_id: LockMode.UPDATE})
    if not authorize(authority.actor, Action.PROJECT_UPDATE, authority.projects[project_id]):
        raise ForbiddenError()
```

### Pinned versions (DEC-11)

| Component | Pin | Reason |
|---|---|---|
| import-linter | 2.17 | Newest release. ARCHITECTURE.md 4.5 names import-linter for the boundary. Development dependency only |

`uv.lock` also adds grimp 3.20, a dependency of import-linter.

## Acceptance criteria
- AC1: Alembic revision `0003` creates the five tables and the sequence as in "Data model". The checks, the unique indexes and the single `disclosure_revision` row are in place. `upgrade head` and `downgrade base` pass. With `PM_RUNTIME_DATABASE_ROLE`, the runtime role gets exactly the listed privileges.
- AC2: `load_actor()` returns the role, the enabled state, the memberships of teams that are not retired and the disclosure revision. The dependency builds the actor once per request from the session user.
- AC3: `visible_projects()` returns exactly the projects of the AC-03 and AC-04 rules for each role and relation: owner, named grant, team grant, organisation-visible and none. A suspended actor or a missing actor gets no row. A grant to a retired team opens nothing. An administrator sees every project.
- AC4: `visible_teams()` returns no team to a Portfolio viewer, the teams that are not retired to a Contributor and every team to an administrator.
- AC5: `authorize()` follows the action table for each role and relation. It denies an unknown action, a missing or disabled actor and a record of the wrong type. A Portfolio viewer who owns a project or has a grant gets no write action and no board.
- AC6: `GET /api/v1/projects` returns the visible projects for the archive scope, in display-number order, with the cursor and the limit. `total` is computed from the same selector before pagination and never counts an invisible project. A bad cursor, or a cursor key that PostgreSQL cannot compare, gives the 400 `invalid_cursor` body.
- AC7: `GET /api/v1/projects/{project_id}` returns a visible project. An invisible project gives 404 with the same status, body and headers as a missing project. Only a manager gets the revision and the grant list.
- AC8: `GET /api/v1/teams` and `GET /api/v1/teams/{team_id}` follow AC4. A Portfolio viewer gets 403 on the list and 404 on a team. A bad team cursor gives 400, as in AC6. Every `next_cursor` of the server is valid, also for 100-character names with non-BMP characters.
- AC9: Grant, membership, role and suspension changes apply at the next request. Removing one route keeps access while another route remains. Removing the last route gives 404.
- AC10: `protected_write()` takes `disclosure_revision` `FOR SHARE` first, then re-reads the actor, then locks the project rows in ID order with one lock for each row. A concurrent access change that holds `disclosure_revision` makes the helper wait, and the helper then uses the new state. Two helpers that name the same projects in opposite order do not deadlock.
- AC11: `run_protected_write()` retries a deadlock or a lock timeout up to 3 times, then raises `WriteRetryExhaustedError`. The application answers 503 with the fixed body and `Retry-After`. A failed attempt rolls back its changes, and only the successful attempt commits.
- AC12: The import-linter contracts pass on the code, and `make lint` runs them. A test adds a direct table import or a `sqlalchemy` import to a route module and shows that `lint-imports` fails.
- AC13: `dev-seed` writes the access fixture by (issuer, subject). A rerun changes nothing. The tests use the same fixture, and each synthetic user sees the projects in "Access fixture".
- AC14: Every new route is in OpenAPI under `/api/v1`, has the session dependency with one activity class and answers 401 without a session.
- AC15: `README.md` describes the fixture and what each synthetic user sees. `CHANGELOG.md` and `log/changelog-2026-12-04.md` record the packet.
- AC16: A fresh Alembic process loads `env.py` with exactly the nine tables. `pm.db.tables` imports every `pm.**.models` module. After `upgrade head`, `compare_metadata` finds no difference.
- AC17: The manual grants in `README.md` are exactly the union of `RUNTIME_GRANTS` of every revision.

## Security considerations
- Auth/authz impact:
  - This packet adds the policy boundary. Every new read goes through a selector. `authorize()` denies by default.
  - A record that the actor cannot see gives the same 404 as a missing record. A visible record with a denied action gives 403.
  - Roles stay local. Membership, grants and ownership never give a higher role (AC-01).
  - A retired team gives no access. This is the deny side of an open point.
- Input handling or injection risk:
  - All SQL uses bound parameters. The path IDs are UUIDs. `limit` has bounds.
  - The cursor is decoded with strict checks. A cursor holds only a sort key that the actor already saw, so a changed cursor cannot widen the result.
- Secrets or credential handling: no new secret.
- Data exposure or privacy impact:
  - Totals count only visible records. Owner names are shown only on visible projects.
  - The grant list, with the names of grantees, is shown only to managers.
  - Viewers get no team names.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: import-linter and grimp, as development dependencies only. pip-audit and Dependabot cover them.
- Security notes for reviewers/testers:
  - Check that no route or other module queries a protected table outside `pm.policy` and `service.py`.
  - Check that the project list total and the page use the same selector.
  - Check the visibility condition for a suspended actor, a downgraded owner and a retired team.
  - Check that the runtime role has no `INSERT` or `DELETE` on the new tables.

## Edge cases
- A project ID that does not exist, and one that exists but is restricted.
- A restricted project with two routes for the same actor, for example a named grant and a team grant.
- A grant to a retired team, and a member of a retired team.
- An owner who is now a Portfolio viewer, and an owner who is suspended.
- A Portfolio viewer who owns a project or has a grant, and asks for a write decision.
- A cursor from another archive scope, a cursor with a changed key, and an empty cursor.
- A cursor key outside BIGINT, a float, a bool, a NUL or an unpaired surrogate.
- `limit=0` and `limit=201`.
- The last project of a page, so `next_cursor` is null.
- Two protected writes that lock the same two projects in opposite order.
- An access change that commits while a protected write waits for `disclosure_revision`.

## Test guidance
- AC1 -> `api/tests/test_access_migration.py`, `api/tests/test_database.py::test_alembic_upgrade_and_downgrade`
- AC2 -> `api/tests/test_actor.py`
- AC3 -> `api/tests/test_project_selectors.py`
- AC4 -> `api/tests/test_team_selectors.py`
- AC5 -> `api/tests/test_authorize.py`
- AC6 -> `api/tests/test_projects_api.py` (the list tests), `api/tests/test_cursor_keys.py`
- AC7 -> `api/tests/test_projects_api.py` (the detail tests)
- AC8 -> `api/tests/test_teams_api.py`, `api/tests/test_cursor_keys.py`
- AC9 -> `api/tests/test_access_changes.py`
- AC10 -> `api/tests/test_protected_write.py`
- AC11 -> `api/tests/test_protected_write.py` (the retry tests, `test_lock_timeout_rolls_back_failed_attempt`)
- AC12 -> `api/tests/test_import_boundary.py`, `tests/test_repo_config.py::test_makefile_targets`
- AC13 -> `api/tests/test_operator.py` (the `test_dev_seed_*` tests), `api/tests/test_projects_api.py::test_fixture_visibility_per_user`
- AC14 -> `api/tests/test_route_protection.py`, `api/tests/test_projects_api.py::test_openapi_lists_access_routes`
- AC15 -> `tests/test_workflow_docs.py::test_readme_access_fixture`
- AC16 -> `api/tests/test_migration_metadata.py`, `api/tests/test_import_boundary.py`
- AC17 -> `tests/test_workflow_docs.py` (`test_readme_grants_match_migrations`, `test_adversarial_readme_grant_drift_detected`)

## Follow-ups
- Increment 2: the create, update and delete endpoints for projects, grants, owners, teams and memberships. They use `run_protected_write()`, start access changes with `UPDATE disclosure_revision`, and add the runtime write privileges.
- Increment 2: the administration screens, with audit entries for access changes (AT-111 P parts).
- Increment 2: the `access.changed` event and the live re-check (AC-27, ARCHITECTURE.md 6.4).
- Increment 2 and later: the other project columns: description, start and target dates, priority, RAG (`rag`, `rag_reason`, `rag_set_at`, `rag_set_by`), `custom_values` and `card_field_keys`.
- Increment 2: the selectors for tasks, boards and counts (`visible_tasks`, `team_board_tasks`), with the viewer task aggregates of AC-02 and D-03.C.
- Add `pm.live` and `pm.worker` to the import-linter contracts when they exist.
- Move the SQL of `pm.auth.router` and `pm.health` into a service. Then add both modules to the route contract (contract 1).
- The hourly high-water mark of `project_display_number_seq` in the off-host security log (DEC-29.6).
- Display-ID lookup (`P-12`) under FND-01.
- AT-106 (P): the concurrency test against write endpoints.
- A decision for the decision register: does a grant to a retired team, or membership of a retired team, give access? This packet denies.
- A decision: can a Portfolio viewer list teams? This packet denies.
These document changes need a separate packet, because this packet must not edit `docs/requirements/`, `docs/ARCHITECTURE.md` or `docs/adr/`:
- ARCHITECTURE.md 4.5: record the action names of `authorize()`, the 503 body and the `Retry-After` header.
- ARCHITECTURE.md 4.5: record that `SELECT ... FOR SHARE` needs the `UPDATE` privilege, so the runtime role has `UPDATE` on `project` and `disclosure_revision`.
- ARCHITECTURE.md 5.1: record the column names of the four access tables, the `retired` rule and the `disclosure_revision` columns `id` and `value`.
- ARCHITECTURE.md 10.2: record the `archive_scope` parameter, the page shape (`items`, `total`, `next_cursor`) and the problem types `not_found`, `forbidden` and `invalid_cursor`.
- 01-work-management, section 5.1, or 03-access-control: state the effect of team retirement on grants and memberships.

## Decision log
- 2026-12-04 (review round 2): one registry module, `pm.db.tables`, imports every table module. `env.py` and the tests use it. The import-linter contract names it as an exception.
- 2026-12-04 (review round 3): cursors use UTF-8 JSON, and the length limit stays 1024. The limit comes from the largest valid key, not from a guess.
- 2026-12-04 (review round 2): the cursor key checks live in `pm.common.pagination`. A service names the type of each key part, so both lists use the same checks.
- 2026-12-04: the action checks receive records that the selectors loaded. Visibility is decided once, in SQL. `authorize()` decides only the role, ownership and lifecycle parts.
- 2026-12-04: the helper locks one project row for each statement, in ID order. One statement for each row makes the order explicit, and a later write takes `FOR NO KEY UPDATE` the first time.
- 2026-12-04: one `REPEATABLE READ` read-only transaction for the count and the page, so the total and the rows come from one snapshot (FL-01).
- 2026-12-04: the fixture is a Python module that `dev-seed` and the tests share. It is the reviewed exception in the import-linter contract.
- 2026-12-04: the grant list is part of the manager schema. A non-manager gets the general schema without the key.
