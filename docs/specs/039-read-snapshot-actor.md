# Read the actor inside the read snapshot

**Spec file:** `docs/specs/039-read-snapshot-actor.md`  
**Spec slug:** read-snapshot-actor  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-09

## Problem statement
- Every read route gets its actor from `_actor()` in `api/src/pm/policy/dependencies.py`. The actor holds the role, the suspension, the team memberships and the disclosure revision of the user.
- `_actor()` calls `load_actor()` on its own connection. The route then opens `read_snapshot()` (`api/src/pm/db/engine.py`). That is a REPEATABLE READ, read-only transaction on another connection.
- An access change can commit between the two reads. Examples are a role change, a suspension, a membership change, a grant change, a team change and an operator write.
- The route then decides visibility with the old access, and it reads the data of the new state. One response mixes two states.
- Example: a Contributor loses the membership of Platform. Platform has a team grant on "Research pipeline". The old actor still holds the Platform team ID, so the selectors still open "Research pipeline" in the new snapshot.
- Codex found the problem in the packet 037 round 3 review (finding F1). David chose PM-19 A on 2026-12-09: fix it once, for all read routes.
- DEC-46.5 (C, recorded in 07-decision-register.md on `main`) holds PM-19 A. It names a follow-up for all read routes. It records the current order as P.
- Expected outcome: a read route that uses a read snapshot decides visibility with an actor that it reads in that same snapshot.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| POL-01 | C (DEC-07, DEC-31.1) | ARCHITECTURE.md 4.5 | The protected selectors of every read route get an actor from the same snapshot as the rows that they select |
| POL-03 | C (DEC-07, DEC-31.1) | ARCHITECTURE.md 4.5 | "A consistent current-data read": the access state and the data of one response come from one snapshot |
| FL-01 (D-06 sentence) | C (DEC-10, DEC-37.3) | 01-work-management.md, D-06 | The count and the rows of a list use the same records, and now also the same access state |
| AC-02, AC-03, AC-04, AC-12, AC-16, AC-21 | C | 03-access-control.md, section 2 | Each read route applies these rules with the access state of its snapshot. The rules do not change |
| SES-01 item 2 | C | 04-non-functional-and-operations.md, ARCHITECTURE.md | A user that is suspended in the window gets the same `401` as a suspended user today |
| ARCHITECTURE.md 4.5, "Actor object" | P | ARCHITECTURE.md 4.5 | The text says "Reads use it as built". This packet changes the implementation. Refer to "Follow-ups" for the text change |
| PM-19 A, DEC-46.5 | C (DEC-46, David's answer 2026-12-09) | 07-decision-register.md, section 5.25 | The whole scope of this packet. DEC-46.5 names the follow-up for all read routes. Its P sentence records the old read order |

AT mapping:
- There is no acceptance test in 06 for this race. AT-106 (C, AC-28) covers protected writes, not reads.
- The tests of this packet are mechanism evidence for POL-01 and POL-03 on the read routes.
- The existing read tests (AT-98, AT-137 and the packet tests of each route) pass without change. They show that the answer of each route does not change when no access change happens.

## Scope
In scope:
- A new module `api/src/pm/policy/snapshot.py` with the context manager `actor_snapshot()`.
- Each read service that opens `read_snapshot()` now opens `actor_snapshot()`. It makes every actor decision inside the snapshot, with the actor of the snapshot.
- Tests on PostgreSQL 17 in testcontainers: the race tests and an inventory test.
- `CHANGELOG.md`, `log/changelog-2026-12-09.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Write routes and `run_protected_write()`. A protected write already re-reads the actor inside its transaction.
- `check_team()` in `api/src/pm/modules/teams/service.py`. Refer to "Routes and functions left out".
- The live hub, the outbox and the check before send (packets 026 to 032).
- Web code. No API answer changes for a client.
- A database migration and a new dependency.
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. Refer to "Follow-ups".

## Assumptions
- PostgreSQL 17 docs, section 13.2.2: a REPEATABLE READ transaction sees one snapshot. The snapshot is "as of the start of the first non-transaction-control statement in the transaction". So the first SELECT of `read_snapshot()` fixes the snapshot. `BEGIN` does not.
- The session check (SES-01 item 2) stays the authentication gate. It refuses a session of a suspended user with `401`. The `401` clears the session cookie.
- A session revocation alone is not an access change. AC-25 rule 20 does not list it. This packet does not re-check the session inside the snapshot.
- The `disclosure_revision` value of the actor is read in the same statement as the role and the memberships. No read route reports this value to the client today.

## Proposed behavior / API
### Mechanism
`pm.policy.snapshot.actor_snapshot(engine, user_id)` is an async context manager. In order, it:
1. opens `read_snapshot(engine)`
2. runs `load_actor()` as the first statement of that transaction, so the actor and the data share one snapshot
3. raises `UnauthenticatedError(clear_cookie=True)` when the user does not exist or is suspended in the snapshot
4. yields the connection and the actor of the snapshot.

The `401` of step 3 has the same body and the same `Set-Cookie` header as the answer to a suspended user today. The session dependency (`InteractiveSession`) does not refresh the activity after an exception, so a refused request is never user activity.

The FastAPI dependency `_actor()` does not change. It stays the authentication and suspension gate of every route. It returns `401` for a missing, expired or revoked session, and for a suspended user.

A read service takes only `actor.user_id` from the request actor. It passes it to `actor_snapshot()` and binds the yielded actor to the name `actor`:

```python
async with actor_snapshot(engine, actor.user_id) as (connection, actor):
    ...  # every selector, authorize() call and role check uses the snapshot actor
```

So the request actor is out of scope after that line. No response uses two actors. The user ID never changes, so a use of `actor.user_id` before the snapshot (for example in a cursor context) is safe.

Round 2: a read service decodes and checks its request inputs inside the `actor_snapshot()` block, after the actor check. So a user that is suspended in the window gets `401`, never `400` or `422`. The service keeps the order of its input errors relative to its `404` and `403` checks.

### Live access examination (packet 056)
- The access examination of the live hub is not a read route. Before packet 056 it opened one `actor_snapshot()` for each user.
- Packet 056 amendment (2026-12-16): it now opens `actors_snapshot(engine, user_ids)`, also in `pm.policy.snapshot`.
  - The actors of all users are the first statement of one read-only REPEATABLE READ transaction.
  - A user that is missing or suspended in the snapshot has no actor. The examination ends the connections of that user.
- So the rule of this spec holds for the examination: no actor is read before the snapshot, and every actor and every access row come from one state.
- Read routes keep `actor_snapshot()` with one actor.

### Request input checks
Every request input that a read service checks, and where the check runs after round 2.

| Input | Service function | Error | Where it runs |
|---|---|---|---|
| `cursor` of the project list | `projects.service.list_projects` | `400` | First step inside the block. Before round 2: before the block |
| `cursor` of search | `search.service.search` | `400` | First step inside the block. Before round 2: before the block |
| `cursor` of a board column | `boards.service.column_page` | `400` | First step inside the block, before the `404` and `403` of the project. Before round 2: before the block |
| `cursor` of the board people, assignee candidates, members and users lists | `_candidate_page()`, `read_user_page()` | `400` | Inside the block, after the visibility checks, as on `5dcd4b0` |
| `cursor` of My tasks | `my_tasks.service.my_tasks` | `400` | Inside the block, after the AC-21 role check, as on `5dcd4b0` |
| `cursor` of the task activity and the teams list | `activity.reading.task_activity`, `teams.service.list_teams` | `400` | Inside the block, as on `5dcd4b0` |
| `team` and `project` filter values of My tasks | `my_tasks.service._check_references()` | `422` | Inside the block, after the AC-21 role check and the cursor, as on `5dcd4b0` |
| `team` filter values of the board and of a board column | `boards.filters.check_references()`, through `visible_teams()` | `422` | Inside the block, after the project visibility check, as on `5dcd4b0` |
| `assignee` people of the board and of a board column (`assignment=people`) | `boards.filters.check_references()`, through `eligible_project_people()` | `422` | Inside the block, after the project visibility check, as on `5dcd4b0` |
| The search term | `search.terms.parse_term` | None. A term that can match nothing gives an empty page | Inside the block |

FastAPI checks some inputs before the service runs, and these checks are out of scope:
- the query parameter types and bounds, for example `limit`, `state`, `origin`, `done` and the path IDs
- the router dependencies `board_order()`, `board_filter()`, `my_task_filter()` and `search_term()`.

These checks do not depend on the actor.

### Read routes
Every `GET /api/v1` route that reads business data, and how it gets its actor.

| Route | Service function | Actor before this packet | Actor after this packet |
|---|---|---|---|
| `GET /projects` | `projects.service.list_projects` | Dependency actor. The selector was built before the snapshot | Snapshot actor. The selector is built inside |
| `GET /projects/{project_id}` | `projects.service.get_project` | Dependency actor | Snapshot actor |
| `GET /projects/{project_id}/board` | `boards.service.project_board` | Dependency actor. The board scope was built before the snapshot | Snapshot actor. The scope is built inside |
| `GET /projects/{project_id}/board/columns/{status}` | `boards.service.column_page` | Dependency actor. The board scope was built before the snapshot | Snapshot actor. The scope is built inside. The cursor context keeps the user ID of the request |
| `GET /projects/{project_id}/board/people` | `boards.service.board_people` | Dependency actor | Snapshot actor |
| `GET /my-tasks` | `my_tasks.service.my_tasks` | Dependency actor. The role check ran before the snapshot | Snapshot actor. The role check runs inside |
| `GET /my-tasks/filter-options` | `my_tasks.service.my_task_options` | Dependency actor. The role check and the statements came before the snapshot | Snapshot actor. Both run inside |
| `GET /tasks/{task_id}` | `tasks.detail.task_detail` | Dependency actor | Snapshot actor |
| `GET /tasks/{task_id}/assignee-candidates` | `tasks.assignees.assignee_candidates` | Dependency actor | Snapshot actor |
| `GET /tasks/{task_id}/activity` | `activity.reading.task_activity` | Dependency actor | Snapshot actor |
| `GET /search` | `search.service.search` | Dependency actor. The search statement was built before the snapshot | Snapshot actor. The statement is built inside |
| `GET /teams` | `teams.service.list_teams` | Dependency actor. The role check ran before the snapshot. The view choice ran after it | Snapshot actor for the check, the rows and the view choice |
| `GET /teams/{team_id}` | `teams.service.get_team` | Dependency actor. The check and the view choice ran after the snapshot | Snapshot actor |
| `GET /teams/{team_id}/memberships` | `memberships.service.list_members` | Dependency actor | Snapshot actor |
| `GET /users` | `users.service.list_users` | Dependency actor. The role check ran before the snapshot | Snapshot actor. The role check runs inside |

### Routes and functions left out
| Route or function | Reason |
|---|---|
| `GET /api/v1/me` | It uses the session dependency only. It has no actor, no selector and no `read_snapshot()` |
| `GET /healthz`, `GET /readyz`, `GET /auth/login`, `GET /auth/callback`, `GET /auth/signed-out` | No session and no actor |
| `check_team()` (`teams.service`) | It opens `read_snapshot()` as the early check of 4 write routes: team update, team retire, membership add and membership remove. It is not a read route. The write then re-reads the actor in `run_protected_write()` (AC-28) and checks again. The brief keeps write routes unchanged |

### Inventory
- A static test parses every module of `pm` with `ast`. Only `pm.db.engine` (the definition), `pm.policy.snapshot` and `check_team()` can name `read_snapshot`.
- Round 2: the static test also finds a qualified name, for example `db_engine.read_snapshot`. An import of `read_snapshot` or `actor_snapshot` under another name is always a finding.
- In each function that opens `actor_snapshot()`, the code before the `async with` uses the name `actor` only as `actor.user_id`. This also applies to a qualified `snapshot.actor_snapshot()`.
- Round 3: every `async with actor_snapshot(...)` binds exactly `(connection, actor)`. So the snapshot actor replaces the request actor for the rest of the function. Any other target form fails the static test.
- A route test calls every `GET /api/v1` route with a valid request. Each route except `/me` must enter `actor_snapshot()` at least once. It must never enter `read_snapshot()` directly. A new `GET` route with no entry fails the test.
- Round 2: the route test counts each entry into the context. A call that creates the context and never enters it does not count.
- The static checks are best effort. The route test is the real control.
- Round 3: the route test also counts the canonical `pm.policy.snapshot.actor_snapshot`, so a qualified call counts. Each entry counts once.

### Inputs / outputs
- Inputs: no change.
- Outputs: no change when no access change commits in the window.
- Error handling: a user that is suspended or deleted in the window gets `401` with the fixed body and a cleared cookie. Before this packet, the route answered with the old access.

## Acceptance criteria
- AC1: `actor_snapshot()` runs `load_actor()` as the first statement of the `read_snapshot()` transaction and yields that actor with the connection. A missing or suspended user raises `UnauthenticatedError(clear_cookie=True)`.
- AC2: Every read route in the "Read routes" table decides visibility, role checks and view choice with the snapshot actor. No route uses the dependency actor for a decision, except the authentication gate.
- AC3: An access change that commits between the dependency read and the first statement of the snapshot does not give a mixed response. The tests show this for the project board, My tasks, the task detail, the project list and search. Each test fails on `5dcd4b0`.
- AC4: A user that is suspended in that window gets the `401` of a suspended user today. The body and the cleared cookie are the same. This applies on every read route in the table, also with a bad cursor. The tests fail on `5dcd4b0`, and the bad cursor tests fail on `2052140`.
- AC5: The inventory tests fail in each of these cases:
  - A module names `read_snapshot` outside the allowed places, also as a qualified name or under an import alias.
  - A function uses the request actor before `actor_snapshot()`.
  - An `actor_snapshot()` block does not bind exactly `(connection, actor)`.
  - A `GET /api/v1` route reads without entering `actor_snapshot()`.
- AC6: The existing API tests pass without change. No write route, no migration, no dependency and no web code changes.
- AC7: `CHANGELOG.md`, `log/changelog-2026-12-09.md`, the test plan and the PR draft describe the change and the follow-ups.

## Security considerations
- Auth/authz impact: the change closes a window where a read used the old access with new data. For example, a removed member read a project of the team grant, and a demoted administrator read every project. After this packet, the access and the data come from one snapshot. The authentication gate does not change.
- Input handling or injection risk: none. No new input. The statements use SQLAlchemy Core with bound values.
- Secrets or credential handling: none.
- Data exposure or privacy impact: less exposure in the race. No new field and no new route.
- File system access impact: none.
- Network or external service impact: one more short SELECT on each read request (the actor statement). No new connection, because the statement runs on the snapshot connection.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - The dependency read stays, so a read request reads the actor twice. Only the snapshot actor decides the response. The dependency read is the gate for `401`.
  - An access change that commits after the first statement of the snapshot is not in the response. The next request sees it. This is the same rule as for every other row in the snapshot.

## Risks
- The static inventory is best effort. The real controls are the runtime route spy and the race tests on real PostgreSQL. A further static pattern the inventory misses is not a blocker (David, PM-36 A, 2026-12-09).
- The PR draft lists the other open risks.

## Edge cases
- The user gains access in the window, for example a new membership. The response shows the new access, because it comes from the snapshot actor.
- The user is deleted in the window. There is no user delete route, but the actor read returns no row. The route answers `401` with a cleared cookie, as `_actor()` does.
- The user is suspended in the window and then reactivated before the snapshot starts. The snapshot sees an enabled user, and the route answers normally.
- An administrator is demoted to Portfolio viewer in the window. `GET /users` gives `403`, and `GET /teams` gives the viewer view.

## Test guidance
- AC1 -> `test_actor_snapshot.py::test_actor_is_first_statement`, `::test_actor_query_is_traced_first`, `test_actor_snapshot.py::test_missing_or_suspended_user_is_unauthenticated`
- AC2 -> `test_read_snapshot_inventory.py`, `test_read_snapshot_race.py`
- AC3 -> `test_read_snapshot_race.py::test_board_after_membership_loss`, `::test_my_tasks_after_membership_loss`, `::test_task_detail_after_membership_loss`, `::test_project_list_after_membership_loss`, `::test_search_after_membership_loss`
- AC4 -> `test_read_snapshot_race.py::test_suspended_in_window`, `::test_suspended_in_window_bad_cursor`, `::test_bad_cursor_order_kept`
- AC5 -> `test_read_snapshot_inventory.py`, including `::test_adversarial_stale_actor_inside_block_detected` and `::test_qualified_actor_snapshot_route_is_guarded`
- AC6 -> `make test`
- AC7 -> review of the documents

## Follow-ups
- ARCHITECTURE.md 4.5, the "Actor object" bullet: "Reads use it as built" is no longer true for read routes. The next docs sync changes it. Proposed text: "A read route re-reads the actor as the first statement of its read snapshot (`actor_snapshot()`). The request actor is the authentication gate only."
- DEC-46.5 (07-decision-register.md, section 5.25): the P sentence on the old read order needs an update in the next docs sync. It names this packet as done.
- `check_team()` still uses the request actor for the early check of 4 write routes. The write re-checks with the fresh actor, so the result is correct. A later packet can move the early check into `actor_snapshot()` if David wants one rule for every `read_snapshot()` call.

## Decision log
- 2026-12-09: re-read the actor inside the snapshot, and keep the dependency as the gate. Reason: the smallest change. No route signature, no write route and no route-protection test changes. The other option was a new read dependency that returns only the user ID. That changes every read route signature and the route inventory.
- 2026-12-09: the service rebinds the name `actor` to the snapshot actor. Reason: the request actor is then out of scope inside the service, so a later edit cannot use it by mistake. The inventory test checks the code before the snapshot.
- 2026-12-09: `actor_snapshot()` lives in `pm.policy`, not in `pm.db`. Reason: `pm.db` must not depend on the policy package.
- 2026-12-09, round 2 (Codex F1): a read service decodes its cursor inside the snapshot block. Reason: the `401` of a suspended user must come before any input error of the service.
- 2026-12-09, round 3 (Codex F1): one rule closes the stale actor gap. Each `actor_snapshot()` block binds exactly `(connection, actor)`. Reason: a per-case pattern list never ends.
- 2026-12-09, round 2 (Codex F2): the static inventory stays a simple best-effort scan. Reason: the route test, which counts entries into the context, is the real control.
- 2026-12-16 (packet 056): the live access examination reads the actors of all users as the first statement of one snapshot (`actors_snapshot()`). Reason: one snapshot for each user passed the 2-second bound of the examination under burst load.
