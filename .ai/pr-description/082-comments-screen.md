## Summary

- Spec: `docs/specs/082-comments-screen.md`
- Test plan: `docs/test-plans/082-comments-screen.md`
- PR draft: `.ai/pr-description/082-comments-screen.md`
- Build packet I3-07 of spec 065, "Increment 3 design" (DEC-52.16): the Discussion section of the task page on the comment API of packet 077.
- The section comes after the description and before the activity (KX-07). It lists the comments oldest first, with "Load more comments" (DEC-52.4).
- Contributors and administrators add comments. The author edits their own comment. Administrators hide and unhide. Ordinary readers see a placeholder for a hidden comment (CO-01, AC-09, AT-29).
- The section follows the purge rule of packet 077. Drafts stay during a refetch and leave with a page purge or the end of the session.
- No API change, no migration and no new dependency.

## Changes

- `web/src/TaskDiscussion.tsx` (new): the section, the add box, the edit, hide and unhide, the refusal messages, the focus after each action and the draft rules.
- `web/src/DiscussionComment.tsx` (new): one comment with the author, the time, the "Edited" and "Hidden" markers, the placeholder and the moderation actor and time.
- `web/src/CommentForm.tsx` (new): the labelled text box with the counter "N of 10,000 characters". A blank or too long body sends nothing. No `maxLength`, so nothing is cut.
- `web/src/useDiscussion.ts` (new): the comment pages under `canShowDiscussion()`. Every purge drops the pages at once. A late answer changes nothing. A `404` reloads the task instead of a page purge.
- `web/src/commentsApi.ts` (new): the five comment routes, the code point count and the `current` check of a `409`.
- `web/src/TaskDetail.tsx`: the section in the KX-07 order, keyed by the task.
- `web/src/styles/index.css`: the section styles, with the existing tokens.
- `web/src/testSupport.ts`: an empty first comment page for the tests that do not name the comment route.
- `e2e/tests/comments.spec.ts` (new) and the project `comments` in `e2e/playwright.config.ts`.
- `e2e/run_e2e.py`: the throwaway stack sets `PM_COMMENTS_ENABLED=true` (deploy step 2). `tests/test_e2e_runner.py` checks it.
- `e2e/tests/purge-invalidation.spec.ts`: its API move sends the preview token and the revision of the options. Step 2 refuses a move without a token (`428`).
- `tests/test_design_tokens.py`: the list `comments` joins the lists without markers.

## What each role gets

- Contributor: reads the discussion, adds comments on a task that is not archived and edits their own comments that are not hidden. A hidden comment is a placeholder with the author and the time.
- Service administrator: as a Contributor, plus Hide and Unhide on every comment in every state. The retained body of a hidden comment shows with "Hidden" and "Hidden by <name>, <time>".
- Portfolio viewer: the task page answers "This task was not found." (AC-02). The comment route answers `404`.

## Tests

- New: `web/src/TaskDiscussion.test.tsx` (71 test cases: 46 tests and 7 `test.each` blocks with 25 cases), `web/src/DiscussionSession.test.tsx` (3 tests) and `e2e/tests/comments.spec.ts` (2 cases).
- AT cases by name:
  - Vitest:
    - "AT-08: a Contributor adds a comment, and focus returns to the box"
    - "AT-08: the author edits their own comment, and only their own"
    - "AT-08 and AT-29: an administrator hides and unhides, and the record stays".
  - Vitest:
    - "AT-29: an ordinary reader sees the placeholder of a hidden comment"
    - "AT-28: a stale edit keeps the text and saves against the current revision"
    - "DEC-52.13: the counter, the limit and no silent truncation".
  - Vitest:
    - "AT-31: Cancel closes the edit and returns focus to Edit"
    - "AT-31: focus on Hide returns after a refetch"
    - the round 2 focus tests (refer to "Round 2").
  - Vitest `DiscussionSession.test.tsx`: sign-out, account switch and expiry remove every comment draft
  - Vitest:
    - "AT-87: the discussion loads only after subscribed, and a close holds it"
    - "AT-87: a comments frame refetches and keeps the draft and focus"
    - "AT-87: a late list answer from before a purge shows no hidden body"
    - "AT-87: a purge message of another tab drops the bodies".
  - Playwright:
    - "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" (owner, contributor, admin and viewer, with the second reader live)
    - "AT-31: the comment journey on a narrow screen".
- Adversarial cases:
  - markup as text
  - a hidden body in an answer for an ordinary reader
  - an ID that cannot be encoded
  - a late answer after a purge
  - 10,001 characters and an emoji.

## Acceptance criteria

- [x] AC1: "Discussion" after the description and before the activity. Oldest first, "Load more comments", author, time and "Edited".
- [x] AC2: Add on a task that is not archived. The counter counts as the server does. A blank or too long body sends nothing, and nothing is cut. Saved only after the answer.
- [x] AC3: Edit only for the author, on a comment that is not hidden. `If-Match`. A stale edit keeps the text. `comment_hidden` closes the edit with its text.
- [x] AC4: Hide and Unhide only for administrators, with the retained body and the moderation actor and time. Placeholder for ordinary readers. No control for a viewer.
- [x] AC5: A message for each refusal (403, 404, 409, 422, 428 and other failures). The text stays, except after `comment_hidden`. A `404` does not purge the page.
- [x] AC6: Loads only after `subscribed`. Every purge drops the bodies at once, in every tab. Late answers show nothing. A refetch keeps the drafts and the focus. A page purge, the end of the session and a task change remove every draft.
- [x] AC7: Labels, keyboard use and focus after each action. A live change does not move focus.
- [x] AC8: The Playwright journey for each role on the e2e stack, with a second reader live.

## Items for the approver

- Drafts and purges: the brief says that a draft comment never survives a purge or a loss of access. The screen keeps the drafts during a discussion refetch. RT-03 (C) says "Never discard unsaved text", and a `comments` change is mostly a comment of another user. The spec, section "Purge rules", lists the events that drop and keep the drafts. A loss of access (page purge), sign-out, an account switch, an expiry and a task change remove every draft. An open edit of a comment that becomes hidden closes with its text (RT-03 exception). If David wants every discussion purge to clear the drafts, that is a change of RT-03 and needs a DEC.
- A `404` of a comment request does not purge the page, because the comment routes answer `404` in deploy step 1. The page reloads the task, and the task read decides.
- A changed edit stays after a purge as unsaved input (RT-03). When the refetch fails, answers `404` or waits, the author still sees their own changed text. The edit closes once a list shows the comment hidden or gone. A stricter rule needs a DEC.
- The screen mirrors only `!task.archived` for the Open state (LIF-03). The server also refuses add and edit in three more cases:
  - a task in a Closed project
  - a task in an archived project
  - an operational task, for a Contributor outside its team (`api/src/pm/policy/actions.py`, `_task_move`).
- The task read has no field for these cases, so the user learns it from the `403` message. A later API packet can give `can_comment` or the lifecycle state.
- In deploy step 1 the add box still shows, while the list says "The discussion is not available.". An add then gets the `404` message.
- The e2e stack now runs deploy step 2 (`PM_COMMENTS_ENABLED=true`). The default in `compose.yaml` stays `false`.
- Section h of spec 065 covers the position on Back to board only. This packet keeps no discussion position on Back to task.
- Security review: done in the spec. No server change. The screen renders text only, shows no hidden body to an ordinary reader and drops bodies and drafts on every purge of the access rules. No secrets, dependency, file or network change.

## Round 2 (Claude review of `a5e99cc`)

- Finding 1: a write waits for its refetched list before it moves focus. Test "AT-31: after Hide, focus waits for the late list and lands on Unhide" (it fails on `a5e99cc`).
- Finding 2: focus after each refusal. Tests:
  - "AT-31: a refused add returns focus to the box"
  - "AT-31: a refused edit returns focus to the edit box"
  - "AT-31: an edit closed by comment_hidden moves focus to the message"
  - "AT-31: a refused %s returns focus to the pressed control" (Hide and Unhide).
- Finding 2 note: in jsdom a disabled button keeps focus, so the Hide and Unhide case also passes on `a5e99cc`. The other three fail on it.
- Finding 3: Load more ends its pending state after a newer load. Test "Load more does not stay off after a write ends during its request".
- Finding 4: `web/src/DiscussionSession.test.tsx` runs the App for sign-out, an account switch and a session expiry. Each removes the discussion and both drafts.
- Finding 5: `useDiscussionWrites.ts`, `useDiscussionFocus.ts`, `CommentList`, `OpenEdit` and `TaskMain` (in `TaskDetail.tsx`). No behaviour change.
  - `TaskDetail` is shorter than on main, but it still has more than 50 lines, as before this packet.
- Finding 6: the button is "Load more comments" (DEC-52.4 "Load more", in the form of "Show more activity").
- Finding 7: the screen says "1 comment.", "1 of 3 comments is shown." and "Remove 1 character.".
  - Tests: "the counts use the singular for one" and "one shown of many uses the singular verb".
- Hardening: the conflict text and the moderation actor show only to an administrator. Test "an ordinary reader sees no hidden conflict text and no moderator".
- "Load more" now moves focus to the first added comment. Test "AT-31: Load more moves focus to the first added comment".
- The tests ran on this branch only. `origin/main` moved (PR #130), and the branch was not merged with it.

## Round 3 (Claude review of `a1e6bd2`)

- Finding 1: a write stays pending until its refetched list arrives. A ref guard in the runner also stops a second submit by any path. Tests:
  - "a second Add while the list refetches sends one POST"
  - "a second Save while the list refetches sends one PATCH and shows no conflict"
  - "a second %s while the list refetches sends one request" (Hide and Unhide).
- Finding 2: a purge closes an open edit whose text still equals the body that opened it. Changed text stays as unsaved input. Tests:
  - "a purge with %s closes an unchanged edit and shows no old body" (a failed list, a `404` list and a held list)
  - "a purge keeps a changed edit, which closes when the list shows the comment hidden".
- Finding 3: an open edit outside the refetched 200 comments shows after them. Test "an open edit beyond the 200 refetched comments stays on screen".
- Finding 4: a `revision_conflict` refetches the list. Test "AT-28: after a conflict, Cancel and Edit save against the current revision".
- Finding 5: the garbled lists of the spec and this description are complete sentences again.
- Nine of the ten new tests fail on `a1e6bd2`. The tenth ("a purge keeps a changed edit") checks behaviour that `a1e6bd2` already had.
- A round 2 test now also checks that Hide stays off until the list arrives. The test is "AT-31: after Hide, focus waits for the late list and lands on Unhide".
- Drafts across a `comments` refetch, a reconnect or a `subscribed`: unchanged. Refer to "Items for the approver".

## Round 4 (Claude review of `e8d81f2`)

- Finding 1, the `walk-through` step "Add assignee": refer to "Checks" for the runs on the branch base and on this branch.
- Finding 3: a failed refetch keeps the list that it showed, if no purge came since. A message says that the comments shown can be out of date. "Try again" loads the list again. After a purge, the old list goes, and "Try again" shows with the failure message. A failed Load more keeps the shown pages too. Tests:
  - "a failed refetch after an own write keeps the list, and Try again reloads it"
  - "a failed list after a purge shows no old list, and Try again loads it"
  - "a Try again that fails again keeps focus on Try again"
  - "a failed Load more keeps the shown pages".
- Finding 4: "a %s refused with %i shows its message" (edit 404, 422 and 500, hide 404 and 500).
- Finding 5: the test count above is the count of the new file.
- Items 6 and 7: refer to "Items for the approver" and "Not in this PR".

## Round 5 (Claude review of `9d4f871`)

- Finding 1: `useDiscussion` had 127 lines. It now composes `useLoad`, `useLoadMore` and `usePurgeReload`, with one stable `Pager` object for the refs and setters. `TaskDiscussion` had 52 lines. `LoadMore` and `AddForm` now hold the button and the add form. No behaviour change. No assertion of an existing test changed.
- Every function that this packet added is now 50 lines or fewer. `TaskDetail` (packet 019) has 135 lines. It had 159 lines on the branch base, and this packet only moved its main panel into `TaskMain`.
- Finding 2: "a %s refused with %i shows its message" now also covers unhide 404 and unhide 500, on a hidden comment.

## Round 6 (Claude review of `2efc900`)

- Finding 1: the runner refetches the list after `409 comment_hidden` and after a `404`, as it did after ok and `revision_conflict`. A hidden or gone comment leaves the screen with no live frame. Tests:
  - "an edit of a comment that an administrator hid closes with its text" now checks the second list read and the placeholder
  - "a %s refused with %i shows its message" now checks the list read and the task read after a `404` (edit, hide and unhide).
- Finding 2: once the list shows, a focus request with a missing target resolves at once. It ends at the comment, the requested fallback or the heading. Test "AT-31: a focus target that is gone after a reload ends at the heading".
- The Follow-up line about a pending focus request is removed, because no request stays pending now.
- Finding 3: "an add refused with %i keeps the draft" checks the task read after a `404`.
- Refetch after each answer of a write:
  - ok: list refetched. `revision_conflict`: list refetched. `comment_hidden`: list refetched.
  - `404`: list refetched, and the page reads the task again.
  - `403`: no list refetch. The page reads the task again (page write guard). The control stays, with the message.
  - `422`, `428` and other failures: no refetch. The server state did not change.
- Five of the six new assertions fail on `2efc900`. The add `404` check passes on it too, because the page write guard already read the task again.

## Round 7 (Claude review of `a4d2da0`)

- Finding 2: a save answer now updates the edit on the screen when the answer arrives. It used the edit from the submit before. A purge during the save can close an unchanged edit. A failed answer then kept it closed, with no purged body. Tests:
  - "a %s answer after a purge keeps the purged edit closed" (403, 422, 500 and a network failure)
  - "a failed save after a purge keeps the changed text and no old body".
- Every state update after a save answer is a functional update. It changes only an open edit of the same comment.
- Add, hide and unhide set no state from a value captured before the write. Refer to the packet log.
- Finding 4: "DEC-52.13: a body of %i characters sends %i POST" (10,000 and 10,001 characters). "a %s refused with %i shows its message" now also covers edit `428`.
- The four cases of finding 2 fail on `a4d2da0`. The other new cases check behaviour that `a4d2da0` already had.
- Finding 1 (drafts across a purge, RT-03): unchanged. Refer to "Items for the approver".
- Finding 3 (the ESLint-config test): unchanged. Refer to "Checks".

## Not in this PR (Follow-ups)

- An API field such as `can_comment`, or the project lifecycle state on the task read. The screen can then hide add and edit in every case that the server refuses.
- I3-08: the notification kinds `STATUS` and `COMMENT`, and the AT-84 comment case.
- An axe scan of the task page with a discussion, with the AT-31 verdict in Increment 7 (DEC-47.7, DEC-50.14).
- The packet 077 follow-ups stay open:
  - the Change project control waits for `subscribed`
  - "Changed by" names the moderator after a hide
  - the stricter `422` and the audience cost.
- The docs packet of spec 065 (I3-00 follow-ups): no new item from this packet.
- `TaskAssignees.tsx` (packet 043) turns Add off while the candidate list of a new task load runs. A live task reload right after a save opens this short window. The e2e step "Add assignee" of `walk-through` can then press a button that turns off. This packet does not change `TaskAssignees.tsx`. A follow-up can make the step wait for a stable list, or keep Add on with the last list.

## Checks

Round 7, on the head of this branch. The tests ran on this branch only. The branch was not merged with `origin/main`.

- `make lint`: passed.
- `make test`: passed. The run started at load average 2.9 and ended at 7.7.
  - pytest: passed (4,577 tests).
  - Vitest: 1,250 passed and 5 expected failures. The ESLint-config test passed.
  - `npm --prefix web run build` and `check:no-eval`: passed.
- A first `make test` run stopped at 50 percent of pytest. The limit of the background job ended it, not a test failure. pytest of another packet ran at the same time.
- The ESLint-config test: this packet does not change the test or its limit. In round 6 it timed out at load average 7 to 9.
- `make security`: passed (Bandit clean, no known vulnerabilities).
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: passed. 116 passed, 11 skipped, 0 failed. The cleanup left nothing.
- `.github/scripts/validate_pr.py` (base `origin/main`, head `HEAD`): passed.

### The `walk-through` step "Add assignee"

- Round 3 had 2 failures at this step: 1 in the full run and 1 in 3 runs alone. The load average was 10 to 13 on 4 CPUs.
- Round 4, five runs alone on the branch base `02c519b`: 5 passed (load average 7 to 9).
- Round 4, five runs alone on this branch: 5 passed (load average 6 to 7).
- Round 4, full run on this branch: passed.
- The trace of the round 3 failure shows the order of events:
  - Playwright found Add enabled, then waited for a stable layout.
  - The live task reload of the title save (300 ms debounce) answered 73 ms before the click.
  - `TaskAssignees.tsx` turned Add off until the candidate list of the new task load arrived, 32 ms after the click.
  - The click hit the disabled button. No `POST` went out.
- `useLiveTask.ts` (packet 030) and `TaskAssignees.tsx` (packet 043) make this window. This packet changes neither file. No comment request ran in the window.
- The base did not fail in 5 runs at moderate load, so the runs do not show the race on the base. The trace shows a mechanism that the base has too. The follow-up stays.
