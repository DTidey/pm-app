# Test Plan: person-fields-api

**Spec:** `docs/specs/094-person-fields-api.md`

## What changed

- Person field values on tasks: the CF-16 form and limits, and the CF-08 enabled-user check of a new selection.
- `people` in the task detail fields, with the current name and the inactive mark.
- `GET /api/v1/people` with the AC-26 rule 8 authority.
- The dedicated person-field fixture of N-021 in `api/tests/person_support.py`.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-55 | Person: enabled users only, the picker lists enabled users only, a stored person who is suspended later stays and shows as inactive, no truncation | `test_at55_new_selection_needs_enabled_user`, `test_at55_person_value_wrong_form_refused`, `test_at80_enabled_users_only`, `test_at81_suspended_person_stays_inactive` |
| AT-80 | API part: no read access, no notification and no My tasks row for an ungranted selected person. The candidate list holds no suspended user and no hidden project detail | `test_at80_selection_grants_nothing`, `test_at80_enabled_users_only`, `test_at80_denials_answer_missing_record` |
| AT-81 | The value stays stored and shows the user as inactive. A new selection is refused | `test_at81_suspended_person_stays_inactive`, `test_at80_enabled_users_only` |
| AT-122 | API parts: single takes one and refuses two, multiple takes 20 and refuses 21 (N-021 fixture), no duplicate, the picker response holds the user ID, the name and the team names only, with no email. The single to multiple conversion stays for I3-19. The screen part stays for I3-15 | `test_at122_single_field_takes_one_person`, `test_at122_twenty_people_stored_twenty_one_refused`, `test_at122_duplicate_person_refused`, `test_at122_result_holds_id_name_and_teams_only` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_at122_single_field_takes_one_person`, `test_at122_twenty_people_stored_twenty_one_refused`, `test_at122_duplicate_person_refused`, `test_at55_person_value_wrong_form_refused` |
| AC2 | `test_at55_new_selection_needs_enabled_user`, `test_at81_suspended_person_stays_inactive`, `test_reorder_is_no_change`, `test_create_checks_enabled_people` |
| AC3 | `test_at80_selection_grants_nothing` |
| AC4 | `test_ac26_edit_and_create_authority`, `test_at80_denials_answer_missing_record`, `test_query_names_one_record`, `test_record_type_not_available` |
| AC5 | `test_at122_result_holds_id_name_and_teams_only`, `test_at80_enabled_users_only`, `test_pages_of_twenty`, `test_name_search`, `test_cursor_bound_to_field_record_and_query` |
| AC6 | `test_n021_fixture_has_21_eligible_people`, `test_at122_twenty_people_stored_twenty_one_refused` |
| AC7 | `api/tests/test_field_values_api.py` (the packet 086 person test is gone, and `VALUE_KEYS` holds `people`), `web/src/FieldPurge.test.tsx` (`the purge helpers clear values and value entries only`) |

All tests are in `api/tests/test_person_values_api.py` and `api/tests/test_people_api.py`, except where the table names another file.

## Adversarial cases (beyond the spec edge cases)

- A duplicate that differs only in case: refused (`test_at122_duplicate_person_refused`).
- Braces, a URN, an ID without hyphens, a nested list and an object: refused (`test_at55_person_value_wrong_form_refused`).
- A forged cursor with no key, and a cursor whose anchor is suspended after the first page: `400 invalid_cursor` (`test_cursor_bound_to_field_record_and_query`).
- `%` and `_` in the name text match only those characters (`test_name_search`).
- A reorder of a value that holds a suspended person: no change and no entry (`test_reorder_is_no_change`).

## Inventories

- The read snapshot inventory, the cursor worst cases, the route protection and the session binding inventories list the new route and its cursor context.
- The policy action inventory lists `field.people.read`.

## Commands

- `make lint`, `make test`, `make security`, `make changelog-check`.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: a regression run. No browser case is new, because the picker screen comes with I3-15.
