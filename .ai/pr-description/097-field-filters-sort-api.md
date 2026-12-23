## Summary

- Spec: `docs/specs/097-field-filters-sort-api.md`
- Test plan: `docs/test-plans/097-field-filters-sort-api.md`
- PR draft: `.ai/pr-description/097-field-filters-sort-api.md`
- Build packet I3-16 of spec 065, "Increment 3 design", section f "Board filter and Sort by" (DEC-52.16).
- Both board kinds filter by custom fields: `cf.<key>` for option, person and checkbox values, and `cf.<key>.from` and `cf.<key>.to` for inclusive date and number ranges.
- Both board kinds sort by a custom field: `sort=cf.<key>`, with empty values last in both directions and ties on `id`.
- A retired, unknown, other-project or unreadable field is ignored. The answer holds `field_notice`, and a sort falls back to the manual order.
- My tasks and search refuse custom field parameters with 422.
- No migration, no index, no lock, no new route and no new dependency.

## Changes

- `api/src/pm/modules/boards/field_query.py` (new): the request form of the `cf.` parameters and of `sort=cf.<key>`, with the limit of 10 filters (Decision 13).
- `api/src/pm/modules/boards/field_resolve.py` (new): the field check in the actor's snapshot, the value checks and the notice.
- `api/src/pm/modules/boards/field_filters.py` (new): the filter conditions on `task.custom_values`. A stored value of another JSON type or form is empty. A date must have the form `YYYY-MM-DD`.
- `api/src/pm/modules/boards/sorting.py`: the custom field sort keys, the person sort (DEC-27) and the keyset with the empty group. The person sort casts only array elements that are JSON strings in the user-ID form.
- `api/src/pm/modules/boards/filters.py` and `paging.py`: the conditions, the digest key `cf` and the cursor sort `cf.<key>`.
- `api/src/pm/modules/boards/service.py`, `team_board.py`, `router.py` and `schemas.py`: the applied filter and sort, `field_notice`, and the new parameters.
- `api/src/pm/common/field_query.py` (new), `my_tasks/router.py` and `search/router.py`: the 422 refusal of custom field parameters.

## Tests

- `api/tests/test_board_field_filters_api.py` (new): the filter forms on both boards, ranges, refusals, counts and cursors, Decision 13, the field scope and the notice, My tasks and search. AT-57, AT-61, AT-72, AT-99 and AT-123.
- `api/tests/test_board_field_sort_api.py` (new): every sortable type in both directions on both boards, with paging, the person sort with the 21-person fixture, refusals, the fallback and the cursor binding. AT-57, AT-97 and AT-99.
- `api/tests/test_board_field_reads_api.py` (new, review round 2): each rule and refusal on the four reads (project board, its column page, team board, its column page), `field_notice` on the column pages, the cursor binding and the cursor order on both board kinds, stored values of another JSON type or form, people with no name and zero bounds.
- `api/tests/test_board_field_forms.py` (new, review round 3): the SQL date and user-ID forms of `field_filters.py` agree with the forms of `values.py`, checked in PostgreSQL.
- `api/tests/test_cursor_keys.py`: the sealed board cursor with a custom field sort and the largest filter fits the cursor limit.
- `api/tests/board_field_support.py` (new): helpers.
- The pinned answer keys in `task_support.py`, `team_board_support.py` and `test_demo_slice.py` hold `field_notice`.
- `test_gap_order_api.py` checks the `sort` pattern. `test_storable_text.py` lists `sort` in `QUERY_STRINGS`.

## Acceptance criteria

- [x] AC1: Both board kinds filter by single-select, multi-select, person and checkbox values with OR within a field, and by inclusive date and number ranges that exclude empty values. Text, long text and URL filters, malformed values and wrong forms get 422. An unknown option gets `422 invalid_reference`. A suspended person stays a valid value.
- [x] AC2: Filtered column counts come before pagination. `filter_digest()` covers the custom field filters, so a cursor of another filter gets `400 invalid_cursor`. A filter without custom fields keeps its digest.
- [x] AC3: A request with 10 custom field filters passes. A request with 11 gets 422.
- [x] AC4: A team board accepts organisation task fields only. A project board also accepts its project fields. A retired, unknown, other-project or unreadable field is ignored with `field_notice`, and the answer is the same as for an unknown key.
- [x] AC5: My tasks and search refuse `cf.` parameters and `sort=cf.<key>` with 422. Search does not find text that exists only in a custom field value.
- [x] AC6: Sort by text, URL, number, date, checkbox, single-select and person follows CF-15 and DEC-27 in both directions. Empty values come last. Ties break on `id`. Paging with Load more gives every card once. Long text and multi-select sorts get 422.
- [x] AC7: A sort by a retired or unavailable field falls back to the manual order with `sort_reset` true. The cursor binds the custom field sort, so another field, direction or sort gets `400 invalid_cursor`.
- [x] AC8: A Portfolio viewer gets 403 on a visible project board and 404 on a team board, also with custom field parameters. On a team board, the 404 comes before any parameter check.

## Security review

- Every condition narrows `visible_tasks()` (POL-01). The field check uses `field.read` and the board scope.
- An unreadable field and an unknown key give the same answer (AC-25, AT-72, AT-77). The notice repeats only the request keys.
- The person filter does not check whether an ID names a user, so it is no user oracle.
- Every value is checked and bound as a parameter. The lists and the filter count are bounded. The cursor length stays bounded.
- The parameters hold keys, IDs and bounds only (DEC-29.5, AC-29 rule 10).
- No secret and no new dependency.

## Items for the approver

- A filter on an unavailable field is ignored with the notice, not refused. ARCHITECTURE.md 5.3 says this for the address, and AT-77 asks for the answer of an unknown field.
- A checkbox `false` filter matches stored `false` only, not a card with no value.
- A person filter accepts an ID that names no user, and it matches nothing.
- An option that the field does not have gets `422 invalid_reference`.
- The project board column page checks the cursor binding after the project read. A token that does not open still gets 400 first. A valid sealed cursor of another context on an unreadable project now gets 404, not 400.
- Round 2: the team board column page opens the seal after the entry check and before the field check. A token that does not open with a refused field value now gets 400 on both column pages, not 422 on the team page.
- Round 2: `-0`, `0` and `0.000` are one number bound with one digest.
- In OpenAPI, `sort` is a string with a pattern, not an enum. The I3-17 screen sends `cf.<key>` in it.

## Not in this PR (Follow-ups)

- I3-17: the filter controls, the Sort by entries, the address rules, the page memory for ranges and the display of `field_notice`.
- I3-20: FIX-02 measurements of the custom field sorts. The person sort takes about 0.2 s for 5,000 cards with the keyset (log, "query plans checked"). It runs one subquery for each card and reads the anchor key three times.
- I3-20: whether the GIN index or an expression index helps. The planner used the board indexes in the checked plans.
- The raw `EXPLAIN (ANALYZE)` output is not recorded. The log holds a summary table of the checked plans, in the section "query plans checked". I3-20 records full plans with the FIX-02 measurements.
- Increments 5 and 6: report filters, CSV and the AT-99 flags.

## Checks

The checks ran on the branch after the rebase on `origin/main` `c9395f6` (packet 096).

- `make lint`: passed.
- `make test`, pytest: 5058 passed (full run, 29 minutes).
- `make test`, Vitest: 1359 passed, 4 expected fail and 1 failed in the full run. The failure was the `eslint-config` test timeout (5000 ms) under host load, in `scripts/eslint-config.test.mjs`. A rerun of that file alone passed (6 of 6). The web build and the no-eval check passed.
- `make security`: passed. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and in `e2e/`.
- `make changelog-check`: passed (32 fragments).
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`, branch ref): passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 120 passed and 11 skipped. No test failed.
