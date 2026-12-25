# Increment 3 manual sessions (AT-31 comment journey)

| | |
|---|---|
| **Document** | `docs/reviews/increment-3-manual-sessions.md` |
| **Packet** | 118 (`docs/specs/118-i3-acceptance-run.md`) |
| **Acceptance commit** | `c702e18` |
| **Cases** | AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17 (catalogue section 12) |
| **Status** | Not run. David Tidey runs the sessions and fills in the result fields |

This script holds every manual case of `docs/acceptance/increment-3-catalogue.md`, section 12. The run record `docs/reviews/increment-3-catalogue-run.md` shows these cases as "Manual pending". A later docs packet copies the results into the run record.

The catalogue names the local stack. This script uses the demo, because David runs the sessions there. The demo must run the acceptance commit `c702e18` or a later commit of main. Write the commit in the session fields.

## Set-up

1. Open `https://pm-demo.tidey.com` and pass Cloudflare Access with your own account.
2. Select "Sign in". Dex shows its login form. Sign in as a synthetic user of README.md, "Synthetic users".
3. Use two browsers, or two browser profiles, each 1280 CSS pixels wide:
   - Browser A: Microsoft Edge, signed in as `admin`.
   - Browser B: Microsoft Edge, signed in as `contributor`.
4. In both browsers, open "Website relaunch", then the task "Write the style guide". The task page shows the "Discussion" section.
5. If the task page shows no "Discussion" section, the comment routes are off (`PM_COMMENTS_ENABLED=false`). Stop and write "Not run: comments off" in each result field.
6. Fill in the session fields before the first session. Write "Pass" or "Fail" for each step. A Fail gets a short note of the fault.

The comment controls, as `web/src/TaskDiscussion.tsx`, `web/src/CommentForm.tsx` and `web/src/DiscussionComment.tsx` name them:

| Control | Visible text (pointer) | Accessible name (screen reader) |
|---|---|---|
| Box for a new comment | Label "Add a comment" | "Add a comment" |
| Save of a new comment | "Add comment" | "Add comment" |
| Edit of a comment | "Edit" | "Edit the comment of <author>, <time>" |
| Box of an open edit | Label "Edit comment" | "Edit comment" |
| Save of an edit | "Save comment" | "Save comment" |
| Hide of a comment | "Hide" | "Hide the comment of <author>, <time>" |
| Unhide of a comment | "Unhide" | "Unhide the comment of <author>, <time>" |

- `<author>` is the display name of the comment author. `<time>` is the creation time of the comment, for example "2026-12-25 16:40 UTC".
- The task can hold other comments. Each step names its comment by its text. Use the control in the list item of that comment.

| Session field | Value |
|---|---|
| Date (YYYY-MM-DD) | |
| Commit on the demo | |
| Browser and version, browsers A and B | |
| Device and operating system | |
| Screen reader and version (S5) | |

## S1. AT-31.10: comment journey, keyboard only, Contributor (C, DEC-11, SC-08)

In browser B, do not use the pointer. Use only Tab, Shift+Tab, Enter and Space.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Move to the box "Add a comment". Type "Keyboard comment". Activate "Add comment" | The comment "Keyboard comment" shows in the list with the author and the time. The focus returns to the box "Add a comment" and stays visible | | |
| 2 | On the comment "Keyboard comment", move to "Edit" (accessible name "Edit the comment of <author>, <time>") and activate it | The box "Edit comment" opens with the text "Keyboard comment". The focus is in the box | | |
| 3 | Change the text to "Keyboard comment, edited". Activate "Save comment" | The comment shows "Keyboard comment, edited" and the "Edited" marker. The focus stays visible | | |

## S2. AT-31.11: hide and unhide, keyboard only, administrator (C, DEC-11, SC-08)

In browser A, use only the keys of S1. Refresh the task page first, so it shows the comment "Keyboard comment, edited".

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | On the comment "Keyboard comment, edited", move to "Hide" (accessible name "Hide the comment of <author>, <time>") and activate it | The comment stays in the list with the "Hidden" marker and "Hidden by", with the name and the time | | |
| 2 | On the same comment, move to "Unhide" (accessible name "Unhide the comment of <author>, <time>") and activate it | The "Hidden" marker goes. The comment shows "Last hidden by", with the name and the time | | |

## S3. AT-31.12: comment journey, simple pointer, Contributor (C, DEC-11, SC-08, KX-10)

In browser B, select every control with one click of a mouse or a touchpad. Do not drag. Use the keyboard only to type the comment text.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | Click the box "Add a comment". Type "Pointer comment". Click "Add comment" | The comment "Pointer comment" shows in the list, with no drag | | |
| 2 | On the comment "Pointer comment", click "Edit" (accessible name "Edit the comment of <author>, <time>"). In the box "Edit comment", change the text to "Pointer comment, edited". Click "Save comment" | The comment shows "Pointer comment, edited" and the "Edited" marker, with no drag | | |

## S4. AT-31.13: hide and unhide, simple pointer, administrator (C, DEC-11, SC-08, KX-10)

In browser A, use single clicks only. Refresh the task page first, so it shows the comment "Pointer comment, edited".

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | On the comment "Pointer comment, edited", click "Hide" (accessible name "Hide the comment of <author>, <time>") | The comment shows the "Hidden" marker, with no drag | | |
| 2 | On the same comment, click "Unhide" (accessible name "Unhide the comment of <author>, <time>") | The "Hidden" marker goes, with no drag | | |

## S5. AT-31.17: screen reader and live announcements (P, UX-01, R-051)

Start NVDA in browser B. Both browsers show the task page of the set-up. Do three runs in this order:

- Run 1: NVDA and the keyboard. `<n>` is 1.
- Run 2: the keyboard only. `<n>` is 2.
- Run 3: the pointer only. `<n>` is 3.

In each run, B edits its own comment "Pointer comment, edited" of S3. After run 1, that comment shows "Edit during run 1". After run 2, it shows "Edit during run 2". After each step of browser A, note what NVDA says, where the focus is and whether the typed text is still there.

| Step | Action | Expected outcome | Result | Evidence or notes |
|---|---|---|---|---|
| 1 | In B, on the own comment of S3, activate "Edit" (accessible name "Edit the comment of <author>, <time>"). In the box "Edit comment", replace the text with "Edit during run <n>". Do not save | The box "Edit comment" holds "Edit during run <n>" | | |
| 2 | In A, add the comment "Live comment <n>" | In B, the focus and the typed text stay in the box "Edit comment". No announcement moves the focus or interrupts the input | | |
| 3 | In A, on the comment "Live comment <n>", activate "Hide" (accessible name "Hide the comment of <author>, <time>") | The same outcome as step 2 | | |
| 4 | In A, on the comment "Live comment <n>", activate "Unhide" (accessible name "Unhide the comment of <author>, <time>") | The same outcome as step 2 | | |
| 5 | In B, activate "Save comment" | The own comment shows "Edit during run <n>" and the "Edited" marker | | |

| Run | Result | Notes |
|---|---|---|
| NVDA and keyboard | | |
| Keyboard only | | |
| Pointer only | | |

## Results

| Session | Case | Result | Notes |
|---|---|---|---|
| S1 | AT-31.10 | | |
| S2 | AT-31.11 | | |
| S3 | AT-31.12 | | |
| S4 | AT-31.13 | | |
| S5 | AT-31.17 | | |

The Playwright test `e2e/tests/comments.spec.ts` "AT-08, AT-09, AT-29, AT-31: the comment journey of each role" covers a part of S1 and S2 in Chromium. It does not replace these sessions. No automated test checks the speech of S5.
