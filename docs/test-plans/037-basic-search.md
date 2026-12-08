# Test Plan: basic-search

Path: `docs/test-plans/037-basic-search.md`

Spec: `docs/specs/037-basic-search.md`

## What changed
- New module `api/src/pm/modules/search/` with the route `GET /api/v1/search`:
  - `terms.py` parses the term and gives the display-number ranges of a digit prefix.
  - `service.py` builds one query from `visible_projects()` and `visible_tasks()`, then counts, pages and serialises.
- Web: the search form in the user bar (`SearchForm.tsx`), the results page at `/search` (`Search.tsx`), the request (`searchApi.ts`) and the data hook (`useSearch.ts`).
- No migration, no extension and no dependency change.

## How the tests run
- The API tests run on PostgreSQL 17 in testcontainers (`make test`). Every request runs as the runtime role through the application.
- `api/tests/search_support.py` writes projects and tasks with explicit display numbers in the 900000 range, far above the sequences. So the tests can check the exact FND-01 order.
- Fixture facts that the tests use:
  - `contributor` is a member of Platform and of the retired Legacy team.
  - `owner` owns Intranet refresh, Research pipeline and Private budget. Private budget has no grant.
  - Finance review has a Legacy team grant and a named grant for `viewer`.
  - Old pilot is archived.
  - `suspended` is a suspended Contributor.
- The web tests run in Vitest with a fetch stub that answers by "METHOD path". An unknown request fails the test.

## Acceptance criteria and tests

| AC | Tests |
|---|---|
| AC1 | `api/tests/test_search_api.py`: `test_roles_and_session` (5 roles), `test_no_session_and_suspended`, `test_term_validation` (5 cases), `test_term_limit`. `api/tests/test_route_protection.py` (interactive session), `api/tests/test_storable_text.py` (`q` inventory) |
| AC2 | `api/tests/test_search_api.py`: `test_task_prefix_scope` (`T-` and `t-`), `test_task_id_prefix`, `test_project_prefix_scope` (`P-` and `p-`), `test_exact_display_id_of_new_task`, `test_empty_suffix_lists_the_type`, `test_invalid_suffix_matches_nothing` (5 cases). `api/tests/test_search_terms.py`: `test_prefixed_terms`, `test_empty_suffix_matches_every_id`, `test_invalid_suffix_matches_nothing` (8 cases), `test_number_ranges`, `test_prefix_ranges_are_exactly_the_longer_numbers` |
| AC3 | `api/tests/test_search_api.py`: `test_number_alone_order`, `test_number_with_leading_zero_matches_text`. `api/tests/test_search_terms.py`: `test_number_alone` |
| AC4 | `api/tests/test_search_api.py`: `test_text_and_ri_terms`, `test_canonical_id_not_a_term`, `test_like_characters_literal`. `api/tests/test_search_terms.py`: `test_text_terms` (6 cases) |
| AC5 | `api/tests/test_search_api.py`: `test_paging_no_repeat_no_gap`, `test_cursor_bound_to_term`, `test_forged_cursor_keys` (8 cases), `test_cursor_of_another_list`. `api/tests/test_cursor_keys.py` (worst case and caller list) |
| AC6 | `api/tests/test_search_api.py`: `test_viewer_projects_only`, `test_contributor_scope`, `test_missing_and_hidden_same_body` (4 cases), `test_retired_team`, `test_no_sequence_disclosure`. `api/tests/test_viewer_team_exposure.py::test_viewer_route_walk` (search paths added) |
| AC7 | `api/tests/test_search_api.py`: `test_archived_records_absent` |
| AC8 | `api/tests/test_search_plans.py`: `test_prefixed_terms_use_the_unique_index` (6 cases), `test_text_plans_recorded`. The plans are in "Query plans" |
| AC9 | `web/src/Search.test.tsx` (17 tests). `web/src/route.test.ts` ("/search is the search results page"). `web/src/adminRequests.test.tsx` (the user bar now holds "Search"). `tests/test_e2e_runner.py` (the leak check forbids "Search projects" after sign-out) |
| AC10 | `tests/test_workflow_docs.py::test_readme_search`, and review of `CHANGELOG.md`, `log/changelog-2026-12-08.md` and the PR draft |

## Mapping to the acceptance tests in 06
- AT-98 (C), search parts:
  - "Search for an exact display ID must return that task": `test_exact_display_id_of_new_task`, `test_task_prefix_scope`.
  - "Search for an ID prefix must return the matching tasks": `test_task_id_prefix`, `test_task_prefix_scope`.
  - "Search by ID must return only tasks the user can read (AC-21)": `test_contributor_scope`, `test_missing_and_hidden_same_body`, `test_retired_team`, `test_viewer_projects_only`.
- AT-137 (C), search part:
  - `T-1042`, `t-1042`, `T-104`, task IDs only, exact first, and the same with `P-`: `test_task_prefix_scope`, `test_task_id_prefix`, `test_project_prefix_scope`.
  - A number alone in the FND-01 order: `test_number_alone_order`.
  - `RI-` as ordinary text, no risks or issues: `test_text_and_ri_terms`.
  - A canonical ID is not a search term: `test_canonical_id_not_a_term`.
  - The same response for a missing and an unreadable display ID: `test_missing_and_hidden_same_body`. FND-01 has no separate direct lookup, so the search covers the "direct lookup" case.
  - No sequence positions and no count of issued numbers: `test_no_sequence_disclosure`, `test_missing_and_hidden_same_body`.
  - The CSV bullets of AT-137 are Increment 6. This packet does not test them.
- AT-61 (C), the search bullet: Increment 3. No custom field exists yet.
- AT-136 (C part, KX-07 and KX-09): the distinct no-term, loading, no-match, invalid and failure states in `web/src/Search.test.tsx`.

## Query plans
The plans come from `test_search_plans.py` on PostgreSQL 17 in testcontainers. The test adds 20,000 tasks and 2,000 projects with display numbers from 1,000,001, then runs `ANALYZE`. To print them, run:

```bash
SEARCH_PRINT_PLANS=analyze uv run --no-sync pytest api/tests/test_search_plans.py -q -s
```

| Term and actor | Page query, main nodes | Total query | Execution time (`EXPLAIN ANALYZE`) |
|---|---|---|---|
| `T-1000104`, Contributor | Bitmap Heap Scan on `task` with a BitmapOr of 13 Bitmap Index Scans on `task_display_number_key`. Merge Right Join to `project` (index scan on `project_pkey`). The grant subplans use `ix_grant_user_id` and `ix_grant_team_id` | The same scan under an Aggregate | 0.24 ms and 0.23 ms |
| `T-1000104`, administrator | The same task scan, with no grant subplan | The same | 0.24 ms and 0.25 ms |
| `t-1000001`, Contributor and administrator | The same task scan, with 13 index scans | The same | 0.24 ms to 0.29 ms |
| `P-1000104`, Contributor and administrator | Bitmap Heap Scan on `project` with a BitmapOr of Bitmap Index Scans on `project_display_number_key`. No task scan | The same | 0.13 ms to 0.19 ms |
| `1000104` (a number alone), Contributor | Append of two branches. Seq Scan on `project` (2,005 rows removed by the filter) and Seq Scan on `task` (19,999 rows removed) | The same | 11.0 ms and 11.5 ms |
| `seed task 104` (text), Contributor | Append of the two branches. Seq Scan on `project` and Seq Scan on `task` (111 rows match) | The same | 10.9 ms and 10.9 ms |

Notes:
- The display-number prefix of a number `v` is a set of ranges `[v * 10^k, (v + 1) * 10^k - 1]`. The unique btree index serves each range. A 7-digit term gives 12 ranges.
- The planner estimates a high cost for the project seq scan in the number-alone plan (49,377). The real time of that node is about 1 ms.
- A number alone and a text term need an infix `LIKE`. No btree index serves it, so they use a sequential scan.
- David, PM-16 A, 2026-12-08: defer indexed text matching until OI-12 confirms `pg_trgm`. Display-ID lookups stay indexed. A decision register entry records PM-16 A in the next docs sync.

## Test-first evidence
- This packet wrote the API code first and the tests after it, in the same run. The route did not exist on `main`, so every new API test fails there with `404`.
- Mutation checks replace the missing failing runs:
  1. The task archive filter removed from `service.py`: `test_archived_records_absent` failed.
  2. The exact group merged into the prefix group: `test_number_alone_order` and `test_contributor_scope` failed.
  3. `App.tsx` showed the search memory of any user: "an account switch drops the search of the old user" failed.
- Each mutation was restored. `git status` showed no change after each.
- Round 2: the new tests ran against the round 1 code before the fix was kept:
  - `test_empty_suffix_lists_the_type` and the 5 cases of `test_invalid_suffix_matches_nothing` failed against the round 1 `terms.py` and `service.py`.
  - 5 web tests failed against the round 1 `App.tsx` and `Search.tsx`. They are:
    - the viewer project result
    - A then B then A, and the expired session
    - both Contributor to Portfolio viewer tests.

## Adversarial cases
Beyond the edge cases of the spec:
1. `test_like_characters_literal`: `%`, `_`, `/` and `\` match only themselves.
2. `test_impossible_numbers`: `T-0900104`, `P-0`, a 20-digit `T-` term and a 30-digit number give an empty `200`, never a database error.
3. `test_forged_cursor_keys`: each of these keys gives `400 invalid_cursor`:
   - a group of 3, a record type of 2 and a display number of 0
   - a negative key, a string key and a boolean key
   - a short key and a key over BIGINT.
4. `test_cursor_bound_to_term`: a cursor of `900104` with the term `900105`, `zephyr` or ` 900104x` gives `400`. The same term with outer spaces is the same term.
5. `test_canonical_id_not_a_term`: the UUID of a task and of a project, also in upper case, finds nothing.
6. `test_retired_team`: the Legacy membership opens no operational task and no Finance review grant.
7. `test_missing_and_hidden_same_body`: the raw bytes of the two answers are equal, not only the parsed JSON.
8. Web, "an account switch drops the search of the old user": `/me` returns user B. The term, the input text and the results of user A disappear.
9. Web, "a reload of /search shows the prompt": `/search?q=T-104` sends no search. The address term is never read.
10. Round 2, `test_invalid_suffix_matches_nothing`: a task title and a project name hold the exact term, for example "Fix T-12a". The search still finds nothing.
11. Round 2, web, "a change to Portfolio viewer drops a pending search": the task answer arrives after the role change. It never shows.
12. Round 2, web, "an expired session drops the search": a `/me` 401 ends the session. The next sign-in of the same user starts with no term.

## Not run
- `make e2e-dev`. The brief excludes it. The e2e leak check list changed (one more forbidden text), and `tests/test_e2e_runner.py` checks the lists.
- The performance workload (packet 033).
