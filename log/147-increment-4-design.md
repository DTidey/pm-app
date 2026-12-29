# Packet 147: Increment 4 design and build plan

## 2026-12-29: first version

Scope and sources:
- The scope is the Increment 4 row of 06 section 2.3 and every DEC that names Increment 4. `grep -rn "Increment 4" docs/` found DEC-16, DEC-22, DEC-27, DEC-37.3, DEC-44.9, DEC-45.15, DEC-46.4, DEC-47.2, DEC-50.3, DEC-50.4, DEC-52.5, DEC-52.9, DEC-54.1, DEC-55.3, DEC-55.4 and DEC-61.
- Section 10 of both acceptance catalogues lists the AT parts that wait for Increment 4. The acceptance mapping uses both lists.
- The packet does not edit the register, the requirement documents, ARCHITECTURE.md or the ADRs.

Readiness:
- 06 section 2.2 names PR-05 and the 03 section 2.6 notes for Increment 4. DEC-31.4 approves PR-05. DEC-61.3 records that every note has its approval.
- The DEC-10 and DEC-12 due dates name Increment 4. DEC-31.1 decides both.

No new ADR:
- ARCHITECTURE.md 5.1 already holds `progress_update`, `risk_issue`, their revision tables and the RAG columns as P text. ARCHITECTURE.md 6.1 holds the `project:` topic and `project.changed`.
- The grouped archive event extends ADR-0009, as DEC-52.14 did for the CF-10 event. The DEC docs packet records it there.

Choices with a non-obvious reason:
- The project page gets its own address. `/projects/{id}` is the board on main, and its links, tests and KX-07 return state stay unchanged.
- The project page counts need no new writer. The hub maps the project board events that change column totals. This keeps the write paths of Increment 2 and 3 unchanged.
- A risk/issue PATCH cannot mix a text correction with a managed edit. LIF-03 allows a correction on an archived project and denies a managed edit there. One request type for each row keeps the check simple.
- CF-11 says 30 project custom fields "per project". Main counts the set per record type, which is the same while only tasks exist. Decision 9 asks for the literal reading.
- `counted_project_tasks()` does not look at the project archive flag. It is correct for Unarchived only, because the list already leaves archived projects out. Decision 7 covers the other scopes.

Name check (AC3):
- Each file, function, route, table, column and constant that the spec names as existing was searched in `api/` and `web/` on `b7e43d7`.
- One miss was fixed: `PAGE_SIZE` is in `api/src/pm/modules/fields/people.py`.
- `readable_fields()` is not on main. ARCHITECTURE.md 4.5 names it as P, so the spec marks it New.

Checks of round 1:
- `make lint` and `make test` passed on `7a656a7`. Pytest 5493 passed, Vitest 1584 passed. The worktree needed `npm ci` in `web/`, because it links only `.venv`.
- `make changelog-check` and a local run of `validate_pr.py` passed. The later re-run of `tests/` printed no summary line.

## 2026-12-29: round 2, review fixes

Global disclosure lock:
- On main, `bump_disclosure_revision()` needs `access_change=True`. `protected_write()` then takes the single `disclosure_revision` row `FOR UPDATE`, and every other protected write takes it `FOR SHARE`.
- So every archive, restore, correction and access change blocks all writes while it runs. Round 1 said that an archive locks only the project row. That was wrong and is removed.
- A project restore must also move the returning ranks (AT-95). The two-step restore moves them in the shared mode first. The rows are still effectively archived, so no reader sees them move. Decision 13 asks David.
- I4-17 measures the hold time of step 2 and the p95 of concurrent writes. The 200 ms hold target is a new proposal.
- Superseded by round 4: the two-step restore above. The restore is now one transaction, and 200 ms is the target of the short access changes.

Other fixes:
- Every real choice of sections a to j now names its rejected alternative.
- `AccessWatcher`, `inboxes_affected()`, `team_boards_affected()`, `views_affected()`, `AdminFields.tsx` and `ProjectFields.tsx` exist on main. The spec extends them.
- The new selector was called `project_readers()`. That name is an `Audience` value on main, so it is now `responsible_candidates()`.
- Counts of an archived project page: D-06 makes Unarchived only the default, so the page shows zero by default with a scope choice (Decision 7).
- Risk/issue custom values moved from I4-07 to I4-15 (I4-15b since round 3). `require_task()` refuses `risk_issue` until then. Migration `0023` adds both `custom_values` columns.
- `admissible()` drops an event type that `PAYLOAD_KEYS` does not list. I4-01 therefore adds `project.changed` there with an empty fan-out branch.
- I4-12 was larger than packet 029. It is now I4-12a (task archive), I4-12b (project archive and the grouped event) and I4-12c (LIF-03 suite). Suffixes avoid renumbering.
- AT-15 has no Increment 4 index part, so its case is a new regression case. Round 2 also dropped AT-141 and AT-143, which round 3 restores. AT-64 has no Increment 4 part.
- Bulk archive of an archived Done task: a no-op with no event, as DEC-58.3 states for an unchanged task.
- The AT-106 RAG scenarios in I4-04 use `GRANT_REMOVAL`, `OWNER_TRANSFER` and `_revoke()` of `api/tests/test_project_link_access.py`, as packet 120 does.
- The ordering check found no packet for the RAG and history screens and the archive controls. I4-04, I4-12a and I4-12b now hold them.

Checks of round 2:
- `make lint` on `4ae4921`: pass. Ruff "All checks passed!", mypy "Success: no issues found in 515 source files", import-linter "Contracts: 4 kept, 0 broken", tsc and ESLint.
- `make test` on `4ae4921`: pass. Pytest "5493 passed in 1468.99s (0:24:28)". Vitest "Test Files 81 passed (81)" and "Tests 1584 passed (1584)". The web build and the no-eval check pass.
- The final amend after this run changes only the documentation: one sentence in the spec and these result lines.
- `make changelog-check`: "2 fragment file(s) and the Unreleased section pass the check."
- `validate_pr.py` on the amended commit: "PR validation passed."

## 2026-12-29: round 3, review fixes

- AT-141 and AT-143: round 2 removed their mapping rows on a wrong reading. Increment 3 catalogue section 10 defers their Increment 4 parts, so the rows are back.
- Project history: on main every task activity row also stores `project_id`, and `ix_activity_task` is the only index. The route needs an action and audience filter and `ix_activity_project`.
- Waits: on main only `Timeouts` writes and the outbox lock set `lock_timeout`. An ordinary write waits for the holder. The live hand-off waits with no timeout, and its send deadline starts after the lock.
- No default `lock_timeout` for ordinary writes: it changes every write of main. The I4-17 p95 shows the real cost.
- Superseded by round 4: "a wait that the holder's `statement_timeout` already bounds". That setting bounds one statement only.
- `AccessWatcher` re-checks project board subscriptions too, through `topic_check()`. Round 2 left them out.
- RAG at creation: the C text allows a rating at creation, so the create body takes an optional rating with its reason.
- Restore: ARCHITECTURE.md 5.3 (P) and AT-95 put a re-entering task at the bottom of its column on that board. This applies to the project board too. Round 4 moved the rank moves into the one restore transaction.
- I4-15 matched four Increment 3 packets in scope. It is now I4-15a and I4-15b.

Checks of round 3:
- `make lint` on `c4cafde`: pass. Ruff "All checks passed!", mypy "Success: no issues found in 515 source files", import-linter "Contracts: 4 kept, 0 broken", tsc and ESLint.
- `make test` on `c4cafde`: pass. Pytest "5493 passed in 1474.68s (0:24:34)". Vitest "Test Files 81 passed (81)" and "Tests 1584 passed (1584)". The web build and the no-eval check pass.
- After this run, only these result lines changed, in the PR draft and the log. The spec and the other files are the tested content.
- `make changelog-check`: "2 fragment file(s) and the Unreleased section pass the check."
- `validate_pr.py` on the amended commit: "PR validation passed."

## 2026-12-29: round 4, review fixes

- Restore: the two-step restore of round 2 commits rank moves before the access check of the flag clear can reject it. That conflicts with AC-28 rule 5 ("the whole write"), AT-106 ("nothing commits") and ARCHITECTURE.md 5.3 ("same transaction"). It also splits one write of DEC-29.4 over two transactions.
- So Decision 13 now recommends one access-change transaction. Its hold grows with the project size. I4-17 measures it under DEC-37.15. The two-step restore stays as option B, with a DEC and ADR-0010 as its price.
- No ADR: the recommended option keeps the lock protocol of DEC-29.4 unchanged.
- Waits: `run_protected_write()` makes `1 + MAX_RETRIES` attempts, so 4 lock timeouts give the `503`. `BULK_TIMEOUTS` has a 30-second statement limit, so the bulk archive gets the 10-second access-change values instead.
- `statement_timeout` bounds one statement. No setting bounds the wait of an ordinary writer, so the I4-17 p95 is the only measured bound.
- Decision 8: ARCHITECTURE.md 6.3 (C, DEC-29.1) says the hub sends "task left this board" on an archive. The grouped event now expands into those frames, so no C text changes.
- Citations: 01 section 6.5 names only roles, ownership and project links. CF-05 does not name the RAG route. Both now say so, and Decision 14 asks about the RAG route.
- AT-108.33: main stores no shared browser data. `columnChoice.ts` uses `sessionStorage`, which is per tab. Increment 4 adds none, so the deferral stays open.

Checks of round 4:
- `make lint` on `0cb72c2`: pass. Ruff "All checks passed!", mypy "Success: no issues found in 515 source files", import-linter "Contracts: 4 kept, 0 broken", tsc and ESLint.
- `make test` on `0cb72c2`: pass. Pytest "5493 passed in 1470.82s (0:24:30)". Vitest "Test Files 81 passed (81)" and "Tests 1584 passed (1584)". The web build and the no-eval check pass.
- After this run, only these result lines changed, in the PR draft and the log. The spec and the other files are the tested content.
- `make changelog-check`: "2 fragment file(s) and the Unreleased section pass the check."
- `validate_pr.py` on the amended commit: "PR validation passed."

## 2026-12-29: round 5, review nits

- Decision log: the round 2 and round 3 bullets on the two-step restore and the 10-second wait bound now say that round 4 superseded them. The round 2 and 3 entries of this log say the same.
- Task-only gates: `_check_flags()`, `require_task()`, `readable_row()`, the list sets, `active_project_keys()`, the promotion sets, a `service.py` lookup and the `people.py` picker all check `RecordType.TASK` on main.
- `active_project_keys()` stays task-only, so `card_field_keys` keeps only task fields. `_check_flags()` gets a `record_type` argument to refuse `show_on_cards` for the new types.
- `access.changed`: `PAYLOAD_KEYS` has `user_id` but no owner keys. The owner transfer adds `from_user_id` and `to_user_id`. A visibility change needs no user key, because the watcher re-checks every user.
- Reverse lock case: on main the CF-10 job allows 120-second statements and the bulk and value writes 30 seconds, all while holding `disclosure_revision` `FOR SHARE`. An access change behind them gets `503` after about 8 seconds and fails safe.

Checks of round 5:
- Only Markdown files changed after the round 4 test run on `0cb72c2`. `make test` was not run again. `make lint`, `make changelog-check` and `validate_pr.py` ran on the amended commit.

## 2026-12-29: round 6, review nits

- Viewer definitions: `_listed()` and `_field_read()` deny every non-Contributor on main. AC-23 rule 9 lets viewers read organisation definitions, but AC-24 rule 4 names only Contributors for project custom field definitions. Decision 17 A embeds the label in the value response, so AC-24 rule 4 stays as written.
- Picker: `_people_read()` and `PickerRecord` know tasks only, so they need project and risk/issue records with AC-10 and AC-11 authority.
- Affected views: `_Before.undo()` knows role, membership, retirement and task scope only. `project_visible()` reads grants, visibility and owner from tables, with `restored_team_ids` as the only before-state. I4-09a adds the before-state fields and their selector use.
- `team_boards_affected()` treats only a kind-only payload as whole-state, so the visibility payload needs its own undo branch.
- Decision 13: ARCHITECTURE.md 5.3 is P (DEC-31 revision), not C. The other three sources are C.
- Decision 11 asked several questions with one option set. It is now three decisions. The total is 17.
- Grant and owner refusals: `add_member()` answers `422 invalid_reference` for a missing or suspended user on main, so grants reuse it. A transfer to the current owner is a New `422 owner_unchanged`.

Checks of round 6:
- Only Markdown files changed after the round 4 test run on `0cb72c2`. `make test` was not run again. `make lint`, `make changelog-check` and `validate_pr.py` ran on the amended commit.

## 2026-12-29: round 7, review fixes

- AT-106 pairs: an owner or administrator write depends on no grant, so a grant removal cannot reject it. Main shows the pattern in `test_project_link_access.py`: such a pair proves the commit order only.
- DEC-50.6 pairs the grant removal with a write that depends on the grant. Main has it in `test_gap_access_api.py` (`test_at106_7_12_grant_removal_rejects_grantee_edit`). I4-04 reruns it, and I4-09b repeats it through the grant route.
- "Contributors only" purge: on main `FIELD_KINDS` holds retire and restore only, `_bump()` names no field for a mark change and `_shows()` knows no project page. I4-16a adds these for project and risk/issue fields. Task fields keep AC-25 rule 8.
- `_shows()` returns true for every organisation field on a task page. With new record types it needs the record type, so `_Field` gains it.
- Role downgrade: the RAG history and the grant list are owner and administrator data. `_Before.undo()` already models the role, so I4-10 adds the project page case.
- `changed_keys` of `project.changed` is internal, like `fields` of `task.changed` on main.
- AT-57 bullet 1 is an Increment 5 case.

Checks of round 7:
- Only Markdown files changed after the round 4 test run on `0cb72c2`. `make test` was not run again. `make lint`, `make changelog-check` and `validate_pr.py` ran on the amended commit.
