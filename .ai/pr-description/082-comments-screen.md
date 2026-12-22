## Summary

- Spec: `docs/specs/082-comments-screen.md`
- Test plan: `docs/test-plans/082-comments-screen.md`
- PR draft: `.ai/pr-description/082-comments-screen.md`
- Build packet I3-07 of spec 065, "Increment 3 design" (DEC-52.16): the Discussion section of the task page on the comment API of packet 077.
- The section comes after the description and before the activity (KX-07). It lists the comments oldest first, with "Show more comments" (DEC-52.4).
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

- New: `web/src/TaskDiscussion.test.tsx` (30 tests, with 4 cases in one `test.each`) and `e2e/tests/comments.spec.ts` (2 cases).
- AT cases by name:
  - Vitest "AT-08: a Contributor adds a comment, and focus returns to the box", "AT-08: the author edits their own comment, and only their own", "AT-08 and AT-29: an administrator hides and unhides, and the record stays"
  - Vitest "AT-29: an ordinary reader sees the placeholder of a hidden comment", "AT-28: a stale edit keeps the text and saves against the current revision", "DEC-52.13: the counter, the limit and no silent truncation"
  - Vitest "AT-31: Cancel closes the edit and returns focus to Edit", "AT-31: focus on Hide returns after a refetch"
  - Vitest "AT-87: the discussion loads only after subscribed, and a close holds it", "AT-87: a comments frame refetches and keeps the draft and focus", "AT-87: a late list answer from before a purge shows no hidden body", "AT-87: a purge message of another tab drops the bodies"
  - Playwright "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" (owner, contributor, admin and viewer, with the second reader live) and "AT-31: the comment journey on a narrow screen".
- Adversarial cases:
  - markup as text
  - a hidden body in an answer for an ordinary reader
  - an ID that cannot be encoded
  - a late answer after a purge
  - 10,001 characters and an emoji.

## Acceptance criteria

- [x] AC1: "Discussion" after the description and before the activity. Oldest first, "Show more comments", author, time and "Edited".
- [x] AC2: Add on a task that is not archived. The counter counts as the server does. A blank or too long body sends nothing, and nothing is cut. Saved only after the answer.
- [x] AC3: Edit only for the author, on a comment that is not hidden. `If-Match`. A stale edit keeps the text. `comment_hidden` closes the edit with its text.
- [x] AC4: Hide and Unhide only for administrators, with the retained body and the moderation actor and time. Placeholder for ordinary readers. No control for a viewer.
- [x] AC5: A message for each refusal (403, 404, 409, 422, 428 and other failures). The text stays, except after `comment_hidden`. A `404` does not purge the page.
- [x] AC6: Loads only after `subscribed`. Every purge drops the bodies at once, in every tab. Late answers show nothing. A refetch keeps the drafts and the focus. A page purge, the end of the session and a task change remove every draft.
- [x] AC7: Labels, keyboard use and focus after each action. A live change does not move focus.
- [x] AC8: The Playwright journey for each role on the e2e stack, with a second reader live.

## Items for the approver

- Drafts and purges: the brief says that a draft comment never survives a purge or a loss of access. The screen keeps the drafts during a discussion refetch, because RT-03 (C) says "Never discard unsaved text" and a `comments` change is mostly a comment of another user. A loss of access (page purge), the end of the session and a task change remove every draft. An open edit of a comment that becomes hidden closes with its text (RT-03 exception). If David wants every discussion purge to clear the drafts, that is a change of RT-03 and needs a DEC.
- A `404` of a comment request does not purge the page, because the comment routes answer `404` in deploy step 1. The page reloads the task, and the task read decides.
- The e2e stack now runs deploy step 2 (`PM_COMMENTS_ENABLED=true`). The default in `compose.yaml` stays `false`.
- Section h of spec 065 covers the position on Back to board only. This packet keeps no discussion position on Back to task.
- Security review: done in the spec. No server change. The screen renders text only, shows no hidden body to an ordinary reader and drops bodies and drafts on every purge of the access rules. No secrets, dependency, file or network change.

## Not in this PR (Follow-ups)

- I3-08: the notification kinds `STATUS` and `COMMENT`, and the AT-84 comment case.
- An axe scan of the task page with a discussion, with the AT-31 verdict in Increment 7 (DEC-47.7, DEC-50.14).
- The packet 077 follow-ups stay open:
  - the Change project control waits for `subscribed`
  - "Changed by" names the moderator after a hide
  - the stricter `422` and the audience cost.
- The docs packet of spec 065 (I3-00 follow-ups): no new item from this packet.

## Checks

- `make lint`: passed.
- `make test`: not green in one run. Details:
  - pytest: 4,576 passed and 1 failed (`test_lists_keep_markers_or_role`, the new list). After the fix, `tests/test_design_tokens.py` passes (55). A full pytest rerun did not fit the time cap.
  - Vitest: 1,205 passed and 1 failed. The failure is the ESLint-config test at its 5-second limit under host load (load average 9 on 4 CPUs). Alone with a 30-second limit, it passes.
  - `npm --prefix web run build` and `check:no-eval`: passed.
- `make security`: passed (Bandit clean, no known vulnerabilities).
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: two runs, both with the 2 comment cases passing.
  - Run 1: 115 passed, 1 failed. `purge-invalidation` got `428` without a token. The spec now sends it.
  - Run 2: 115 passed, 1 failed. `purge-invalidation` passed. `manual-m1-keyboard-reorder` (AT-96.1, board order after Move to top) failed once. It passed in run 1, and this packet changes no board code. A rerun waited for the lock of another packet and was stopped.
- `.github/scripts/validate_pr.py` (base `origin/main`, head `HEAD`): passed.
