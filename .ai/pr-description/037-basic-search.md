## Summary
- Builds the Increment 2 "selected search basics": global project and task search (FND-01, DEC-03).
- New route `GET /api/v1/search` with `q`, `limit` and `cursor`. The FND-01 display-ID lookup rules:
  - `T-<digits>` finds task display IDs only. `P-<digits>` finds project display IDs only. Any case.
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
  - `/search` lists the results. A task links to its page and a project to its board.
  - The page has Load more, and distinct no-term, loading, no-match, invalid and failure states.
  - The heading takes focus after a search. The narrow view wraps the form.
  - The term stays in page memory for the signed-in user. It is never in the address or the history state (DEC-29.5).
- No migration, no extension, no dependency change. No change to `run_protected_write()`, the outbox or the live hub.

## Indexes and query plans
- `T-` and `P-` terms use the existing unique indexes `task_display_number_key` and `project_display_number_key`.
- The prefix match is a set of number ranges `[v * 10^k, (v + 1) * 10^k - 1]`, so PostgreSQL 17 uses a BitmapOr of index scans.
- At 20,000 tasks and 2,000 projects, `EXPLAIN ANALYZE` gives these times:
  - `T-` and `P-` terms: 0.13 ms to 0.29 ms
  - a number alone or a text term: about 11 ms, because both tables are read without an index.
- The test plan records the plans. `api/tests/test_search_plans.py` checks the index use.

## Migrations of the parallel packets
- Packet 037 adds no migration. The head stays `0006_task_detail` on this branch.
- Packet 026 adds revision `0007`. No `down_revision` change is necessary for packet 037, whichever packet merges first.

## FND-01 parts deferred
- Indexed name and title matching: waits for OI-12 (`pg_trgm` on the central instance, ARCHITECTURE.md section 8, P). The brief allows no new extension.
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
- [x] AC2: A `T-` term matches task display IDs only and a `P-` term matches project display IDs only, in any case. The exact display ID comes first, then the IDs that start with the term. A prefixed term never matches text.
- [x] AC3: A number alone matches task and project display numbers and name or title text. The order is exact display-ID matches, then display-ID prefix matches, then name or title matches. Each record appears once, in its first group.
- [x] AC4: Every other term matches name or title text, case-insensitive, with `%`, `_`, `/` and `\` taken literally. An `RI-` term is ordinary text. A canonical ID is not a search term. No risk or issue appears.
- [x] AC5: Within each group, projects come before tasks, then display ID ascending. Pages follow this one order with no repeat and no gap. The total counts every authorised match before pagination. A cursor of another term or another list gives `400 invalid_cursor`.
- [x] AC6: A Portfolio viewer gets projects only. A Contributor gets the projects and tasks that the selectors allow. An administrator gets every unarchived project and task. Hidden records are absent from the items and the total. Hidden records are restricted projects without a grant, their tasks, and operational tasks of other teams or of a retired team. A missing display ID and an unreadable display ID give the same body.
- [x] AC7: Search returns unarchived records only (D-06). An archived project, an archived task and a task of an archived project are absent. There is no archive switch.
- [x] AC8: A `T-` term and a `P-` term use the unique display-number index in the PostgreSQL 17 query plan. The test plan records the plans. The packet adds no migration and no extension.
- [x] AC9: The header has a search form for every role. The results page lists results with links to the task page and the project board. It has distinct no-term, loading, no-match, failure and invalid states, Load more, keyboard access and the narrow view. The term is never in the page address or the history state.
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
  - pytest: 2638 passed and 0 skipped, so every Docker test ran on PostgreSQL 17 in testcontainers
  - Vitest: 25 files and 491 tests passed
  - the web build and `check:no-eval` passed.
- `make security` passed: Bandit 0 issues, pip-audit found no known vulnerabilities, npm audit found 0 vulnerabilities in `web/` and `e2e/`.
- `make precommit` passed (ruff and ruff-format).
- New tests: 47 cases in `api/tests/test_search_api.py`, 24 in `api/tests/test_search_terms.py`, 7 in `api/tests/test_search_plans.py`, 13 in `web/src/Search.test.tsx` and 1 in `web/src/route.test.ts`.
- Changed inventory tests: `test_route_protection.py`, `test_viewer_team_exposure.py` (the walk now sends a query string), `test_cursor_keys.py`, `test_storable_text.py`, `tests/test_e2e_runner.py`, `tests/test_workflow_docs.py` and `web/src/adminRequests.test.tsx`.
- The tests came after the code in this run. Three mutation checks show that the tests catch an archive leak, a wrong group order and a search memory of another user. The test plan lists them.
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
- Name and title matching has no index. At 20,000 tasks it takes about 11 ms. A much larger data set costs more until a `pg_trgm` index exists.
- The plan test depends on the PostgreSQL 17 planner with fresh statistics. A planner change can turn the bitmap scans into another index scan form. The test then fails and needs a review, not a silent pass.
- The e2e smoke test did not run. Only the leak-check list changed there.
- The archive switch of FND-01 is missing until Increment 4.

## Follow-ups
- OI-12 and ARCHITECTURE.md section 8: a packet adds `pg_trgm` and GIN trigram indexes on `lower(task.title)` and `lower(project.name)` when the central instance confirms the extension.
- A DEC entry that defers the FND-01 archive switch to Increment 4, like DEC-44.9 for My tasks.
- ARCHITECTURE.md section 10.2: add `GET /api/v1/search`. Section 4.5: search uses `visible_projects()` and `visible_tasks()` with no action check.
- 06-delivery-and-acceptance.md: record that AT-98 (search parts) and AT-137 (search part) pass.
- 07-decision-register.md: record the packet 037 assumptions if David confirms them. Refer to "Questions for David".

## Questions for David
1. Name and title matching: this packet uses "contains", the rule of the board text filter (KX-03). FND-01 says only "name/title text". Do you confirm "contains"? The alternative is "starts with". A btree expression index can serve it without `pg_trgm`, but it needs a migration.
2. Indexed text search: OI-12 is open. Do you want a packet that adds `pg_trgm` now, or do you wait for the central instance owner?
3. Archive switch: do you confirm Increment 4 for the FND-01 archive switch? No requirement names the increment for search.
