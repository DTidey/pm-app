## Summary

- Spec: `docs/specs/094-person-fields-api.md`
- Test plan: `docs/test-plans/094-person-fields-api.md`
- PR draft: `.ai/pr-description/094-person-fields-api.md`
- Build packet I3-13 of spec 065, "Increment 3 design", section f "Person fields and the picker" (DEC-52.16).
- Tasks hold person field values. A value is an array of distinct user IDs: one for a single field, at most 20 for a multiple field. A new selection must name an enabled user.
- A stored person who is suspended later stays stored. Task detail shows that person as inactive.
- `GET /api/v1/people` lists 20 enabled people for each page, with the user ID, the name and the team names only. Only an actor who can edit the named person field on the named record can call it.
- No migration, no new lock and no new dependency.

## Changes

- `api/src/pm/modules/fields/values.py`: the person normaliser (CF-16 form, at most 20, one for a single field, no duplicate, canonical IDs).
- `api/src/pm/modules/fields/task_values.py`: `check_people()`, the enabled-user check of a new selection, and `people` in the task detail fields.
- `api/src/pm/modules/fields/people.py` (new), `router.py` and `schemas.py`: `GET /api/v1/people`, with `PersonCandidate` and `PeoplePage`.
- `api/src/pm/policy/actions.py`: the action `field.people.read` with `PickerRecord` (AC-26 rule 8).
- `api/src/pm/modules/tasks/`: `PersonRef` and `FieldValue.people`. The update and the create call `check_people()`.
- `api/src/pm/common/problems.py`: `person_values_not_available` is gone. `PEOPLE_REQUEST_RESPONSE` documents the 422 answers of the route.
- `web/src/taskApi.ts` and `web/src/fieldPurge.ts`: the `people` type, and the purge clears it with the value.

## Tests

- `api/tests/test_person_values_api.py` (new): AT-55 (person), AT-80, AT-81 and AT-122 value cases, wrong forms, the reorder and the create.
- `api/tests/test_people_api.py` (new): the result shape, enabled users only, pages, the name search, the cursor binding, the authority and its denials, the query shape and the N-021 fixture.
- `api/tests/person_support.py` (new): the dedicated person-field fixture with 21 enabled people (FIX-01, N-021).
- `api/tests/test_field_values_api.py` and `value_support.py`: the packet 086 person test is gone, and the field keys hold `people`.
- `web/src/FieldPurge.test.tsx`: the purge clears `people`.
- Updated inventories for the new route, its cursor context and the new policy action.

## Acceptance criteria

- [x] AC1: A person value is an array of distinct user IDs. A single field takes exactly one. A multiple field takes 20 and refuses 21. Every wrong form is refused whole with `422 field_value_not_valid`, the key and the label. Nothing is truncated.
- [x] AC2: A new selection of a suspended or unknown user is refused with the same answer. A stored person who is suspended later stays stored, can stay in a changed value and shows `active: false` in task detail.
- [x] AC3: A selection grants no access to the task, adds nothing to My tasks, writes no notification and no assignment. The activity holds the user IDs.
- [x] AC4: `GET /api/v1/people` answers only an actor with the edit authority for the named person field on the named task, or the create authority in the named project. Every other request gets the missing-record answer.
- [x] AC5: Each people result holds only `id`, `name` and `teams`, for enabled users only, 20 for each page, with a name search and a cursor that is bound to the field, the record and the query.
- [x] AC6: The person-field fixture holds 21 enabled people who are eligible for the picker. It does not change the small profile or the demo data.
- [x] AC7: The answer `person_values_not_available` is gone. The web purge clears `people` with the values.

## Security review

- The people search checks the AC-26 rule 8 authority through an explicit policy action. Every denial gets the missing-record answer.
- A result holds the user ID, the name and the team names only. No email, role, account state, project membership or total.
- A value grants no access and makes no assignment or notification.
- A suspension and a value write are ordered through `disclosure_revision` (AC-28), so the enabled-user check needs no lock.
- No secret and no new dependency.

## Items for the approver

- The picker lists every enabled user, of every role, also Portfolio viewers. CF-08 and AC-26 rule 1 name no role. A value grants nothing, so a viewer in a value reads nothing.
- "Inactive" means suspended. The application has no other account state.
- The people search needs `field_id` also for a new task, so the server can check that the field belongs to the project.
- No total in the people page (AC-26 rule 2).
- Team names come from teams that are not retired.

## Not in this PR (Follow-ups)

- I3-15: the picker screen, the person editors and the inactive display on screen.
- I3-15: a people search for a new operational task. Spec 065 names a project only. A `team_id` form needs a spec 065 change.
- I3-15: names instead of user IDs in the value activity entries.
- I3-16: person filters and the person sort.
- I3-19: the single to multiple conversion (AT-122, last part).
- Packet 086 documents name the removed test `test_person_values_not_available`. A docs packet can update them.

## Checks

The checks ran on the branch only. The branch does not merge `origin/main`.

- `make lint`: passed.
- `make test`, pytest: 4935 passed and 5 failed in the full run. The 5 failures were the route and cursor inventories that did not list the new route yet. After the fix, those 6 inventory files pass (245 tests).
- `make test`, Vitest: 1332 passed, 4 expected fail and 1 failed in the full run. The failure was the `eslint-config` timeout under host load. It failed again alone under load, then passed alone (6 of 6). The web build and the no-eval check passed.
- `make security`: passed.
- `make changelog-check`: passed.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 116 passed, 11 skipped and 1 failed. The failure was the "Add assignee" status message in `walk-through.spec.ts:96`. The API answered `201` for every assignee add in that run. This packet changes no screen and no assignee code. A rerun of the `walk-through` project alone passed (6 passed).
