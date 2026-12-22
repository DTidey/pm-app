# Add the field definitions API

**Spec file:** `docs/specs/084-field-definitions-api.md`  
**Spec slug:** field-definitions-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-22

## Problem statement

- Increment 3 adds custom fields on tasks in two tiers: organisation fields and project custom fields (CF-01). Main has no definition table, route or audit read.
- Administrators define organisation fields. The project owner or an administrator defines the custom fields of one project (AC-23, AC-24).
- This packet is the build packet I3-11 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan.
- Goal: the definition storage and the definition routes for both tiers on tasks.
- The routes include the limits, retire, restore, promotion, the card field choice, the audit rows and the audit read route. Values come with I3-12.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-01 | C | `docs/requirements/01-work-management.md` | Two tiers: organisation fields (administrators) and project custom fields (owner or administrator) |
| CF-02 | C | `docs/requirements/01-work-management.md` | A project custom field targets tasks of one project. A check refuses a project custom field on the project record. The API serves `task` only (spec 065 section f) |
| CF-03 | C | `docs/requirements/01-work-management.md` | The nine types and their settings |
| CF-04 | C | `docs/requirements/01-work-management.md` | The definition attributes. A generated, immutable key, unique across both tiers |
| CF-05 | C | `docs/requirements/01-work-management.md` | No task field is "required when created" (DEC-52.11) |
| CF-06 | C | `docs/requirements/01-work-management.md` | "Show on cards" for organisation fields. The card field choice of a project (`project.card_field_keys`) |
| CF-07 | C | `docs/requirements/01-work-management.md` | The definition authority. Value authority comes with I3-12 |
| CF-09 | C | `docs/requirements/01-work-management.md` | Retire and restore. No hard delete. Labels change at any time |
| CF-10 | C | `docs/requirements/01-work-management.md` | Option rename, colour and order keep the option IDs. Removal and conversion wait for I3-19 |
| CF-11 | C | `docs/requirements/01-work-management.md` | 50 organisation fields, 30 project custom fields, 100 options. Retired fields do not count |
| CF-12 | C | `docs/requirements/01-work-management.md` | Every definition change writes an administrator audit row |
| CF-14 | C | `docs/requirements/01-work-management.md` | Promotion keeps the key and the stored values |
| CF-16 | C | `docs/requirements/01-work-management.md` | A person field holds `settings.cardinality` |
| AC-23 | C | `docs/requirements/03-access-control.md` | Rules 1 to 4, 7, 8 and 9 for organisation fields on tasks |
| AC-24 | C | `docs/requirements/03-access-control.md` | Rules 1 to 6, 9 and 10 for project custom fields on tasks |
| AC-25 | C | `docs/requirements/03-access-control.md` | Rule 4: a Portfolio viewer gets no task field definition. Rule 17: one answer for an unknown, retired or other-project key. Rule 20: the disclosure revision bumps |
| AC-28 | C | `docs/requirements/03-access-control.md` | Every definition write checks its authority in its transaction (`run_protected_write()`) |
| LIF-02, LIF-03 | C | `docs/requirements/01-work-management.md` | AC-24 rule 9: no definition change on an archived project. A Closed project allows it |
| ACT-01 | C | `docs/requirements/01-work-management.md` | "Restrict full audit to administrators": the audit read route |
| DEC-52.11 | C | `docs/requirements/07-decision-register.md` | Custom fields on tasks stay optional |
| DEC-52.13 | C | `docs/requirements/07-decision-register.md` | Label 100, help text 500 and option label 100 characters |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-11 of the approved plan. Its "New" statements are P, and this spec makes them exact |
| ARCHITECTURE.md 5.2 | P | `docs/ARCHITECTURE.md` | The storage, the key form, the option IDs and the palette names |

Acceptance tests: AT-54 (tasks), AT-57 (definition parts), AT-59, AT-60 (definition audit), AT-70, AT-71, AT-72 (definitions part) and AT-78 (the revision bump only).

## Scope

In scope:

- Migration `0012` with the content of the `0013` row of spec 065 section i.
- The `pm.modules.fields` module: the type registry for the settings, the definition reads and writes, and the routes.
- The `pm.modules.audit` module: `GET /api/v1/admin/audit`.
- The policy actions `field.read`, `field.manage`, `field.promote` and `audit.read`.
- Tests for every route, rule, refusal, lock order and AT case, and the migration test.

Out of scope / non-goals:

- I3-12 values: `custom_values` in `PATCH`, task detail fields, value activity and CF-17.
- I3-13 person picker. I3-14 to I3-17 screens, filters and sorts. I3-18 worker. I3-19 type conversion and option removal.
- Projects and risks/issues as record types (Increment 4).
- The `column.changed` event of a card field change. Refer to "Decision log".
- Any new dependency. Any change to the requirement documents, the register or spec 065.

## Assumptions

- Spec 065 proposes `0013` for this migration. Revision numbers follow the merge order (the `0005` rule). Main ends at `0011` on base `bcb5feb`, so this packet adds `0012`. David approved the migration inside this packet (PM-263 A).
- The audit read route is part of I3-11 (Build plan row). It also returns the comment hide rows, because they hold `task_id`.

## Proposed behavior / API

### Data (migration `0012`)

- Table `field_definition`: `id`, `key`, `tier`, `record_type`, `project_id`, `label`, `help_text`, `type`, `settings JSONB`, `display_order`, `state`, `revision`, the four flags and the metadata columns.
- Checks:
  - `ck_field_definition_project`: an organisation field has no project. A project custom field has a project and targets `task` or `risk_issue` (CF-02).
  - `ck_field_definition_tier`, `_record_type`, `_type` and `_state`: the allowed values.
  - `ck_field_definition_key`: `^f_[0-9a-hjkmnp-tv-z]{6}$`, the Crockford base-32 alphabet of the examples in ARCHITECTURE.md 5.2.
  - `ck_field_definition_label` (not blank, at most 100), `ck_field_definition_help_text` (at most 500) and `ck_field_definition_settings` (a JSON object).
- `uq_field_definition_key` and `ix_field_definition_set` on (`tier`, `record_type`, `project_id`, `state`, `display_order`).
- `task.custom_values JSONB NOT NULL DEFAULT '{}'` with the GIN index `ix_task_custom_values` (`jsonb_path_ops`).
- `project.card_field_keys text[] NOT NULL DEFAULT '{}'`.
- `ck_activity_action` adds `task.custom_values_changed` and `task.custom_values_removed`. Their writers come with I3-12.
- Grants to the runtime role: `SELECT, INSERT, UPDATE` on `field_definition` and `SELECT` on `admin_audit`.
- The downgrade revokes the audit read, drops the table, the columns and the GIN index, and restores the old action check as `NOT VALID`.

### Settings of each type

| Type | `settings` |
|---|---|
| `single_select`, `multi_select` | `options`: at most 100, each with `id` (`opt_` and 6 characters), `label` (at most 100), `colour` (a palette name) and `order` |
| `number` | `decimal_places` (0 to 6, default 0) and `unit` (at most 20 characters, optional) |
| `person` | `cardinality`: `single` (default) or `multiple` |
| `text`, `long_text`, `date`, `checkbox`, `url` | none |

- The palette names are `grey`, `red`, `orange`, `yellow`, `green`, `teal`, `blue`, `purple` and `pink`. I3-14 maps them to theme tokens. The API refuses free CSS (CSP-01).
- A new option has no ID in the request. The server gives it one.
- An edit keeps every existing option ID. It can add, rename, recolour and reorder options. An edit that leaves out an option gets `422 option_removal_not_allowed`. Removal is a CF-10 job (I3-19).
- An edit cannot change the person cardinality. Single to multiple is a CF-10 conversion (I3-19).

### Routes

| Route | Who | Effect |
|---|---|---|
| `GET /api/v1/fields?record_type=task&project_id=&state=` | Contributors and administrators | Organisation fields, then the project's custom fields, each in display order. `card_field_keys` for a request with a project |
| `POST /api/v1/fields` | AC-23 rule 1, AC-24 rule 1 | Create. No `project_id`: an organisation field |
| `GET /api/v1/fields/{field_id}` | Readers of the field | One definition with its `ETag` |
| `PATCH /api/v1/fields/{field_id}` with `If-Match` | The defining authority | Label, help text, display order, flags, settings |
| `POST /api/v1/fields/{field_id}/retire` and `.../restore` | The defining authority | Only `state` changes |
| `GET /api/v1/fields/{field_id}/promotion` | Administrators | The preview of AC-24 rule 10 |
| `POST /api/v1/fields/{field_id}/promote` with `If-Match` | Administrators | The promotion |
| `PUT /api/v1/projects/{project_id}/card-fields` | The owner or an administrator | The project custom fields on the project board cards, in order |
| `GET /api/v1/admin/audit?task_id=` or `?field_id=` | Administrators | The matching audit rows, newest first, 50 for each page, at most 200 |

- `record_type` other than `task` gets `422 record_type_not_available`, for the list and the create.
- `state=retired` lists retired definitions only to their defining authority (01 section 6.2, P).
- A reorder is a `PATCH` of `display_order`. A new field goes to the end of its set.
- An edit of `settings` changes only the keys that it names. The other stored keys stay. For example, an edit of `unit` keeps `decimal_places`, and `unit: null` clears the unit.
- The `options` list of a select field is one key. Its list replaces the stored list and must keep every existing option.
- CF-09: labels change at any time. The defining authority can edit a retired field, and the field stays retired. Other users cannot read it, so they get `404`.
- The request refuses extra fields. A body that names `key`, `tier`, `type`, `state` or `revision` gets `422` (AT-54).

### Authority

- Organisation fields: only an administrator creates, changes, retires, restores and promotes (AC-23).
- Project custom fields: the enabled owner with the Contributor role, or an administrator (AC-24 rules 1 to 3). Archived project: `403` (AC-24 rule 9). Closed project: allowed.
- Reads: a Contributor or an administrator. A Portfolio viewer gets an empty list and `404` for a field (AC-25 rule 4).
- A project that the actor cannot read gives `404` for its definitions and for each of its fields. A known ID and an unknown ID get the same body (AC-24 rule 6, AT-72).
- A readable field with no change authority gives `403`.
- Promotion: `403` for a non-administrator. `409 field_not_promotable` for an organisation field or a retired field.

### Rules of each write

- CF-05, DEC-52.11: `required_on_create: true` on a task field gets `422 field_settings_not_valid`.
- CF-06: `show_on_cards: true` on a project custom field gets `422 field_settings_not_valid`. The project chooses its card fields.
- CF-11: the create, the restore and the promotion lock the definition set with an advisory lock, then count the active fields. At the limit, `409 field_limit_reached`.
- Key: `f_` and 6 random characters. A key collision rolls back to a savepoint and retries, at most 5 times.
- CON-01: every change raises `revision`. A stale `If-Match` gets `409 revision_conflict` with the current field. A request that changes nothing writes nothing.
- AC-25 rule 20: a `contributors_only` change, a retirement, a restoration and a promotion bump `disclosure_revision` once and write `access.changed` with the `kind` only. These writes take the revision row `FOR UPDATE` from the start.
- CF-12: every change writes one audit row with the field ID, key, tier, record type and project. A change row holds the before and after values of each changed attribute.
- Promotion (CF-14): `tier` becomes `organisation`, `project_id` becomes null, the key and the values stay. The key leaves `card_field_keys`, and `show_on_cards` starts off. The new display order is the end of the organisation set.
- Card fields (CF-06, AC-25 rule 17): each key must be an active project custom field of that project. Otherwise `422 field_key_not_available`, which names only the sent key. A repeated key gets `422 field_settings_not_valid`. A retired field stays in the stored list, so a restore returns it. The list route shows only active keys.

### Lock order (DEC-29.4)

1. `disclosure_revision`, `FOR SHARE`, or `FOR UPDATE` for a write that can bump it.
2. The project row of a project custom field: `FOR SHARE`, or `FOR NO KEY UPDATE` for the promotion and the card fields.
3. The advisory lock of the definition set (create, restore, promotion). The key is a digest of `pm.fields:` and the set.
4. The definition row, `FOR NO KEY UPDATE`.
5. The outbox lock, for a write with an event.

### Errors

| Code | Status | Cause |
|---|---|---|
| `record_type_not_available` | 422 | `record_type` is not `task` |
| `field_settings_not_valid` | 422 | Settings or flags that do not fit the field |
| `option_removal_not_allowed` | 422 | An edit leaves out an existing option |
| `field_key_not_available` | 422 | A card field key that is not an active project custom field of the project |
| `audit_filter_required` | 422 | Not exactly one of `task_id` and `field_id` |
| `field_limit_reached` | 409 | CF-11 |
| `field_not_promotable` | 409 | An organisation field or a retired field |
| `revision_conflict` | 409 | A stale `If-Match` |

## Acceptance criteria

- AC1: Migration `0012` creates `field_definition` with its checks and indexes, `task.custom_values` with its GIN index, `project.card_field_keys` and the two activity actions. The runtime role has exactly `SELECT, INSERT, UPDATE` on `field_definition` and `SELECT, INSERT` on `admin_audit`. The downgrade revokes the audit read and keeps the activity rows of the new actions.
- AC2: An administrator creates organisation fields, and an owner creates project custom fields. Both tiers allow all nine types, with a generated key in the ARCHITECTURE.md 5.2 form. The list returns organisation fields first, then the project's fields. A project custom field appears only with its project. `record_type` other than `task` gets `422 record_type_not_available`. A Portfolio viewer gets no task field.
- AC3: Only an administrator changes an organisation field. Only the enabled owner or an administrator changes a project custom field. An archived project blocks every change, also a promotion. A user who cannot read the project gets the answer of a missing record for its definitions. A known ID and an unknown ID get the same body.
- AC4: An edit with `If-Match` changes the named attributes and keeps the key. An edit of `settings` changes the named keys only. A `display_order` edit reorders the list. The authority can edit a retired field. A stale edit gets `409` with the current field. Options keep their IDs. A removal, a cardinality change and settings that do not fit the type get `422`.
- AC5: A retirement keeps the stored values and hides the field from the active list. Only the defining authority lists retired fields. A restoration returns it. The limits of CF-11 apply to creates and restorations, retired fields do not count, and two concurrent creates at the limit cannot both pass.
- AC6: An administrator promotes an active project custom field after the preview, with the preview revision in `If-Match`. The key and the values stay, the key leaves the card fields and the field counts toward the organisation limit. The owner chooses the card fields with active keys of the project only.
- AC7: A `contributors_only` change, a retirement, a restoration and a promotion bump the disclosure revision once and write `access.changed`. Other changes do not. Every definition change writes an audit row. Only administrators read the audit route, by task or by field, newest first, with a cursor.
- AC8: The definition writes take their locks in the DEC-29.4 order with no upgrade. The lock inventory lists each new lock site.

## Security considerations

- Auth/authz impact:
  - new routes and the policy actions `field.read`, `field.manage`, `field.promote` and `audit.read`
  - every write checks its authority inside its transaction (AC-28)
  - every denial for a project that the actor cannot read gives the missing-record `404`, so no route discloses a hidden project's field (AC-24 rule 6).
- Input handling or injection risk:
  - labels, help texts, option labels and units are plain text through `StorableText`, with the DEC-52.13 limits
  - option colours are palette names only, never CSS (CSP-01)
  - the settings of each type refuse unknown keys
  - the advisory lock key is a digest of server values, never of caller text.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - the runtime role gets `SELECT` on `admin_audit`. Only the administrator audit route reads it.
  - audit rows and their log lines hold definition attributes (label, settings), never values.
  - `access.changed` holds the change kind only.
  - the card field error echoes only the key that the request sent.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - a Portfolio viewer gets an empty list for a readable project, not the definitions (AC-25 rule 4)
  - a retired field is readable only by its defining authority, so a retirement never widens access (AC-25 rule 9).

## Edge cases

- An administrator promotes a field while the owner edits it. The owner's edit locks the project and the row after the promotion and gets `409 revision_conflict` with the organisation field.
- An administrator restores a field when another administrator creates the 50th field. The advisory lock orders them, and one gets `409 field_limit_reached`.
- A retired project custom field stays in `card_field_keys`. The list does not show it. A restore shows it on cards again.
- A request that changes nothing, for example a repeated retirement, writes no audit row and no bump.
- A former owner who is now a Portfolio viewer cannot read the project's task fields, so every change gets `403` or `404`.

## Test guidance

- AC1 -> `api/tests/test_field_migration.py`: every test. `test_runtime_role_privileges` asserts the exact grants.
- AC2 -> `api/tests/test_fields_api.py`: `test_at54_create_organisation_field`, `test_cf03_nine_types`, `test_cf03_settings_refused`, `test_cf05_cf06_flags_refused`, `test_cf02_record_type_not_available`, `test_at54_project_field_only_in_its_project`, `test_ac25_viewer_gets_no_task_fields`.
- AC3 -> `test_at70_organisation_field_denied`, `test_at71_project_field_authority`, `test_at71_former_owner_denied`, `test_at72_hidden_project_definitions`, `test_ac24_rule9_archived_project`, `test_ac24_rule9_archived_project_field_changes`.
- AC4 -> `test_at54_key_is_immutable`, `test_con01_stale_and_missing_if_match`, `test_cf10_option_edits`, `test_cf10_cardinality_and_null_label`, `test_reorder_by_display_order`, `test_cf09_retired_field_edit`, `test_settings_edit_changes_named_keys`.
- AC5 -> `test_at57_retire_and_restore`, `test_at59_organisation_limit`, `test_at59_project_limit`, `test_at59_option_limit`, `test_at59_restore_at_limit`, `test_at59_concurrent_creates_at_limit`, `test_key_collision_retries`.
- AC6 -> `test_cf14_promotion`, `test_cf14_promotion_refusals`, `test_cf14_promotion_at_limit`, `test_cf06_card_fields`, `test_cf06_card_field_keys_not_available`.
- AC7 -> `test_at78_revision_bumps`, `test_at70_at60_administrator_changes_are_audited`, `test_audit_route`, `test_audit_route_task_filter`, `test_cf14_promotion` and `test_cf06_card_fields` (their audit rows).
- AC8 -> `api/tests/test_lock_order_fields.py` and `api/tests/test_lock_inventory.py`.

## Decision log

- 2026-12-22: Migration `0012`, not `0013`. Main ends at `0011`, and the `0005` rule numbers by merge order. The content is the `0013` row of spec 065 section i.
- 2026-12-22: The `column.changed` event of a "show on cards" or card field change (spec 065 section f, New, so P under DEC-52.16) moves to I3-15. The hub fans out `column.changed` only for a task (`task_id` in `api/src/pm/live/fanout.py`), and packet 081 changes `api/src/pm/live/` now. No board shows custom fields before I3-15, so no open board misses a change.
- 2026-12-22: `access.changed` of a field change holds the `kind` only. The access examination reads no other key of it, and AC-25 rule 8 gives the mark no read effect on task fields.
- 2026-12-22: Promotion counts as a definition change of a project custom field, so an archived project blocks it (AC-24 rule 9).
- 2026-12-22: Some values are New, because the documents leave them open. They are the palette names, the unit label limit of 20 characters and display orders from 0 to 1,000,000.
- 2026-12-22 (round 2): An edit of `settings` merges the named keys into the stored settings. The rule "only the named attributes change" then also holds inside `settings`. The `options` list is one key, so it replaces the stored list.
- 2026-12-22 (round 2): The defining authority reads a retired field on an archived project. The authority depends on the person, not on the project state. AC-24 rule 9 blocks only changes.
