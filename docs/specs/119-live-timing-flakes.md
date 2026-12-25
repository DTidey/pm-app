# Vitest focus and live timing flakes

**Spec file:** `docs/specs/119-live-timing-flakes.md`  
**Spec slug:** live-timing-flakes  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-25

## Problem statement
- Four Vitest tests fail now and then with no code change (David, test-reliability packet):
  1. `web/src/CloseOutFocus.test.tsx` "a Move to on the narrow view gives the focus to the column selector". It made GitHub CI on main `c702e18` red (run 51808712030). It failed in 3 of 13 local runs. The focused element was `<body>`.
  2. `web/src/CloseOutFocus.test.tsx` "a Move to by keyboard keeps the focus during the write, then gives it to the moved card". It failed in CI on PR #179 with `expected <body> to be <a>`.
  3. `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it". It failed in full local `make test` runs of packets 109 and 118.
  4. `web/src/DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed". It failed once in a full local `make test` run of packet 118.
- Goal: find the cause of each failure with evidence. Remove the race. Keep what each test proves.
- Expected outcome: the result of each test depends on the behaviour of the application, not on the speed of the host.

## Cause
### Tests 1 and 2: a late effect clears the kept focus (application defect)
- `useCardFocus()` in `web/src/Board.tsx` keeps the focused card button of a Move to or a reorder. An effect with no dependencies runs after each commit. It reads the mutable keep and the `busy` value of its own render.
- The effect clears the keep when the focus is on an element and `busy` is false. That rule ends the keep after the write.
- React runs the effects of a commit outside an event in a later task. The board answer is such a commit. A key press can come before that task.
- Then React runs the old effect at the start of the render of the key press. The effect sees the new keep, the focused button and the `busy` value of the old render, that is false. It clears the keep.
- When the write ends, the button leaves its column with the card. The focus falls to `<body>`, and no code moves it.
- In the browser, a user who presses Move to just after the board renders loses the focus. This breaks KX-09 ("Restore focus after dialogs") and the rule that focus never falls to the page body.
- Evidence:
  - An uncommitted probe logged each run of the effect with the time of its render. In a failed run, the effect ran 0.8 milliseconds after the key press. Its render was 39 milliseconds older. It cleared the keep.
  - A new test presses the key in the microtask after the commit of the board answer. On the code before this packet, it failed 5 of 5 runs, for the wide and the narrow view. The messages are the messages of CI: `expected <body> to be <a>` and `expected <body> to be <select>`.

### Test 3: the test reads a state that renders in a transition
- A live reload starts a background unit. The start of background work renders in a transition (packet 091), so it can commit after the column read went out.
- The test waited for the column read. Then it expected `aria-disabled="true"` at once. When the transition had not committed, the value was `null`.
- The application behaves as packet 091 requires. A click before the transition commits queues the move after the reload. No defect.
- Evidence:
  - The full-run failures of packets 109 and 118 fail at line 683: `expected null to be 'true'`.
  - An uncommitted probe ran the test 40 times in one file under 4 busy CPU loops. It failed 9 of 40 at the same assertion. With the wait of this packet, it passed 40 of 40.

### Test 4: the test reads the form between two options answers
- `subscribed` reloads the task page (RT-07). The choices reload after each load of the task (packet 077).
- The form shows the preview only for an options answer of the current task load (packet 043 round 3). Between the two answers, it shows "The choices are being refreshed."
- `openPreview()` waits only for the Change project button. Under load, the form opened between the two answers. Then the test read the form text at once.
- The application behaves as packets 043 and 077 require. No defect.
- Evidence:
  - The packet 118 failure received `Move toChoose a destinationIntranet refresh (P-2)The choices are being refreshed.Move taskCancel`.
  - An uncommitted probe held the second options answer. The form text was exactly the same text. After the answer, the preview showed the comment.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| KX-09 | C | docs/requirements/01-work-management.md | Fixed: a Move to pressed before the effects of the last board commit still gives the focus to the moved card or to the column selector. |
| KX-10 | C | docs/requirements/01-work-management.md | The keyboard reorder uses the same keep, so the same fix applies. Not otherwise changed. |
| 04 section 6.1 | C (DEC-11, DEC-17, DEC-31.1) | docs/requirements/04-non-functional-and-operations.md | Clear focus: the focus no longer falls to the page body in this race. |
| AT-31 | C / P | docs/requirements/06-delivery-and-acceptance.md | Tests of the keyboard focus and of background work, test 3 not changed in what it proves. |
| AT-87 | C | docs/requirements/06-delivery-and-acceptance.md | Test 4, not changed in what it proves: no preview before `subscribed`, the preview after it. |

This packet changes no requirement, no catalogue case and no decision.

## Scope
In scope:
- `web/src/Board.tsx`: `useCardFocus()`.
- `web/src/CloseOutFocus.test.tsx`: a new test for the late effect, for the wide and the narrow view.
- `web/src/BoardLive.test.tsx`: test 3.
- `web/src/DiscussionPurge.test.tsx`: test 4.

Out of scope / non-goals:
- Any other test, API code, requirement, decision, migration or dependency.
- The files of packet 117: `FieldTable.tsx`, `TaskDetail.tsx`, `CardFieldsForm.tsx` and `MoreFields.tsx`.

## Assumptions
- React 19 runs the passive effects of a commit outside a discrete event in a later task. Before it renders a new update, it runs the effects that wait.
- In Node, React schedules that task with `setImmediate`. Testing Library waits with `setTimeout(0)` after a `waitFor` or a `findBy` query. The order of the two in the event loop depends on the time and the phase of the loop. So the window opens more often under load.

## Items for the approver
- Tests 1 and 2 show an application defect, now fixed. A user who pressed Move to just after the board rendered lost the focus to the page body. The fix adds one field and four lines to `useCardFocus()`.
- One more AT-87 test in `DiscussionPurge.test.tsx`, "a task opened while the socket waits after 4003", has the same pattern. It reads the form at once after `openPreview()`, as test 4 did. It has the same race in principle. It is out of scope, and it did not fail in the logs that we have. Refer to "Not in this PR" in the PR draft.
- The first `make e2e-dev` run of this packet failed `manual-m1-keyboard-reorder.spec.ts` (AT-96.1). The trace shows a key press during the own-write live column reload, which background work ignores by design. It is not a result of this packet. The PR draft gives the evidence.

## Proposed behavior / API
### Public interface
- Functions/classes/modules affected: `useCardFocus()` in `web/src/Board.tsx`, private to the module.
- CLI entry points (if any): none.

### Inputs / outputs
- Inputs: the keep of a card button, and the `busy` value of each render.
- Outputs:
  - A keep acts only after a render that saw `busy` true, that is the render of its write.
  - An effect of a render from before the write does nothing with the keep.
  - After that, the rules of packet 105 apply as before.
- Error handling: not changed.

### Examples
```ts
// Effect of the render before the key press, run after it: busy is false, keep.started is false.
// The keep stays. The render of the write sets keep.started, and the old rules apply.
```

## Acceptance criteria
- AC1: A Move to can come in the microtask after the commit of a board answer, before the effects of that commit run. The focus then stays on its button during the write. After the write, the focus goes to the title link of the moved card on the wide view. On the narrow view, it goes to the column selector. The new test fails on the code before this packet.
- AC2: Test 3 waits for `aria-disabled="true"` on the focused button before the click. It keeps every other check. The focus stays, and the button is not disabled. The click sends nothing, and the button is active again after the reload.
- AC3: Test 4 waits for the hidden-comment text of the preview after `subscribed`. It keeps the checks before `subscribed`: no options read, no Change project button and no discussion.
- AC4: No test gets a longer timeout, a retry, `skip`, `todo` or `test.fails`. No focus check accepts `<body>` or any element.
- AC5: Each of the four tests of the brief passes at least 20 times in a row under 4 busy CPU loops. The whole Vitest suite passes at least 3 times.

## Security considerations
- Auth/authz impact: none. The change moves the focus only.
- Input handling or injection risk: none.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. Test 4 still proves that no preview loads before `subscribed` (AT-87).
- File system access impact: none.
- Network or external service impact: none. No request changes.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: no meaningful security impact.

## Edge cases
- The user moves the focus to another control during the write: the focus stays there, as before. The test of packet 105 covers this.
- A Move to started by a click with no focused card button: no keep, no focus move, as before.
- A second user write already runs when the key press comes: the effect sees `busy` true at once. The rules of packet 105 apply as before.

## Test guidance
- AC1 -> the new test of `web/src/CloseOutFocus.test.tsx` (`wide` and `narrow`), and the two tests 1 and 2.
- AC2 -> `web/src/BoardLive.test.tsx` "a focused Move to button keeps the focus during a held live reload and after it".
- AC3 -> `web/src/DiscussionPurge.test.tsx` "AT-87: a task page loads no preview before its subscribed".
- AC4 -> review of the diff.
- AC5 -> repeat runs in the test plan.

## Decision log
- 2026-12-25: tests 1 and 2 are fixed in the application. The focus really falls to the page body, and the fix is small and inside the focus code.
- 2026-12-25: the keep waits for a render of its write (`started`). A render counter is also possible, but it needs a side effect in the render.
- 2026-12-25: tests 3 and 4 wait for the named final state. The intermediate states are correct behaviour of packets 091, 043 and 077.
