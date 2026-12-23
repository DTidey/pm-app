# Add person field values and the people search

**Spec file:** `docs/specs/094-person-fields-api.md`  
**Spec slug:** person-fields-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-23

## Problem statement

- Packet 084 (I3-11) lets an authority create a person field with `settings.cardinality`. Packet 086 (I3-12) refuses every person value with `422 person_values_not_available`.
- This packet is the build packet I3-13 of `docs/specs/065-increment-3-design.md`, section f, "Person fields and the picker". DEC-52.16 approves that design and its build plan.
- Goal: person values on tasks with the CF-16 limits and the CF-08 enabled-user rule, the inactive display in task detail, and `GET /api/v1/people` with the AC-26 rule 8 authority.
- The picker screen and the editors come with I3-15. Person filters and the person sort come with I3-16. The single to multiple conversion comes with I3-19.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-03 | C | `docs/requirements/01-work-management.md` | The ninth value type: person |
| CF-08 | C | `docs/requirements/01-work-management.md` | Only enabled users for a new selection and in the picker. A stored inactive person stays and shows as inactive. A selection grants no access |
| CF-11 | C | `docs/requirements/01-work-management.md` | At most 20 people in one value. No silent truncation |
| CF-16 | C / P | `docs/requirements/01-work-management.md` | C: single or multiple, at most 20, no duplicate, the user ID is stored, the picker result holds the user ID, the name and the team names only, search by name with pages. P: the page limit of 20 (section 12.1) |
| AC-26 | C | `docs/requirements/03-access-control.md` | Rules 1, 3, 6, 8 and 9. Rule 4 for My tasks and notifications |
| AC-25 | C | `docs/requirements/03-access-control.md` | Rules 11 and 14: the picker uses the task edit authority and the lifecycle locks |
| FIX-01, N-021 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | The dedicated person-field fixture with 21 enabled people |
| AT-55 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | The person part |
| AT-80, AT-81 | C | `docs/requirements/03-access-control.md` | Whole tests, API part |
| AT-122 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | API parts. The single to multiple conversion stays for I3-19 |

## Scope

In scope:

- The person normaliser in `api/src/pm/modules/fields/values.py`.
- The enabled-user check of a new selection in `api/src/pm/modules/fields/task_values.py`, for the task update and the task create.
- `people` in each item of `custom_fields` of the task detail.
- `GET /api/v1/people` in `api/src/pm/modules/fields/people.py`, with a new policy action `field.people.read`.
- The removal of the `person_values_not_available` answer of packet 086.
- The person-field fixture in `api/tests/person_support.py`.
- `people` in the web type of a field value and in the purge of `web/src/fieldPurge.ts`.

Out of scope:

- The picker screen and the person editors (I3-15).
- Person filters and the person sort (I3-16).
- The single to multiple conversion job (I3-19).
- A person name in the activity entries. The entries hold the user IDs, as stored.
- Any migration, any new dependency and any change to the requirements, the register or spec 065.

## Assumptions

- An enabled user is a user row with `suspended` false. The role does not matter (CF-08 says "enabled users"). AT-80 selects an ungranted Contributor.
- The application has no separate deactivated state. A deactivation in Okta becomes a suspension (ARCHITECTURE.md 4.4). Thus "inactive" means suspended.
- A team name in a picker result comes from a team that is not retired. A retired team gives no access, and only administrators read retired teams.
- The e2e smoke test has no person field case before I3-15. Thus the e2e seed does not change.

## Design

### Person values (CF-16, CF-08, ARCHITECTURE.md 5.2)

- A value is a JSON array of user IDs as strings. The server stores each ID in the canonical lower-case form.
- A single field takes exactly one ID. A multiple field takes 1 to 20 IDs. A JSON `null` clears the key, as for the other types.
- The server refuses an empty array, a non-array, an item that is not a UUID string and a duplicate ID. The refusal is `422 field_value_not_valid` with the key and the label (packet 086).
- A new selection is an ID in the new value that the stored value of that key does not hold. Each new selection must name an existing user with `suspended` false. An unknown or a suspended user gets the same `422 field_value_not_valid`. The answer names no user.
- An ID that the stored value of that key already holds stays valid, also when the user is suspended now (AC-26 rule 6, AT-81).
- The server never truncates. A value with 21 people is refused whole.
- A value with the same people in another order is no change, as for a multi-select.
- Value activity follows packet 086. `before` and `after` hold the user IDs. The log line of a request holds no value.

### Task detail (CF-16, CF-08)

- Each item of `custom_fields` gets `people`. For a person field it lists the stored people in value order. Each entry has `id`, `name` and `active`. `active` is false for a suspended user. For the other types `people` is null.
- A task reader can read the value already. `people` adds the current name and the inactive mark that CF-16 and CF-08 require.

### People search: `GET /api/v1/people` (AC-26 rules 1, 8 and 9)

Query parameters:

- `field_id` (required): a person field.
- `task_id`: an existing task. Or `project_id` with `record_type=task`: a new task in that project.
- `q` (optional): a part of the name, case-insensitive, at most 200 characters. A blank text is no filter.
- `cursor` (optional): the `next_cursor` of the previous page.

Checks, in this order:

1. Exactly one of `task_id` and `project_id`. `record_type` goes with `project_id` only, and `project_id` needs it. Otherwise `422` with the FastAPI `detail` list. A `record_type` other than `task` gets `422 record_type_not_available`.
2. The task: the actor must read it (`404` otherwise). The project: the actor must read it (`404` otherwise).
3. The field: an active person field on tasks. It is an organisation field, or a project custom field of the task's project or of the named project. Otherwise `404`.
4. The authority (`field.people.read`): for a task, the task edit authority (AC-08, AC-17, LIF-03, AC-25 rules 11 and 14). For a new task, an enabled Contributor or administrator and a project that is open for task work (AC-06, LIF-01, LIF-02). Otherwise `404`.

Every failure in steps 2 to 4 gives the same answer as a missing record. A Portfolio viewer always gets `404`.

The answer:

- `items`: at most 20 people, in name and ID order. Each item holds `id`, `name` and `teams` only. `teams` lists the names of the person's teams that are not retired, in name order.
- `next_cursor`: the cursor of the next page, or null.
- Only users with `suspended` false. No email, role, account state, project membership or total.
- The cursor holds the ID of the last person only. Its context names the field and the task or the project. The anchor must be in the same filtered set, so a cursor of another query, field or record gets `400 invalid_cursor`.

### Lock order (DEC-29.4, ARCHITECTURE.md 4.5)

- This packet adds no lock. The enabled-user check reads the `user` rows without a lock, inside the protected write.
- A suspension is an access change. It holds `disclosure_revision` `FOR UPDATE` (packet 036). A value write holds it `FOR SHARE`. Thus a suspension and a value write never overlap, and the check reads the committed state.
- The people search is a read in `actor_snapshot()`. It takes no lock.

### No access, no assignment (AC-26 rules 3 and 4, AT-80)

- A value writes no `task_assignment` row, no project grant, no notification and no live event for the selected person. The task does not appear in that person's My tasks.

### Fixture (FIX-01, N-021)

- `api/tests/person_support.py` adds 21 enabled Contributors with synthetic names, e-mail addresses and memberships. It writes nothing in the small profile of 12 accounts and nothing in the demo data.

## Acceptance criteria

- AC1: A person value is an array of distinct user IDs. A single field takes exactly one. A multiple field takes 20 and refuses 21. Every wrong form is refused whole with `422 field_value_not_valid`, the key and the label. Nothing is truncated.
- AC2: A new selection of a suspended or unknown user is refused with the same answer. A stored person who is suspended later stays stored, can stay in a changed value and shows `active: false` in task detail.
- AC3: A selection grants no access to the task, adds nothing to My tasks, writes no notification and no assignment. The activity holds the user IDs.
- AC4: `GET /api/v1/people` answers only an actor with the edit authority for the named person field on the named task, or the create authority in the named project. Every other request gets the missing-record answer.
- AC5: Each people result holds only `id`, `name` and `teams`, for enabled users only, 20 for each page, with a name search and a cursor that is bound to the field, the record and the query.
- AC6: The person-field fixture holds 21 enabled people who are eligible for the picker. It does not change the small profile or the demo data.
- AC7: The answer `person_values_not_available` is gone. The web purge clears `people` with the values.

## Security considerations

- Authorisation: the people search checks the AC-26 rule 8 authority through the explicit action `field.people.read` (POL-01). Every denial gives the missing-record answer, so the route does not disclose a task, a project or a field.
- Data exposure: a result holds the user ID, the name and the team names only. It never holds an email, a role, an account state or a project membership (CF-16, AC-26 rule 9). No total is returned, so a count discloses nothing.
- The task detail shows a name and an inactive mark only to readers of the task. These readers already read the value.
- Enumeration: a valid user ID can be tested only by an actor who can edit a person field. The refusal does not say whether the user is unknown or suspended.
- No access: a value is not a grant, an assignment or a notification (AC-26 rules 3 and 4).
- Input handling: the IDs are parsed as UUIDs. The name search escapes `%`, `_` and `/`. The text has a length limit.
- Concurrency: a suspension is ordered against a value write through `disclosure_revision` (AC-28).
- Logs: the request log lines hold IDs only. No value goes to a log.
- Secrets: none. No new dependency.

## Edge cases

- A value that keeps a suspended stored person and adds an enabled person: accepted.
- A value that only reorders the stored people: no change, no revision, no activity.
- An upper-case user ID: stored in lower case. A duplicate after that canonical form is refused.
- A user with an empty name: listed, with an empty name. A name search does not match it.
- A user who is suspended between two pages: the next page skips the user. A cursor whose anchor is that user gets `400 invalid_cursor`.
- A retired person field, a field of another project and a text field: `404` from the people search.
- An archived task, a task in a Closed project and a new task in an archived project: `404` from the people search.

## Test guidance

- AC1, AC2, AC3 -> `api/tests/test_person_values_api.py`.
- AC4, AC5 -> `api/tests/test_people_api.py`.
- AC6 -> `api/tests/person_support.py` and a test in `api/tests/test_people_api.py`.
- AC7 -> `api/tests/test_field_values_api.py` and `web/src/FieldPurge.test.tsx`.
- Each test names its AT ID: AT-55, AT-80, AT-81 or AT-122.

## Decision log

- 2026-12-23: The people search requires `field_id` also for a new task. AC-26 rule 8 checks edit authority "for that field". The reason is in `log/094-person-fields-api.md`.
- 2026-12-23: Spec 065 names a project for a new task. A new operational task has no project, so this packet offers no search for it. Follow-up for I3-15.
- 2026-12-23: The page size is fixed at 20, with no `limit` parameter (ARCHITECTURE.md 5.2, P).
