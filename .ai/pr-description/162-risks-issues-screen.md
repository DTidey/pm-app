## Summary

- Spec: `docs/specs/162-risks-issues-screen.md`
- Test plan: `docs/test-plans/162-risks-issues-screen.md`
- PR draft path: `.ai/pr-description/162-risks-issues-screen.md`
- Build packet I4-08 of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18.
- The build plan pairs I4-08 with I4-06 in one PR. I4-06 merged alone as PR #233, before the I4-07 API was on main. So this PR holds I4-08 only.
- Requirements covered:
  - 01 section 2.1, DEC-10, DEC-27(7), DEC-62.2, DEC-62.10, DEC-62.11 and DEC-62.18
  - PUB-01, PUB-03, AC-02, AC-04, AC-11, AC-20, AC-27 rule 11 and AC-29
  - LIF-03, CF-12, CON-01 and the 02 counts.
- Behaviour change:
  - The project page shows a "Risks and issues" section to every reader, with the unresolved risk and issue counts.
  - The register lists the non-withdrawn records with their `RI-` ID, kind, title, status, responsible person and update time, with kind and status filters.
  - The detail of a record shows every field and the "Edited" marker.
  - The owner and administrators create records and change the kind, status and responsible person on a project that is not archived.
  - The owner and administrators correct the text and withdraw with a reason in every project state, and read the history.
  - Administrators show the withdrawn records, restore them and read the revisions.
  - A live `risks_issues` or `withdrawn` change reads the register and the counts again. A withdrawn record leaves every open page with no reload.

## Changes

- Web (new): `riskIssuesApi.ts`, `RiskIssueRegister.tsx`, `RiskIssueTables.tsx`, `RiskIssueDetail.tsx`, `RiskIssueDialogs.tsx`, `RiskIssueFields.tsx`, `riskDraft.ts`, `ResponsiblePicker.tsx`, `RiskIssueRecords.tsx` and `usePagedList.ts`.
- Web (changed):
  - `ProjectOverview.tsx`: shows the section and routes `risks_issues` and `withdrawn` to it and to the project read.
  - `useUpdateList.ts`: a thin wrapper of `usePagedList.ts`. Its interface and messages do not change.
  - `ProjectHistory.tsx`: the neutral text of the five `risk_issue.*` actions. `HistoryEntry` takes the list as `view`, never the action prefix. The history Dialog of a risk/issue shows only the risk/issue texts, with "made a change." for an unknown or incomplete entry. The project history shows only the packet 158 project texts, with "changed the project." for such an entry. A grant entry without its grantee falls to that text.
  - `api.ts`: the result `mixed-edit` for `422 correction_with_managed_edit`.
  - `projectsApi.ts`: `risk_count` and `issue_count` on `ProjectDetail`.
  - `testSupport.ts`: an empty default answer for the register.
- Tests:
  - New: `web/src/RiskIssues.test.tsx`, `web/src/RiskIssuesLive.test.tsx` and `e2e/tests/risks-issues.spec.ts`, with its entry at the end of the projects of `e2e/playwright.config.ts`.
  - Changed: `web/src/ProjectLive.test.tsx`. Its example of a change type that the page does not show is now `fields`.
  - Changed: `web/src/ProjectUpdatesLive.test.tsx`. A `withdrawn` frame reads the project once more, for the counts.
  - Merge with packet 158: `api/tests/test_risks_issues_restricted.py` (new), one new case in `web/src/RiskIssuesLive.test.tsx`, two in `web/src/ProjectHistory.test.tsx` and one more in `web/src/RiskIssues.test.tsx` for the fallback of each list. `web/src/RiskIssues.test.tsx` expects "changed the project." for an unknown `project.*` entry.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/162-risks-issues-screen.md` and `log/162-risks-issues-screen.md`.
- No API change, no migration and no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or the Increment 4 catalogue.

## Tests

- [x] AC1: Every reader of the project sees the register. Each row shows the `RI-` ID, kind, title, status, responsible person and update time. A suspended person shows "No longer active". The section shows the unresolved risk and issue counts. The kind and status filters use the API parameters. Load more reads the next page (AT-98.20).
- [x] AC2: The detail shows the `RI-` ID, every field, the dates and the "Edited" marker. The owner and administrators get Edit on a project that is not archived, and Correct text, Withdraw and History in every state. A Contributor who is not the owner and a Portfolio viewer get no write control (AT-98.21, AT-02.24, AT-02.25, AT-38.48).
- [x] AC3: The owner and administrators create a risk/issue with a kind, a nonblank title and an optional responsible person from the candidates. The form checks the limits before it sends and keeps the input after `403`, `404`, `422` and `503` (AT-02.23).
- [x] AC4: A managed edit sends only the changed kind, status or responsible person with `If-Match`. It changes no task count. A correction sends only the changed text with a reason and `If-Match`. A `409 revision_conflict` keeps the input and makes the `current` revision the base. `422 correction_with_managed_edit`, `409 risk_issue_withdrawn`, `403` and `503` show their messages (AT-12.42).
- [x] AC5: A withdrawal needs a reason of at most 500 characters and sends `If-Match`. The record then leaves the register and the detail. A `404` drops the record (AT-12.43).
- [x] AC6: Only administrators get the withdrawn list, Restore and Revisions. Restore needs a reason. The owner and administrators read the history with neutral text. An unknown history action never fails the list.
- [x] AC7: A `project.changed {change: risks_issues}` frame reads the register and the counts again after the 300 ms window. A `{change: withdrawn}` frame removes the withdrawn record from the register and the detail with no reload. A failed read after a withdrawal hides them (AT-62.40, web part).
- [x] AC8: The browser test creates, edits, corrects and withdraws a risk/issue as the owner. A Portfolio viewer reads the register with no write control. The axe-core scans of the register, the detail and two open Dialogs find no WCAG 2.2 A or AA violation.

AT cases:

- AT-02.23: `AT-02.23: the owner creates a risk/issue, and the register shows it` and the e2e test `AT-02.23, AT-12.42, AT-12.43: ...`.
- AT-02.24, AT-02.25: `AT-02.24, AT-02.25: a non-owner Contributor gets no create and no edit control`.
- AT-12.42: `AT-12.42: a status change sends a managed edit and no task or board request`. The e2e step AT-12.42 checks the unchanged task counts end to end.
- AT-12.43: `AT-12.43: the owner withdraws a risk/issue, and the register no longer shows it` and the e2e step.
- AT-38.48, AT-98.20: `AT-98.20, AT-38.48: a viewer reads the register and the counts with no write control` and the e2e test `AT-38.48, AT-98.20: ...`.
- AT-98.21: `AT-98.21: the detail of a risk/issue shows its RI- ID and every field` and the detail step of the viewer e2e test.
- AT-62.40 (web part): `AT-62.40: a risks_issues event shows a new record and the new counts after one read`.
- AT-12, DEC-10: `AT-12: the board never reads the risks and issues register`.
- Role and state matrix: `AC2: the %s on a %s project gets its controls`, 12 cases (four roles in the active, closed and archived states).

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] Auth/authz behavior changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The page hides controls by the manager view and the role. The server checks every request (POL-01), so a hidden control is never the only guard.
  - Only administrators request the withdrawn list and the revisions. Only the owner and administrators request the history and the candidates.
  - After a withdrawal frame, a failed read hides the register and the detail. The page keeps no copy of a withdrawn record (AC-29).
  - An open Edit, Correct or Withdraw Dialog hides the text when the detail no longer shows the record.
  - Every text renders as React text. No HTML comes from server data.

## Items for the approver

- The register shows no owner column. The record has no owner field, only `created_by`, and the detail shows it as "Created".
- Separate PR from I4-06: the build plan pairs I4-06 and I4-08. I4-06 merged alone as PR #233, so this PR holds I4-08 only. The spec records it as a P change of spec 147.
- Role and lifecycle states: the table in the spec, "Controls by role and state". LIF-03 allows a create and a managed edit in the Open and Closed lifecycle states, so only the archive flag hides them. Correct text, Withdraw and History stay on an archived project.
- Withdrawn-content audience: only administrators see the withdrawn list, Restore and Revisions (AC-20). The owner reads the history, which holds field names and values but no text and no reason.
- The detail under the table is a P addition of this packet. Spec 147 names the register and the Dialogs only. AT-98.21 asks for a detail.
- `usePagedList.ts` holds the list rules of packet 160. The updates section uses it through `useUpdateList.ts`. Its packet 160 tests pass unchanged.

## Not in this PR (Follow-ups)

- ARCHITECTURE.md, section 6.1: the web project page handles the `risks_issues` change value.
- A later API packet can add a filter for withdrawn records only to the administrator list.
- I4-16b adds the custom field values of risks/issues to the form and the detail.
- I4-12c adds the LIF-03 suite cases AT-120.139 and AT-120.144 through these controls.
- Open for the approver: spec 159 asks for a migration "no later than I4-08". It adds a check on `risk_issue_revision.kind` and an index on `risk_issue_id`. This packet adds no migration, so the item stays open.

## Checks

The checks of the fourth fix round ran on `800f8d2`. That commit holds a merge of `origin/main` (`40b63a6c`, packets 164 and 166) on `90c1c276`, and one fix commit. The earlier rounds are in the log file.

- Merge of `40b63a6c`: two conflicts, both resolved by keeping both sides. `ProjectHistory.tsx` adds the packet 166 archive texts to the project history view, with a contract for each action. `ProjectOverview.tsx` shows the risks and issues register and the archive control.
- Blank check: `historyContract.ts` checks a blank RAG reason with the API rule, Python `str.strip()` in `_nonblank` (`api/src/pm/modules/projects/schemas.py`). It uses the 29 characters of `str.isspace()`, not JS `trim()`.
- `uv run --no-sync alembic heads`: one head, `0022`.
- `UV_NO_SYNC=1 make lint`: passed.
- `UV_NO_SYNC=1 make test`: passed. pytest 6,314 passed. Vitest 2,066 passed in 92 files. The build and the no-eval check passed.
- `UV_NO_SYNC=1 make security`: passed. No known vulnerability.
- `UV_NO_SYNC=1 make changelog-check`: passed, 20 fragment files.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 156 passed and 1 failed. The failure was `at108-first-frame.spec.ts:210`, in the Dex sign-in of user B. Both `risks-issues` tests and the packet 166 archive tests passed.
- The `at108` project alone then passed 52 of 52, the failed case included.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): passed.
- `git merge-base --is-ancestor 8f81c004 HEAD` and `git merge-base --is-ancestor baf12a8 HEAD`: passed.
