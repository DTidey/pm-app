# Add the Discussion section to the task page

**Spec file:** `docs/specs/082-comments-screen.md`  
**Spec slug:** comments-screen  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-22

## Problem statement

- Packet 077 (I3-06) added the comment API. The task page has no screen for it yet.
- Users must read, add, edit, hide and unhide comments on the task page (CO-01, AC-09, KX-07).
- This packet is the build packet I3-07 of `docs/specs/065-increment-3-design.md`. DEC-52.16 approves that design and its build plan.
- The build plan pairs I3-07 with I3-08. I3-08 waits for I3-05, so this packet runs alone.
- Goal: the Discussion section with its states and refusals. The purge rules of packet 077 apply to it. The packet also adds the comment journeys of AT-08, AT-29 and AT-31.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CO-01 | C / P | `docs/requirements/01-work-management.md` | The screen for add, read, own edit and hide. P part: plain text with author, time and the "Edited" marker |
| AC-09 | C | `docs/requirements/03-access-control.md` | Controls only for the actors that the rule names. Administrators see the retained body |
| AC-27 | C | `docs/requirements/03-access-control.md` | Rule 10: an ordinary reader sees a placeholder for a hidden comment, never a body |
| AC-29 | C | `docs/requirements/03-access-control.md` | Rules 3 and 4: the discussion follows the purge of packet 077. A page purge removes every draft |
| KX-07 | C | `docs/requirements/01-work-management.md` | "Discussion" after the description and before the activity. Pending, saved, denied and conflict states. Unsaved text is kept |
| RT-03 | C | `docs/requirements/01-work-management.md` | A live change keeps the unsaved text. The exception for unreadable data closes an edit of a hidden comment |
| LIF-03 | C | `docs/requirements/01-work-management.md` | No add box and no Edit on an archived task. Hide stays |
| DEC-52.3 | C | `docs/requirements/07-decision-register.md` | Edit by the author with no time limit. No delete. Hide and unhide by administrators |
| DEC-52.4 | C | `docs/requirements/07-decision-register.md` | "Oldest first, with Load more at the end". The button is "Load more comments" |
| DEC-52.13 | C | `docs/requirements/07-decision-register.md` | At most 10,000 characters, with a counter |
| DEC-52.16 | C | `docs/requirements/07-decision-register.md` | Builds I3-07 of the approved plan |
| DEC-47.7 | C | `docs/requirements/07-decision-register.md` | The comment journey of AT-31 |

Acceptance tests: AT-08 (screen part), AT-09 (P, comment part), AT-29 (screen part) and AT-31 (comment journey, DEC-47.7). Also the regressions AT-28, AT-37 and AT-87 on the new screen.

## Scope

In scope:

- `web/src/TaskDiscussion.tsx`, `DiscussionComment.tsx`, `CommentForm.tsx`, `useDiscussion.ts`, `useDiscussionFocus.ts`, `useDiscussionWrites.ts` and `commentsApi.ts` (new).
- `web/src/TaskDetail.tsx`: the section in the KX-07 order. `web/src/styles/index.css`: the section styles.
- `web/src/testSupport.ts`: an empty comment page for the tests that do not name the comment route.
- Vitest tests and one Playwright spec (`e2e/tests/comments.spec.ts`).
- `e2e/run_e2e.py`: the e2e stack runs deploy step 2 (`PM_COMMENTS_ENABLED=true`).

Out of scope / non-goals:

- I3-08: the notification kinds `STATUS` and `COMMENT` and the AT-84 comment case.
- I3-05: the live team board. No change in `api/src/pm/live/` or in the board live code.
- Any API change, migration or new dependency.
- Changes to the requirement documents, the register and spec 065.
- The follow-ups of packet 077.

## Assumptions

- The KX-07 discussion row of the acceptance mapping places the section in the KX-07 order. Section h of spec 065 covers the position on Back to board only. So this packet keeps no discussion position.
- The API answers `428 if_match_required` only without `If-Match`. The client always sends it. `api.ts` maps a `428` to the general failure, and this packet does not change `api.ts`.
- The comment routes also answer `404` in deploy step 1 (packet 077). So a `404` of a comment request does not purge the page. The page reads the task again, and the task read decides.

## Proposed behavior / API

### Section

- The heading "Discussion" follows the description and its editor. The activity follows the section.
- The list is oldest first, with 50 comments for each page.
- "Load more comments" adds the next page with the cursor of the API.
- The label follows DEC-52.4 ("Load more") in the form of the activity button "Show more activity".
- Each comment shows the author, the server time in UTC and the "Edited" marker when `edited_at` is set.
- The text renders as text, never as HTML.
- A state line says "Loading the discussion.", "No comments yet.", "N comments." or "N of M comments are shown.".

### Roles

| Actor | Add | Edit | Hide and unhide | Hidden comment |
|---|---|---|---|---|
| Contributor | Yes, on a task that is not archived | Own comments that are not hidden, on a task that is not archived | No | Placeholder |
| Service administrator | Yes, on a task that is not archived | Own comments, as a Contributor | Yes, in every state | Retained body, "Hidden" and the moderation actor and time |
| Portfolio viewer | No | No | No | The task page answers "not found" (AC-02) |

- The server decides every request. The screen only hides the controls that a role cannot use.
- The placeholder is "An administrator hid this comment.". It names the author and the time and no body.
- A hidden comment that an answer returns with a body still shows the placeholder to an ordinary reader.
- For an administrator, a comment that was hidden before shows "Last hidden by <name>, <time>".

### Add and edit

- The text box has a label ("Add a comment" or "Edit comment") and a counter "N of 10,000 characters".
- The counter counts code points, as the server does.
- The box has no `maxLength`, so a paste is never cut (AT-37).
- A blank body or a body over 10,000 characters shows an error at the box and sends nothing.
- Pending shows "Saving.". The saved message shows only after the server answers.
- After an add, the box empties and gets focus. After an edit, focus returns to the Edit button of the comment.
- Cancel closes the edit with no request, and focus returns to Edit.

### Focus after each action (AT-31)

| Action | Focus after an ok answer | Focus after a refusal |
|---|---|---|
| Add | The add box | The add box |
| Edit (open) | The edit box | Not used |
| Save an edit | Edit of the comment, after the refetched list | The edit box. After `comment_hidden`: the message |
| Cancel | Edit of the comment | Not used |
| Hide | Unhide, after the refetched list | Hide |
| Unhide | Hide, after the refetched list | Unhide |
| Load more | The first comment of the added page | Load more, or the message when the list failed |
| A refetch closes an edit | The message | Not used |

- A focus target waits until it is in the page and enabled. A write waits for its refetched list before it moves focus.
- Once the list shows, a missing target resolves at once. Focus goes to the comment, the requested fallback or the heading "Discussion". No request stays pending.
- A write stays pending until its refetched list arrives. Its box and its buttons stay off in that window, so no second press sends the same write again.
- After a `revision_conflict`, the section also refetches the list. So a new edit starts from the current text and revision.
- After `409 comment_hidden` and after a `404` of an edit, a hide or an unhide, the section also refetches the list. A hidden or gone comment then leaves the screen with no live frame. The page also reads the task again after a `404`.
- When the control is gone, focus goes to the comment, or to the message after a refusal.
- An edit sends the comment `revision` in `If-Match`.

### Hide and unhide

- "Hide" and "Unhide" buttons for administrators. Each accessible name names the author and the time of the comment.
- After a hide, focus moves to Unhide. After an unhide, focus moves to Hide.

### Refusals

| Answer | Add | Edit | Hide or unhide |
|---|---|---|---|
| 403 | "You cannot comment on this task. The task is possibly closed, or your access changed." Text kept | "You cannot edit this comment. ..." Text kept | "Only service administrators can hide and unhide comments." |
| 404 | "The discussion is not available." Text kept. The page reads the task again | "This comment is not available." Text kept | "This comment is not available." |
| 409 `revision_conflict` | Not used | The text stays. The current text shows. The next save sends the current revision | Not used |
| 409 `comment_hidden` | Not used | The edit closes, and its text goes (RT-03 exception) | Not used |
| 422 | The server message at the box. Text kept | The same | Not used |
| 428 and other failures | "The comment was not saved. Try again." Text kept | The same | The same |

- Every write goes through the page write guard of packet 019. One write runs at a time. The page reloads the task and the activity after the answer.
- A comment write never purges the page on `404`. The reload of the task decides.

### Failed loads

- A failed first load shows "The discussion could not be loaded." and a "Try again" button.
- A failed refetch keeps the list that the section showed, if no purge came since. The section adds "The discussion did not reload. The comments shown can be out of date." and "Try again".
- A failed Load more keeps the shown pages, with the same message and "Try again".
- After a purge, no old list shows. A failed load then shows the failure message and "Try again".
- A `404` replaces the list with "The discussion is not available." and reloads the task.
- "Try again" loads the list again. Focus goes to the heading "Discussion" after a load that works. Focus stays on "Try again" while the load fails.

### Purge rules (packet 077, AC-29)

- The section loads and shows comments only while `canShowDiscussion(taskId)` is true. That is only after a `subscribed` of the task.
- Every purge of the discussion drops the loaded pages at once. The purges are a `comments` change, a `view.refetch`, a purge message of another tab, a new `subscribed` and every close of the connection.
- An answer to a request from before a purge changes nothing. The check uses the load counter and the purge generation of the task.
- A new load after a purge asks for as many comments as the section showed, at most 200.
- The text of the add box and of an open edit stays during a refetch (RT-03). Both forms stay mounted, so a live change does not move focus or interrupt input (AT-31).
- A focused control of the list gets focus back after the refetch.
- An open edit closes, and its text goes, when the refetched comment is hidden, or when a complete list no longer holds it. A purge also drops the current text of a conflict.
- A purge closes an open edit whose text still equals the body that opened it. This applies also when the refetch fails, answers `404` or waits. So the box never shows a body that a hide made unreadable. The section says "The discussion changed, so the edit with no changes closed.".
- An open edit with changed text stays as unsaved input after a purge. The body that opened it leaves memory.
- A save answer applies to the edit on the screen when the answer arrives, not to the edit at submit. An edit that a purge closed during the save stays closed. A refusal then shows its message, and focus goes to the message.
- An open edit whose comment is not in the loaded pages shows after them. A refetch loads at most 200 comments, so this case is possible. The form never disappears while the edit is open.
- These events remove the add draft and an open edit:
  - a page purge, that is a loss of access (AC-29 rule 3)
  - sign-out, an account switch and a session expiry
  - a change of the task.
- An open edit also goes when its comment becomes hidden or gone. The add draft stays.
- These events keep the add draft and an open edit with changed text:
  - a `comments` change and a `view.refetch`
  - a purge message of another tab
  - a reconnect and a new `subscribed`.
- The same events close an open edit with no changes.

## Acceptance criteria

- AC1: The task page shows "Discussion" after the description and before the activity. The list is oldest first and pages with "Load more comments". Each comment shows the author, the time and the "Edited" marker.
- AC2: A Contributor or administrator adds a comment on a task that is not archived. The counter counts characters as the server does. A blank body or a body over 10,000 characters sends nothing, and the text is never cut. The saved state shows only after the server answers.
- AC3: Only the author sees Edit, on a comment that is not hidden, on a task that is not archived. The edit sends `If-Match`. A stale edit keeps the text and shows the current text. An edit of a hidden comment closes and discards its text.
- AC4: Only an administrator sees Hide and Unhide. The administrator sees the retained body, "Hidden" and the moderation actor and time. An ordinary reader sees the placeholder and never a body. A Portfolio viewer sees no control.
- AC5: Each refusal (403, 404, 409, 422, 428 and other failures) shows its message. The text stays, except after `comment_hidden`. A `404` of a comment request does not purge the page.
- AC6: The section loads only after a `subscribed` of the task. Every purge of packet 077 drops the shown bodies at once, in every tab. A late answer from before a purge shows nothing. A refetch keeps the drafts and the focus. A page purge, the end of the session and a task change remove every draft.
- AC7: Every control has a label and works with the keyboard. Focus moves to a defined control after each action. A live change does not move focus.
- AC8: On the e2e stack, the Playwright journey covers AT-08, AT-29, AT-31 and the comment part of AT-09. It uses the author, a second Contributor, an administrator and a Portfolio viewer. A second reader sees the hide and the unhide with no reload.

## Security considerations

- Auth/authz impact: no server change. The screen shows controls only for the actors of AC-09 and LIF-03. The server checks every request in its transaction (AC-28).
- Input handling or injection risk: the comment body renders as React text, never as HTML. A test renders markup as text. An ID that `encodeURIComponent` cannot encode sends no request.
- Secrets or credential handling: none. Writes send the CSRF token of the session, as every write does.
- Data exposure or privacy impact:
  - an ordinary reader never sees a hidden body, also when an answer holds one
  - the section drops the bodies at once on every purge of packet 077, and drops late answers
  - an open edit of a comment that becomes hidden closes, and its text goes
  - every draft leaves memory with the page purge and the end of the session.
- File system access impact: none.
- Network or external service impact: none. The e2e stack turns on the comment routes for the throwaway run only.
- Dependency or supply-chain impact: none. No new package.

## Edge cases

- Another user adds a comment while the user types. The list refetches, and the draft and the focus stay.
- An administrator hides a comment while its author edits it. The edit closes after the refetch, or at the save with `409 comment_hidden`.
- A comment was edited in another tab. The save gets `409 revision_conflict`. The text stays and the next save replaces the current text.
- The comment routes are off (deploy step 1). The section says "The discussion is not available." and the task stays.
- A body of exactly 10,000 characters is valid. A body of 10,001 characters is refused on the screen. An emoji counts as one character.
- The page has no live client. The section stays "Loading the discussion.", as the link preview of packet 077 does.

## Test guidance

- AC1 -> `web/src/TaskDiscussion.test.tsx`:
  - "KX-07: the Discussion section sits between the description and the activity"
  - "DEC-52.4: oldest first, and Load more adds the next page"
  - "the counts use the singular for one"
  - "one shown of many uses the singular verb".
- AC2 -> "AT-08: a Contributor adds a comment, and focus returns to the box", "DEC-52.13: the counter, the limit and no silent truncation".
- AC3 -> these tests:
  - "AT-08: the author edits their own comment, and only their own"
  - "AT-28: a stale edit keeps the text and saves against the current revision"
  - "an edit of a comment that an administrator hid closes with its text".
- AC4 -> these tests:
  - "AT-08 and AT-29: an administrator hides and unhides, and the record stays"
  - "AT-29: an ordinary reader sees the placeholder of a hidden comment"
  - "CO-01: a Portfolio viewer gets no comment controls"
  - "LIF-03: an archived task offers no add and no edit, and hide stays".
- AC6 session tests -> `web/src/DiscussionSession.test.tsx`:
  - "AC-29: sign-out removes the discussion and every comment draft"
  - "AC-29: an account switch removes the drafts of user A, and they do not return"
  - "AC-29: a session expiry removes the discussion and every comment draft".
- AC5 -> these tests:
  - "an add refused with %i keeps the draft" (403, 404, 428, 500)
  - "an add refused with 422 shows the server message at the box"
  - "an edit refused with 403 keeps the text"
  - "a hide refused with 403 names the rule"
  - "a comment list 404 does not purge the task page".
- AC6 -> these tests:
  - "AT-87: the discussion loads only after subscribed, and a close holds it"
  - "AT-87: a comments frame refetches and keeps the draft and focus"
  - "AT-87: a late list answer from before a purge shows no hidden body"
  - "AT-87: a purge message of another tab drops the bodies"
  - "an open edit survives a refetch and closes when its comment is hidden"
  - "AC-29: a page purge removes the discussion and every draft"
  - "a task switch drops the discussion and its draft"
  - "Load more does not stay off after a write ends during its request"
  - "an ordinary reader sees no hidden conflict text and no moderator".
- AC7 -> these tests:
  - "AT-31: Cancel closes the edit and returns focus to Edit"
  - "AT-31: focus on Hide returns after a refetch"
  - "AT-31: after Hide, focus waits for the late list and lands on Unhide"
  - "AT-31: a refused add returns focus to the box"
  - "AT-31: a refused edit returns focus to the edit box"
  - "AT-31: an edit closed by comment_hidden moves focus to the message"
  - "AT-31: a refused %s returns focus to the pressed control" (Hide and Unhide)
  - "AT-31: Load more moves focus to the first added comment"
  - the focus checks of the AC2 to AC4 tests.
- AC8 -> `e2e/tests/comments.spec.ts`:
  - "AT-08, AT-09, AT-29, AT-31: the comment journey of each role"
  - "AT-31: the comment journey on a narrow screen".
- AC8 -> `tests/test_e2e_runner.py`: `test_env_file` and `test_e2e_compose_model`.

## Decision log

- 2026-12-22: The drafts stay during a refetch of the discussion. RT-03 (C) says "Never discard unsaved text". A `comments` change names no comment, so most refetches are not an access loss. The drafts go with the page purge, the end of the session and a task change. An open edit goes when its comment becomes hidden or gone (the RT-03 exception for unreadable data).
- 2026-12-22: A `404` of a comment request does not purge the page. The comment routes answer `404` in deploy step 1 while the task stays readable. The task reload decides the access loss.
- 2026-12-22: The open edit keeps the ID, revision, author and times of its comment, never the body. During a refetch, the list then shows only the edit, so the text box stays mounted and keeps focus.
- 2026-12-22: The e2e stack runs deploy step 2. The comment journey needs the comment routes. The setting is for the throwaway stack only.
- 2026-12-22 (round 2): the button is "Load more comments". DEC-52.4 says "Load more". The activity list names its button "Show more activity", so the label adds the noun in the same form.
- 2026-12-22 (round 2): a write waits for its refetched list before it moves focus. A focus target waits until it is enabled. A refusal returns focus to the box or the pressed control.
- 2026-12-22 (round 2): the conflict text and the moderation actor follow the rule of a hidden body. Only an administrator sees them.
- 2026-12-22 (round 3): a write stays pending until its refetched list arrives. A second press before that sends nothing, so no duplicate comment and no false conflict appear.
- 2026-12-22 (round 3): a purge closes an open edit with no changes. The refetch can fail or wait, and the box must never keep a body that a hide made unreadable.
- 2026-12-22 (round 3): an open edit outside the refetched 200 comments shows after them. A `revision_conflict` refetches the list.
- 2026-12-22 (round 4): a failed refetch keeps a list with no purge since its load, as `useTaskPage.ts` keeps the task. A purge always drops the list. "Try again" gives a way back after every failed load.
- 2026-12-22 (round 6): every answer that says the server state changed refetches the list: ok, `revision_conflict`, `comment_hidden` and `404`. A focus request with a missing target ends at the heading.
- 2026-12-22 (round 7): a failed save after a purge keeps the purged edit closed. Each write answer updates the current state, so a purged body never returns.
