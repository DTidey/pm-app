## Summary
- Spec: `docs/specs/065-increment-3-design.md`. Test plan: `docs/test-plans/065-increment-3-design.md`.
- A design packet for Increment 3, "Daily team working". It changes no code, no requirement document, no ARCHITECTURE.md and no ADR.
- It covers the Increment 3 row of 06 section 2.3 and every DEC that moved work into Increment 3. These DECs are DEC-41.1, DEC-42.3, DEC-44.9, DEC-45.15, DEC-45 conditions 3 and 4, DEC-47.2, DEC-47.4, DEC-47.7 and DEC-47.17.
- Readiness: every 06 section 2.2 rule for Increment 3 is met (DEC-31.4, DEC-37.3, DEC-05 through DEC-31.1). Increment 2 acceptance stays open (packet 061).
- David approves the design by answering "Decisions for David". A later docs packet records the DEC. This packet records no DEC and marks nothing C.
- No new ADR: ARCHITECTURE.md 5.2 already holds the custom field storage model, and ADR-0008 and ADR-0009 hold the other architecture choices.
- Recommended design:
  - Team boards: new read routes under `/api/v1/teams/{team_id}/board` on the existing `team_board_rank`. Each readable task once. Project and origin filters (DEC-44.9).
  - Team board live: the `team-board:{team_id}` topic, `column.changed` and the first writer of `task.left_board`.
  - Comments: a `task_comment` table, author edit with `If-Match`, administrator hide and unhide, no delete.
  - Notifications: status and comment notifications for current eligible assignees, with the activity row as the event.
  - History: new activity actions for comments and custom field values. Old values only for fields that the reader can read now.
  - Bulk actions: one atomic route for at most 100 tasks. Assignee replacement and team change now, bulk archive with the Increment 4 archive writes.
  - Team retirement: a checklist on the administration team page that uses the bulk team change.
  - Custom fields: the ARCHITECTURE.md 5.2 model on tasks, both tiers, nine types, board filters and Sort by, administration screens.
  - Job worker: accept ADR-0008, `procrastinate==3.12.0` in a `worker` service. The CF-10 mapping and conversion is its first job.
  - KX-07: Back to board restores the loaded pages and the scroll position from a session-bound memory store. The history state keeps its confirmed content.

## Changes
- `docs/specs/065-increment-3-design.md` (new): sources, readiness, current state on main, the design (sections a–j), the build plan, the acceptance mapping, decisions, risks and follow-ups.
- `docs/test-plans/065-increment-3-design.md` (new): the review checks of the spec. The validator counts `log/` as code, so the PR needs a test plan. David allows it as a scope exception (PM-189 A).
- `docs/changelog/unreleased/065-increment-3-design.md` (new): the changelog fragment.
- `log/065-increment-3-design.md` (new): the reasoning of this packet.
- `.ai/pr-description/065-increment-3-design.md` (new): this draft.

## Acceptance Criteria
- [x] AC1: One recommended option and at least one rejected alternative for each real design choice.
- [x] AC2: Every design statement has a C, P or New basis.
- [x] AC3: Every existing name is present on main at `2ac535e`.
- [x] AC4: Readiness states each 06 section 2.2 rule for Increment 3, met or not, with its DEC.
- [x] AC5: The build plan lists ordered packets with scope, migrations, AT-nn, dependencies and the PR grouping.
- [x] AC6: The acceptance mapping covers every Increment 3 rule and AT part, and lists the cases with no packet.
- [x] AC7: "Decisions for David" covers the ADR-0008 dependency, the pin, the comment rules and the bulk scope and limits.
- [x] AC8: The spec states that no new ADR is necessary, with the reason.
- [x] AC9: The packet changes only the spec, the test plan `docs/test-plans/065-increment-3-design.md` (PM-189 A exception), the PR draft, the fragment and the log file.

## Decisions for David
1. ADR-0008 and the job worker: A, accept ADR-0008 and build the `worker` service with the relay jobs consumer.
2. New runtime dependency: A, `procrastinate==3.12.0`, pinned exactly.
3. Comment rules: A, author edit with no time limit, no delete, administrator hide and unhide, no old body kept.
4. Discussion order: A, oldest first.
5. Bulk scope: A, assignee replacement and team change now, bulk archive in Increment 4. Option B needs a DEC first (DEC-46.4).
6. Bulk assignee replacement: A, replace person X with person Y, or remove X.
7. Bulk revision check: A, the `change_revision` of each task from the preview. Option B compares the detail, workflow and scope revisions and the assignees of every task.
8. Bulk selection: A, a select mode on both boards, plus the retirement checklist.
9. Handover: A, the `needs_active_assignee` flag and filter, and a read-only list of projects with an inactive owner. Option C needs a DEC first (Increment 4 row).
10. Retired field history: A, label and "changed", no values.
11. Custom fields at creation: A, not in the create form.
12. Dialog: A, the Base UI Dialog after a CSP check.
13. Open limits: A, comment 10,000, label 100, help text 500, option label 100, at most 10 field filters.
14. Live events of the CF-10 job: A, one grouped outbox event.
15. KX-07 return state: A, a session-bound memory store for the counts, anchor IDs and scroll offset. Option B, the history state, needs a DEC that revises DEC-29.5.

## Build plan
- I3-00 DEC docs packet: the answers and the follow-up document changes.
- I3-01 Team board read API (own PR).
- I3-02 Team board screen and team board task creation (own PR).
- I3-03 Team board drag and reorder (one PR with I3-04).
- I3-04 KX-07 usable position (one PR with I3-03).
- I3-05 Live team board (own PR, risky).
- I3-06 Comments API, `task.discussion_revision`, the tolerant inbox reader and the server link preview checks in two deploy steps, migration `0011` (own PR).
- I3-07 Comment screens on the task page (one PR with I3-08).
- I3-08 Status and comment notifications and the AT-84 comment case, after I3-05 (one PR with I3-07).
- I3-09 Bulk actions API and `task.assignee_replaced`, migration `0012`, after I3-05 and I3-06 (own PR, risky).
- I3-10 Bulk selection and the team retirement checklist (own PR).
- I3-11 Field definitions API, migration `0013` (own PR).
- I3-12 Field values API and the CF-17 removal (own PR).
- I3-13 Person fields and the picker (own PR).
- I3-14 Field administration screens (own PR).
- I3-15 Task page and card fields, with the field purges (own PR).
- I3-16 Board field filters and Sort by, API (own PR).
- I3-17 Board field filters and Sort by, screen (own PR).
- I3-18 Job worker foundation, migration `0014` on Alembic's connection (own PR, risky).
- I3-19 CF-10 job with admission, run budget, job-ID fencing and recovery, migration `0015`, after I3-13 (own PR, risky).
- I3-20 FIX-01 and FIX-02 data and measurement, after I3-06 and I3-19 (own PR).
- I3-21 Increment 3 atomic catalogue, after I3-20 and the Q3 and Q4 answers (own PR).
- I3-22 AT-101 validation packet (own PR).
- I3-23 Increment 3 acceptance run, after every feature and measurement packet (own PR).

## Review round 2 (PM-189 A)
- Fixed the 14 Codex findings in the design. First: the link preview token, the key scope in history, the audit `SELECT` grant and unlogged removed values.
- Also: the team-board departure of a project-link move.
- Also: task checks through coalescing, the field and role purges, the notification eligibility join and the inbox state from the event.
- Also: one bump with scope records for a bulk change, and attempt ownership and recovery for the CF-10 job.
- Also: the sorted drag rule and the session-bound KX-07 store.
- Also: the test plan exception, the build plan dependencies and the parameter names.
- The generalising check added regression rows (AT-28, AT-37, AT-65, AT-66) and the grouped-event hand-off check.
- It also added the bulk retry rule and moved the field purges to I3-15.

## Review round 3
- The link `PATCH` cannot change the description or the title. The preview and its token come from one snapshot.
- Team board items are screened before they count toward any `OutQueue` limit, fold or refetch decision.
- An operational task attached to a restricted project leaves the team board for members without a grant, with a purge.
- After a membership removal or a team retirement, only subscriptions that fail `TEAM_BOARD_READ` close.
- Purges after field changes and administrator downgrades reach only affected views.
- A comment writes an access-checked `column.changed` on each board, with no rank change (AT-84).
- The CF-10 job fences by job ID, budgets across job IDs, replaces an ended job atomically and locks task rows in ID order.
- The Procrastinate schema runs on Alembic's connection, with a recovery test after an injected failure.
- Decision 7 B also compares the assignees. A new action `task.assignee_replaced` records both sides (migration `0012`).
- The inbox reader becomes tolerant of unknown kinds in I3-06. The rollback limit is in the spec's risks.
- AT-10 and AT-72 are split by dependency. The moderation actor and time are P (AT-29).

## Review round 4
- The link token binds the task, the destination scope and its effective audience, on both save paths. I3-06 ships these checks with comments.
- A comment hide purges the discussion and the cached link preview in every tab. A field retirement also purges filter and sort state.
- Stale queue screens are screened again before a fold, a refetch collapse or a slow-client closure.
- One supported-kind selector serves the inbox list, count, cursors and both mark routes.
- The bulk preview reads one snapshot. Comments raise `change_revision`, as DEC-45.9 requires.
- The CF-10 job counts runs as `attempts + 1` and across job IDs. It separates `pending_dispatch` from `dispatched` and sets lock, statement and idle timeouts.
- The I3-18 image is the rollback floor once a `field_change` exists.
- New dependencies: I3-09 after I3-05, I3-19 after I3-13. The AT-57, AT-61 and AT-123 child parts each have a packet or a later increment.

## Review round 5
- Fold, refetch-collapse and closure decisions read the committed `disclosure_revision` under its row lock, not the watcher's cached value.
- I3-06 deploys in two steps: the token client first, then the mandatory token with the comment routes. Change project keeps working.
- Rollback floors: I3-06 for comments and new notification kinds, I3-12 for custom field values, I3-19 for `field_change`.
- The CF-10 run count is `field_change.runs`. It counts deaths before a claim and adds one run for a missing job.
- KX-07 uses the default page size for a saved count of 0. I3-20 depends on I3-06. AT-97 maps My tasks and search to I3-16 and I3-17.

## Review round 6
- A link `PATCH` that also changes the team is refused, so the preview and the check use the final team.
- I3-06 ships the client purge of hidden comments with the link preview. A move purges removed field values (I3-12).
- Folds count only candidates screened under the committed revision lock. The outgoing frame comes from changes still authorised at hand-off.
- Retirement purges reach only boards where the field was eligible for cards, filters or Sort by.
- A bulk team change raises `detail_revision`, as the single team write does.
- The CF-10 run count only rises. Cancelled, aborted and missing jobs end `failed`. Timeouts apply before the first lock of `run_protected_write()`.
- The Procrastinate 3.12.0 schema is frozen with its migration. Revision numbers follow merge order.
- AT-56 names the KX-06 quick-create check. Decision 11 B needs a DEC. The test plan points to the spec table as the complete list.

## Review round 7 (PM-194 A)
- At hand-off, the writer recomputes a fold from the changes that are still authorised. One surviving change goes out as `column.changed`.
- The grouped CF-10 event keeps the originating scope of each change for the frame checks.
- Retirement purge eligibility follows the board features of each deploy, with `project.card_field_keys` for project cards.
- Purges use their own channel, not the session channel of `web/src/sessionSignal.ts`. An unaffected sibling tab stays signed in.
- The link `access.changed` payload carries `from_project_id`, so `undo()` in `affected.py` finds the inboxes that lost the task.
- A `PATCH` that changes the project and custom values together is refused (AT-123).
- Fixes of the mapping: the I3-01 test uses `project`. AT-99 maps to I3-17. AT-105 runs in I3-06. The migration summary keeps `0012` for bulk actions.
- Risks: the live-event and client-purge rules are best effort at design level. The AC-27 and AC-29 tests of each build packet are the binding control.

## Review round 8 (PM-195 A)
- A frame from a CF-10 change needs both current task access and originating-scope access at hand-off. Findings 2 to 7 are open items of their build packets.

## Open items
The design states each obligation. The build packet closes it with code and tests:
- I3-05: screen and fold under the committed revision lock. Choose the outgoing frame at hand-off from authorised changes only.
- I3-06 and I3-12: client purges for a hidden comment and for removed values, also on reconnect, in every tab and for late responses.
- I3-09 and I3-19: the `timeouts` argument of `run_protected_write()`, tested with the disclosure lock held.
- I3-18: the frozen 3.12.0 schema file and the injected-failure test.
- I3-19: the run count that only rises, and the terminal states for cancelled, aborted and missing jobs.
- I3-19 (round 8): a CF-10 frame needs current task access and originating-scope access, not the OR rule of `_passes()`. Test the move to a readable project.
- I3-05: when the sole survivor of a fold is `task.left_board`, keep that frame type. Apply the normal fold rules to the authorised changes alone, and test both cases against a run without the burst.
- I3-15: use `show_on_cards` for organisation fields on both board types, and `card_field_keys` only for project custom fields. Test a displayed organisation field on a project board before I3-17.
- I3-06: bind the purge channel to the current application session. Test that an old tab's purge reaches only tabs of that session.
- I3-08: ship the `from_project_id` producer, the `access.changed` allowlist (`PAYLOAD_KEYS` in `outbox.py`) and the `undo()` change together, before the new notification writers. Test that a stalled refetch leaves no stale title or count.
- I3-19: count each execution before a requeue, also repeated deaths before the claim on one job ID. Test three consecutive deaths before the claim.
- I3-21: list the AT-99 report target-date assertion with the Increment 5 report cases.

## Not in this PR (Follow-ups)
- The DEC with David's answers and the document changes in the spec, "Follow-ups". They touch the register, ADR-0008 status, ADR-0009, ARCHITECTURE.md 3.2, 4.5, 5.1, 5.2, 5.5, 6.1, 6.6, 7.2 and 12.1, and 01 and 06.
- The answers to `docs/reviews/increment-2-acceptance.md`, section 8 (packet 061). The spec lists the items that this design touches.
- Open risks: the CF-10 job locks every affected task for its transaction. The team board adds fan-out cost. OI-12 and OI-13 stay open for the worker.

## Checks
- `make lint`: pass (ruff, mypy, import-linter 4 contracts kept, tsc, ESLint).
- `make test`: pass. pytest 4235 passed. Vitest 1005 passed in 44 files. The web build and the no-eval check pass.
- `make changelog-check`: pass (2 fragments).
- `.github/scripts/validate_pr.py` with a synthetic event for this branch: "PR validation passed."
- A Python style check of the five files: no sentence over 25 words, no semicolon, modal verb, Latin abbreviation or contraction.
- `git diff --name-only origin/main...HEAD`: the five packet files only.
