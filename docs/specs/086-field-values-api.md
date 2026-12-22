# Add custom field values on tasks

**Spec file:** `docs/specs/086-field-values-api.md`  
**Spec slug:** field-values-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-22

## Problem statement

- Packet 084 (I3-11) added the field definitions on tasks. A task cannot hold a custom field value yet.
- This packet is the build packet I3-12 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan.
- Goal: values on tasks for eight of the nine types, in the task update and the task create, with checks, activity and the CF-17 removal on a project move.
- Person values come with I3-13. The screens come with I3-14 and I3-15.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-03 | C | `docs/requirements/01-work-management.md` | The value of each type, except person (I3-13) |
| CF-05 | C | `docs/requirements/01-work-management.md` | DEC-52.11: the create accepts optional values. The KX-06 inputs alone still create a task |
| CF-06 | C | `docs/requirements/01-work-management.md` | The task detail returns the active fields, organisation fields first |
| CF-07 | C | `docs/requirements/01-work-management.md` | Value edits need the task edit authority (AC-08, AC-25) |
| CF-09 | C | `docs/requirements/01-work-management.md` | A retired field takes no value. Its stored values stay |
| CF-11 | C | `docs/requirements/01-work-management.md` | The value limits. Values are plain text |
| CF-12 | C | `docs/requirements/01-work-management.md` | Value activity with before and after values. Long text records an edit only |
| CF-14 | C | `docs/requirements/01-work-management.md` | A promotion never shows a value that CF-17 removed |
| CF-17 | C | `docs/requirements/01-work-management.md` | A project move removes the source project's values. The administrator audit keeps them |
| AC-25 | C | `docs/requirements/03-access-control.md` | Rules 4 and 8 (every task reader reads the values), 16 to 18 (one answer, one invalid value rejects all), 22 and 23 (activity) |
| AC-22, ACT-01 | C | `docs/requirements/03-access-control.md`, `01-work-management.md` | Two new activity actions with read-time redaction |
| AC-19, LIF-03 | C | `docs/requirements/03-access-control.md`, `01-work-management.md` | Value edits only while the project is open for task work |
| AC-23, AC-24 | C | `docs/requirements/03-access-control.md` | The task parts that I3-12 owns: values of both tiers on tasks |
| AC-29 | C | `docs/requirements/03-access-control.md` | The client purge of removed values after a move |
| KX-06, DEC-52.11 | C | `docs/requirements/01-work-management.md`, `07-decision-register.md` | Quick creation with the KX-06 inputs stays |
| D-05, CON-01 | C | `docs/requirements/01-work-management.md` | A value edit is a detail edit with `If-Match` |
| AT-37 | P | `docs/requirements/06-delivery-and-acceptance.md` | Field value boundaries with no silent truncation |

## Scope

In scope:

- The value part of the type registry: `api/src/pm/modules/fields/values.py`.
- The value writes and reads on tasks: `api/src/pm/modules/fields/task_values.py`.
- `custom_values` in `PATCH /api/v1/tasks/{task_id}` and in `POST /api/v1/tasks`.
- `custom_fields` in the task detail. `removed_fields` in the project-link options.
- The activity actions `task.custom_values_changed` and `task.custom_values_removed`, with their reader.
- The CF-17 removal, its audit row and the keyword `log_details` of `write_audit()`.
- The client purge of the values after a move (`web/src/fieldPurge.ts`).

Out of scope:

- Person values and the picker (I3-13). Until then the API refuses a person value with `422 person_values_not_available`.
- Administration screens (I3-14). The task page field section and editors (I3-15).
- Board filters and sorts (I3-16, I3-17). The worker and the CF-10 job (I3-18, I3-19).
- Projects and risks/issues as record types (Increment 4). Any migration or new dependency.

## Assumptions

- Migration `0012` of packet 084 holds the columns, the index and the activity actions. This packet adds no migration.
- Select options of packet 084 are never removed without a CF-10 job, so an option ID that a value holds stays in the settings until I3-19.

## Proposed behavior / API

### Value of each type (CF-11, ARCHITECTURE.md 5.2)

| Type | Stored value | Refused |
|---|---|---|
| text | string, 1 to 500 characters | longer, empty, not a string |
| long text | string, 1 to 10,000 characters | longer, empty |
| URL | string, at most 2,000 characters, `http` or `https` with a host name | other schemes, no host name (`https://@`), whitespace or a control character, longer |
| number | JSON number within plus or minus 10^15, at most 6 decimal places | larger, more decimals, a string, a boolean |
| date | exactly `YYYY-MM-DD` with ASCII digits | an invalid day, another ISO form (`2027-W05-1`, `20270105`), a time |
| single-select | one option ID of the field | an unknown ID, an ID of another field |
| multi-select | a list of distinct option IDs of the field, in request order | an empty list, a duplicate |
| checkbox | `true` or `false` | any other value |
| person | refused until I3-13 | every value |

- A JSON `null` clears the key. An absent key means empty.
- An equal value writes nothing. A boolean never equals a number. `1` equals a stored `1.0`. A multi-select with the same options in another order is equal.
- Nothing is truncated or rounded. The answer is `422 field_value_not_valid` with the key and the label.
- Text cannot hold the NUL character or an unpaired surrogate.

### Writes

- `PATCH /api/v1/tasks/{task_id}` accepts `custom_values`, an object of at most 80 keys. Each key has the form `f_` and 6 characters.
- `POST /api/v1/tasks` accepts the same object as an option (DEC-52.11). Without it, the create does not change.
- A key is available when its field is an active task field of the organisation, or of the task's project. Every other key gets `422 field_key_not_available` with the sent key only (AC-25 rules 16 and 17, AT-75).
- The checks of all keys come first, then the checks of all values. One refusal rejects the whole request, also the title or team in the same body (AC-25 rule 18).
- The SQL changes only the named keys: `custom_values || :set - :cleared`.
- A changed value raises `detail_revision` and `change_revision` by 1. It writes `column.changed {detail}` and `task.changed {detail}` with the field name `custom_values`. A value equal to the stored value changes nothing.
- A value change sends no notification (AT-99, CF-08, DEC-21).
- A body with `project_id` and `custom_values` gets `422 link_with_detail_change` after the authority check (AT-123). A reader who cannot edit the task gets the missing-task answer first.

### Activity (CF-12, ACT-01, AC-25 rules 22 and 23)

- `task.custom_values_changed`: one entry for each key scope. The details hold `scope_project_id` (null for organisation fields) and, for each key, the field ID, `before` and `after`. Long text holds `edited: true` and no text.
- `task.custom_values_removed`: the source project and the removed keys. No value.
- The reader does not return an entry of a project scope that differs from the current project of the task.
- The reader also does not return a project scope entry from before the latest project move of the task. Spec 065 asks to hide entries from before the latest removal of each key. The latest move is the same point or later, so the rule hides at least those entries. It also hides an entry whose value was cleared before the move.
- A shown item has the current label. A retired field shows the label without values (DEC-52.10). Select values show the current option label, or "(removed option)".
- The removal entry shows the source project label, redacted when the reader cannot read that project.

### Project move (CF-17)

- `link_values()` removes the keys of the source project's custom fields (any state) that hold a value: `custom_values - :keys`. Organisation values, also promoted ones, stay.
- The same transaction writes the removed values to `admin_audit` (action `task.custom_values_removed`, details `task_id`, `from_project_id`, `to_project_id`, `values`) and the activity entry.
- `write_audit()` gets the keyword `log_details` (default true). False logs the action, the operator, the target and the `_id` details only. The removal and the field definition audit pass false.
- The project-link options get `removed_fields`: the key and label of each field whose value a move removes. The move form names those fields.

### Task detail (CF-06, KX-07)

- `custom_fields` lists every active organisation task field in display order, then every active project custom field of the task's project. Each item holds the field ID, key, tier, label, help text, type, settings, display order and value.
- Every reader of the task reads them (AC-25 rules 4 and 8). A Portfolio viewer reads no task.

### Lock order (DEC-29.4, ARCHITECTURE.md 4.5)

- A value write locks the named `field_definition` rows `FOR SHARE` in ID order after the project rows and before the board columns and the task row.
- A body with `project_id` locks no definition. It always ends in `link_with_detail_change`, so it never locks a definition after the destination columns.
- A move reads the source definitions without a lock. It holds `disclosure_revision` exclusively, and a promotion needs it exclusively too.

### Client purge (AC-29, AC-25 rule 23)

- `web/src/fieldPurge.ts`: one `FieldPurges` for each tab, with the view `task-fields`. The tabs share it over their own channel `pm-purge-fields`, never `SESSION_CHANNEL`.
- `task.changed {scope}` and `view.refetch` purge in every tab. A later `subscribed` (a reconnect) purges in this tab.
- A purge sets every shown value to null and removes the value activity entries at once. Reloads in flight change nothing. A write that started before it shows no task from its answer. Then the page reloads.

## Acceptance criteria

- AC1: The registry stores a value of each of eight types at its limit exactly, and refuses every value over a limit or of a wrong form with the key and label. A person value gets `422 person_values_not_available`.
- AC2: `PATCH` with `custom_values` changes only the named keys, clears a key with null, raises both revisions and checks `If-Match`. Unknown, retired and other-project keys get one answer that names only the sent key. One invalid value rejects the whole body. Value edits need the task edit authority and an open project. No notification.
- AC3: `POST /api/v1/tasks` accepts optional values and still creates a task with the KX-06 inputs alone. The task detail lists the active fields in order with their display data and values.
- AC4: Each value change writes one activity entry for each key scope, with before and after values, an edit only for long text, the current option labels and no values for a retired field.
- AC5: Each value write takes its locks in the order of ARCHITECTURE.md 4.5, with the definitions `FOR SHARE` between steps 2 and 3. The lock inventory lists the new lock site.
- AC6: A project move removes the source project's values and keeps the organisation values. The administrator audit holds the removed values. The activity and the request log lines hold none. The preview names the removed fields.
- AC7: A `PATCH` with `project_id` and `custom_values` gets `422 link_with_detail_change`. After a move from P1 to P2, a promotion of the P1 field and a move back to P1, no ordinary reader sees a pre-move value.
- AC8: The task page clears the values and their activity entries on a move event, in every tab, on a reconnect and for late answers.

## Security considerations

- Authorisation: value writes use the task edit authority (AC-08, AC-25) inside `run_protected_write()` (AC-28). LIF-03 applies through the same check.
- Non-disclosure: a key of another project gets the same answer as an unknown key, with no label (AT-75). The combined move and value body is refused after the authority check, so a denied reader gets the missing-task answer.
- Data exposure: CF-17 removed values go to `admin_audit` only. The audit log line holds IDs only. The field definition audit log no longer holds labels or help texts.
- Activity: entries of another project scope and entries from before the latest move are never returned (AC-25 rule 23).
- Input handling: values are plain JSON with CF-11 limits. URL values accept `http` and `https` only. The web shows values as text, never as HTML.
- Denial of service: at most 80 keys in one body. Each value has a length limit.
- Secrets: none. No new dependency.

## Edge cases

- A value equal to the stored value: no write, no revision, no entry. This includes `1` over `1.0` and the same multi-select options in another order.
- A select option ID of another field: refused.
- A number `1` and `1.0`: both valid. The stored JSON keeps the sent form.
- A move to operational work: the removal applies.
- A move back to the source project: the removed values do not return. Their old entries stay hidden.
- A value cleared before a move: its old entries stay hidden after a move back.
- A retired field: its value stays stored, it leaves the detail, and its entries show the label only.

## Test guidance

- AC1, AC2, AC3, AC4 -> `api/tests/test_field_values_api.py`.
- AC5 -> `api/tests/test_lock_order_values.py` and `api/tests/test_lock_inventory.py`.
- AC6, AC7 -> `api/tests/test_field_values_move.py`.
- AC8 -> `web/src/FieldPurge.test.tsx`.

## Decision log

- 2026-12-22: Rollback floor (spec 065 section i): once a value exists, an image before this packet moves a task without the CF-17 removal. This packet builds nothing for it.
- 2026-12-22: The activity reader hides project scope entries from before the latest move, not only from before the latest removal of each key. The reason is in `log/086-field-values-api.md`.
- 2026-12-22: The number setting `decimal_places` is display data. The value limit is the C limit of 6 decimal places (CF-11).
- 2026-12-22: Spec 065 says that the move preview already states the removal (`TaskProjectLink.tsx`, packet 043). Main does not. This packet adds `removed_fields` and the sentence in the form.
- 2026-12-22 (round 2): the review asked for exact date and URL forms, a boolean-aware equality, no definition lock for a link body and more tests. The spec states each rule above.
