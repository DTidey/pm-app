# Add the written updates screen

**Spec file:** `docs/specs/160-written-updates-screen.md`  
**Spec slug:** written-updates-screen  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-30

## Problem statement

- Packet 155 (I4-05) added the written updates API. The project page shows no update yet.
- Every reader of a project must read its published updates (01 section 2.2).
- Every reader must also read the latest update with its age (PUB-02, spec 147 section a).
- The owner and administrators must publish, correct and withdraw updates on the page (AC-10, PUB-01). Administrators must see withdrawn updates, restore them and read the revisions (AC-20).
- An open page must drop a withdrawn update with no reload (AC-27 rule 11, AC-29).
- This packet is build packet I4-06 of `docs/specs/147-increment-4-design.md`. DEC-62.18 approves that design and build plan.
- The build plan pairs I4-06 with I4-08 (the risks/issues screen) in one PR. I4-08 needs the risks/issues API of I4-07, which is not on main. So this packet has its own PR.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| Section 2.2 | C / P | 01-work-management | The page lists each update with its author and its publication time, newest first |
| PUB-01 | C | 01-work-management | The owner and administrators correct and withdraw with a reason. Readers see the current text with an "Edited" marker. A withdrawn update gives no placeholder. Administrators restore |
| PUB-02 | C | 01-work-management | The page shows the latest published update with its author and age, or "No written update". A correction keeps the publication time |
| PUB-03 | C | 01-work-management | Ordinary readers never see a withdrawn update or a retained body |
| AC-02 | C | 03-access-control | A Portfolio viewer reads the updates with no write control (AT-38) |
| AC-10 | C | 03-access-control | Only the owner with the Contributor role and administrators get the publish, correct and withdraw controls |
| AC-20 | C | 03-access-control | Only administrators see withdrawn updates, the restore control and the revisions |
| AC-27 rule 11, AC-29 | C | 03-access-control | `project.changed {change: withdrawn}` makes every open page read the list again and drop the update. A failed read after a withdrawal shows no list |
| LIF-03 | C | 01-work-management | Publish only on a project that is not archived. Correct, withdraw and restore in every state |
| CON-01 | C | ARCHITECTURE.md | A stale correction or withdrawal keeps the user input and shows the conflict |
| DEC-62.11 | C | 07-decision-register | Body at most 10,000 characters, reason at most 500, with counters and no truncation |
| DEC-62.18 | C | 07-decision-register | Builds I4-06 as spec 147 designs it, with the P details of "Changes to P statements of spec 147" |

## Scope

In scope:

- The updates section of the project page: the latest update with its age, the list with Load more, the publish form.
- The correct, withdraw and restore Dialogs and the revisions Dialog.
- The administrator list of withdrawn updates.
- The live reload on `project.changed {change: updates}` and `{change: withdrawn}`.

Out of scope / non-goals:

- I4-08, the risks/issues screen. It waits for the risks/issues API.
- The access screen, the archive screens and custom fields.
- Any API change, migration or new dependency. Main has every route and field that the screen needs.
- Any change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Assumptions

- Main holds the six routes of packet 155 and the `project:` topic of packet 153.
- The manager view of `GET /api/v1/projects/{project_id}` (the answer with `revision`) goes only to the owner and administrators. Packet 152 already uses it for the edit control.

## Proposed behavior / API

### Public interface

- `web/src/updatesApi.ts` (new): the types and calls of the six packet 155 routes.
- `web/src/ProjectUpdates.tsx` (new): the updates section.
- `web/src/UpdateDialogs.tsx` (new): the correct, withdraw and restore Dialog and the revisions Dialog.
- `web/src/ProjectOverview.tsx`: shows the section and sends the live changes to it.
- `web/src/useLiveProject.ts`: `reload` gets the set of change types of its window. Existing callers ignore it.

### The section

- Heading "Written updates". Every reader of the project sees it.
- "Latest update" (PUB-02): the first item of the ordinary list. It shows the publication time, the author and the age in whole days. With no published update it shows "No written update".
- The list (`GET .../updates`, 50 for each page): newest first. Each item shows "Published `<time>` by `<author>`", the body as plain text and, after a correction, the "Edited" Badge with the edit time.
- "Load more updates" reads the next page while `next_cursor` is set.
- A failed read shows "The updates did not load. Try Refresh." Refresh of the page reads the list again.

### Controls by role and state

| Reader | Publish form | Correct, Withdraw | Withdrawn list, Restore, Revisions |
|---|---|---|---|
| Owner (Contributor), project not archived | Yes | Yes | No |
| Owner, archived project | No | Yes | No |
| Administrator, project not archived | Yes | Yes | Yes |
| Administrator, archived project | No | Yes | Yes |
| Contributor who is not the owner | No | No | No |
| Portfolio viewer | No | No | No |

- The page knows the owner and administrators by the manager view (the answer with `revision`). An administrator has the role `service_administrator`. The server checks each request again.

### Publish form

- Label "New update", a Textarea with no `maxLength`, a counter "`n` of 10,000 characters" and the button "Publish update".
- A blank body shows "Enter the update text." and sends nothing. A body over 10,000 characters shows "The update is too long. Remove `n` characters." and sends nothing.
- After `201` the form clears, the status line says "Update published." and the list reads again.
- Each publish and each Dialog save clears the status line when it starts.
- `422`: "Check the update text." `403`: "You cannot publish an update on this project." and the page reads again. `404`: "This project is no longer available." Any other failure, `503` included: "The update was not published. Try again." The text stays after each refusal.

### Correct, withdraw and restore Dialogs

- Correct: the Textarea "Update text" holds the current body. The Textarea "Reason" is required. Both have counters. The button is "Save correction".
- Withdraw: the Textarea "Reason" is required. The button is "Withdraw update".
- Restore (administrators): the Textarea "Reason" is required. The button is "Restore update".
- A blank reason shows "Enter a reason." A reason over 500 characters shows "The reason is too long. Remove `n` characters." Nothing is sent.
- Correct and withdraw send `If-Match` with the revision of the shown update.
- On success the Dialog closes, the status line says "Update corrected.", "Update withdrawn." or "Update restored.", and the lists read again.
- `409 revision_conflict` (CON-01): the user input stays. The `current` update of the answer becomes the base, so the next save uses its revision. The message: "Someone changed the update after you opened it. Your text is kept. Save again to replace the current version." The list reads again.
- The base revision of a Dialog is the revision at its opening. A live reread never changes it.
- After a `409` whose `current` is no update record, the next list revision becomes the base.
- These refusals show a message, and the lists read again after each of them:
  - `409 update_withdrawn`: "This update is withdrawn."
  - `409 update_not_withdrawn`: "This update is not withdrawn."
  - `404`: "This update is no longer available."
  - `403`: "You cannot change this update."
- `422`: "Check the text and the reason." Any other failure, `503` included: "The change was not saved. Try again." The input stays.
- Focus goes into the Dialog. When it closes, the focus goes back to the button that opened it.
- A successful withdrawal or restoration moves the item out of its list. The focus then goes to the section heading.
- An open Correct or Withdraw Dialog shows only "This update is no longer available." with Save disabled when the update leaves the list.
- The message of a refusal stays visible in that Dialog, for example "This update is withdrawn."

### Administrator views (AC-20)

- "Show withdrawn updates" reads `include_withdrawn=true` and shows only the withdrawn items, each with "Withdrawn `<time>` by `<name>`", the reason and the body. Load more reads the next page. "Hide withdrawn updates" closes the list.
- Each withdrawn item has "Restore".
- Each item button names its update after its visible text, for example "Correct the update published 2027-01-06 10:00 UTC" (WCAG 2.5.3).
- Each item of both lists has "Revisions". The Dialog lists the revisions oldest first, each with its kind, time, actor, reason and body, with Load more.

### Live updates

- `useLiveProject` collects the change types of one 300 ms window and passes them to `reload`.
- `detail` and `counts` read the project again, as on main. `updates` and `withdrawn` read the update lists again. A confirmed subscription reads both (RT-07).
- After a `withdrawn` change, a failed read of the list shows no list and the message "The updates did not reload. Try Refresh." So a withdrawn update never stays on the page (AC-29).
- The closed read flag holds this rule:
  - A `withdrawn` change sets the flag. Only an ok read of the first page clears it.
  - An own withdrawal, a `404` and a `409 update_withdrawn` remove the update at once and set the flag too.
  - A Refresh or a read after an own write keeps the flag. If it fails, the list is hidden.
  - Load more does nothing while the flag is set.
  - A first-page read drops every Load more answer that is still due.
- The access purge of packet 153 drops the whole page, the updates section included.

### Changes to P statements of spec 147

DEC-62.18 keeps the New statements of spec 147 as P. This packet sets these details, each with its reason:

- I4-06 has its own PR, not a PR with I4-08. I4-08 waits for the risks/issues API (I4-07).
- The age of the latest update is in whole days from the time of the page render. It does not count down live. Spec 147 section a asks for "the age of that update in days" only.
- The administrator list of withdrawn updates filters the `include_withdrawn` pages in the browser. A page can then show fewer than 50 withdrawn items. Spec 155 offers no filter for withdrawn items only, and this packet adds no API change.
- A `withdrawn` frame names no update. So the page reads the whole first page again, and a failed read hides the list. Spec 147 section c asks that the client "removes the withdrawn update from its caches and open views".

## Acceptance criteria

- AC1: Every reader of the project sees the section with the latest update, its author, its publication time and its age in days. The list is newest first, with Load more. Without a published update the section shows "No written update" (AT-02.21).
- AC2: A corrected update shows the "Edited" Badge with its edit time. The publication time stays (AT-12.14, PUB-02).
- AC3: The owner and administrators get the publish form on a project that is not archived. An archived project shows no publish form. A Contributor who is not the owner and a Portfolio viewer get no publish, correct or withdraw control (AT-02.22, AT-38.47).
- AC4: The publish form refuses a blank body and a body over 10,000 characters before it sends. It shows a counter and never cuts the text. It keeps the text after `403`, `404`, `422` and `503`.
- AC5: The correct and withdraw Dialogs need a reason of at most 500 characters and send `If-Match`. They work on an archived project. A `409 revision_conflict` keeps the input and makes the `current` revision the base. `409 update_withdrawn`, `404`, `403`, `422` and `503` each show their message.
- AC6: Only administrators get "Show withdrawn updates", Restore and Revisions. The withdrawn list shows each withdrawn update with its reason. Restore needs a reason. The revisions Dialog lists every revision with its kind, actor, time and reason (AT-12.26, AC-20).
- AC7: A `project.changed {change: updates}` or `{change: withdrawn}` frame reads the list again after the 300 ms window. The withdrawn update leaves the page with no placeholder. A failed read after a withdrawal hides the list (AT-12.20, AT-87.9, AT-87.10).
- AC8: The browser test publishes, corrects and withdraws as the owner. A Portfolio viewer reads the update with no control. The axe-core scan of the project page with the section and an open Dialog finds no WCAG 2.2 A or AA violation.

## Security considerations

- Auth/authz impact: none on the server. The page hides controls by the manager view and the role. The server checks every request (POL-01).
- Data exposure or privacy impact:
  - Only administrators read the withdrawn list and the revisions. A Portfolio viewer and a Contributor who is not the owner never request them.
  - A withdrawal frame holds no text. The page reads the list again and keeps no copy of a withdrawn update.
  - A failed read after a withdrawal hides the list, so the page fails closed (AC-29).
  - The access purge of packet 153 drops the section.
- Input handling or injection risk: React renders bodies and reasons as text. No HTML is rendered from server data.
- Secrets or credential handling: none.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. No new package.

## Edge cases

- The only update is withdrawn while a viewer has the page open. The page shows "No written update", not a stale age (PUB-02).
- An owner withdraws an update while another tab of the owner has the Correct Dialog open. The save answers `404`, and the Dialog shows "This update is no longer available."
- A body of exactly 10,000 characters with characters outside the Basic Multilingual Plane counts by code points, as the server counts.

## Test guidance

- AC1 to AC7 -> `web/src/ProjectUpdates.test.tsx`, with the AT IDs in the test names.
- AC7 -> also `web/src/ProjectUpdatesLive.test.tsx` with the fake live server.
- AC8 -> `e2e/tests/project-updates.spec.ts`.
- Adversarial cases:
  - a stale correction whose `current` is not an update record
  - a double press of Publish during a pending save
  - a withdrawal frame of another project
  - a failed refetch after a withdrawal.

## Follow-ups

- I4-08 adds the risks/issues screen in its own PR.
- A later API packet can add a filter for withdrawn items only to the administrator list.
- ARCHITECTURE.md, section 6.1: the web project page handles the `updates` and `withdrawn` change values.

## Decision log

- 2026-12-30: The section reads the latest update as the first item of the list, as spec 155 states. No new API field.
- 2026-12-30: One subscription for the page. `useLiveProject` passes the change types to `reload`, so the page reads only the parts that changed.
