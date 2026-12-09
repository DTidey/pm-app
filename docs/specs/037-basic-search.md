# Global search basics: projects and tasks by display ID and by name or title

**Spec file:** `docs/specs/037-basic-search.md`  
**Spec slug:** basic-search  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-08

## Problem statement
- People need to find a project or a task from anywhere in the app. Today they can only browse the project list, a project board or My tasks.
- FND-01 (C, DEC-03) requires global project and task search by display ID and by name or title. The 06 Increment 2 row names "selected search/My tasks basics" and "display IDs ... in search".
- AT-98 (C, the search parts) and AT-137 (C, the search part) must pass in Increment 2.
- DEC-44.9 left global search (FND-01) out of packet 024. This packet builds it.
- Expected outcome:
  - One search route under `/api/v1` that applies the FND-01 display-ID lookup rules and the access rules of AC-21 and AC-02.
  - A search form in the app header and a results page with links to the task page and the project board.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| FND-01 | C (DEC-03, DEC-31.1) | 01-work-management.md, section 10 | Global project and task search: case-insensitive exact and prefix display ID, and name or title text. Portfolio viewers get projects only. Authorisation before matching, totals and pagination. Unarchived records only. 200-character limit. One stable sort order. Refer to "FND-01 parts delivered and deferred" |
| FND-01 display-ID lookup rules | C (DEC-03, DEC-26, DEC-27, DEC-29) | 01-work-management.md, section 10 | Every bullet of the rules. `T-` and `P-` scope the term to one record type. Exact matches come before prefix matches. A number alone matches IDs and text. `RI-` is text. There is one order. A canonical ID is not a term. There is no separate lookup. A missing and an unreadable display ID give the same result |
| DEC-26, DEC-27 (7) | C | 07-decision-register.md | Search uses the readable display IDs `T-` and `P-`. `RI-` records do not exist yet and are not searched |
| DEC-29 (R-049) | C | 07-decision-register.md | One sort order, no separate direct lookup |
| DEC-28.4, AR-01 | C | 07-decision-register.md | No sequence position or count of issued numbers in a response. Only visible display IDs appear |
| AC-21 | C (DEC-03) | 03-access-control.md | Search returns only the record types and fields allowed for the actor. Every row and the total need current access |
| AC-02 | C | 03-access-control.md | A Portfolio viewer gets no task record from search |
| AC-17, AC-18 | C (DEC-01) | 03-access-control.md | Operational tasks only for members of the responsible team and administrators. A retired team gives no access (DEC-32.1) |
| POL-01, POL-03 | C (DEC-07) | ARCHITECTURE.md 4.5 | Results and the total come from `visible_projects()` and `visible_tasks()` before matching, counting and paging |
| D-06 | C (DEC-37.3) | 01-work-management.md, section 4.1 | "Unarchived only" is the default for search. An effectively archived task and an archived project are left out |
| CF-13 | C (DEC-31.4) | 01-work-management.md | No custom field text is searched. No custom field exists yet |
| KX-07, KX-09 | C (DEC-03) | 01-work-management.md | Distinct loading, empty, no-match and failure states. Keyboard use and the narrow view |
| DEC-29.5, AC-29 | C | 07-decision-register.md, 03-access-control.md | The search term stays in page memory. It is never in the page address or the history state |
| ARCHITECTURE.md section 8 | C (the FND-01 bullets) | ARCHITECTURE.md | No search of comments, revisions or custom field text. Results come from the POL-01 selectors |

AT mapping:
- AT-98 (C), search parts: an exact display ID returns that task. A prefix returns the matching tasks. Search by ID returns only tasks that the user can read.
- AT-137 (C), search part, every bullet except the CSV bullets. The CSV bullets are Increment 6.
- AT-61 (C), the bullet "A search for text that exists only in a custom field value must not return the record": Increment 3. No custom field exists, so this packet cannot test it.

## FND-01 parts delivered and deferred

Delivered:
- Global project and task search by case-insensitive exact and prefix display ID, and by name or title text.
- The display-ID lookup rules, every bullet.
- Portfolio viewers receive projects only. Contributors and administrators also receive tasks.
- Authorisation before matching, totals and pagination.
- The default of unarchived records (D-06 "Unarchived only").
- The existing PostgreSQL service. The 200-character limit. The one stable sort order.
- Indexed display-ID lookups: `T-` and `P-` terms, and the exact and prefix number match. They use the existing unique display-number indexes. Refer to "Indexes and query plans".

Deferred:

| FND-01 part | Deferred to | Reason |
|---|---|---|
| Indexed name, title and bare-number text matching | A later packet, after OI-12 confirms `pg_trgm` | David, PM-16 A, 2026-12-08: defer indexed text matching until OI-12 confirms that the central PostgreSQL service provides `pg_trgm`. Until then, name, title and bare-number text matching can use a sequential scan of the authorised rows. Display-ID lookups stay indexed. A decision register entry records PM-16 A in the next docs sync. ARCHITECTURE.md section 8 (P) names the `pg_trgm` GIN indexes |
| An explicit archive switch | Increment 4 | No route archives a project or a task yet. The 06 Increment 4 row holds "approved archive/closed-project rules" and the archived view (D-04). No DEC defers the switch for search explicitly. DEC-44.9 defers the same switch for My tasks to Increment 4. Refer to "Follow-ups" |
| Suggestions and snippets | Not built | FND-01 does not require them. It requires only that authorisation comes before them. This packet returns no suggestion and no snippet |
| Search in the approved interactive performance workload | Packet 033 | The brief puts the workload run in packet 033 |
| Risks and issues | Not in the first release | FND-01: risks and issues are not in search. `RI-` is ordinary text |

## Scope
In scope:
- `GET /api/v1/search` in a new module `api/src/pm/modules/search/`.
- The search form in the app header, the results page at `/search`, and its data hook.
- API tests on PostgreSQL 17 in testcontainers, unit tests of the term parser, a query plan test, and Vitest tests.
- `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft.

Out of scope / non-goals:
- Search of discussion, revisions, custom fields, risks and issues.
- Archive inclusion, saved searches, suggestions and snippets.
- A command palette (ARCHITECTURE.md section 8 mentions one without a C marker).
- The performance workload run (packet 033).
- Database migrations, extensions and dependency changes.
- `run_protected_write()`, the outbox and the live hub (packet 026).
- Edits to `docs/requirements/`, `docs/ARCHITECTURE.md` and `docs/adr/`. Refer to "Follow-ups".

## Assumptions
- "Name or title text" matches when the record's name or title contains the term anywhere, case-insensitive. This is the rule of the packet 024 board text filter (KX-03). FND-01 does not say "starts with" for text.
- The term is trimmed. A blank term is a validation error (`422`). The 200-character limit applies to the trimmed term, as for the board text filter.
- Round 2 (FND-01): every term that starts with `T-` or `P-`, in any case, is a display-ID term of that record type. It never matches name or title text.
  - `T-` or `P-` alone matches every display ID of that type, because every display ID starts with its prefix.
  - A suffix of ASCII digits matches by the exact and prefix rules.
  - Any other suffix matches nothing, for example `T-12a`, `T-12 report` and `T- 12`.
- A display ID never has leading zeros. A digit string with a leading zero, or longer than a signed 64-bit number, matches no display ID. A `T-` or `P-` term then matches nothing. A number alone still matches text.
- A record that matches in more than one group appears once, in its first group.
- The total counts the authorised matching records before pagination, like My tasks and the project list.
- A suspended user has no valid session (SES-01 item 2). The route answers `401`, as every other route does.

## Proposed behavior / API
### Public interface
- New route: `GET /api/v1/search` (interactive, `InteractiveActor`), in `api/src/pm/modules/search/router.py`.
- New module files:
  - `terms.py`: parses the term and gives the display-number ranges of a digit prefix.
  - `schemas.py`: `SearchProject`, `SearchTask`, `SearchPage`.
  - `service.py`: builds the search query from `visible_projects()` and `visible_tasks()`, counts, pages and serialises.
- `api/src/pm/main.py` includes the router.
- No new policy action. The selectors decide visibility. Every signed-in role can search, as every role can list projects.
- Web:
  - `web/src/SearchForm.tsx`: the form in the header.
  - `web/src/Search.tsx`: the results page.
  - `web/src/searchApi.ts`, `web/src/useSearch.ts`: the request and the data hook.
  - `web/src/route.ts`: the route `/search`.
  - `web/src/App.tsx`: the form in the user bar and the screen.

### Inputs / outputs
- Inputs (query string):
  - `q` (required): the term. Trimmed. 1 to 200 characters after trimming. No NUL character and no unpaired surrogate (`StorableText`).
  - `limit`: 1 to 200, default 50.
  - `cursor`: the `next_cursor` of the previous page of the same term.
- Output `200`:
  - `items`: a list of results. Each result has `type`:
    - `"project"`: `id`, `display_id` (`P-<n>`), `name`.
    - `"task"`: `id`, `display_id` (`T-<n>`), `title`, `status`, `team` (`id`, `name`), `project` (`id`, `display_id`, `name`, or null for an operational task).
  - `total`: the number of authorised matching records.
  - `next_cursor`: an opaque cursor, or null on the last page.
- Error handling:
  - `401 unauthenticated`: no valid session. This includes a suspended user.
  - `422`: `q` is missing, blank, longer than 200 characters after trimming, or not storable text. `limit` is out of range. The body is the FastAPI validation list without input values.
  - `400 invalid_cursor`: a cursor that does not decode, a cursor of another term or another list, or a key outside the valid range.

### Matching rules (FND-01)
1. `T-<digits>` (any case): task display IDs only. No project and no text match.
2. `P-<digits>` (any case): project display IDs only. No task and no text match.
3. `T-` or `P-` alone: every readable display ID of that type, in the prefix group. Any other suffix after `T-` or `P-`: no result.
4. `<digits>` alone: task and project display numbers, and project names and task titles that contain the digits.
5. A term in the canonical UUID form (8-4-4-4-12 hexadecimal digits, any case): no result. FND-01 says that a canonical ID must not operate as a search term (David, PM-19 A, 2026-12-09).
6. Every other term, for example `RI-12`: project names and task titles that contain the term. No display ID and no canonical ID is compared.

For a digit string `d` with value `v`:
- Exact match: the display number equals `v`.
- Prefix match: the display number starts with `d` and is not `v`. The server checks this with the number ranges `[v * 10^k, (v + 1) * 10^k - 1]` for `k = 1, 2, ...` up to the largest 64-bit value. So the existing unique index on the display number serves the match.

### Sort order and pagination
- Groups: 0 for an exact display-ID match, 1 for a display-ID prefix match, 2 for a name or title match.
- The order is group, then projects before tasks, then display number ascending. This is the only order.
- The cursor holds the key (group, record type, display number) of the last row. The key is unique, so a page never repeats or skips a row when the data do not change.
- The cursor context binds a SHA-256 digest of the trimmed term. A cursor of another term gives `400 invalid_cursor`.
- The total and the page come from one `REPEATABLE READ` read-only snapshot (`read_snapshot()`).

### Access (AC-21, AC-02, POL-01)
- Projects: `visible_projects(actor)` and the project is not archived.
- Tasks: `visible_tasks(actor)` and the task is not effectively archived (D-06). `visible_tasks()` gives no task to a Portfolio viewer.
- Matching, the total and the cursor apply to these authorised rows only. A display ID that the actor cannot read and a display ID that does not exist give the same `200` body.
- The details of a task result come from `card_statement(actor)`, so they pass `visible_tasks()` again.

### Indexes and query plans
- No migration. The search uses these existing indexes:
  - `task_display_number_key` (unique, `task.display_number`)
  - `project_display_number_key` (unique, `project.display_number`).
- Round 3: each record type has up to two branches, joined by `UNION ALL`. Both use the same selector and the same archive filter.
  - The display-ID branch holds only the display-number predicates: the exact number and the prefix ranges. No `OR` joins it to a text predicate. So the unique index serves it.
  - The text branch holds the name or title `LIKE`. It leaves out the rows that the display-ID branch returns (`NOT` of its condition).
  - The branches never overlap. So each record appears once, in its best group, and the total counts each record once.
- The query shapes:

| Term | Branches | Plan of each branch |
|---|---|---|
| `T-<digits>` | Task display ID | Bitmap index scans on `task_display_number_key` |
| `P-<digits>` | Project display ID | Bitmap index scans on `project_display_number_key` |
| `<digits>` alone | Project display ID, project text, task display ID, task text | The two display-ID branches use their unique index. The two text branches use a sequential scan |
| Other text, for example `RI-3` | Project text, task text | Sequential scan |
| `T-` or `P-` alone | Every display ID of the type | A scan of every authorised row of the type. Every row matches, so no index narrows it |

- No btree index serves an infix `LIKE`. So the text branches use a sequential scan of the authorised rows. David, PM-16 A, 2026-12-08, accepts this until OI-12 confirms `pg_trgm`.
- Measured with `EXPLAIN ANALYZE` at 20,000 tasks and 2,000 projects:
  - `T-` and `P-` terms: 0.12 ms to 0.24 ms
  - a number alone: about 9 ms to 15 ms. The display-ID branches take about 0.1 ms each. The task text branch takes the rest
  - a text term: about 11 ms
  - the `T-` branch alone, with every one of the 20,000 tasks: about 107 ms.
- The test plan records the plans.

### Web
- The user bar holds a search form for every role:
  - Label: "Search projects and tasks" for Contributors and administrators, "Search projects" for Portfolio viewers.
  - A search input with `maxLength` 200 and a "Search" button. Enter submits.
- Submit opens `/search`. The term stays in the app memory of the signed-in user in the current role.
- Round 2: every applied change of the user or the role drops the term and the results. The end of the session drops them too. This includes a session that expires on a `/me` check. The role is in the key of the results page, so a change to Portfolio viewer drops pending and loaded task results.
- The results page:
  - shows the heading "Search results" and the term
  - takes focus on its heading after a new search, so keyboard users start at the results
  - lists each result with its display ID, its name or title and a type label. A task links to its task page. For Contributors and administrators, a project links to its board
  - shows a project name as text for a Portfolio viewer, with no board link (AC-02), as the project list does
  - shows a task's status, team and project or "Operational"
  - shows "N of M shown" and Load more
  - has distinct states: no term, loading, no match, failure with Try again, and invalid term.
- The narrow view wraps the user bar and the form. The results use the card list styles of My tasks.
- Round 3: the term line and every result paragraph use `overflow-wrap: anywhere`. A 200-character term with no space, or a long project or team name, then wraps on a phone. Other screens do not change.

### Examples
```text
GET /api/v1/search?q=T-104   -> T-104, then T-1040 ... T-1049, T-10400 ... (tasks only)
GET /api/v1/search?q=p-7     -> P-7, then P-70 ... (projects only)
GET /api/v1/search?q=T-      -> every readable task, display ID ascending
GET /api/v1/search?q=T-12a   -> {"items": [], "total": 0, "next_cursor": null}
GET /api/v1/search?q=104     -> P-104, T-104, then P-1040 ..., T-1042 ..., then "Room 104" (name or title)
GET /api/v1/search?q=RI-3    -> names and titles that contain "ri-3", case-insensitive
GET /api/v1/search?q=T-99999 -> {"items": [], "total": 0, "next_cursor": null}, also when T-99999 is hidden
```

## Acceptance criteria
- AC1: `GET /api/v1/search` answers `200` for every signed-in role and `401` without a valid session, including a suspended user. `q` is required and trimmed. A blank term, a term over 200 characters and a term that is not storable text give `422`. A term of exactly 200 characters is accepted.
- AC2: A `T-` term matches task display IDs only and a `P-` term matches project display IDs only, in any case. The exact display ID comes first, then the IDs that start with the term. A prefixed term never matches text. `T-` or `P-` alone matches every display ID of that type. Any other suffix that is not ASCII digits matches nothing.
- AC3: A number alone matches task and project display numbers and name or title text. The order is exact display-ID matches, then display-ID prefix matches, then name or title matches. Each record appears once, in its first group.
- AC4: Every other term matches name or title text, case-insensitive, with `%`, `_`, `/` and `\` taken literally. An `RI-` term is ordinary text. A canonical ID is not a search term. No risk or issue appears.
- AC5: Within each group, projects come before tasks, then display ID ascending. Pages follow this one order with no repeat and no gap. The total counts every authorised match before pagination. A cursor of another term or another list gives `400 invalid_cursor`.
- AC6: A Portfolio viewer gets projects only. A Contributor gets the projects and tasks that the selectors allow. An administrator gets every unarchived project and task. Hidden records are absent from the items and the total. Hidden records are restricted projects without a grant, their tasks, and operational tasks of other teams or of a retired team. A missing display ID and an unreadable display ID give the same body.
- AC7: Search returns unarchived records only (D-06). An archived project, an archived task and a task of an archived project are absent. There is no archive switch.
- AC8: In the PostgreSQL 17 plan, the unique display-number index serves `T-` terms, `P-` terms and the display-ID branches of a number alone. No display-ID predicate shares a branch with a text predicate. The test plan records the plans of every query shape. The packet adds no migration and no extension.
- AC9: The header has a search form for every role. The results page lists results with links to the task page and, except for Portfolio viewers, the project board. A change of the user or the role, and a session end, drop the term and the results. It has distinct no-term, loading, no-match, failure and invalid states, Load more, keyboard access and the narrow view. In the narrow view, the term, names and titles wrap, also with no space. The term is never in the page address or the history state.
- AC10: `CHANGELOG.md`, `log/changelog-2026-12-08.md`, the test plan and the PR draft describe the change, the deferred FND-01 parts and the follow-ups.

## Security considerations
- Auth/authz impact:
  - A new read route. Results come only from `visible_projects()` and `visible_tasks()`, before matching, counting and paging (POL-01, AC-21).
  - A Portfolio viewer gets no task record (AC-02).
  - No new policy action. The route needs a valid interactive session.
- Input handling or injection risk:
  - The term reaches SQL only as a bound parameter. The `LIKE` pattern escapes `%`, `_` and the escape character (`autoescape`).
  - `StorableText` refuses NUL and unpaired surrogates, so the database never raises an encoding error (500).
  - The 200-character limit bounds the pattern. Digit strings longer than 19 digits give no number comparison, so no integer overflow reaches PostgreSQL.
  - The cursor keys pass the typed key checks of `pm.common.pagination`. A forged cursor gives `400`, never `500`.
- Secrets or credential handling: none.
- Data exposure or privacy impact:
  - A hidden display ID and a missing display ID give the same body (FND-01, AT-137). The total counts only authorised records. No response holds a sequence value or a count of issued numbers (AR-01).
  - The 422 body does not echo the term.
  - The web keeps the term out of the page address and the history state (DEC-29.5). Authenticated answers keep `Cache-Control: no-store`.
- File system access impact: none.
- Network or external service impact: none. The existing PostgreSQL service only.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers:
  - Name, title and bare-number text matching uses a sequential scan of the authorised rows (David, PM-16 A, 2026-12-08). The 200-character limit and the interactive session bound the cost. Packet 033 measures it.

## Edge cases
- `t-104` and `T-104` give the same results.
- `T-0104` and `P-0` match no display ID. `0104` matches only text.
- A 20-digit number matches no display ID, and never raises an overflow.
- `T-` alone lists every readable task. `T-12a` matches nothing, also when a title holds `T-12a`.
- A term with `%` or `_` matches those characters literally.
- A term with surrounding spaces is trimmed. Only spaces is `422`.
- A display number equal to the largest 64-bit value has an exact match and no prefix range.

## Test guidance
- AC1 -> `test_search_api.py::test_roles_and_session`, `test_term_validation`, `test_term_limit`
- AC2 -> `test_search_api.py::test_task_prefix_scope`, `test_project_prefix_scope`, `test_empty_suffix_lists_the_type`, `test_invalid_suffix_matches_nothing`, `test_search_terms.py`
- AC3 -> `test_search_api.py::test_number_alone_order`, `test_number_and_title_match_once`, `test_number_and_title_paging`
- AC4 -> `test_search_api.py::test_text_and_ri_terms`, `test_canonical_id_not_a_term`, `test_like_characters_literal`, `test_search_terms.py::test_uuid_term_matches_nothing`, `test_near_uuid_is_text`
- AC5 -> `test_search_api.py::test_paging_no_repeat_no_gap`, `test_cursor_bound_to_term`
- AC6 -> `test_search_api.py::test_viewer_projects_only`, `test_contributor_scope`, `test_missing_and_hidden_same_body`, `test_retired_team_and_suspended`
- AC7 -> `test_search_api.py::test_archived_records_absent`
- AC8 -> `test_search_plans.py`: `test_prefixed_terms_use_the_unique_index`, `test_bare_number_uses_both_indexes`, `test_every_shape_keeps_id_and_text_apart`, `test_prefix_alone_lists_the_type`
- AC9 -> `web/src/Search.test.tsx`, `web/src/route.test.ts`, `tests/test_web_config.py::test_search_page_text_wraps`
- AC10 -> review of the documents

## Follow-ups
- A decision register entry (07) that records PM-16 A (David, 2026-12-08): the deferral of indexed text matching. The next docs sync adds it.
- OI-12 (07-decision-register.md, section on open items): the indexed text matching depends on its answer for `pg_trgm`.
- An indexed text-matching packet once OI-12 confirms `pg_trgm`. It adds the extension and GIN trigram indexes on `lower(task.title)` and `lower(project.name)`, with a migration. That closes the indexed text part of FND-01.
- Packet 033 measures search in the approved interactive performance workload.
- Every read route loads the access of the user before its read snapshot starts (ARCHITECTURE 4.5). A follow-up fixes this for all read routes together (David, PM-19 A).
- Archive switch (FND-01, D-06 "Include archived"): build it in Increment 4 with the archive writes. We recommend a DEC entry that records the deferral, like DEC-44.9 for My tasks.
- ARCHITECTURE.md section 10.2: add `GET /api/v1/search`. Section 4.5: note that search uses `visible_projects()` and `visible_tasks()` with no action check.
- 07-decision-register.md: the packet 037 assumptions (text "contains" matching, blank term `422`, limit on the trimmed term) need a DEC entry if David confirms them.
- 06-delivery-and-acceptance.md: record that AT-98 (search parts) and AT-137 (search part) pass in Increment 2.

## Decision log
- 2026-12-09, round 4 (David, PM-19 A): a term in the canonical UUID form matches nothing, also when a title contains that text.
- 2026-12-09, round 4 (David, PM-19 A): the server checks access on every search request. That check is the control for access loss. Results already on the screen after a later access loss are an open risk, not a blocker.
- 2026-12-08: No migration. The unique display-number indexes serve the `T-` and `P-` terms through number ranges. So the packet needs no expression index and no `down_revision` coordination with packet 026.
- 2026-12-08: Name and title matching uses "contains", the rule of the board text filter. A record that matches by ID and by text appears once, in its ID group.
- 2026-12-08: No new policy action. The project list has none either. The selectors decide visibility, and an unknown role gets no row.
- 2026-12-08: The term stays in app memory, not in the address. DEC-44.3 and DEC-29.5 apply the same rule to the board text term.
- 2026-12-08: David, PM-16 A: defer indexed text matching until OI-12 confirms `pg_trgm`. Name, title and bare-number text matching can use a sequential scan. Display-ID lookups stay indexed. No migration and no extension in this packet.
- 2026-12-08, round 2: every `T-` and `P-` term is a display-ID term (FND-01). A suffix that is not digits matches nothing. A viewer's project result has no board link. A user, role or session change drops the search.
- 2026-12-09, round 3: a display-ID branch and a text branch per record type, joined by `UNION ALL`. The text branch leaves out the display-ID rows, so no `GROUP BY` is necessary. The search page text wraps on a phone.
