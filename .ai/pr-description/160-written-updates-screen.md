## Summary

- Spec: `docs/specs/160-written-updates-screen.md`
- Test plan: `docs/test-plans/160-written-updates-screen.md`
- PR draft path: `.ai/pr-description/160-written-updates-screen.md`
- Build packet I4-06 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18.
- The build plan pairs I4-06 with I4-08 (the risks/issues screen). I4-08 waits for the risks/issues API (I4-07), so this PR holds I4-06 only.
- Requirements covered: 01 section 2.2, PUB-01, PUB-02, PUB-03, AC-02, AC-10, AC-20, AC-27 rule 11, AC-29, LIF-03, CON-01, DEC-62.11 and DEC-62.18.
- Behaviour change:
  - The project page shows a "Written updates" section to every reader.
  - It shows the latest update with its author and age, or "No written update".
  - It lists the published updates newest first, with an "Edited" marker after a correction.
  - The owner and administrators publish on a project that is not archived. They correct and withdraw with a reason in every project state.
  - Administrators show the withdrawn updates with their reasons, restore them and read the revisions.
  - A live `updates` or `withdrawn` change reads the update list again. A withdrawn update leaves every open page with no reload.

## Changes

- Web (new): `updatesApi.ts`, `ProjectUpdates.tsx`, `UpdatePublishForm.tsx`, `UpdateDialogs.tsx`, `UpdateRevisions.tsx`, `UpdateTextField.tsx` and `useUpdateList.ts`.
- Web (changed):
  - `ProjectOverview.tsx`: shows the section and sends `updates` and `withdrawn` changes to it.
  - `useLiveProject.ts`: `reload` gets the change types of the 300 ms window. The board header ignores them.
  - `testSupport.ts`: an empty default answer for the update list.
- Tests:
  - New: `web/src/ProjectUpdates.test.tsx`, `web/src/ProjectUpdatesLive.test.tsx` and `e2e/tests/project-updates.spec.ts` with its entry at the end of the projects of `e2e/playwright.config.ts`.
  - Changed: `web/src/ProjectLive.test.tsx`. Its example of a change type that the page does not show is now `risks_issues`.
  - Changed: `tests/test_e2e_at108.py`. One adversarial case now finds the at108 project by its timeout, not by the end of the project list.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/160-written-updates-screen.md` and `log/160-written-updates-screen.md`.
- No API change, no migration and no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the Increment 4 catalogue.

## Tests

- [x] AC1: Every reader of the project sees the section with the latest update, its author, its publication time and its age in days. The list is newest first, with Load more. Without a published update the section shows "No written update" (AT-02.21).
- [x] AC2: A corrected update shows the "Edited" Badge with its edit time. The publication time stays (AT-12.14, PUB-02).
- [x] AC3: The owner and administrators get the publish form on a project that is not archived. An archived project shows no publish form. A Contributor who is not the owner and a Portfolio viewer get no publish, correct or withdraw control (AT-02.22, AT-38.47).
- [x] AC4: The publish form refuses a blank body and a body over 10,000 characters before it sends. It shows a counter and never cuts the text. It keeps the text after `403`, `404`, `422` and `503`.
- [x] AC5: The correct and withdraw Dialogs need a reason of at most 500 characters and send `If-Match`. They work on an archived project. A `409 revision_conflict` keeps the input and makes the `current` revision the base. `409 update_withdrawn`, `404`, `403`, `422` and `503` each show their message.
- [x] AC6: Only administrators get "Show withdrawn updates", Restore and Revisions. The withdrawn list shows each withdrawn update with its reason. Restore needs a reason. The revisions Dialog lists every revision with its kind, actor, time and reason (AT-12.26, AC-20).
- [x] AC7: A `project.changed {change: updates}` or `{change: withdrawn}` frame reads the list again after the 300 ms window. The withdrawn update leaves the page with no placeholder. A failed read after a withdrawal hides the list (AT-12.20, AT-87.9, AT-87.10).
- [x] AC8: The browser test publishes, corrects and withdraws as the owner. A Portfolio viewer reads the update with no control. The axe-core scan of the project page with the section and an open Dialog finds no WCAG 2.2 A or AA violation.

AT cases:

- AT-02.21: `AT-02.21: the section shows the latest update, ...`, `AT-02.21: the owner publishes an update, ...` and the e2e test `AT-02.21, AT-12.14: ...`.
- AT-02.22, AT-38.47: `%s gets no update control` (two cases) and the e2e test `AT-38.47, AT-87.9: ...`.
- AT-12.14: `AT-12.14: a corrected update shows the Edited marker ...` and the e2e test.
- AT-12.20: `AT-12.20, AT-87.9, AT-87.10: a withdrawal event removes the only update ...` and the e2e step of the viewer test.
- AT-12.26: `AT-12.26: an administrator reads a withdrawn update with its reason and restores it`.
- AT-87.9, AT-87.10: the same live test and the e2e test.
- AT-28 (regression): `AT-28: a stale correction keeps the input ...`, `AT-28: a conflict with no current record ...`.
- AT-87.9, closed read flag: `AT-87.9: Load more during a withdrawal read ...`, `AT-87.9: a Load more answer that arrives after a withdrawal read started is dropped`, `AT-87.9: a failed Refresh during a withdrawal read hides the list`, `AT-87.9: an ok read after a withdrawal clears the flag, ...`.
- AT-87.9, open Dialog: `AT-87.9: an open Correct Dialog shows no body after the update leaves the list`.
- Role and state matrix: `AC3, AC6: an administrator on an archived project ...`, `AC3: an administrator on an open project gets the publish form`, and the withdrawn list, restore and withdrawal refusal cases of `ProjectUpdates.test.tsx`.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] Auth/authz behavior changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The page hides controls by the manager view and the role. The server checks every request (POL-01), so a hidden control is never the only guard.
  - Only administrators request the withdrawn list and the revisions.
  - After a withdrawal frame, a failed read hides the list. The page keeps no copy of a withdrawn update (AC-29).
  - The closed read flag of `useUpdateList.ts` survives a Refresh, an own write and Load more. Only an ok first-page answer clears it.
  - An open Correct or Withdraw Dialog hides the body and the typed text when the update leaves the list.
  - Bodies and reasons render as React text. No HTML comes from server data.

## Items for the approver

- Separate PR from I4-08: the build plan pairs them. I4-08 needs the I4-07 API, which is not on main. The spec records this as a P change.
- Roles and lifecycle states:
  - Owner (Contributor) and administrators: publish on a project that is not archived (Open and Closed, LIF-03). Correct and withdraw in every state, the archived state too.
  - Administrators only: the withdrawn list, Restore (every state) and Revisions (AC-20).
  - A Contributor who is not the owner and a Portfolio viewer: read only.
- P details of this spec (DEC-62.18):
  - The age of the latest update is in whole days at render time. It does not count down live.
  - The administrator list filters the `include_withdrawn` pages in the browser. A page can show fewer than 50 withdrawn items.
  - A withdrawal frame reads the whole first page again, and a failed read hides the list.
- `useLiveProject.ts` now passes the change types of the window to `reload`. The board header of packet 153 ignores them.

## Not in this PR (Follow-ups)

- I4-08, the risks/issues screen, in its own PR after I4-07.
- An API filter for withdrawn items only in the administrator list.
- ARCHITECTURE.md, section 6.1: the web project page handles the `updates` and `withdrawn` change values.

## Review

- The closed read flag: a withdrawal signal sets it, and only an ok first-page answer clears it. Load more waits while it is set. A first-page read drops a Load more answer that is still due.
- Role and state matrix: new cases for the administrator on archived and open projects, the withdrawn list states and the restore and withdrawal refusals.
- Each item button names its update, for example "Correct the update published 2027-01-06 10:00 UTC".
- An open Correct or Withdraw Dialog shows "This update is no longer available." with Save disabled after the update leaves the list.
- The conflict message is now "Someone changed the update after you opened it." It is new in this packet.
- The focus returns to the opener after Cancel, Close and a successful correction. A successful withdrawal or restoration sends it to the section heading.
- New tests cover the revisions pages, the denied and failed revisions reads, the list and restore refusals and the focus rule.
- AT-12.20 is now cited on the live test where the only update is withdrawn, as the catalogue case states.
- The `project-updates` entry is now the last project of `e2e/playwright.config.ts`. The update list answer is the last default answer of `testSupport.ts`.
- A refusal that drops the update from the list keeps its own message in the Dialog, for example "This update is withdrawn."
- The unused `opener` field of the open Dialog state is gone.
- `tests/test_e2e_at108.py` found the at108 project by the end of the list. It now uses the at108 timeout and `use` line, so a later project does not break it.
- An own withdrawal, a `404` and a `409 update_withdrawn` remove the update at once. The reread then fails closed, so the update never stays shown.
- Each publish and each Dialog save clears the status line when it starts.
- A live reread no longer changes the base revision of an open Dialog. The save sends the revision of the opening, and a newer update gives the `409` conflict.
- A restore `404` no longer sets the closed read flag of the ordinary list.
- The section, the list hook, the publish form and the revisions hook are split into functions of at most 50 lines. The behaviour does not change.
- `ProjectOverview` (136 lines on main) and `useLiveProject` (90 lines on main) were over 50 lines before this packet. This packet adds lines to them but does not split them.

## Checks

The checks ran on commit `1e1230d`. The amend after them changes only this section and the log file.

- `UV_NO_SYNC=1 make lint`: passed.
- `UV_NO_SYNC=1 make test`: passed. pytest 5,853 passed. Vitest 1,717 passed. The build and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. No known vulnerability.
- `UV_NO_SYNC=1 make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`:
  - First run: 148 passed and 2 failed. Both were AT-108 cases, in the sign-in of the second user. Neither case opens the project page.
  - Second run on the same commit: 150 passed. The three axe-core scans of the updates section found 0 violations.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed on the final tip.
