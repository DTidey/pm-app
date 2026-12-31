# Test Plan: written-updates-screen

Path: `docs/test-plans/160-written-updates-screen.md`

## What changed

- Web: the written updates section of the project page. It holds these parts:
  - the latest update and its age, and the list
  - the publish form
  - the correct, withdraw and restore Dialogs
  - the administrator list of withdrawn updates and the revisions Dialog.
- Web: `useLiveProject.ts` passes the change types of a window to `reload`. The project page reads the update lists on `updates` and `withdrawn`.
- No API change, no migration and no new dependency.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns AT-02 and AT-87 (screen) to I4-06.
- The Increment 4 catalogue assigns eight child cases to I4-06: AT-02.21, AT-02.22, AT-12.14, AT-12.20, AT-12.26, AT-38.47, AT-87.9 and AT-87.10.
- The test names hold these case IDs.

## Acceptance criteria coverage

The web tests are in `web/src/ProjectUpdates.test.tsx` and `web/src/ProjectUpdatesLive.test.tsx`. The browser test is `e2e/tests/project-updates.spec.ts`.

- AC1:
  - `AT-02.21: the section shows the latest update, its author and age, and the list newest first`
  - `AC1: a project with no published update shows No written update`
  - `ageText counts whole days and never goes below zero`
  - `AC1: Load more appends the next page of updates`
  - `AC1: a failed read shows a message, and Refresh reads the updates again`
  - `AC1: a denied update list shows no update`
  - `AC1: a Load more answer 403 and 503 shows its message` (two cases)
- AC2: `AT-12.14: a corrected update shows the Edited marker and keeps its publication time`.
- AC3:
  - `AT-38.47: a Portfolio viewer gets no update control`
  - `AT-02.22: a Contributor who is not the owner gets no update control`
  - `AC3: an archived project has no publish form, and the owner still corrects`
  - `AC3, AC6: an administrator on an archived project corrects, withdraws, restores and reads revisions`
  - `AC3: an administrator on an open project gets the publish form`
- AC4:
  - `AT-02.21: the owner publishes an update, and it shows as the latest written update`
  - `AC4: a blank or too long update is refused before the send and is not cut`
  - `AC4: 10,000 astral characters count as 10,000 and are sent`
  - `AC4: a publish answer 422, 403, 404 and 503 keeps the text` (four cases)
  - `AC4: a double press of Publish sends one request`
  - `AC4: a failed publish after a successful one does not show the old success text`
- AC5:
  - `AC5: the owner corrects an update with If-Match and a reason`
  - `AT-28: a stale correction keeps the input and saves on the current revision next`
  - `AT-28: a conflict with no current record takes the newer revision of the list reread`
  - `AC5: a correction answer 409 update_withdrawn, 404, 403, 422 and 503 shows its message` (five cases)
  - `AC5: the owner withdraws an update, and it leaves the list`
  - `AC5: a withdrawal answer 404, 403 and 503 shows its message` (three cases)
  - `AC5: after a successful correction the focus returns to Correct`
  - `AC5: Cancel on the Correct and Withdraw Dialog returns the focus to its opener` (two cases)
  - `AC5: a correction and a withdrawal answer 409 update_withdrawn keeps its message after the update leaves the list` (two cases)
  - `AC5: after an own withdrawal a failed reread shows neither the update nor its buttons`
  - `AC5: after a withdrawal answer 404 and a correction answer 409 update_withdrawn a failed reread does not show the update` (two cases)
- AC6:
  - `AC6: the owner gets no withdrawn list, no Restore and no Revisions`
  - `AT-12.26: an administrator reads a withdrawn update with its reason and restores it`
  - `AC6: an administrator reads the revisions of an update`
  - `AC6: Hide withdrawn updates closes the administrator list`
  - `AC6: the withdrawn list loads more and shows the empty state only on the last page`
  - `AC6: the withdrawn list with no withdrawn update and no next page shows the empty state`
  - `AC6: a restore answer 409 update_not_withdrawn shows its message`
  - `AC6: a restore answer 403 and 503 shows its message and keeps the reason` (two cases)
  - `AC6: a restore answer 404 keeps the ordinary list when its reread fails`
  - `AC6: Load more revisions appends the next page with the cursor`
  - `AC6: a revisions answer 403 and 503 shows its message and no revision` (two cases)
  - `AC6: a Load more revisions answer 403 and 503 shows its message` (two cases)
- AC7 (`ProjectUpdatesLive.test.tsx`):
  - `AT-12.20, AT-87.9, AT-87.10: a withdrawal event removes the only update with no placeholder`
  - `AC7: an updates event shows a new update as the latest after one read`
  - `AC7: a failed read after a withdrawal event hides the list`
  - `AC7: a withdrawal of another project and a detail change read no update list`
  - `AT-87.9: Load more during a withdrawal read sends nothing, and the withdrawal read wins`
  - `AT-87.9: a Load more answer that arrives after a withdrawal read started is dropped`
  - `AT-87.9: a failed Refresh during a withdrawal read hides the list`
  - `AT-87.9: an ok read after a withdrawal clears the flag, so a later failed Refresh keeps the list`
  - `AC7: withdrawn and updates events read the open withdrawn list of an administrator`
  - `AT-87.9: an open Correct Dialog shows no body after the update leaves the list`
  - `AT-28: an open correct and withdraw Dialog keeps its base revision after a live reread` (two cases)
  - `ProjectLive.test.tsx`: the packet 153 tests pass with the new `reload` argument. The unknown change type of its adversarial test is now `risks_issues`, because `updates` is a shown change.
- AC8 (`project-updates.spec.ts`):
  - `AT-02.21, AT-12.14: the owner publishes, corrects and withdraws an update`, with the axe-core scans "project page updates" and "correct update dialog"
  - `AT-38.47, AT-87.9: a viewer reads with no control and sees a withdrawal live`, with the axe-core scan "project page updates, viewer".

## Adversarial cases

- A double press of Publish during a pending save sends one request.
- A `409 revision_conflict` whose `current` is no update record. The next save uses the revision of the list reread.
- A withdrawal frame of another project reads no update list.
- A failed read after a withdrawal frame hides the list.
- Load more and a failed Refresh during a withdrawal read.
- A withdrawal elsewhere while the Correct Dialog is open.
- 10,000 characters outside the Basic Multilingual Plane count as 10,000.

## Commands

- `UV_NO_SYNC=1 make lint`
- `UV_NO_SYNC=1 make test`
- `UV_NO_SYNC=1 make security`
- `UV_NO_SYNC=1 make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
