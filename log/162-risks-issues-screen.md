# Packet 162: risks and issues screen

## 2026-12-31: build choices

- Own PR: the build plan pairs I4-08 with I4-06. I4-06 merged alone as PR #233, because the I4-07 API was not on main then. So I4-08 has its own PR. The spec records this as a P change of spec 147.
- No API change: the nine routes of packet 159 and `risk_count` and `issue_count` of `ProjectView` give every screen need. The web type `ProjectDetail` only gets the two count fields.
- Shared list rules: the register needs the same fail-closed list as the updates section. The rules of `useUpdateList.ts` moved to `usePagedList.ts`, with a `load` function and a noun for the messages. `useUpdateList.ts` keeps its interface and its messages. The 70 packet 160 tests passed unchanged after the move.
- A new `load` reads the first page: a filter change gives a new `load`, so the register reads again with the new parameters.
- Detail under the table: a table row has no room for the description and the action notes, and AT-98.21 asks for a detail. The detail reads its own record (`GET /api/v1/risks-issues/{id}`) on each live change. A filter can hide a record that still exists, so the register list alone cannot tell a withdrawal from a filter change.
- Fail closed in the detail: a `withdrawn` change hides the detail until an ok answer. A failed read keeps it hidden. A `404` or `403` closes it.
- Separate Dialogs for a managed edit and a correction: each sends only its own changed fields. So the screen never sends a mixed PATCH. The `422 correction_with_managed_edit` body still gets its own result kind (`mixed-edit`) and message, so a server refusal is never a generic failure.
- Optional texts: an empty description or action notes text sends null, which clears the stored text (spec 159).
- Responsible person picker: `PersonPicker.tsx` is bound to the person fields of packet 100 (its `field_id` and record). The register uses the `responsible-candidates` route, so it has its own small picker with the same paging and the same superseded-answer rule.
- Counts: a `risks_issues` or `withdrawn` change reads the project again for `risk_count` and `issue_count`. A `withdrawn` frame does not say whether it names an update or a risk/issue, so it reads both sections and the project. `ProjectUpdatesLive.test.tsx` now expects one more project read for a `withdrawn` frame.
- History text: the project history route returns `project.*` entries only (spec 159). So the five `risk_issue.*` texts serve the history Dialog of a record. They live in `ProjectHistory.tsx` with the project texts, and `HistoryEntry` is exported. An unknown action, or an entry without its fields, shows "made a change." on both lists.
- Filter labels: "Status" clashed with the Status field of the project edit form in the existing tests. The filters are "Filter by kind" and "Filter by status".
- Lists: `tests/test_design_tokens.py` refuses a utility class on a `ul` or `ol`. The people list has `role="list"` and no class.
- Shared `.venv`: every Python run used `UV_NO_SYNC=1` and `uv run --no-sync`.

## 2026-12-31: check results

- `make lint`, `make security`, `make changelog-check` and the PR validator passed.
- `make test`: pytest 6,061 passed, Vitest 1,772 passed. The build and the no-eval check passed.
- `make e2e-dev`: 153 passed and 1 failed. Both new tests passed, and the five new axe-core scans found 0 violations.
- The failed case is `at108-back-forward.spec.ts`. It timed out at the "Sign in" link of the second user in the same tab. It does not open the project page, and packet 160 saw the same failure kind. The brief allows one e2e run, so it was not run again.

## 2026-12-31: review round 2

- Rebased on main after packet 161. The only conflict was the project list of `e2e/playwright.config.ts`. Both entries stay, packet 161 first.
- Role and state matrix: one table-driven test covers the four roles in the active, closed and archived states (12 cells). LIF-03 allows a create and a managed edit in the Closed lifecycle state, so only the archive flag hides them.
- AT-12.42: the old count assertion compared two answers of the same constant, so it never failed. The test now checks that the screen sends no task or board request. The e2e step checks the counts end to end, because the rule itself is on the server (packet 159).
- New refusal cases: create `404`, managed edit `403` and `422 invalid_reference`, withdrawal `409 revision_conflict`, a reason over 500 characters and restore `409 risk_issue_not_withdrawn`.
- Withdrawn list: a page with no withdrawn record and a further page showed an empty table. It now says "No withdrawn risk or issue on this page." above Load more.
- Filter change: the old rows and cursor stayed until the new read answered. So Load more sent the old cursor with the new filter when pressed then. A failed read also kept the old rows. A new `load` now drops the shown rows at once. The updates lists change `load` only with the project, and the packet 160 tests pass unchanged.
- Spec 159 follow-up: its migration item "no later than I4-08" stays open. This packet adds no migration, so the spec names it for the approver.
- Checks on `c35498c`: `make lint`, `make test` (pytest 6,100, Vitest 1,796), `make security` and `make changelog-check` passed.
- `make e2e-dev`: 154 passed and 1 failed. The failure was `at108-account-switch.spec.ts` on the task page. Run alone, that spec passed, 39 of 39.
- `at108-back-forward.spec.ts`, the round 1 failure, passed in the full run and alone. So no run on a worktree of main was needed.

## 2026-12-31: review round 3

- Administrator detail: `GET /risks-issues/{id}` answers `200` with `withdrawn: true` for an administrator. The detail kept the record and its write controls after a withdrawal elsewhere. Such an answer now closes the detail, as a `404` does.
- Read paths of one record for an administrator:
  - The detail reread closes on `withdrawn: true`.
  - The Edit, Correct and Withdraw Dialogs take the record from the detail. When the detail closes, they show the gone message with Save disabled.
  - The History and Revisions Dialogs read lists, not the record. Their entries hold no text that the reader cannot read. Revisions are for administrators only.
  - Restore and its Revisions open only from the withdrawn list.
- Conflict base: the draft kept the values of the old base. So the second save named untouched fields and reverted the change of another user. The Dialog now tracks the touched fields and moves the others to the new base.
- `send` creates only for the create action. Another action without a record gives a failed result.
- History guards: an entry without `action` threw in `startsWith`. Every read of an entry field now accepts a missing value. This covers the action, the actor, the kind, the status, the values and the RAG rating.
- Interaction marker: ARCHITECTURE.md section 4.3, SES-01 implementation item 3, names explicit filter actions as user actions. The first read after a filter change now sends the marker.
- Owner column: the record has no owner field. The PR draft names this for the approver.
- Checks on `1e7b13a`: `make lint`, `make test` (pytest 6,100, Vitest 1,801), `make security` and `make changelog-check` passed.
- `make e2e-dev`: 154 passed and 1 failed. The failure was `at108-two-tabs.spec.ts`, in the sign-in of the second user. The case does not open the project page.
- That spec alone failed once on the branch, then passed 3 times of 3. On an export of main it passed once. `git worktree add` is not allowed here, so the main run used `git archive` in `/dev/shm`. The export was removed afterwards.

## 2026-12-31: review round 4

- Conflict base: the set of touched fields only grew. A field that the user changed and then set back still counted, and the next save reverted the change of another user. The Dialog now keeps no set. After a conflict, a field counts as an edit only while its draft value differs from the old base.
- Body builders: `managedBody` and `correctionBody` name only the fields that differ from the current base. A create has no base and names the kind, the title, the status and each filled optional field.
- Picker focus: `fieldset disabled` removed the focus from a picker control during a save. The picker controls and the Kind and Status selects are now inert with `readOnly` or `aria-disabled`, and their handlers do nothing during the save.
- Shared e2e state: the suite runs with one worker and no stored sign-in state. The `risks-issues` project runs after the `at108` project. It shares only the synthetic users and the stack, each test in its own browser context.
- Checks on `1443a57`: `make lint`, `make test` (pytest 6,100, Vitest 1,804), `make security` and `make changelog-check` passed. `make e2e-dev` passed 155 of 155, every AT-108 case included.

## 2026-12-31: merge of main (packet 158)

- PR #235 (packet 158, grant management API, migration `0020` after `0021`) merged into main as `2fa5515`. A merge commit of `origin/main` on `baf12a8` brings it in. There is no rebase, so the PR moves by fast-forward.
- Conflict: `web/src/ProjectHistory.tsx` only. `web/src/projectsApi.ts` merged with no conflict.
  - Kept from main: the `EntryText` switch with the grant and visibility texts, `granteeText` and the fallback "changed the project." for an unknown `project.*` action.
  - Kept from this branch: the five `risk_issue.*` texts, `RiskEntryText` and the fallback "made a change.". The guards for an entry without its fields stay in the RAG, lifecycle and edit cases. Such an entry falls to the packet 158 fallback.
  - Routing: `HistoryEntry` sends only a `project.*` action to `EntryText`. Every other entry, also one without an action, goes to `RiskEntryText`. So the history Dialog of a record keeps "made a change.", as spec 162 states.
- Semantic conflict in the tests: the branch test `AC6: an unknown project history action shows neutral text and never fails` expected "made a change." for `project.archived`. The packet 158 test expects "changed the project." for an unknown `project.*` action. Main is the merged behaviour, and the test intent is a neutral text that never fails. So the branch test now expects the packet 158 text. Spec 162 names this in its list of changed files.
- Interaction with restricted visibility:
  - API: the risk/issue reads use `visible_projects()`, which already reads the visibility and the grants. Main changed no file in `pm/policy` or `pm/modules/risks_issues`. A new pytest uses the packet 158 route to make a project restricted. Then the project read, the register, the record, the revisions and the history answer `404` to an organisation member without a grant. Before the change, the revisions answered `403` to that reader, which is the AC-20 audience. A named grant gives the reads back. No route leaks.
  - Web: a live access loss calls the purge of `ProjectOverview`. It drops the shown project, so the register, the counts and the detail unmount before the reread answers. A new Vitest case holds the reread and checks this for `subscription.closed {access}` and `view.refetch`. With the purge body removed, both cases fail. Without a held reread the `404` alone hides the page, so the held reread is necessary.
- Checks on the merge commit: `make lint`, `make test` (pytest 6,183, Vitest 1,811), `make security` and `make changelog-check` passed. `alembic heads` gives one head, `0020`.
- `make e2e-dev`: 152 passed and 3 failed, at a host load of about 4.7. The failures were `at108-account-switch`, `at108-back-forward` and `at108-two-tabs`, each in the sign-in of the second user. Main changed only `ProjectHistory.tsx`, `projectsApi.ts` and a history test in `web/`, so the merge does not touch the sign-in path. The `at108` project alone then passed 52 of 52. Round 3 recorded the same kind of AT-108 sign-in failure.

## 2026-12-31: fix round after the merge

- Second merge: `origin/main` moved to `0f1142a` (packet 163, custom field definitions on projects and risks, no migration). A new merge commit on `8f81c004` brings it in, with no conflict. Packet 163 changes only API, policy and field files. `alembic heads` stays one head, `0020`.
- Review finding, blocking: the first merge chose the history texts by the action prefix.
  - An unknown action without `project.` got the risk/issue text in the project history.
  - A `project.grant_added` entry without `grantee` threw in the history Dialog of a risk/issue. That broke AC6.
- Fix: `HistoryEntry` takes the list as `view` (`project` or `risk-issue`), never the action prefix.
  - The project history shows only the project texts. Each unknown or incomplete entry, a `risk_issue.*` entry included, shows "changed the project.".
  - The Dialog shows only the risk/issue texts. Each unknown or incomplete entry, a `project.*` entry included, shows "made a change.".
  - A grant entry without its grantee name now falls to the project fallback. Before, it read `grantee.name` and threw.
  - One new Vitest case for each list. With the old prefix choice put back, both cases fail.
- Review findings, not blocking:
  - The comment in `test_risks_issues_restricted.py` and the test plan said the owner reads the revisions. The revisions are for administrators only (AC-20). The comment and the test plan now say so.
  - After the grant, the test now asserts that the grantee gets `403 forbidden` on the history. The grantee is a reader, and the history is for the owner and administrators.
- Checks on `540a030`: `make lint`, `make test` (pytest 6,229, Vitest 1,813), `make security` and `make changelog-check` passed. `make e2e-dev` passed 155 of 155, every AT-108 case included.

## 2027-01-01: second fix round

- Review findings, blocking (AC6):
  - Project history: the texts read fields with no type check. A RAG change with no reason showed an empty reason. A visibility change with an unknown value showed "another value". A grant with an unknown `grantee_type` showed that value.
  - History Dialog of a risk/issue: a managed edit showed its changes without a valid `fields` list.
- Fix: one text builder for each action, in a table for each list (`PROJECT_TEXTS` and `RISK_TEXTS`). Each builder checks the fields of its action first and gives null when a check fails. A null, or an action not in the table, gives the fallback of the list.
  - Shared checks: `isKnown` (a string that is a key of the label table), `isFieldList` (a non-empty list of non-empty strings) and `isNonBlank`.
  - Project history: a RAG change needs a known rating and a nonblank reason. A status change needs a valid `fields` list and known statuses. An edit needs a valid `fields` list. A visibility change needs a known `to_visibility`. A grant needs `grantee_type` `user` or `team` and a grantee with a string name. An empty name still shows "a user" or "a team" (packet 158).
  - Dialog: a managed edit shows its changes only with a valid `fields` list. Inside a valid change, a missing or unknown value shows "unknown". A responsible person that is not an object shows "unknown", and a missing one shows "Not set", as before. A create needs a known kind and status. A correction needs a valid `fields` list.
  - Packet 158 showed "another value" for an unknown visibility. That entry now shows "changed the project.", which the review asks for.
- Tests: 17 new Vitest cases. With the previous `ProjectHistory.tsx`, 14 of them fail. The cases of a grant without a grantee passed before, because the first fix round covered them.
- Test order: the first fix round put its Dialog test between an existing comment and the test that the comment belongs to. The comment is back above its own test.
- Checks on `3a61c51`: `make lint`, `make test` (pytest 6,229, Vitest 1,831), `make security` and `make changelog-check` passed. `make e2e-dev` passed 155 of 155.
