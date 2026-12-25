# Packet 123: Increment 3 Gap tests, part D (screens)

## 2026-12-25: scope and placement
- Group D of `docs/reviews/increment-3-acceptance.md`, section 8: 10 cases. David approved the packet on 2026-12-25.
- Each case gets a new test in the test file that already holds its screen fixtures. So the tests reuse the local helpers, and no existing assertion changes.
- AT-09.8 needs two signed-in users on the real stack, so it is a Playwright test. It goes in `e2e/tests/comments.spec.ts` with its own project and task. The existing Playwright project `comments` runs it, so `e2e/playwright.config.ts` does not change.

## 2026-12-25: case notes
- AT-29.11: the comment is from 09:30 and the hide from 10:00. The test reads the `time` element of the moderation line, so a screen that shows the comment time fails.
- AT-82.5: the removal activity entry names the old project with `name: null`, the form for a project that the reader cannot see. The test does not depend on this. It checks only that no field label or value of the old project shows.
- AT-97.36: the board turns the reorder controls off while a sort is chosen (`web/src/Board.tsx`, `isSorted`). A drop in the same column then has no reorder handler and sends nothing. The test checks both, and a drop in another column as the control.
- AT-97.41 and AT-97.42: My tasks and the search page read no field list. The tests answer the field list with two sortable organisation fields anyway, so the case setup holds if a later change reads it.
- AT-122.15: the API answer holds no email (AT-122.9). The test adds an email to one person of the stubbed answer, so it proves the screen rule on its own.
- AT-123.2: the task answer holds the values of both fields of the old project. The values show in the Fields section. The confirmation names the fields and holds no value.

## 2026-12-25: results
- All 10 cases pass on the code of `a0fbc40`. No expected failure. No deferral candidate.
