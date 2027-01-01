# Test Plan: risks-issues-screen

Path: `docs/test-plans/162-risks-issues-screen.md`

## What changed

- Web: the risks and issues register of the project page. It holds these parts:
  - the unresolved risk and issue counts, the filters and the register table
  - the detail of one record
  - the create, edit, correct, withdraw and restore Dialogs with the responsible person picker
  - the administrator list of withdrawn records, the revisions Dialog and the history Dialog.
- Web: `usePagedList.ts` holds the list rules of packet 160. The updates section and the register share them.
- Web: the project page reads the register and the counts on `risks_issues` and `withdrawn`.
- Web: `ProjectHistory.tsx` gives neutral text for the five `risk_issue.*` actions and for an unknown action.
- No API change, no migration and no new dependency.

## Acceptance tests (06 and 03)

- Spec 147, "Acceptance mapping", assigns AT-12 and AT-38 (screen) to I4-08.
- The Increment 4 catalogue assigns eight child cases to I4-08: AT-02.23, AT-02.24, AT-02.25, AT-12.42, AT-12.43, AT-38.48, AT-98.20 and AT-98.21.
- The web part of AT-62.40 (owner I4-07) has a Vitest case too.
- The test names hold these case IDs.

## Acceptance criteria coverage

The web tests are in `web/src/RiskIssues.test.tsx` and `web/src/RiskIssuesLive.test.tsx`. The browser test is `e2e/tests/risks-issues.spec.ts`.

- AC1:
  - `AT-98.20, AT-38.48: a viewer reads the register and the counts with no write control`
  - `AC1: the kind and status filters read the register with the API parameters`
  - `AC1: Load more reads the next page`
  - `AC1: a title with HTML tags shows as text`
  - `AC1: a filter change drops the old rows, and a failed read shows none of them`
  - `AC1: the read after a filter change sends the user marker`
- AC2:
  - `AT-98.21: the detail of a risk/issue shows its RI- ID and every field`
  - `AT-02.24, AT-02.25: a non-owner Contributor gets no create and no edit control`
  - `AC2: an archived project offers correction and withdrawal only`
  - `AC2: the %s on a %s project gets its controls` (12 cases: the owner, an administrator, a non-owner Contributor and a Portfolio viewer on an active, a closed and an archived project)
- AC3:
  - `AT-02.23: the owner creates a risk/issue, and the register shows it`
  - `AC3: a create refused with %s keeps the input and shows its message` (403, 404, 422 `invalid_reference`, 422 validation, 503 retry)
  - `AC3: a double press of Create sends one request`
  - `AC3: clearing the responsible person sends null`
  - `AC3: a refused candidates search offers nobody`
  - `AC3: the picker keeps the focus and is inert during a pending save`
- AC4:
  - `AT-12.42: a status change sends a managed edit and no task or board request`. The e2e step AT-12.42 checks the unchanged task counts end to end.
  - `AC4: a managed edit refused with %s keeps the input` (403, 422 `invalid_reference`)
  - `AC4: after a conflict a managed edit sends only the field that the user changed`
  - `AC4: after a conflict a correction sends only the text that the user changed`
  - `AC4: after a conflict a managed edit sends no field that the user set back`
  - `AC4: after a conflict a correction sends no text that the user set back`
  - `AC4: a revision conflict keeps the input and the next save uses the current revision`
  - `AC4: the owner corrects the title with a reason`
  - `AC4: a correction refused with %s shows its message` (422 `correction_with_managed_edit`, 409 `risk_issue_withdrawn`, 403, 503)
  - `AC4: a title over 250 characters is refused before the send`
- AC5:
  - `AT-12.43: the owner withdraws a risk/issue, and the register no longer shows it`
  - `AC5: a withdrawal answered with 404 drops the record`
  - `AC5: a withdrawal refused with 409 revision_conflict keeps the reason`
  - `AC5: a withdrawal reason over 500 characters is refused before the send`
- AC6:
  - `AC6: the owner reads the history of a record with neutral text`
  - `AC6: an unknown history action shows neutral text and never fails`
  - `AC6: an unknown project history action shows neutral text and never fails`
  - `AC6: an administrator restores a withdrawn record and reads its revisions`
  - `AC6: a restore refused with 409 risk_issue_not_withdrawn shows its message`
  - `AC6: a withdrawn list page with no withdrawn record names it above Load more`
  - `AC6: a history entry without an action or its fields shows neutral text`
  - `AC6: a managed edit of the kind alone shows the kind change`
  - `AC6: unknown and project entries in the history Dialog show the risk fallback text` (an unknown action with and without the `project.` prefix, and a `project.grant_added` entry without a grantee)
  - `AC6: a managed edit without a valid fields list shows the fallback, the others still show` (no `fields`, a string, an empty list and a list with a number, then a valid change with a missing value and a valid correction in the same list)
- AC7:
  - `AT-62.40: a risks_issues event shows a new record and the new counts after one read`
  - `AC7: a withdrawn event removes the record from the register and the detail`
  - `AC7: failed reads after a withdrawn event hide the register and the detail`
  - `AC7: a risks_issues event of another project reads nothing`
  - `AC7: an open Correct Dialog of a record withdrawn elsewhere shows it is gone`
  - `AC7: an administrator's open detail closes when the record is withdrawn elsewhere`
  - `AC7: %s on the project clears the register and the detail` (`subscription.closed {access}` and `view.refetch`, merge with packet 158)
- AC6 and AC8 with packet 158 (pytest, `api/tests/test_risks_issues_restricted.py`):
  - `test_restricted_visibility_hides_the_risks_and_issues`: after the packet 158 visibility route makes a project restricted, the project read, the register, the record, the revisions and the history answer `404` to an organisation member without a grant. A named grant gives back the project read, the register and the record. The revisions are for administrators only and the history for the owner and administrators (AC-20). So the grantee gets `403` on both after the grant.
- AC8 (Playwright, project `risks-issues`):
  - `AT-02.23, AT-12.42, AT-12.43: the owner creates, edits, corrects and withdraws a risk/issue`, with axe-core scans of the register, the detail, the create Dialog and the correction Dialog
  - `AT-38.48, AT-98.20: a viewer reads the register with no write control`, with an axe-core scan of the viewer page.
- DEC-10 (never a card): `AT-12: the board never reads the risks and issues register`.

## Changed tests

- `web/src/ProjectLive.test.tsx`: its example of a change type that the page does not show is now `fields`. `risks_issues` is a page change now.
- `web/src/ProjectUpdatesLive.test.tsx`: a `withdrawn` frame reads the project once more, for the unresolved counts.
- `web/src/RiskIssues.test.tsx`: `AC6: an unknown project history action shows neutral text and never fails` expects the packet 158 text "changed the project." for a `project.*` entry.
- `web/src/ProjectHistory.test.tsx`: a `project.edited` or `project.lifecycle_changed` entry without its fields shows "changed the project." (merge with packet 158).
- `web/src/ProjectHistory.test.tsx`: `unknown and incomplete entries show the project fallback text`. An unknown action with and without the `project.` prefix, a `risk_issue.created` entry and grant entries without a grantee each show "changed the project.".
- `web/src/historyContract.test.tsx` (new): the API contract of each history action, in both lists.
  - `a complete entry %j shows its text`: one complete entry for each action shows its text.
  - `%s %s shows the fallback text`: for each action and each key of its entry, the entry without the key and the entry with a value of a wrong type show the fallback of the list.
  - `the entry %j shows the fallback text`: a null, a string, a number and a list in place of an entry.
  - `project history: %s shows the fallback text`: unknown visibility values, a grantee ID that is missing, no UUID or a number, an actor or entry ID that is no UUID, a time that does not parse, and field lists that break the contract.
  - `history Dialog: %s shows the fallback text`: the field names of a managed edit do not match its changes, or a change is no object.
  - `history Dialog: %s inside a valid change`: "Not set" only for an explicit null person. A missing or malformed person shows "unknown".
  - `history Dialog: a missing value inside a valid change shows unknown`, and `history Dialog: a create with a malformed responsible person shows the fallback text`.
  - `the blank set is the 29 characters of Python str.isspace()`: the blank check of a RAG reason uses the API rule, not JS `trim()`.
  - `a RAG reason of %s, which the API accepts, shows the RAG change`: U+FEFF alone, twice and between spaces, and U+200B.
  - `a RAG reason of only U+%s falls back`, one case for each of the 29 characters, and `a RAG reason of mixed API whitespace falls back`.
  - The packet 166 actions `project.archived` and `project.restored` are in the table: a complete entry shows its text, and each key is removed and mistyped.
- `web/src/ProjectHistory.test.tsx`: `a list with invalid entries still shows the valid entries`, with a null entry in the list.
- `web/src/ProjectHistory.test.tsx`, `web/src/ProjectRag.test.tsx` and `web/src/RiskIssues.test.tsx`: the history entries of the fixtures use UUIDs for the entry, the actor and the people, and hold every key of their action, as the API sends them.

## Adversarial cases

- A double press of Create during a pending save.
- A withdrawal answered with `404`, and a correction answered with `409 risk_issue_withdrawn`.
- A title with HTML tags.
- A filter change while the old filter has a further page, with a failed read of the new filter.
- A refused candidates search.
- An unknown history action on a record and on the project history.
- A frame of another project.
- Failed reads of the register and the detail after a withdrawal frame.
- A Correct Dialog that is open when the record is withdrawn in another tab.
- A live access loss while the detail of a record is open, with the rereads held until the purge shows.

## Commands

- `npm --prefix web test`, `npm --prefix web run typecheck` and `npm --prefix web run lint`.
- `UV_NO_SYNC=1 make lint`, `UV_NO_SYNC=1 make test`, `UV_NO_SYNC=1 make security` and `UV_NO_SYNC=1 make changelog-check`.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`.
