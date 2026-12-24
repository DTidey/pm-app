# Add custom field filters and sorts to the board API

**Spec file:** `docs/specs/097-field-filters-sort-api.md`  
**Spec slug:** field-filters-sort-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-23

## Problem statement

- Packets 084, 086 and 094 store custom field definitions and values on tasks. The boards cannot filter or sort by these values yet.
- This packet is the build packet I3-16 of `docs/specs/065-increment-3-design.md`, section f, "Board filter and Sort by". DEC-52.16 approves that design and its build plan.
- Goal: both board kinds accept custom field filters and a custom field sort in the API. The screens come in I3-17.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-13 | C | `docs/requirements/01-work-management.md` | Filters for single-select, multi-select, person, checkbox, date range and number range. Project boards also offer the project's fields. Search does not search custom field values |
| CF-15 | C | `docs/requirements/01-work-management.md` | The sort keys of text, URL, number, date, checkbox, single-select and person. Long text and multi-select are refused |
| DEC-27 | C | `docs/requirements/07-decision-register.md` | The person sort uses the alphabetically first display name. Fields that are not on cards are offered |
| KX-01 | C | `docs/requirements/01-work-management.md` | Filtered column counts come before pagination |
| KX-03 | C | `docs/requirements/01-work-management.md` | Options combine with OR. Different fields combine with AND |
| KX-04 | C | `docs/requirements/01-work-management.md` | The cursor binds the custom field filters and sort |
| KX-11 | C | `docs/requirements/01-work-management.md` | A team board offers organisation task fields only. A project board also offers its project fields |
| DEC-29.5, AC-29 rule 10 | C | `docs/requirements/03-access-control.md` | The parameters hold keys, option IDs, user IDs, `true` or `false` and range bounds only |
| AC-25 | C | `docs/requirements/03-access-control.md` | An unreadable field and an unknown key get one answer (AT-72, AT-77) |
| ARCHITECTURE.md 5.3 | P | `docs/ARCHITECTURE.md` | Empty values last in both directions, ties on `id`, a keyset with an explicit empty group, the manual order with a notice for a retired or unreadable field |
| Decision 13 | P | `docs/specs/065-increment-3-design.md` | At most 10 custom field filters for each request |
| AT-57, AT-61, AT-72, AT-97, AT-99, AT-123 | C | `docs/requirements/06-delivery-and-acceptance.md`, `docs/requirements/03-access-control.md` | The board filter and Sort by parts named in the test plan |

## Scope

In scope:

- The query parameters `cf.<key>`, `cf.<key>.from`, `cf.<key>.to` and `sort=cf.<key>` on `GET /api/v1/projects/{project_id}/board`, its column page, `GET /api/v1/teams/{team_id}/board` and its column page.
- The field check, the filter conditions, the sort keys, the digest and the cursor in `api/src/pm/modules/boards/`.
- The new response field `field_notice` on the four board answers.
- The 422 refusal of `cf.` parameters on `GET /api/v1/my-tasks` and `GET /api/v1/search`.

Out of scope:

- The filter and sort controls and the address rules on screen (I3-17). The page memory for ranges (I3-17).
- Report filters and CSV (Increments 5 and 6). Flags in AT-99 (Increment 5).
- Any migration or index. Any new dependency. Any change to the requirements, the register, ARCHITECTURE.md or spec 065.

## Assumptions

- A checkbox filter matches the stored value only. `false` does not match a card with no value. CF-15 also keeps "unchecked" and "empty" apart in the sort.
- A person filter accepts any well-formed user ID. A stored inactive person stays a valid value. An ID that names no user matches nothing.
- A selected option that the field does not have is an unknown reference, as an unknown team is.

## Design

### Parameters (spec 065 section f, Decision 13)

- `cf.<key>` repeats for each value: option IDs, user IDs, or `true` and `false`. At most 100 values for each key.
- `cf.<key>.from` and `cf.<key>.to` hold one inclusive bound each, a date `YYYY-MM-DD` or a number. One bound is an open range.
- `sort=cf.<key>` sorts by the field, with `dir=asc` or `dir=desc`.
- At most 10 distinct keys in the filters. An 11th key gets 422. The server never drops a filter.
- A malformed name, a key that does not have the key form, values and a range on one key, and a repeated bound get 422.

### Field check (KX-11, CF-06, AC-25, ARCHITECTURE.md 5.3)

- The board reads the active task field definitions of the request keys in the actor's snapshot.
- A team board accepts organisation fields. A project board also accepts the fields of its project. A field that is not on cards counts (DEC-27).
- The board ignores a key that is retired, unknown, of another project or not readable. A sort by such a key falls back to the manual order.
- The answer then holds `field_notice` with the ignored keys and `sort_reset`. The keys are the request keys, so the notice discloses nothing new. Otherwise `field_notice` is null.
- For an available field:
  - text, long text and URL filters get the 422 validation answer (CF-13, AT-61)
  - long text and multi-select sorts get the 422 validation answer (CF-15)
  - a value of the wrong form gets the 422 validation answer
  - an option that the field does not have gets `422 invalid_reference`.

### Filter conditions (CF-13, KX-03, RCF-01 forms)

- Single-select: the value is one of the selected options. Multi-select and person: the value holds any selected value. Checkbox: the stored `true` or `false`.
- These conditions use `@>` on `task.custom_values`, which the GIN index `ix_task_custom_values` can serve.
- Date: the ISO text in byte order. Number: the value as `numeric`. A range excludes the cards with no value.
- A stored value of the wrong JSON type or form is empty, never a cast error. A date must have the form `YYYY-MM-DD`.
- A person sort casts only an element that is a JSON string in the user-ID form. Any other element names nobody.

### Sort keys (CF-15, DEC-27, ARCHITECTURE.md 5.3)

- Text and URL: lower case in the ICU root collation, as the title sort.
- Number, date and checkbox: the typed value. `false` comes before `true`.
- Single-select: the position of the option in the current option order.
- Person: the lower-case first current display name among the stored people. A suspended person keeps a name. A blank name is no name.
- Empty values come last in both directions. Ties break on `id`.
- The keyset predicate of a custom field sort has an explicit empty group:
  - an anchor with a value: a later value, the same value with a later `id`, or any empty value
  - an anchor without a value: an empty value with a later `id`.

### Counts, digest and cursor (KX-01, KX-04)

- The checked filters narrow the counts and the cards before the limit.
- `filter_digest()` adds the key `cf` only when a custom field filter is present. A filter without one keeps the digest of packets 024 and 075.
- The canonical form holds each key with its sorted, unique values or its normalised bounds. Equivalent forms, for example `5` and `5.000`, share one digest.
- The cursor binds the filter and the sort that the board applied after the field check. The sort is `cf.<key>` for a custom field sort.
- A project board column page checks the cursor binding after the project read, because the applied sort and filter need the field check. A token that does not open still gets 400 before 404.
- Both column pages use one order for a token that does not open. It gets 400 before any custom field refusal (422 or `invalid_reference`).
  - Project board column page: 401 for a suspended user, then 400 for a token that does not open, then 404 or 403, then the field checks, then 400 for another context.
  - Team board column page: 401, then 404, then 400 for a token that does not open, then the field checks, then 400 for another context.
- In OpenAPI, `sort` is a string with a pattern of the standard options and `cf.<key>`.

### My tasks and search (AT-97, CF-13, FND-01)

- Both routes refuse any `cf.` parameter and `sort=cf.<key>` with the 422 validation answer.
- `GET /api/v1/search` results do not change. Search does not search custom field values.

### Lock order and inventories

- No new lock path. The reads run in `actor_snapshot()` (packet 039).
- No new route, so the route inventories do not change.

## Acceptance criteria

- AC1: Both board kinds filter by single-select, multi-select, person and checkbox values with OR within a field, and by inclusive date and number ranges that exclude empty values. Text, long text and URL filters, malformed values and wrong forms get 422. An unknown option gets `422 invalid_reference`. A suspended person stays a valid value.
- AC2: Filtered column counts come before pagination. `filter_digest()` covers the custom field filters, so a cursor of another filter gets `400 invalid_cursor`. A filter without custom fields keeps its digest.
- AC3: A request with 10 custom field filters passes. A request with 11 gets 422.
- AC4: A team board accepts organisation task fields only. A project board also accepts its project fields. A retired, unknown, other-project or unreadable field is ignored with `field_notice`, and the answer is the same as for an unknown key.
- AC5: My tasks and search refuse `cf.` parameters and `sort=cf.<key>` with 422. Search does not find text that exists only in a custom field value.
- AC6: Sort by text, URL, number, date, checkbox, single-select and person follows CF-15 and DEC-27 in both directions. Empty values come last. Ties break on `id`. Paging with Load more gives every card once. Long text and multi-select sorts get 422.
- AC7: A sort by a retired or unavailable field falls back to the manual order with `sort_reset` true. The cursor binds the custom field sort, so another field, direction or sort gets `400 invalid_cursor`.
- AC8: A Portfolio viewer gets 403 on a visible project board and 404 on a team board, also with custom field parameters. On a team board, the 404 comes before any parameter check.

## Security considerations

- Authorisation: every condition narrows `visible_tasks()` (POL-01). The field check uses `field.read` and the board scope. A filter never widens the cards.
- Data exposure: an unreadable field and an unknown key give the same answer (AC-25, AT-72, AT-77). The notice repeats only the request keys. No label, help text or option of an unavailable field is in an answer.
- Enumeration: the person filter does not check whether a user ID names a user, so it is no user oracle. The option check runs only for a readable field, whose options the actor can read.
- Input handling: every value is checked before it reaches SQL. All values are bound parameters. Number bounds use the CF-11 limits. The value lists are bounded.
- Resource use: at most 10 filters with 100 values each. The digest has a fixed length, so the cursor length stays bounded.
- Address content: the parameters hold keys, IDs and bounds only (DEC-29.5, AC-29 rule 10). The screen keeps ranges in page memory (I3-17).
- Secrets and logs: no change. No new dependency.

## Edge cases

- A filter and a sort by the same unavailable key: one key in the notice, `sort_reset` true.
- `dir=desc` with an unavailable sort field: the manual order, which is ascending only.
- A stored value of another JSON type or form, for example after a type change: empty for the filter and the sort, never a 500.
- A person value with an element that is not a user ID string: the element names nobody, never a 500.
- A person value with only unnamed people: empty for the sort.
- A number bound of `-0`, `0`, `0.000`, `1e3` or `5.000`: accepted within the limits, with one canonical form. `-0`, `0` and `0.000` share one digest.
- The anchor card of a cursor that left the column: the fingerprint check gives 409, as before.

## Test guidance

- AC1 to AC5 and AC8 -> `api/tests/test_board_field_filters_api.py`.
- AC6 and AC7 -> `api/tests/test_board_field_sort_api.py`.
- Each rule and refusal on the four reads, the cursor order and the edge cases -> `api/tests/test_board_field_reads_api.py`. The four reads are the project board, its column page, the team board and its column page.
- The sealed cursor size with a custom field sort and the largest filter -> `api/tests/test_cursor_keys.py`.
- Each test names its AT ID: AT-57, AT-61, AT-72, AT-97, AT-99 or AT-123.

## Decision log

- 2026-12-23: An unavailable field in a filter is ignored with the notice, as ARCHITECTURE.md 5.3 says for the sort. AT-77 asks for the answer of an unknown field. The reason is in `log/097-field-filters-sort-api.md`.
- 2026-12-23: A checkbox `false` filter matches stored `false` only. This is an item for the approver.
- 2026-12-23: No expression index (spec 065 section f). The query plans and the slow person sort path are in the log.
