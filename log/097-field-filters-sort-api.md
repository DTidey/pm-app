# Packet 097: board custom field filters and Sort by API (I3-16)

## 2026-12-23: choices inside spec 065, section f

- Unavailable field in a filter: ARCHITECTURE.md 5.3 (P) says that the server ignores a retired or unreadable field in the address and returns the manual order with a notice. The address holds the filter keys too (DEC-29.5). AT-77 asks that the server treats an unreadable key as an unknown field. So the board drops such a filter and names the key in `field_notice`. A 422 for it tells a known field from an unknown key.
- One answer: a retired field, an unknown key, a field of another project and an unreadable field all give the same `field_notice`. The notice holds only the keys of the request, sorted. The tests compare the whole answer for a real key with the answer for an unknown key.
- Refusals for an available field: a text, long text or URL filter and a long text or multi-select sort get the FastAPI 422 validation answer of the parameter. The brief calls this the existing invalid-filter refusal shape. It is the shape of a text filter over 200 characters.
- Unknown option: `422 invalid_reference`, the answer of an unknown team or project. The field is readable, so its options are not secret.
- Person filter: any well-formed user ID is accepted, also an ID that names no user. A stored inactive person stays a valid value. No existence check, so the filter is no user oracle.
- Checkbox `false`: matches stored `false` only. A card with no value is empty, as in the sort (CF-15 keeps "unchecked" and "empty" apart). Item for the approver.
- Ranges: RCF-01 says that a range excludes records with no value while it is active. The board copies the report forms (spec 065 section f).
- Number bounds: the CF-11 limits (within 10^15, at most 6 decimal places). The canonical form is `Decimal.normalize()` in fixed notation, so `5` and `5.000` share one digest.
- Date keys: the ISO text in byte order (`COLLATE "C"`). This needs no cast, so a stored value of the wrong form can never raise a cast error.
- Person sort: the minimum of `lower(name)` in the ICU root collation over the stored people. `NULLIF(name, '')` ignores an unnamed account (dev-seed users have no name before their first sign-in). A suspended person keeps a name, as task detail shows it.
- Limit count: Decision 13 counts distinct keys. A range with both bounds is one filter. Unknown keys count too, so the limit discloses nothing.
- Cursor: it binds the filter and the sort that the board applied, after the field check. A cursor of a field that retires later gets 400 on the next page, and the client reloads. For this, the project board column page checks the binding after the project read. `test_bad_cursor_order_kept` pins 400 before 404 for a bad token, so the page opens the seal first, inside the snapshot. The snapshot check of a suspended user still comes first (401). Only a valid sealed cursor of another context on a project that the actor cannot read now gets 404 instead of 400.
- OpenAPI: `sort` is now a string with a pattern of the standard options and `cf.<key>`, not an enum. `test_at97_1_sort_options_listed` checks the pattern. `sort` is in `QUERY_STRINGS` of `test_storable_text.py`, because the pattern refuses a NUL.
- `field_notice` is a new key on four answers. The pinned key sets in the tests changed. The web types ignore an extra key.
- No new route, so the read snapshot, session binding and viewer exposure inventories do not change. No lock, so no lock order change.
- Packet 096 runs in parallel. The new code is in new files and new functions. `BoardFilter` gets one new attribute at its end. `filter_conditions()` and `filter_digest()` get new lines at their ends. `_assignment_condition()` and `AssignmentMode` are not changed.

## 2026-12-23: query plans checked

Method: a throwaway pytest (not committed) on PostgreSQL 17 in testcontainers. It added 5,000 Research tasks of Platform in To Do, with a single-select, a number, a person and a date value on each, then ran `ANALYZE task`. It ran `EXPLAIN (ANALYZE)` on the first page statement (limit 50) of `_column_cards()` for the owner. The person case added the keyset predicate of page 2.

| Case | Board | Access path | Time |
|---|---|---|---|
| Single-select filter (1 in 7 match) | Project | Index Scan on `ix_task_project_board`, filter on `@>` | 0.3 ms |
| Single-select filter | Team | Seq Scan on `task`, then sort by rank | 3.9 ms |
| Number range and date sort desc | Project | Seq Scan on `task`, sort on the CASE key | 23 ms |
| Number range and date sort desc | Team | Seq Scan on `task`, sort on the CASE key | 8.9 ms |
| Person sort with the keyset of page 2 | Project | Seq Scan on `task`, a correlated `user` subquery for each card, the anchor key read three times | 246 ms |
| Person sort with the keyset of page 2 | Team | Same | 169 ms |

- The planner did not use the GIN index `ix_task_custom_values` in these cases. The board scope (project or team and column) is narrower than one option value. The `@>` conditions can use it when a later plan finds it cheaper.
- Slow path: the person sort. Each card runs one subquery over its people, and the keyset reads the anchor key three times. At 5,000 cards it takes about 0.2 s. FIX-02 measurements decide in I3-20 whether this needs a change (spec 065 section f: no expression index up front).

## 2026-12-23: review round 2

- Person sort cast: the round 1 key cast every array element to `uuid`. A stored element that was not a UUID string made the column read fail with 500. The key now reads the elements with `jsonb_array_elements()`. It casts an element only when it is a JSON string in the user-ID form, inside a CASE. Any other element names nobody. A test confirmed the 500 on the round 1 code before the fix.
- Other casts: the number key casts the text of a JSON number only. The checkbox key casts the text of a JSON boolean only. The single-select key and the option, person and checkbox filters use `array_position` and `@>`, which never cast. The date key had no cast, but it treated any JSON string as a date. It now needs the form `YYYY-MM-DD`, so a stored text such as `hello` is empty.
- Zero bound: `Decimal("-0").normalize()` gives `-0`. `_number()` now returns `0` for every zero, so `-0`, `0` and `0.000` share one digest.
- Cursor order: the team board column page now opens the seal after the entry check and before the field check. A token that does not open now gets 400, not 422, when a field value is refused at the same time. The project board column page already opened the seal first. The order of each page is in spec 097, section "Counts, digest and cursor".
- `SORT_PATTERN` in `router.py` now comes from `KEY_PATTERN`, as the filter parameter names do.
- Tests: the new module `test_board_field_reads_api.py` runs each rule and refusal on the four reads. These are the project board, its column page, the team board and its column page. The project-only refusal tests of round 1 moved there. The four-card setup moved to `board_field_support.py`.

## 2026-12-23: review round 3

- `field_filters.DATE_FORM` and `USER_ID_FORM` repeat the forms of `pm/modules/fields/values.py` as PostgreSQL regular expressions. The new test `test_board_field_forms.py` applies each SQL form with the PostgreSQL `~` operator and compares it with `fullmatch()` of `values.py`. The two agree on every sample, so the patterns stay unchanged. The samples include a trailing newline, full-width digits and upper-case IDs.
- Documentation only otherwise: one banned word in this log, one split list in the test plan and one Follow-up line in the PR draft. No query, sort, filter or API behaviour changed.

## 2026-12-23: rebase on packet 096 (origin/main c9395f6)

- One conflict, in `api/tests/task_support.py`. Packet 096 adds `needs_active_assignee` to `CARD_KEYS`. Packet 097 adds `field_notice` to `BOARD_KEYS`. The resolution keeps both lines.
- `boards/filters.py`, `boards/schemas.py` and `test_cursor_keys.py` merged without a conflict. `AssignmentMode.NEEDS_ACTIVE` and its branch in `_assignment_condition()` stay as packet 096 wrote them. The custom field lines are at the end of `filter_conditions()` and `filter_digest()`.
- New test `test_needs_active_with_custom_fields` runs `assignment=needs_active` with a custom field filter and a custom field sort on the four reads. The conditions combine with AND (KX-03).
- Checks after the rebase: all passed. The only failure was the `eslint-config` Vitest timeout under host load. It passed alone. The PR draft holds the counts.
