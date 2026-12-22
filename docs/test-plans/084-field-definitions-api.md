# Test Plan: field-definitions-api

Path: `docs/test-plans/084-field-definitions-api.md`

## What changed

- `api/src/pm/db/migrations/versions/0012_field_definition.py` (new): `field_definition`, `task.custom_values`, `project.card_field_keys`, the two activity actions and the grants.
- `api/src/pm/modules/fields/` (new): the enums, the table, the type registry, the schemas, the reads, the writes and the routes.
- `api/src/pm/modules/audit/` (new): the administrator audit read route.
- `api/src/pm/policy/actions.py`: the actions `field.read`, `field.manage`, `field.promote` and `audit.read`.
- `api/src/pm/common/problems.py`: the new problem bodies.
- `api/src/pm/modules/tasks/models.py`, `projects/models.py`, `activity/enums.py` and `activity/models.py`: the new columns and actions. `pm/db/tables.py` and `pm/main.py`: the registration.
- `README.md`: the runtime grants by hand.
- Inventory tests: write, read snapshot, session binding, viewer route walk, cursor contexts, lock sites, migration metadata, Alembic head and the `admin_audit` grants.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-54 | Tasks: an organisation field and a project custom field on tasks. A project custom field only on its project. A generated key that does not change. A project custom field on the project record is refused | API, database | `test_at54_create_organisation_field`, `test_at54_project_field_only_in_its_project`, `test_at54_key_is_immutable`, `test_cf02_record_type_not_available`, `test_field_migration.py::test_checks` |
| AT-57 | Definition parts: retire hides the field from the active list and keeps the values. No hard delete. Restore by the owner and by an administrator | API | `test_at57_retire_and_restore`, `test_at71_project_field_authority` |
| AT-59 | The 51st organisation field, the 31st project custom field and the 101st option are refused. Retired fields do not count. A restore at the limit is refused | API | `test_at59_organisation_limit`, `test_at59_project_limit`, `test_at59_option_limit`, `test_at59_restore_at_limit`, `test_at59_concurrent_creates_at_limit` |
| AT-60 | Definition audit: create, change, retire, restore and promote each write an audit row with its details. A card field change writes one row, and a request with no change writes none | API | `test_at70_at60_administrator_changes_are_audited` (create, change, retire, restore), `test_cf14_promotion` (`field.promoted`), `test_cf06_card_fields` (`project.card_fields_changed`), `test_audit_route` |
| AT-70 | A Contributor, an owner and a viewer are denied every organisation field change. The administrator succeeds with audit rows | API | `test_at70_organisation_field_denied` (3 users), `test_at70_at60_administrator_changes_are_audited` |
| AT-71 | The owner and an administrator change project custom fields. A non-owner Contributor, a former owner now a viewer and a suspended owner are denied | API | `test_at71_project_field_authority`, `test_at71_former_owner_denied` (2 cases) |
| AT-72 | Definitions part: an ungranted Contributor gets the same `404` for a known and an unknown field and project, with no label, help text or option | API | `test_at72_hidden_project_definitions` |
| AT-78 | The revision bump only: `contributors_only` set and cleared, retire, restore and promotion | API | `test_at78_revision_bumps` |

AT-61 (promotion part, with I3-14): `test_cf14_promotion` checks the preview statement and that the values stay.

## Acceptance criteria coverage

- AC1: `api/tests/test_field_migration.py`: `test_defaults`, `test_checks` (13 cases), `test_key_unique_across_tiers`, `test_label_and_help_text_at_limit`, `test_new_columns`, `test_indexes`, `test_activity_actions`, `test_runtime_role_privileges`, `test_runtime_role_limits`, `test_single_head`, `test_upgrade_and_downgrade`. Also `test_admin_migration.py` and `test_database.py` (head `0012`).
- AC2: `api/tests/test_fields_api.py`: `test_at54_create_organisation_field`, `test_cf03_nine_types` (9 types), `test_cf03_settings_refused` (5 cases), `test_cf05_cf06_flags_refused`, `test_cf02_record_type_not_available` (2 record types), `test_at54_project_field_only_in_its_project`, `test_ac25_viewer_gets_no_task_fields`.
- AC3: `test_at70_organisation_field_denied`, `test_at71_project_field_authority`, `test_at71_former_owner_denied`, `test_at72_hidden_project_definitions`, `test_ac24_rule9_archived_project`, `test_ac24_rule9_archived_project_field_changes`.
- AC4: `test_at54_key_is_immutable`, `test_con01_stale_and_missing_if_match`, `test_cf10_option_edits`, `test_cf10_cardinality_and_null_label`, `test_reorder_by_display_order`, `test_cf09_retired_field_edit`, `test_settings_edit_changes_named_keys`.
- AC5: `test_at57_retire_and_restore`, `test_at59_organisation_limit`, `test_at59_project_limit`, `test_at59_option_limit`, `test_at59_restore_at_limit`, `test_at59_concurrent_creates_at_limit`, `test_key_collision_retries`.
- AC6: `test_cf14_promotion`, `test_cf14_promotion_refusals`, `test_cf14_promotion_at_limit`, `test_cf06_card_fields`, `test_cf06_card_field_keys_not_available`.
- AC7: `test_at78_revision_bumps` (a create bumps nothing), `test_at70_at60_administrator_changes_are_audited`, `test_audit_route`, `test_audit_route_task_filter`.
- AC8: `api/tests/test_lock_order_fields.py`: `test_field_create_organisation`, `test_field_create_project`, `test_field_edit`, `test_field_retire_and_restore`, `test_field_promote`, `test_field_card_fields`. `api/tests/test_lock_inventory.py`: the two new sites.

## Adversarial cases (beyond the spec edge cases)

- Two concurrent creates at 49 active organisation fields: exactly one passes (`test_at59_concurrent_creates_at_limit`).
- A forced key collision: the create retries with a new key (`test_key_collision_retries`).
- A forged option ID, a free CSS colour and a body that names the key, the tier or the type are refused (`test_cf10_option_edits`, `test_cf03_settings_refused`, `test_at54_key_is_immutable`).
- A card field key of another project, of a retired field and of an organisation field get the same answer as an unknown key (`test_cf06_card_field_keys_not_available`).
- An audit cursor of one field used for another field gets `400` (`test_audit_route`).
- The runtime role reads the audit but cannot change or delete an audit row or a definition (`test_runtime_role_limits`).

## Commands

```bash
uv run pytest api/tests/test_fields_api.py api/tests/test_field_migration.py api/tests/test_lock_order_fields.py -q
make lint
make test
make security
make changelog-check
```
