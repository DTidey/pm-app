## Summary

- Spec: `docs/specs/152-project-page-screen.md`
- Test plan: `docs/test-plans/152-project-page-screen.md`
- PR draft path: `.ai/pr-description/152-project-page-screen.md`
- Build packet I4-02 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. It builds on the packet 150 project edit API (I4-01, merged).
- Requirements covered: DEC-62.1, AC-02, AC-03, AC-10, PR-01, PR-02, PR-03, D-03.C, D-06, DEC-62.7, D-05, CON-01, LIF-02, DEC-62.11 and DEC-62.18.
- Behaviour change:
  - New project page at `/projects/{id}/overview`. The board stays at `/projects/{id}`.
  - The page shows the project information, the read-only owner, the manual status and the task counts under Unarchived only. Every reader of the project reads it, a Portfolio viewer too.
  - The owner and administrators edit the project with the packet 150 `PATCH` and `If-Match`.
  - The project list links a Portfolio viewer to the project page. The project board header links to the project page.
  - The project read gives zero counts for an archived project.

## Changes

- Web:
  - `web/src/route.ts`: the route `project` and `projectOverviewPath()`.
  - `web/src/ProjectOverview.tsx` (new): the page, its load states and the archived notice.
  - `web/src/ProjectEditForm.tsx` (new): the edit form, the counters, the local checks and the answers of a save.
  - `web/src/projectsApi.ts`: `ProjectDetail`, `getProjectDetail()`, `updateProject()`, `isProjectDetail()`, `textLength()` and the limits 200 and 20,000.
  - `web/src/api.ts`: the result kind `dates-not-valid` for `422 project_dates_not_valid`.
  - `web/src/App.tsx`, `ProjectList.tsx` and `Board.tsx`: the screen and the two links.
- API: `api/src/pm/modules/projects/service.py`: `_page_counts()` gives zero counts for an archived project in `get_project()` and `manager_view()`. No new route, no schema change, no migration.
- Tests:
  - New: `web/src/ProjectOverview.test.tsx`, `api/tests/test_project_page_counts.py`, `e2e/tests/project-page.spec.ts`.
  - Added cases: `web/src/route.test.ts`, `web/src/api.test.ts`, `web/src/Board.test.tsx`.
  - Updated: the viewer cases of `web/src/ProjectList.test.tsx` and `e2e/tests/walk-through.spec.ts`. The viewer now gets the project page link. `e2e/playwright.config.ts` has the new project `project-page`.
- Review round 2:
  - The page shows the answer of a `200` save at once. A failed reread no longer shows "Saved." beside the old values.
  - A `409` with an invalid `current` takes the reread project as the new base, so Save again does not loop on `409`.
  - A reread that hides the form also closes it. It does not reopen with no click.
  - The list and board link tests name AC7, as the spec does.
  - New Vitest cases: a `404` save, a network error, a failed reread after a save and a `409` with an invalid `current`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/152-project-page-screen.md` and `log/152-project-page-screen.md`.
- No new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: `/projects/{id}/overview` is the project page. `/projects/{id}` stays the board. Other path forms are "not found".
- [x] AC2: Every reader reads the page. A viewer and a non-owner Contributor get no edit control. A viewer gets no board link. An unreadable or missing project shows "This project was not found."
- [x] AC3: The counts use Unarchived only. An archived project reads with zero counts and shows "Project archived" and no edit control. The list counts do not change.
- [x] AC4: The owner and administrators edit the fields. Save sends the changed fields only, with `If-Match`. The page shows the new values at once, also when the reread fails.
- [x] AC5: Blank and over-limit values show an error and send nothing. No box cuts the text. A server `422` and the date order refusal show at their fields.
- [x] AC6: A stale revision keeps the draft, shows the current values and reads the page again. Save again uses the new revision, also when the `409` body has no valid `current`. A `403` or `404` save reads the page again.
- [x] AC7: The list links a viewer to the project page and a Contributor or administrator to the board. The board header links to the project page.

AT cases:

- AT-02, AT-03: "AT-02, AT-03: the owner edits the name and the status with If-Match" (Vitest). E2E "AT-02, AT-03: the owner opens the page from the board, edits it, and gets the date order error".
- AT-38 (read): "AT-38: a Portfolio viewer reads the project page with no edit control and no board link" (Vitest). E2E "AT-38: a Portfolio viewer opens the page from the project list and reads it with no edit control".
- AT-01 (regression): "a Contributor gets Create project and a board link" (unchanged), and the walk-through.
- AT-28 (regression):
  - "AT-28: a stale revision keeps the draft, shows the current values and saves again"
  - "a 409 with an invalid current takes the reread project as its base".

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] Auth/authz behavior changed
- [x] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The edit form shows only for the manager view of a project that is not archived. This is a display rule. The server checks `project.update` on each save (packet 150).
  - A `403` read and a `404` read show the same message, so the page discloses nothing about an unreadable project.
  - The form cuts no text. React escapes every value, and the description renders as plain text.
  - The zero counts of an archived project show fewer facts. The counts still come from `counted_project_tasks()` (POL-03).

## Items for the approver

- API read change: `GET /api/v1/projects/{project_id}` gives zero counts for an archived project. Spec 147 section a and DEC-62.7 (C) name this for the page. The list in the Include archived scope still counts those tasks. I4-13 adds the scope choice.
- New P detail: the page shows "Open board" for Contributors and administrators. Spec 147 names only the links from the list and the board.
- New P detail: Visibility shows read only on the page. The visibility change comes with I4-11.
- The notice "Project archived" is on the page now (DEC-62.7). No route archives a project on main yet.
- The viewer step of `walk-through.spec.ts` changes: a viewer now gets a project link, to the project page and not to the board.

## Not in this PR (Follow-ups)

- I4-03: the live `project:` topic, the subscribe check, `AccessWatcher` and the live counts of the page.
- I4-04 to I4-16b: the RAG, history, updates, risks and issues, access, archive controls and custom field sections of the page.
- I4-13: the archive scope choice on the page and the list, and the Include archived counts of the page.
- README and ARCHITECTURE.md: the later docs work of spec 147 can name the route `/projects/{id}/overview` and the web screen.

## Checks

- [x] `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass.
- [x] `make test`: pytest 5,581 passed. Vitest 1,615 tests in 82 files, the web build and the no-eval check pass. These are the round 2 results.
- [x] `make security`: Bandit, pip-audit and npm audit in `web/` and `e2e/` report no finding.
- [x] `make changelog-check`: every fragment passes.
- [x] `flock /dev/shm/pm-e2e.lock make e2e-dev`: 145 passed in round 2, the two `project-page` tests included. The cleanup left no container, network, volume or image tag.
- [x] `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`) passes.
- The required checks for `main` are `test`, `analyze (python)`, `analyze (javascript-typescript)`, `analyze (actions)` and `Validate PR title`.
- The changelog fragment `docs/changelog/unreleased/152-project-page-screen.md` records the outcome.
