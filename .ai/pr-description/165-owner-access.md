## Summary

- Spec: `docs/specs/165-owner-access.md`
- Test plan: `docs/test-plans/165-owner-access.md`
- PR draft path: `.ai/pr-description/165-owner-access.md`
- Build packets I4-10 (owner transfer API) and I4-11 (access screen) of `docs/specs/147-increment-4-design.md`, approved by DEC-62.18. The build plan pairs them in one PR.
- Requirements covered:
  - AC-04, AC-10 note 6, AC-12, AC-25 rule 20, AC-27 rules 17 and 18, AC-28 and AC-29 rules 1 and 2
  - D-02 (owner transfer), AT-19, AT-39, ON-02, LIF-03, OPS-03
  - DEC-28.5, DEC-29.4, DEC-47.2, DEC-50.6, DEC-52.9, DEC-62.3, DEC-62.12, DEC-62.15 and DEC-62.18.
- Behaviour change:
  - The owner and administrators transfer a project to an enabled Contributor or administrator. The transfer adds no grant for the former owner.
  - The transfer is an access change: one bump, `access.changed`, one audit row, one history entry and `project.changed {detail}`.
  - A project page whose user gains or loses the manager status, by a role change or a transfer, gets `view.refetch`.
  - The project page has the access section for the owner and administrators. The ON-02 list links to it.

## Changes

- API:
  - `api/src/pm/modules/projects/owner.py` (new): `transfer_owner()`.
  - `api/src/pm/modules/projects/grant_reads.py`: `owner_candidates()` and the shared page helper.
  - `api/src/pm/modules/projects/router.py`, `schemas.py` and `history.py`: the two routes, `OwnerChange`, `OwnerCandidatePage`, `OwnerChangedEntry` and the owner history entry.
  - `api/src/pm/common/problems.py`: `422 owner_unchanged` and `OWNER_RESPONSES`.
  - `api/src/pm/live/outbox.py`: `from_user_id` and `to_user_id` in `PAYLOAD_KEYS`.
  - `api/src/pm/live/affected.py`: the `project.owner_changed` branch of `_Before.undo()`.
  - `api/src/pm/live/project_affected.py` (new) and `api/src/pm/live/access.py`: the project page rule.
- Web:
  - New: `ProjectAccess.tsx`, `ProjectOwnerTransfer.tsx`, `AccessCandidates.tsx`, `AccessConfirm.tsx`, `accessApi.ts` and `accessWrite.ts`.
  - Changed: `ProjectOverview.tsx` (renders the section), `ProjectHistory.tsx` (owner entry), `AdminInactiveOwners.tsx` and `AdminUsers.tsx` (the "Transfer owner" link), `projectsApi.ts` (types) and `api.ts` (`owner-unchanged`).
- Tests:
  - New: `api/tests/test_project_owner_api.py`, `test_project_owner_access.py`, `test_project_owner_catalogue.py`, `owner_support.py`, `web/src/ProjectAccess.test.tsx` and `e2e/tests/project-access.spec.ts`.
  - Updated: `web/src/ProjectHistory.test.tsx`, `web/src/AdminRetireTeam.test.tsx`, and the four route inventories (appended lines only).
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/165-owner-access.md` and `log/165-owner-access.md`.
- No migration and no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR, spec 147 or a catalogue.

## Tests

- [x] AC1: `PUT /owner` with `If-Match` sets the owner to an enabled Contributor or administrator with `204` and the new `ETag`. It adds no grant for the former owner.
- [x] AC2: A missing, suspended or Portfolio viewer target gets `422 invalid_reference`. The current owner gets `422 owner_unchanged`. No `If-Match` gets `428`, a stale one `409`. A refusal changes nothing.
- [x] AC3: The route allows the owner with the Contributor role and administrators, in every project state. Another reader gets `403`, also a role-ineligible owner. A user who cannot read the project gets `404`.
- [x] AC4: The transfer runs as an access change with the `Timeouts` of DEC-62.15 and the lock order of DEC-29.4. It bumps the disclosure revision once and writes the `access.changed` payload, one audit row, one history entry and `project.changed {detail}`.
- [x] AC5: After a transfer the new owner has the owner powers and reads the RAG history. The former owner gets `403` on owner-only writes and on the history, and keeps only the read of other routes (AT-19, AT-103).
- [x] AC6: The AT-106 pairs pass through the transfer route with controlled pauses. Transfer first: the former owner's RAG change gets `403`, and nothing of it commits. RAG change first: it stays, and the next one is denied.
- [x] AC7: `GET /owner-candidates` serves managers only. It pages 20 enabled Contributors and administrators without the current owner, with the ID and the name only.
- [x] AC8: `_Before.undo()` undoes an owner transfer. A team board or an inbox of a former owner with partial loss gets `view.refetch`.
- [x] AC9: A project page that stays readable gets `view.refetch` when a role change or a transfer changes the manager status of its user. An owner with the page open in two tabs who is downgraded to Portfolio viewer gets it in both tabs. A grant removal gives the owner's page nothing.
- [x] AC10: The project page shows the access section to the owner and administrators only. Viewers and other Contributors see no access control.
- [x] AC11: The section adds and removes user and team grants, and changes the visibility with a confirmation that names the grants that keep access.
- [x] AC12: The section transfers the ownership with a confirmation that states the loss of access of the previous owner on a restricted project. Conflict, `422` and retryable `503` answers keep the dialog with their message.
- [x] AC13: The section reads the project again on `project.changed` and `view.refetch`, and closes on an access loss. The ON-02 list action "Transfer owner" opens the access section of the project.
- [x] AC14: The project history shows the owner entry with both names and no ID.

The test plan maps each AC and each catalogue child case to its test.

## Items for the approver

- Decision 3 option A (DEC-62.3): the transfer adds no grant for the former owner.
  - On a restricted project without another route, the former owner loses the project at once. The open project page closes (`test_at88_17_transfer_closes_former_owner_page`), and the next read is `404`.
  - The transfer confirmation says so before the user confirms (Vitest "AT-19.20, AT-19.21", Playwright).
- The role-downgrade purge (spec 147 section d, I4-10):
  - The access watcher now re-checks project pages that stay readable. A page gets `view.refetch` when a role change or an owner transfer changes whether its user manages the project.
  - A page that gains the manager values gets `view.refetch` too, for example the new owner. Spec 147 compares the manager view before and after.
  - Without the rule, `test_at107_36_38_downgrade_refetches_both_project_tabs` and `test_transfer_refetches_former_and_new_owner` fail. The log records the run.
- The paired I4-10 and I4-11 PR: the API and the screen land together, as the build plan says. The screen uses the grant routes of packet 158 and the transfer route of this packet.
- New P details of this spec (DEC-62.18 allows them), each with its reason in the spec decision log:
  - the transfer answers `204` with `ETag`
  - a new route `GET /owner-candidates`, because the grant candidates hold Portfolio viewers
  - `owner_unchanged` comes before `invalid_reference`, and the revision check before both.
- AT-143.12 and AT-143.13 (Increment 3 catalogue, C, DEC-52.9): the tests now allow one "Transfer owner" link in each row, because a link that sends no request changes no project or owner.

## Not in this PR (Follow-ups)

- A live refresh of other manager tabs after a grant change. A grant change writes no `project.changed`, so another open manager tab shows a new grant at its next read. A manager-only event needs a hub check for managers (spec 147 section h, AC-27 rule 9).
- The I4-18 catalogue update: the AT-143.12 and AT-143.13 reading above, and the status of the I4-10 and I4-11 child cases.
- ARCHITECTURE.md: the owner transfer route, the owner candidates route and the project page rule of the access watcher.
- I4-12c (LIF-03 suite) adds the transfer to its table of every project state.

## Checks

Merge round 2: `origin/main` at `1a806300` (packet 162) is merged in `195fe880`. Commit `997bcc98` maps the route transfer restore pair to AT-106 in the packet 166 test plan. Every check ran once, as its own command, on `997bcc98`.

- `UV_NO_SYNC=1 make lint`: pass (ruff, ruff format, mypy with no issues in 600 source files, import-linter, tsc and ESLint).
- `UV_NO_SYNC=1 make test`: pass. pytest gave 6360 passed. Vitest gave 2118 passed in 93 files. The web build and the no-eval check pass.
- `UV_NO_SYNC=1 make security`: pass. Bandit, pip-audit and both npm audits report nothing.
- `UV_NO_SYNC=1 make changelog-check`: pass (21 fragments).
- `uv run --no-sync alembic heads`: one head, `0022`, as on main. This packet adds no migration.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 159 passed and 1 failed.
  - The three tests of `project-access.spec.ts` pass. Their axe-core scans report 0 violations.
  - The failure is `field-admin.spec.ts:86`. It timed out on the "Project fields" button after the administrator sign-in. This packet does not change that flow.
  - The `field-admin` project alone gave 6 passed, that test included.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
