# Test Plan: project-page-screen

Path: `docs/test-plans/152-project-page-screen.md`

## What changed

- New route `/projects/{id}/overview` and the project page screen (`ProjectOverview.tsx`).
- New edit form (`ProjectEditForm.tsx`) for the owner and administrators, with the packet 150 `PATCH` and `If-Match`.
- The project list links a Portfolio viewer to the project page. The project board header links to the project page.
- `GET /api/v1/projects/{project_id}` gives zero counts for an archived project (Unarchived only).

## Acceptance tests (06)

- AT-02 (the web part of the standard fields), AT-03 (the status change through the edit) and AT-38 (the read part). Spec 147, "Acceptance mapping", assigns these parts to I4-02.
- AT-01: regression. The project list still links Contributors and administrators to the board.
- AT-28: regression for the stale project edit in the web client.

## Acceptance criteria coverage

- AC1: `web/src/route.test.ts`:
  - "the overview path of a UUID is the project page, with the ID in lower case"
  - "%s is not the project page" (5 paths).
- AC2: `web/src/ProjectOverview.test.tsx`:
  - "AT-38: a Portfolio viewer reads the project page with no edit control and no board link"
  - "a Contributor who is not the owner gets no edit control and a board link"
  - "a read with status %i shows its message and no project" (404, 403 and 500).
  - E2E `e2e/tests/project-page.spec.ts`: "AT-38: a Portfolio viewer opens the page from the project list and reads it with no edit control".
- AC3: `api/tests/test_project_page_counts.py`: `test_archived_project_read_counts_zero`, `test_archived_project_list_counts_unchanged`, `test_unarchived_project_read_counts`. `ProjectOverview.test.tsx`: "an archived project shows the notice and no edit control".
- AC4: `ProjectOverview.test.tsx`:
  - "AT-02, AT-03: the owner edits the name and the status with If-Match"
  - "an administrator clears the start date and the description"
  - "Save without a change sends nothing"
  - "a saved edit shows the new values when the reread fails"
  - E2E: "AT-02, AT-03: the owner opens the page from the board, edits it, and gets the date order error".
- AC5: `ProjectOverview.test.tsx`:
  - "a target date before the start date shows the date order error"
  - "a 422 detail item shows at its field"
  - "a name over the limit shows an error, keeps every character and sends nothing"
  - "200 astral characters are within the name limit and go out in full"
  - "a description over the limit shows an error and sends nothing"
  - "a blank name shows an error and sends nothing"
  - `web/src/api.test.ts`: the `project_dates_not_valid` row of "requestJson maps status"
  - E2E: the date order step.
- AC6: `ProjectOverview.test.tsx`:
  - "AT-28: a stale revision keeps the draft, shows the current values and saves again"
  - "a denied save shows the denial and the reread hides the form". When the manager view comes back, the form stays closed.
  - "a 404 save shows that the project is no longer available and reads the page again"
  - "a 409 with an invalid current takes the reread project as its base"
  - "a network error on the save keeps the draft and shows the failure"
  - "a signed-out save hands the reason to the app shell"
  - "a pending save ignores a second Save, and a failed reread keeps the draft".
- AC7:
  - `web/src/ProjectList.test.tsx`: "a Contributor gets Create project and a board link" (AT-01 regression, unchanged).
  - `web/src/ProjectList.test.tsx`: "a Portfolio viewer gets no Create project and no board link, only the project page link".
  - `web/src/Board.test.tsx`: "the project board links to the project page".
  - E2E: the board step of the AT-02 test, and the viewer step of `walk-through.spec.ts`.

Shared tests that this packet updates:

- `web/src/ProjectList.test.tsx`: the viewer test expected no link. A viewer now gets the project page link.
- `e2e/tests/walk-through.spec.ts`: the viewer step expected no link for "Website relaunch". It now expects the project page link.
- `e2e/playwright.config.ts`: the new project `project-page`.

## Edge cases

- From spec:
  - 200 characters outside the Basic Multilingual Plane: "200 astral characters are within the name limit and go out in full".
  - A second Save during a pending save, and a failed reread with an open form. Test: "a pending save ignores a second Save, and a failed reread keeps the draft".
  - The owner loses the manager role: "a denied save shows the denial and the reread hides the form".
  - An archived project for the owner and a viewer: `test_archived_project_read_counts_zero`.
- Additional adversarial cases:
  - A name of 201 characters stays whole in the box, the box has no `maxlength`, and no request goes out.
  - A blank name of spaces sends nothing.
  - A `403` read shows the same message as a `404` read, so the page discloses nothing about an unreadable project.
  - Path forms with a wrong case of "overview", an extra segment or a non-UUID ID are "not found".
  - The list in the Include archived scope keeps the counts of an archived project: `test_archived_project_list_counts_unchanged`.
  - A task with its own archive flag stays out of the counts of an unarchived project: `test_unarchived_project_read_counts`.

## Notes

- Flaky risks: the E2E test reads the project list of the viewer. The list shows at most 200 projects. The E2E stack holds far fewer.
- Determinism considerations: the Vitest tests use the fetch stub of `testSupport.ts` and no timer. The E2E tests build their own projects with unique names.
