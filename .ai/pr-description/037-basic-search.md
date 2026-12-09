## Round 4 (Hermes, David's PM-19 A)
- Finding 3, `api/src/pm/modules/search/terms.py`: a term in the canonical UUID form matches nothing, also when a title contains it (FND-01). New tests in `test_search_terms.py` and `test_search_api.py::test_canonical_id_not_a_term`.
- Finding 5, the test plan: the test-first deviation is now labelled as a deviation from the AGENTS.md rule.
- Findings 2 and 4 are open risks. Finding 1 is a follow-up for all read routes. David chose this in PM-19 A.

## Round 3 (review of 45b8777)
- The round 2 review of tip `45b8777` gave CHANGES REQUESTED: bare-number index use, narrow-view wrapping.
- Finding 1, `api/src/pm/modules/search/service.py` (`_id_match`, `_text_match`, `_branches`, `search_branches`, `search_hits`):
  - Each record type now has a display-ID branch and a text branch, joined by `UNION ALL`. Both use the same selector and archive filter.
  - The display-ID branch holds only the exact number and the prefix ranges. So the unique index serves it, also for a bare number.
  - The text branch leaves out the display-ID rows. So a record appears once, in its best group. Totals, the sort and the cursor rules do not change.
- Finding 2, `web/src/Search.tsx` (the term line) and `web/src/styles.css` (`.search-term`, `.search-results p`): the term and every result paragraph use `overflow-wrap: anywhere`. Other screens do not change.
- Generalising checks:
  - `test_every_shape_keeps_id_and_text_apart` explains each branch of every query shape. No display-ID predicate shares a branch with a text predicate. The test plan lists each shape and its plan.
  - Every element of `Search.tsx` that shows a term, a name, a title or a team name now wraps. `SearchForm.tsx` shows the term only inside the input, which scrolls its own text.

## Round 2 (review findings and PM-16 A)
- Finding 1, `web/src/App.tsx` (search memory and the results page key): the memory holds the role. The role is in the key of the results page. A change to Portfolio viewer drops pending and loaded task results.
- Finding 2, `api/src/pm/modules/search/terms.py` (`parse_term`): every `T-` and `P-` term is scoped to display IDs. `T-` alone lists every readable ID of the type. `T-12a` matches nothing. Neither searches text.
- Finding 3, `web/src/App.tsx` (the `/me` apply): every applied change of the user or the role, and a session end, clear the search memory. A, then B, then A starts empty. A `/me` 401 clears it.
- Finding 4, `web/src/Search.tsx` (`ProjectRow`): a Portfolio viewer's project result is text, with no board link (AC-02).
- Finding 5: the 34-word sentence in the spec requirements table is split. Every added Markdown sentence, including table cells, has 25 words or fewer and no semicolon.
- PM-16 A: the spec, test plan, CHANGELOG, log and this draft cite "David, PM-16 A, 2026-12-08" for the text-matching deferral. No migration and no extension.

## Summary
- Builds the Increment 2 "selected search basics": global project and task search (FND-01, DEC-03).
- New route `GET /api/v1/search` with `q`, `limit` and `cursor`. The FND-01 display-ID lookup rules:
  - `T-<digits>` finds task display IDs only. `P-<digits>` finds project display IDs only. Any case.
  - Round 2: every `T-` or `P-` term is a display-ID term. `T-` or `P-` alone lists every readable display ID of that type. Any other suffix, for example `T-12a`, matches nothing.
  - A number alone finds task and project display numbers, and names and titles that contain it.
  - Every other term finds names and titles that contain it, case-insensitive. `RI-` is ordinary text. A canonical ID is not a search term.
  - The exact display ID comes before display IDs that start with the term.
- One sort order: exact display IDs, then display-ID prefixes, then names and titles. In each group, projects come before tasks, then the display ID ascending. A record appears once, in its first group.
- Access (AC-21, AC-02, POL-01):
  - Results, the total and the pages come from `visible_projects()` and `visible_tasks()` before matching.
  - A Portfolio viewer gets projects only.
  - A hidden display ID and a missing one give the same `200` body.
  - A suspended user gets `401`, like every route.
- Unarchived records only (D-06). There is no archive switch.
- Validation: `q` is required, trimmed, 1 to 200 characters and storable text, else `422`. A cursor of another term or list gives `400 invalid_cursor`.
- Web:
  - The user bar has a search form for every role: "Search projects and tasks", or "Search projects" for a viewer.
  - `/search` lists the results. A task links to its page. A project links to its board, except for a Portfolio viewer, who gets the name as text (AC-02).
  - The page has Load more, and distinct no-term, loading, no-match, invalid and failure states.
  - The heading takes focus after a search. The narrow view wraps the form.
  - The term stays in page memory for the signed-in user in the current role. It is never in the address or the history state (DEC-29.5).
  - Round 2: every applied change of the user or the role, and a session end, drop the term and the results. This includes a `/me` 401.
- No migration, no extension, no dependency change. No change to `run_protected_write()`, the outbox or the live hub.

## Indexes and query plans
- `T-` and `P-` terms, and the display-ID branches of a bare number, use the existing unique indexes `task_display_number_key` and `project_display_number_key`.
- Round 3: the display-ID match and the text match are separate branches per record type, joined by `UNION ALL`.
- The prefix match is a set of number ranges `[v * 10^k, (v + 1) * 10^k - 1]`, so PostgreSQL 17 uses a BitmapOr of index scans.
- At 20,000 tasks and 2,000 projects, `EXPLAIN ANALYZE` gives these times:
  - `T-` and `P-` terms: 0.12 ms to 0.24 ms
  - a number alone: about 9 ms to 15 ms. The display-ID branches take about 0.1 ms each, and the task text branch takes the rest
  - a text term: about 11 ms, with a sequential scan of both tables (PM-16 A)
  - the `T-` branch alone, with all 20,000 tasks: about 107 ms.
- The test plan records the plans. `api/tests/test_search_plans.py` checks the index use.

## Migrations of the parallel packets
- Packet 037 adds no migration. The head stays `0006_task_detail` on this branch.
- Packet 026 adds revision `0007`. No `down_revision` change is necessary for packet 037, whichever packet merges first.

## FND-01 parts deferred
- Indexed name, title and bare-number text matching: deferred by David, PM-16 A, 2026-12-08, until OI-12 confirms that the central PostgreSQL service provides `pg_trgm`. Text matching uses a sequential scan until then. Display-ID lookups stay indexed. A decision register entry records PM-16 A in the next docs sync.
- The explicit archive switch: Increment 4, with the archive writes. No DEC defers it for search explicitly. DEC-44.9 defers the same switch for My tasks.
- Suggestions and snippets: FND-01 does not require them. None is built.
- The performance workload run: packet 033.

## Spec
- Spec: `docs/specs/037-basic-search.md`
- Test plan: `docs/test-plans/037-basic-search.md`
- PR draft path: `.ai/pr-description/037-basic-search.md`
- Requirements covered:
  - FND-01 and its display-ID lookup rules (C, DEC-03, DEC-26, DEC-27, DEC-29)
  - DEC-28.4 and AR-01 (C)
  - AC-21, AC-02, AC-17 and AC-18 (C)
  - POL-01 and POL-03 (C)
  - D-06 "Unarchived only" (C)
  - CF-13 (C, no custom field text)
  - KX-07 and KX-09 (C, states, keyboard, narrow view)
  - DEC-29.5 and AC-29 (C, the term is not in the address).
- AT mapping: AT-98 (search parts) and AT-137 (search part). The CSV bullets of AT-137 are Increment 6. The AT-61 search bullet is Increment 3.

## Acceptance Criteria
- [x] AC1: `GET /api/v1/search` answers `200` for every signed-in role and `401` without a valid session, including a suspended user. `q` is required and trimmed. A blank term, a term over 200 characters and a term that is not storable text give `422`. A term of exactly 200 characters is accepted.
- [x] AC2: A `T-` term matches task display IDs only and a `P-` term matches project display IDs only, in any case. The exact display ID comes first, then the IDs that start with the term. A prefixed term never matches text. `T-` or `P-` alone matches every display ID of that type. Any other suffix that is not ASCII digits matches nothing.
- [x] AC3: A number alone matches task and project display numbers and name or title text. The order is exact display-ID matches, then display-ID prefix matches, then name or title matches. Each record appears once, in its first group.
- [x] AC4: Every other term matches name or title text, case-insensitive, with `%`, `_`, `/` and `\` taken literally. An `RI-` term is ordinary text. A canonical ID is not a search term. No risk or issue appears.
- [x] AC5: Within each group, projects come before tasks, then display ID ascending. Pages follow this one order with no repeat and no gap. The total counts every authorised match before pagination. A cursor of another term or another list gives `400 invalid_cursor`.
- [x] AC6: A Portfolio viewer gets projects only. A Contributor gets the projects and tasks that the selectors allow. An administrator gets every unarchived project and task. Hidden records are absent from the items and the total. Hidden records are restricted projects without a grant, their tasks, and operational tasks of other teams or of a retired team. A missing display ID and an unreadable display ID give the same body.
- [x] AC7: Search returns unarchived records only (D-06). An archived project, an archived task and a task of an archived project are absent. There is no archive switch.
- [x] AC8: In the PostgreSQL 17 plan, the unique display-number index serves `T-` terms, `P-` terms and the display-ID branches of a number alone. No display-ID predicate shares a branch with a text predicate. The test plan records the plans of every query shape. The packet adds no migration and no extension.
- [x] AC9: The header has a search form for every role. The results page lists results with links to the task page and, except for Portfolio viewers, the project board. A change of the user or the role, and a session end, drop the term and the results. It has distinct no-term, loading, no-match, failure and invalid states, Load more, keyboard access and the narrow view. In the narrow view, the term, names and titles wrap, also with no space. The term is never in the page address or the history state.
- [x] AC10: `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft describe the change, the deferred FND-01 parts and the follow-ups.

## Security Review
- [x] Security considerations were reviewed and updated in the linked spec
- [ ] No meaningful security impact
- [x] Auth/authz behavior changed
- [ ] Secrets or credential handling changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed

- Disposition:
  - A new read route. It reads only through the POL-01 selectors, before matching, counting and paging. A viewer gets no task record (AC-02).
  - A hidden display ID and a missing one give equal bytes. The total counts authorised records only. No sequence value is in an answer (AR-01).
  - The term reaches SQL only as a bound parameter, with escaped `LIKE` wildcards. `StorableText` refuses NUL and unpaired surrogates. Digit strings over BIGINT never reach PostgreSQL as numbers. Forged cursors give `400`.
  - The 422 body does not echo the term. The web keeps the term out of the address and the history state. An account switch drops it.
  - Name and title matching reads the authorised rows without an index. The 200-character limit and the interactive session bound the cost. Packet 033 measures it.

## Validation
- `make lint` passed (Ruff, `ruff format --check`, mypy strict, import-linter with 4 contracts kept, `tsc` and ESLint).
- `make test` passed:
  - pytest: 2662 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers
  - Vitest: 25 files and 496 tests passed
  - the web build and `check:no-eval` passed.
- `make security` passed: Bandit 0 issues, pip-audit found no known vulnerabilities, npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- The checks above ran again after the round 3 commits.
- New tests: 55 cases in `api/tests/test_search_api.py`, 31 in `api/tests/test_search_terms.py`, 14 in `api/tests/test_search_plans.py`, 18 in `web/src/Search.test.tsx`, 1 in `web/src/route.test.ts` and 2 in `tests/test_web_config.py`.
- Changed inventory tests: `test_route_protection.py`, `test_viewer_team_exposure.py` (the walk now sends a query string), `test_cursor_keys.py`, `test_storable_text.py`, `tests/test_e2e_runner.py`, `tests/test_workflow_docs.py` and `web/src/adminRequests.test.tsx`.
- Round 1: the tests came after the code. Three mutation checks show that the tests catch an archive leak, a wrong group order and a search memory of another user.
- Round 2: 6 new API cases and 5 new web tests failed against the round 1 code, then passed with the fixes. The test plan lists them.
- Round 3: `test_bare_number_uses_both_indexes` failed against the round 2 `service.py`. The new wrap test failed against the round 2 `Search.tsx`. Both pass with the fixes.
- `make e2e-dev` did not run. The brief excludes it. The e2e leak check forbids one more text, "Search projects".
- `.github/scripts/validate_pr.py` passed on this draft, with the branch diff from `3896e0b` as the base.
- The tests ran with `UV_NO_SYNC=1` and `PYTHONPATH` on the worktree `api/src`, and a worktree `web/node_modules`. The shared `.venv` did not change.

## GitHub Checks
- Required checks for `main` (unchanged):
  - `test`
  - `analyze (python)`
  - `analyze (javascript-typescript)`
  - `analyze (actions)`
  - `Validate PR title`

## Changelog
- [x] Add to `CHANGELOG.md` under `## Unreleased` if the change needs a note before the next explicit release.

## Open Risks
- Name, title and bare-number text matching uses a sequential scan (David, PM-16 A, 2026-12-08). At 20,000 tasks it takes about 11 ms. A much larger data set costs more until a `pg_trgm` index exists.
- `T-` or `P-` alone lists every readable row of the type, so no index narrows it. The whole `T-` branch takes about 107 ms at 20,000 tasks. Packet 033 measures it.
- The plan test depends on the PostgreSQL 17 planner with fresh statistics. A planner change can turn the bitmap scans into another index scan form. The test then fails and needs a review, not a silent pass.
- The e2e smoke test did not run. Only the leak-check list changed there.
- The archive switch of FND-01 is missing until Increment 4.
- Results already on the screen stay after a later access loss, for example a removed project grant (`App.tsx`, `useSearch.ts`). The server checks access on every request, so a new search or a page open shows only permitted records (David, PM-19 A).
- The search form counts characters in another way than the API. So the form can refuse a valid term of 200 characters that holds some Unicode characters, for example emoji (David, PM-19 A).

## Follow-ups
- A decision register entry (07) that records PM-16 A: the deferral of indexed text matching. The next docs sync adds it.
- OI-12: the indexed text matching depends on its answer for `pg_trgm`.
- An indexed text-matching packet once OI-12 confirms `pg_trgm`. It adds the extension and GIN trigram indexes on `lower(task.title)` and `lower(project.name)`, with a migration.
- Packet 033 measures search in the approved interactive performance workload.
- Every read route loads the access of the user before its read snapshot starts (ARCHITECTURE 4.5). A follow-up fixes this for all read routes together (David, PM-19 A).
- A DEC entry that defers the FND-01 archive switch to Increment 4, like DEC-44.9 for My tasks.
- ARCHITECTURE.md section 10.2: add `GET /api/v1/search`. Section 4.5: search uses `visible_projects()` and `visible_tasks()` with no action check.
- 06-delivery-and-acceptance.md: record that AT-98 (search parts) and AT-137 (search part) pass.
- 07-decision-register.md: record the packet 037 assumptions if David confirms them. Refer to "Questions for David".

## Questions for David
1. Name and title matching: this packet uses "contains", the rule of the board text filter (KX-03). FND-01 says only "name/title text". Do you confirm "contains"? The alternative is "starts with". A btree expression index can serve it without `pg_trgm`, but it needs a migration.
2. Archive switch: do you confirm Increment 4 for the FND-01 archive switch? No requirement names the increment for search.
