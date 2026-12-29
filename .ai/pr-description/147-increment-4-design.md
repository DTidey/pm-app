## Summary
- Spec: `docs/specs/147-increment-4-design.md`. Test plan: `docs/test-plans/147-increment-4-design.md`.
- A design packet for Increment 4, "Project oversight and content lifecycle". It changes no code, no requirement document, no ARCHITECTURE.md and no ADR.
- It covers the Increment 4 row of 06 section 2.3 and every DEC that moved work into Increment 4. These DECs are DEC-16, DEC-22, DEC-27, DEC-37.3, DEC-44.9, DEC-45.15, DEC-46.4, DEC-47.2, DEC-50.3, DEC-50.4, DEC-52.5, DEC-52.9, DEC-54.1, DEC-55.3, DEC-55.4 and DEC-61.
- Readiness: every "before Increment 4 begins" rule is met (DEC-31.4, DEC-37.3, DEC-61.3). Increment 3 is accepted (DEC-60.6).
- David approves the design by answering "Decisions for David". A later docs packet records the DEC. This packet records no DEC and marks nothing C.
- No new ADR: ARCHITECTURE.md 5.1 and 6.1 already hold the storage and topic choices as P text, and ADR-0009 covers the live path. No new runtime dependency.
- Behaviour change: none. Recommended design:
  - Project page at `/projects/{id}/overview`. The project `PATCH` edits standard fields with `If-Match`.
  - Risks/issues: a `risk_issue` table with `RI-` IDs. A text edit is a PUB-01 correction with a reason.
  - Written updates: `progress_update`. A correction keeps `progress_published_at`. A withdrawal leaves every ordinary read.
  - Grants, visibility and owner transfer: access changes with the revision bump, `access.changed` and the audit.
  - Archive: project and task archive and restore, the LIF-03 suite and the D-06 labels. Also archived views, the search and My tasks switch and bulk archive of Done tasks.
  - Custom fields on projects and risks/issues on the Increment 3 model, with "required when created" and "Contributors only".
  - RAG: four `project` columns, `PUT /rag` with a reason, history for the owner and administrators, and a note 8 test.
  - Live: the `project:{id}` topic and one grouped outbox event for a project archive.
  - Global lock: every archive, restore, correction and access change holds the `disclosure_revision` row `FOR UPDATE` (AC-25 rule 20). The project restore stays one transaction, as AC-28 and ARCHITECTURE.md 5.3 require. I4-17 measures the hold.

## Changes
- `docs/specs/147-increment-4-design.md` (new): sources, readiness, current state on main, the design (sections a–j), the build plan, the acceptance mapping, decisions, risks and follow-ups.
- `docs/test-plans/147-increment-4-design.md` (new): the review checks of the spec. The validator counts `log/` as code, so the PR needs a test plan.
- `docs/changelog/unreleased/147-increment-4-design.md` (new): the changelog fragment.
- `log/147-increment-4-design.md` (new): the reasoning of this packet.
- `.ai/pr-description/147-increment-4-design.md` (new): this draft.

## Decisions for David
1. Project page address: A, `/projects/{id}/overview`, board unchanged (recommended).
2. Risk/issue text edits: A, a text edit is a PUB-01 correction with a reason (recommended).
3. Owner transfer P text (D-02, AT-19): A, adopt it, with no automatic grant (recommended).
4. Visibility change: A, its own access-management route, allowed when archived (recommended).
5. Search and My tasks switch: A, Unarchived only and Include archived (recommended).
6. Archived view: A, lists on the project page and the team board, Restore on the task page (recommended).
7. Counts on the project list and page: A, follow the selected archive scope, Unarchived only by default (recommended).
8. Project archive live event: A, one grouped `project.archive_changed` event that the hub expands into `task.left_board` frames (recommended).
9. Project custom field limit: A, 30 for each project, tasks and risks/issues together (recommended).
10. Responsible person: A, any unsuspended user who can read the project (recommended).
11. P text and content limits: A, adopt the PR-02 RAG defaults, the 12.1 limits, a 500-character reason, pages of 20 and no grant limit (recommended).
12. Project history: A, RAG, values, edits, archive, owner, grants and visibility, for the owner and administrators (recommended).
13. Project restore: A, one access-change transaction (recommended). It conforms to the C texts of AC-28 rule 5, AT-106 and DEC-29.4, and the P text of ARCHITECTURE.md 5.3. The two-step option B needs a DEC and ADR-0010.
14. The RAG route and CF-05: A, a RAG change is exempt from "required when created" (recommended).
15. Access-change `Timeouts`: A, `Timeouts(lock="2s", statement="10s")` for every access change, the bulk archive included (recommended).
16. Global lock targets: A, p95 hold at most 200 ms for short access changes and 3 s for a 5,000-task restore (recommended).
17. Viewers and project custom fields on risks/issues: A, the value response embeds label, type and options, with no definition read (recommended).

## Build plan
- I4-00 DEC docs packet with the answers.
- I4-01 Project edit API (`0016`). With I4-02.
- I4-02 Project page screen. With I4-01.
- I4-03 Live project page (`project:` topic). Own.
- I4-04 RAG rating, history and the note 8 proof (`0017`). Own.
- I4-05 Written updates API (`0018`). Own.
- I4-06 Written updates screen. With I4-08.
- I4-07 Risks/issues API without custom values, and AT-137.12 (`0019`). Own.
- I4-08 Risks/issues screen. With I4-06.
- I4-09a Project access before-state in `Actor` and the selectors. Own.
- I4-09b Grant management API (`0020`). Own.
- I4-10 Owner transfer API. With I4-11.
- I4-11 Access screen. With I4-10.
- I4-12a Task archive writes (`0021`). Own.
- I4-12b Project archive writes, the one-transaction restore and the grouped event (`0022`). Own.
- I4-12c LIF-03 suite. Own.
- I4-13 Archive views and the search and My tasks switch. Own.
- I4-14 Bulk archive of Done tasks. Own.
- I4-15a Field definitions on projects and risks/issues. Own.
- I4-15b Values on projects and risks/issues (`0023`). Own.
- I4-16a "Contributors only" purge for project and risk/issue fields. Own.
- I4-16b Project and risk/issue field screens. Own.
- I4-17 FIX-01 and FIX-02 data and measurement, with the global lock hold time. Own.
- I4-18 Increment 4 atomic catalogue, with the new bulk archive and owner transfer cases. Own.
- I4-19 Increment 4 acceptance run. Own.

## Not in this PR (Follow-ups)
- The DEC with David's answers and the document changes of the spec, "Follow-ups": ARCHITECTURE.md 4.5, 5.1, 5.2, 6.1 and 8, ADR-0009, 01 and 03.
- The build packets I4-01 to I4-19.
- Open risks: the global `disclosure_revision` lock and more revision bumps, project page traffic, the archive event query cost and the open OI-12 and OI-13. The spec, "Risks and open items", lists them.

## Checks
- Spec link: `docs/specs/147-increment-4-design.md`.
- Security review disposition: no code change, so no direct security impact. The spec, "Security considerations", lists the design points for reviewers.
- `make lint` on `0cb72c2`: pass. Ruff "All checks passed!", mypy "Success: no issues found in 515 source files", import-linter "Contracts: 4 kept, 0 broken", tsc and ESLint.
- `make test` on `0cb72c2`: pass. Pytest "5493 passed in 1470.82s (0:24:30)". Vitest "Test Files 81 passed (81)" and "Tests 1584 passed (1584)". The web build and the no-eval check pass.
- After this run, only Markdown files changed (the docs edits of rounds 4 to 7 and these result lines). `make test` was not run again.
- `make lint` on the round 7 content: pass.
- `make changelog-check`: "2 fragment file(s) and the Unreleased section pass the check."
- `.github/scripts/validate_pr.py` with a synthetic event (base `origin/main`, head the amended commit): "PR validation passed."
- A documentation style check of the five files: no long sentence, semicolon, modal verb, Latin abbreviation or contraction.
- [x] AC1: One recommended option and at least one rejected alternative for each real design choice.
- [x] AC2: Every design statement has a C, P or New basis.
- [x] AC3: Every existing name is present on main at `b7e43d7`.
- [x] AC4: Readiness states each "before Increment 4 begins" rule, met or not, with its DEC.
- [x] AC5: Ordered packets with scope, migrations, AT-nn, dependencies and the PR grouping.
- [x] AC6: The acceptance mapping covers every Increment 4 rule and AT part, and lists the cases with no packet.
- [x] AC7: The decisions cover the open P text, the limits and the runtime dependency question, each with 2-4 options.
- [x] AC8: The spec states that no new ADR is necessary, and why.
- [x] AC9: The packet changes only the spec, the test plan, the PR draft, the changelog fragment and the log file.
