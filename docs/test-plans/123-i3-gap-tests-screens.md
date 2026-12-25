# Test Plan: i3-gap-tests-screens

Path: `docs/test-plans/123-i3-gap-tests-screens.md`

## What changed
- New tests for the 10 group D Gap cases of the Increment 3 run record (`docs/reviews/increment-3-acceptance.md`, section 8). No application code changes.
- Vitest: one new test in each of these files:
  - `web/src/Board.test.tsx`
  - `web/src/BoardDrop.test.tsx`
  - `web/src/BoardFieldFilters.test.tsx`
  - `web/src/MyTasks.test.tsx`
  - `web/src/Search.test.tsx`
  - `web/src/TaskDiscussion.test.tsx`
  - `web/src/TaskProjectLink.test.tsx`
- Vitest: two new tests in `web/src/TaskFields.test.tsx`.
- Playwright: one new test in `e2e/tests/comments.spec.ts`. The existing project `comments` runs it.
- Result: all 10 cases pass. No expected failure. No deferral candidate.

## Acceptance tests (06 and 03)
- Acceptance tests: AT-04, AT-09, AT-29, AT-61, AT-82, AT-97, AT-122 and AT-123, only the cases in the table.

| Case | AC | Level | Test | Result |
|---|---|---|---|---|
| AT-04.10 | AC1 | Vitest | `web/src/Board.test.tsx` "AT-04.10: the project board shows the cards of both teams" | Pass |
| AT-09.8 | AC2 | Playwright | `e2e/tests/comments.spec.ts` "AT-09.8: a comment added from the team board shows on the task opened from the project board" | Pass |
| AT-29.11 | AC3 | Vitest | `web/src/TaskDiscussion.test.tsx` "AT-29.11: the screen shows the time of the hide to an administrator" | Pass |
| AT-61.7 | AC4 | Vitest | `web/src/BoardFieldFilters.test.tsx` "AT-61.7: the filter bar has no control for the URL field" | Pass |
| AT-82.5 | AC5 | Vitest | `web/src/TaskFields.test.tsx` "AT-82.5: a task page opened after the move shows no value or label of a field of A" | Pass |
| AT-97.36 | AC6 | Vitest | `web/src/BoardDrop.test.tsx` "AT-97.36: a custom field sort turns drag-to-reorder in a column off" | Pass |
| AT-97.41 | AC7 | Vitest | `web/src/MyTasks.test.tsx` "AT-97.41: My tasks offers no sort by a custom field" | Pass |
| AT-97.42 | AC7 | Vitest | `web/src/Search.test.tsx` "AT-97.42: the search page offers no sort by a custom field" | Pass |
| AT-122.15 | AC8 | Vitest | `web/src/TaskFields.test.tsx` "AT-122.15: the person picker on the task page shows no email address" | Pass |
| AT-123.2 | AC9 | Vitest | `web/src/TaskProjectLink.test.tsx` "AT-123.2: the move confirmation states that the move removes the values of the named P1 fields" | Pass |

## Positive controls
Each negative assertion has a positive control in the same test:
- AT-29.11: the comment time (09:30) differs from the hide time (10:00). The test checks the `dateTime` of the hide.
- AT-61.7: the single-select control shows in the same filter controls. Sort by offers the URL field.
- AT-82.5: the organisation field, its value and the removal activity entry show.
- AT-97.36: a drop in another column sends the move.
- AT-97.41: the state, origin, team and project controls of My tasks show.
- AT-97.42: the search box, the Search button and the result links show.
- AT-122.15: the name and the team names of each person show.
- AT-123.2: the field values show in the Fields section of the same page.

## Adversarial cases
Beyond the edge cases of the spec:
- AT-122.15: the people answer carries an email address against the C rule. The page still shows none.
- AT-97.41: the address holds `sort=cf.f_aaaa05&dir=asc`. The list request holds no sort parameter.
- AT-97.36: three drops in the same column of the sorted board send nothing. They are a drop on a To Do card, a drop on an In Progress card and a drop on the To Do column itself.
- AT-123.2: a cleared destination removes the statement again.
- AT-82.5: the removal activity entry names a project that the reader cannot see. The page names neither the project nor its fields.

## Commands
- `npm --prefix web test`
- `make e2e-dev` (with `flock /dev/shm/pm-e2e.lock`)
- `make lint`, `make test`, `make security` and `make changelog-check`.
