# Test Plan: comments-screen

Path: `docs/test-plans/082-comments-screen.md`

## What changed

- `web/src/TaskDiscussion.tsx` (new): the Discussion section, its writes, refusals, focus and drafts.
- `web/src/DiscussionComment.tsx` (new): one comment, the placeholder, the markers and the controls.
- `web/src/CommentForm.tsx` (new): the text box, the counter and the local checks.
- `web/src/useDiscussion.ts` (new): the comment pages under the purge rule of packet 077.
- `web/src/commentsApi.ts` (new): the five comment routes of packet 077.
- `web/src/TaskDetail.tsx`: the section in the KX-07 order. `web/src/styles/index.css`: the section styles.
- `web/src/useDiscussionFocus.ts` and `useDiscussionWrites.ts` (round 2): the focus rules and the writes, split out of `TaskDiscussion.tsx`.
- `web/src/testSupport.ts`: an empty comment page for the tests that do not name the comment route.
- `e2e/tests/comments.spec.ts` (new), `e2e/playwright.config.ts` (project `comments`), `e2e/run_e2e.py` (deploy step 2 on the e2e stack) and `tests/test_e2e_runner.py`.
- `e2e/tests/purge-invalidation.spec.ts`: the API move sends the preview token (deploy step 2). `tests/test_design_tokens.py`: the list `comments`.

## Acceptance tests (06)

| AT | Part | Level | Test |
|---|---|---|---|
| AT-08 | A Contributor adds and edits their own comment. Another ordinary user cannot edit it. An administrator hides it and the record stays. Viewers cannot comment | Web, browser | Vitest "AT-08: a Contributor adds a comment, and focus returns to the box", "AT-08: the author edits their own comment, and only their own", "AT-08 and AT-29: an administrator hides and unhides, and the record stays", "CO-01: a Portfolio viewer gets no comment controls". Playwright "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" |
| AT-09 (P) | Comment part: a comment added through the project board shows the same discussion through the team board | Browser | Playwright step "AT-09: the owner opens the task from the team board and reads the same discussion" |
| AT-29 | An ordinary reader sees a placeholder. An administrator sees the retained body with the moderation actor and time | Web, browser | Vitest "AT-29: an ordinary reader sees the placeholder of a hidden comment", "AT-08 and AT-29: ...". Playwright steps "AT-08, AT-29: the administrator hides the comment" and "AT-29: both ordinary readers get the placeholder with no reload" |
| AT-31 | Comment journey (DEC-47.7): keyboard, simple pointer, focus and the narrow screen | Web, browser | Vitest "AT-31: Cancel closes the edit and returns focus to Edit", "AT-31: focus on Hide returns after a refetch". Playwright keyboard steps and "AT-31: the comment journey on a narrow screen" |
| AT-28 | Regression: a stale comment edit keeps the text and shows the current comment | Web | "AT-28: a stale edit keeps the text and saves against the current revision" |
| AT-37 (P) | Regression: no silent truncation at the comment limit | Web | "DEC-52.13: the counter, the limit and no silent truncation" |
| AT-87 | Regression: a hidden comment leaves the open page at once, also with a late answer | Web | "AT-87: a comments frame refetches and keeps the draft and focus", "AT-87: a late list answer from before a purge shows no hidden body", "AT-87: a purge message of another tab drops the bodies", "AT-87: the discussion loads only after subscribed, and a close holds it" |

## Acceptance criteria coverage

- AC1:
  - "KX-07: the Discussion section sits between the description and the activity"
  - "DEC-52.4: oldest first, and Load more adds the next page"
  - "the counts use the singular for one"
  - "one shown of many uses the singular verb".
- AC2: "AT-08: a Contributor adds a comment, and focus returns to the box", "DEC-52.13: the counter, the limit and no silent truncation".
- AC3:
  - "AT-08: the author edits their own comment, and only their own"
  - "AT-28: a stale edit keeps the text and saves against the current revision"
  - "an edit of a comment that an administrator hid closes with its text".
- AC4:
  - "AT-08 and AT-29: an administrator hides and unhides, and the record stays"
  - "AT-29: an ordinary reader sees the placeholder of a hidden comment"
  - "CO-01: a Portfolio viewer gets no comment controls"
  - "LIF-03: an archived task offers no add and no edit, and hide stays".
- AC5:
  - "an add refused with %i keeps the draft" (4 cases: 403, 404, 428, 500)
  - "an add refused with 422 shows the server message at the box"
  - "an edit refused with 403 keeps the text"
  - "a hide refused with 403 names the rule"
  - "a comment list 404 does not purge the task page".
- AC6:
  - "AT-87: the discussion loads only after subscribed, and a close holds it"
  - "AT-87: a comments frame refetches and keeps the draft and focus"
  - "AT-87: a late list answer from before a purge shows no hidden body"
  - "AT-87: a purge message of another tab drops the bodies"
  - "an open edit survives a refetch and closes when its comment is hidden"
  - "AC-29: a page purge removes the discussion and every draft"
  - "a task switch drops the discussion and its draft"
  - "Load more does not stay off after a write ends during its request".
- AC6, `web/src/DiscussionSession.test.tsx`:
  - "AC-29: sign-out removes the discussion and every comment draft"
  - "AC-29: an account switch removes the drafts of user A, and they do not return"
  - "AC-29: a session expiry removes the discussion and every comment draft".
- AC7: these tests, with the late answers released after React rendered:
  - "AT-31: Cancel closes the edit and returns focus to Edit"
  - "AT-31: focus on Hide returns after a refetch"
  - "AT-31: after Hide, focus waits for the late list and lands on Unhide"
  - "AT-31: a refused add returns focus to the box"
  - "AT-31: a refused edit returns focus to the edit box"
  - "AT-31: an edit closed by comment_hidden moves focus to the message"
  - "AT-31: a refused %s returns focus to the pressed control" (Hide and Unhide)
  - "AT-31: Load more moves focus to the first added comment"
  - the focus checks in the AC2 to AC4 tests (`pressEnter` on each control).
- AC8: `e2e/tests/comments.spec.ts` (2 cases). `tests/test_e2e_runner.py`: `test_env_file` and `test_e2e_compose_model` check `PM_COMMENTS_ENABLED=true` on the e2e stack.

## Round 3 coverage

- AC2 and AC4, one request for each press:
  - "a second Add while the list refetches sends one POST"
  - "a second Save while the list refetches sends one PATCH and shows no conflict"
  - "a second %s while the list refetches sends one request" (Hide and Unhide).
- AC3: "AT-28: after a conflict, Cancel and Edit save against the current revision".
- AC6, an open edit after a purge:
  - "a purge with %s closes an unchanged edit and shows no old body" (3 cases)
  - "a purge keeps a changed edit, which closes when the list shows the comment hidden"
  - "an open edit beyond the 200 refetched comments stays on screen".

## Round 4 coverage

- AC5, refusals of edit and hide: "a %s refused with %i shows its message" (edit 404, 422 and 500, hide 404 and 500).
- AC6 and AC7, failed loads:
  - "a failed refetch after an own write keeps the list, and Try again reloads it"
  - "a failed list after a purge shows no old list, and Try again loads it"
  - "a Try again that fails again keeps focus on Try again"
  - "a failed Load more keeps the shown pages".

## Refusal coverage

| Action | Refusal | Test |
|---|---|---|
| Add | 403, 404, 428, 500 | "an add refused with %i keeps the draft" |
| Add | 422 | "an add refused with 422 shows the server message at the box" |
| Add | blank, too long | "DEC-52.13: the counter, the limit and no silent truncation" |
| Edit | 403 | "an edit refused with 403 keeps the text" |
| Edit | 404, 422, 500 | "a %s refused with %i shows its message" |
| Edit | 409 `revision_conflict` | "AT-28: a stale edit keeps the text and saves against the current revision" |
| Edit | 409 `comment_hidden` | "an edit of a comment that an administrator hid closes with its text" |
| Hide | 403 | "a hide refused with 403 names the rule" |
| Hide | 404, 500 | "a %s refused with %i shows its message" |
| Hide, Unhide | 403 with focus | "AT-31: a refused %s returns focus to the pressed control" |
| Unhide | 404, 500 | "a %s refused with %i shows its message" |

## Round 6 coverage

- AC5 and AC6, a refetch after an answer that says the server state changed:
  - `comment_hidden`: "an edit of a comment that an administrator hid closes with its text" (second list read, placeholder, no old body)
  - `404` of edit, hide and unhide: "a %s refused with %i shows its message" (second list read and task read)
  - `404` of add: "an add refused with %i keeps the draft" (task read)
  - `revision_conflict`: "AT-28: after a conflict, Cancel and Edit save against the current revision" (second list read).
- AC7: "AT-31: a focus target that is gone after a reload ends at the heading".

## Round 7 coverage

- AC5 and AC6, a failed save after a purge closed the edit during the save:
  - "a %s answer after a purge keeps the purged edit closed" (403, 422, 500 and a network failure). The edit stays closed, the purged body does not return, and focus goes to the message.
  - "a failed save after a purge keeps the changed text and no old body" (500 on an edit with changed text).
- AC2, the limit of DEC-52.13: "DEC-52.13: a body of %i characters sends %i POST". 10,000 characters send one `POST` with that body. 10,001 characters send nothing.
- AC5, an edit refused with `428`: "a %s refused with %i shows its message".

## Adversarial cases

- A comment body with HTML markup renders as text. No element comes from it ("a comment body with markup is text").
- An answer holds a body with `hidden: true` for an ordinary reader. The screen still shows the placeholder ("AT-29: an ordinary reader sees the placeholder of a hidden comment").
- A comment ID that `encodeURIComponent` cannot encode sends no request ("an edit of a comment with a broken ID sends nothing").
- A purge while the first list read is in flight. The late answer holds a hidden body and shows nothing ("AT-87: a late list answer from before a purge shows no hidden body").
- A body of 10,001 characters, an emoji and a body of white space only ("DEC-52.13: ...").
- A conflict answer with a hidden body and a moderation actor for an ordinary reader. Neither shows ("an ordinary reader sees no hidden conflict text and no moderator").

## Commands

- `npm --prefix web test`, `npm --prefix web run typecheck`, `npm --prefix web run lint`.
- `make lint`, `make test`, `make security`, `make changelog-check`.
- `flock /dev/shm/pm-e2e.lock make e2e-dev` (Playwright project `comments` on the throwaway stack).

## Not covered here

- The AT-84 comment case and the comment notifications: I3-08.
- The AT-31 screen-size and WCAG 2.2 verdict: Increment 7 (DEC-47.7, DEC-50.14). The axe scan of the task page with a discussion is a follow-up.
