## Summary

- Spec: `docs/specs/084-field-definitions-api.md`
- Test plan: `docs/test-plans/084-field-definitions-api.md`
- PR draft: `.ai/pr-description/084-field-definitions-api.md`
- Build packet I3-11 of spec 065, "Increment 3 design" (DEC-52.16).
- It adds field definitions for both tiers on tasks, with limits, retire, restore, promotion and card fields. It also adds audit rows and the administrator audit read route.
- Administrators define organisation fields. The project owner or an administrator defines project custom fields (CF-01, AC-23, AC-24).
- Migration `0012`, with the content of the `0013` row of spec 065 section i. No new dependency. No value is written yet (I3-12).

## Changes

- Migration `0012`: `field_definition` with its checks, `uq_field_definition_key` and `ix_field_definition_set`. `task.custom_values` with the GIN index `ix_task_custom_values`. `project.card_field_keys`. The actions `task.custom_values_changed` and `task.custom_values_removed`. Grants: `SELECT, INSERT, UPDATE` on `field_definition`, `SELECT` on `admin_audit`.
- `api/src/pm/modules/fields/` (new):
  - `GET` and `POST /api/v1/fields`, `GET` and `PATCH /api/v1/fields/{field_id}`
  - `POST /api/v1/fields/{field_id}/retire`, `.../restore` and `.../promote`, `GET /api/v1/fields/{field_id}/promotion`
  - `PUT /api/v1/projects/{project_id}/card-fields`
  - the type registry for the settings of the nine types and the key generation with retry
  - the CF-11 limits under an advisory lock of the definition set.
- `api/src/pm/modules/audit/` (new): `GET /api/v1/admin/audit?task_id=` or `?field_id=`, administrators only, newest first, with a cursor.
- `api/src/pm/policy/actions.py`: `field.read`, `field.manage`, `field.promote` and `audit.read`.
- `api/src/pm/common/problems.py`: `record_type_not_available`, `field_settings_not_valid`, `option_removal_not_allowed`, `field_key_not_available`, `field_limit_reached`, `field_not_promotable` and `audit_filter_required`.
- A `contributors_only` change, a retirement, a restoration and a promotion bump `disclosure_revision` and write `access.changed` (AC-25 rule 20). Every definition change writes an audit row (CF-12).

## Tests

- `api/tests/test_fields_api.py` (new, 52 cases): every route, rule and refusal, and the adversarial cases of the test plan.
- It covers AT-54, AT-57, AT-59, AT-60, AT-70, AT-71, AT-72 and AT-78.
- `api/tests/test_field_migration.py` (new, 23 cases): checks, indexes, columns, exact grants, runtime limits, single head, upgrade and downgrade.
- `api/tests/test_lock_order_fields.py` (new, 6 tests): the DEC-29.4 order of each write.
- `README.md`: the runtime grants of `field_definition` and `admin_audit`.
- Updated inventories: write, read snapshot, session binding, viewer route walk, cursor contexts, lock sites, migration metadata, Alembic head (`0012`) and the `admin_audit` grants of `test_admin_migration.py`.

## Acceptance criteria

- [x] AC1: Migration `0012` with the exact runtime grants. The downgrade revokes the audit read and keeps the activity rows of the new actions.
- [x] AC2: Both tiers on tasks, all nine types, a generated key, the list order, `record_type_not_available` and no task field for a Portfolio viewer.
- [x] AC3: The authority of AC-23 and AC-24, the archived project block and one `404` answer for a hidden project.
- [x] AC4: Edits with `If-Match`, the immutable key, option IDs kept and the refused removal, cardinality change and settings.
- [x] AC5: Retire keeps the values, restore returns the field, the CF-11 limits, and one winner for concurrent creates at the limit.
- [x] AC6: Promotion after the preview with its revision, and the card field choice with active project keys only.
- [x] AC7: The disclosure revision bumps of AC-25 rule 20, an audit row for every change and the administrator audit route.
- [x] AC8: The DEC-29.4 lock order of each write, and the lock inventory.

## Items for the approver

- Migration `0012`. Spec 065 lists it as `0013`. Main ends at `0011`, so the merge order rule gives `0012`. It is not applied to any shared database: not to `pm_app_dev` and not to `pm_app_demo`. Only the test databases of the suite ran it.
- The migration grants `SELECT` on `admin_audit` to the runtime role (spec 065 section d). Only the administrator audit route reads it.
- The `column.changed` event of a card field change moves to I3-15. The hub needs a `task_id` for that event, and packet 081 changes the live code now. No board shows custom fields before I3-15.
- New values that the documents leave open:
  - the option palette names `grey`, `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple` and `pink`
  - the unit label limit of 20 characters
  - display orders from 0 to 1,000,000.
- A promotion on an archived project is refused (AC-24 rule 9). A retired field cannot be promoted.
- Round 2, settings edit: I chose to merge the named keys, not to replace the whole object. An edit of `unit` keeps `decimal_places`, and `unit: null` clears the unit. The `options` list stays one key, because an omitted option is a removal (CF-10).
- Round 2, retired field: the defining authority can edit a retired field (CF-09). The field stays retired. It also reads a retired field on an archived project, but cannot change it.

## Not in this PR (Follow-ups)

- I3-12: values in `PATCH`, task detail fields, value activity with the two new actions, CF-17 and the `log_details` keyword of `write_audit()`.
- I3-14: the administration screens, with the palette names mapped to theme tokens.
- I3-15: the `column.changed` event of a "show on cards" or card field change, and the card display.
- I3-19: type conversion and option removal with a mapping.
- I3-15 scope: Hermes asks David to add the deferred `column.changed` event of a card field change to I3-15.
- An expression index for the audit filters `details->>'field_id'` and `details->>'task_id'` on `admin_audit`. Migration `0012` matches the spec row, so I3-12 or I3-20 adds it.
- `write_audit()` logs all details to the `pm.audit` logger, so project field labels and help texts reach the off-host log. I3-12 adds the `log_details` keyword, and then the definition audit logs IDs and the change kind only.
- ARCHITECTURE.md 4.5: the advisory lock of the definition set in the lock order. ARCHITECTURE.md 5.2: the key alphabet, the palette names and the `card_field_keys` type. A docs packet records them.

## Checks

The checks ran on the branch only. The branch does not merge `origin/main`.

- `make lint`: passed.
- `make test` (full, on the round 2 commit): pytest 4670 passed. Vitest 1224 passed and 4 expected fail, in 55 files. The web build and the no-eval check passed.
- `make security`: passed.
- `make changelog-check`: passed.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 107 passed and 4 failed. All 4 failures are in the AT-108 project.
- The AT-108 project alone (`run_e2e.py -- --project at108`): 47 passed and the same 4 failed. They fail alone too, so host load is not the cause:
  - `at108-account-switch.spec.ts:54`: "frames with data of A after the switch"
  - `at108-first-frame.spec.ts:139`: "AT-108.1, AT-108.35: the Cache Storage at the first render (sign-out)"
  - `at108-first-frame.spec.ts:210`: "AT-108.37: the Cache Storage at the first render (switch)"
  - `at108-two-tabs.spec.ts:46`: "frames with signed-in content or data of A after the sign-out"
- This packet changes no web code. The failures are in the sign-out, account switch and Cache Storage paths of the web client. I did not change web code for them.

Generated with [Claude Code](https://claude.com/claude-code)
