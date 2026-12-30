# Add the project access before-state

**Spec file:** `docs/specs/156-project-access-before-state.md`  
**Spec slug:** project-access-before-state  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- An access change can remove part of a view and keep the rest. The user then gets `view.refetch` (AC-29 rule 2). To find these views, the hub compares the view before the change with the view after it.
- The affected modules (`pm.live.affected`, `pm.live.team_affected`, `pm.live.field_affected`) compute the state before by undoing the changes on an `Actor`. On main, the only project access input of that undo is `Actor.restored_team_ids`, for a team retirement.
- `project_visible()` reads the grants, the visibility and the owner of a project from the tables. So no `Actor` can give the view before a grant change, a visibility change or an owner transfer.
- This packet is build packet I4-09a of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan. The build plan marks I4-09a as risky: it changes the access selectors that every read uses. It has its own PR.
- I4-09b (grant routes) and I4-10 (owner transfer) add the undo branches that set the new fields.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-03 | C | 03-access-control | Organisation visibility, ownership, a named grant and a team grant stay the routes to a project. A before-state replaces the row values of these routes for the named projects only |
| AC-04 | C (P part) | 03-access-control | Suspension and the administrator role keep precedence over every before-state. A Portfolio viewer with a grant reads the project and no task |
| AC-12 | C | 03-access-control | The fields model the grant set, the visibility and the owner that a manager changes. No grant route here |
| AC-17 | C | 03-access-control | Operational tasks stay readable through team membership. A project before-state does not change them |
| AC-25 rule 20 | C | 03-access-control | The machinery for the effects of a grant, visibility or owner change. The disclosure revision bump comes with I4-09b and I4-10 |
| AC-27 rules 17 and 18 | C | 03-access-control | Machinery only (AT-88). `AccessWatcher` already re-checks every subscription. No live behaviour change |
| AC-29 rules 1 and 2 | C | 03-access-control | Machinery only (AT-107). The before view of a user after a grant, visibility or owner change, for the partial loss check of later packets |
| DEC-32.1 | C | 07-decision-register | A grant to a retired team gives no access, also in a before-state |
| DEC-45.15, DEC-55.4 | C | 07-decision-register | The grant removal part of AT-107 is an Increment 4 part. This packet builds its selector machinery |
| ARCHITECTURE.md 4.5 | P | ARCHITECTURE.md | The actor is passed explicitly. The new fields are part of it, and `load_actor()` never sets them |
| ARCHITECTURE.md 6.3 | P | ARCHITECTURE.md | The re-check after an access change uses the same selectors. No change to it |
| DEC-62.18 | C | 07-decision-register | Builds I4-09a as spec 147 designs it |

## Scope

In scope:

- Four new `Actor` fields in `api/src/pm/policy/actor.py`, each a `frozenset` with the default `frozenset()`, as `restored_team_ids`:
  - `restored_grants`: grant rows that a change removed. They count as present.
  - `hidden_grants`: grant rows that a change added. They count as absent.
  - `replaced_visibility`: pairs of a project ID and its visibility before the change.
  - `replaced_owners`: pairs of a project ID and its owner before the change.
- The named tuple `ProjectGrant(project_id, user_id, team_id)` for one grant row.
- A check in `Actor.__post_init__()` that refuses an inconsistent before-state.
- `project_visible()` in `api/src/pm/policy/selectors.py` honours the fields. `scope_visible()` and `_task_visible()` honour them through `project_visible()`.
- Tests with SQL access changes on the owner role. No route exists yet.

Out of scope / non-goals:

- The `_Before.undo()` branches, the `access.changed` payload keys and every live behaviour change (I4-09b, I4-10).
- The grant routes, migration `0020` and the audit (I4-09b). The owner transfer (I4-10). The access screen (I4-11).
- `is_manager()` in `pm.policy.actions` and the manager clause of `project_grants()`. They read the owner of the row. The manager view before an owner transfer is part of I4-10.
- `_project_routes()` and the audience selectors that use it (`project_audiences()`, `eligible_project_people()`, `needs_active_assignee()`). They evaluate each user row of the current state, not an actor.
- Any web change, migration or new dependency. Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main is at `5768f7f`, with packet 153 (I4-03) merged.
- `project_access_grant` holds exactly one grantee in each row (`ck_grant_one_grantee`).
- The undo branches of I4-09b and I4-10 can build the fields from the `access.changed` payloads of spec 147 section d. A grant change names `project_id` and `user_id` or `team_id`. An owner transfer names `from_user_id`. A visibility change names `project_id` only, so its undo reads the visibility of the project now and sets the other value.
- The fields describe the project rows, not one user. So one before-state applies to every actor of an examination, and the selectors use only the parts that concern the actor.

## Proposed behavior / API

### Public interface

- `pm.policy.actor.ProjectGrant`: a `NamedTuple` of `project_id`, `user_id` and `team_id`. Exactly one of `user_id` and `team_id` is set.
- `pm.policy.actor.Actor`: the four new fields after `restored_team_ids`, with the default `frozenset()`.
- `pm.policy.selectors.project_visible()`: the routes with a before-state, as the table below states.
- No change to the signatures of `scope_visible()`, `_task_visible()`, `visible_projects()`, `visible_tasks()` or `counted_project_tasks()`.

### The routes with a before-state

| Route | Without a before-state (main) | With a before-state |
|---|---|---|
| Organisation | `visibility = 'organisation'` | The row value, except for a project of `replaced_visibility`. For that project, the replaced value decides |
| Owner | `owner_id = actor` | The row value, except for a project of `replaced_owners`. For that project, the replaced owner decides |
| Named grant | A grant row to the actor | A grant row to the actor that is not in `hidden_grants`, or a restored grant to the actor |
| Team grant | A grant row to a team of the actor that is not retired or is in `restored_team_ids` | The same, without the rows of `hidden_grants`. Or a restored grant to a team of the actor, with the same team row check |

- The selectors keep only the grants of the actor and of the actor's teams (`team_ids`). A grant of another user or team in a before-state opens and hides nothing.
- A restored team grant needs a team row that is not retired, or is in `restored_team_ids` (DEC-32.1). A stale team ID opens nothing.
- Suspension, a missing actor and the administrator role give the result of main, whatever the before-state holds.

### Inputs / outputs

- Inputs: an `Actor` with or without before-state fields.
- Outputs: SQLAlchemy conditions and statements, as on main.
- Error handling: `Actor()` and `dataclasses.replace()` raise `ValueError` for:
  - a grant in both `restored_grants` and `hidden_grants`
  - a grant with no grantee or with two grantees
  - two entries for one project in `replaced_visibility` or in `replaced_owners`.

### Examples

```python
# The view of the former owner before an owner transfer of the project
before = dataclasses.replace(actor, replaced_owners=frozenset({(project_id, former_owner_id)}))
statement = visible_projects(before)
```

## Acceptance criteria

- AC1: `Actor` has the fields `restored_grants`, `hidden_grants`, `replaced_visibility` and `replaced_owners`, each with the default `frozenset()`. `load_actor()` never sets them. An inconsistent before-state raises `ValueError`.
- AC2: `project_visible()` honours the fields in its Python branches and in its SQL. `scope_visible()` and `_task_visible()` honour them through it. A grant of another user or team opens and hides nothing. A restored grant to a retired team opens nothing unless `restored_team_ids` names the team (DEC-32.1).
- AC3: For each kind of change, the before-state reproduces the view before the change, and the plain actor gives the view after it. The kinds are a user grant and a team grant added and removed, a visibility change in both directions and an owner transfer. The cases cover restricted and organisation projects, a retired team grant, a Portfolio viewer with a grant and the owner. A Python model of the access rules gives the same views (AT-88 and AT-107, machinery).
- AC4: `permitted_many()` gives the result of `permitted()` for before-state actors.
- AC5: Without a before-state, `project_visible()` compiles to the SQL of main with the same parameters. Every selector result on the fixture stays the same.
- AC6: No `_Before.undo()` branch, payload key, route, live behaviour change, migration or dependency is added.

## Security considerations

- Auth/authz impact: this packet changes the selector that every project and task read uses. A wrong branch leaks or hides data everywhere.
  - Without a before-state, the condition is the SQL of main, with the same parameters. A test compiles both for every fixture user and compares them.
  - `load_actor()` never sets the fields. Only the undo branches of later packets set them, on a copy of the actor, for the live comparison.
  - A before-state opens no project for a user that the state before did not open. The selectors filter it to the actor's own grants and teams, and a restored team grant still needs an active team row (DEC-32.1).
- Input handling or injection risk: the fields hold UUIDs and `Visibility` values. They go to the database as bound parameters.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none directly. No route, payload or frame changes.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: mutation checks of the new branches fail the tests. The log file lists them.

## Edge cases

- A grant is added and removed in one examination. The undo of later packets sets the earliest state. Both fields cannot name one grant (AC1).
- A project of `replaced_visibility` is now organisation-visible and was restricted. Its organisation route is false in the before-state, and the other routes still apply.
- A Portfolio viewer gets a grant. The project becomes visible, and still no task record (AC-02).
- A grant to the retired Legacy team is removed or added. No view changes, before or after (DEC-32.1).
- A team grant removal and a retirement of the same team are undone together. The team grant counts again only with both fields.
- An archived organisation project becomes restricted. `visible_projects()` has no archive filter, so the archived project leaves the view.

## Test guidance

- AC1 -> `test_loaded_actor_has_no_before_state` (the fields of each actor from `load_actor()` and `load_actors()`, and the defaults). `test_adversarial_inconsistent_before_state` (5 rows).
- AC2 -> `test_before_state_reproduces_the_view_before` (the scopes and tasks of each view), `test_adversarial_grants_of_others_change_nothing`, `test_adversarial_restored_grant_of_retired_team`, `test_adversarial_hidden_grant_keeps_other_routes`, `test_adversarial_replaced_values_stay_on_their_project`.
- AC3 -> `test_before_state_reproduces_the_view_before` (15 rows).
- AC4 -> `test_before_state_same_in_permitted_many` (5 rows).
- AC5 -> `test_no_before_state_keeps_the_main_condition`, `test_no_before_state_keeps_every_result`, and the existing selector tests.
- AC6 -> `git diff --name-only origin/main...HEAD`. No test pins this criterion, because I4-09b and I4-10 change these parts on purpose.

## Decision log

- 2026-12-30: Grants use two fields of rows, not one replaced grant set for each project. A set needs the current rows of the project, and so a query in the undo. Two fields of rows need no query, as `restored_team_ids` needs none. P statement of spec 147 section d ("before-state fields for the grants") changed in form only (DEC-62.18).
- 2026-12-30: The fields describe the project rows, not one user. The selectors keep only the parts of the actor. One before-state then serves every actor of an examination.
- 2026-12-30: `scope_visible()` and `_task_visible()` need no own code. Both build on `project_visible()`, and the operational task route does not depend on a project.
- 2026-12-30: `is_manager()` and `project_grants()` stay unchanged. Spec 147 names only the three selectors. The manager view before an owner transfer is part of I4-10.
