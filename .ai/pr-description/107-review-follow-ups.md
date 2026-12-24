## Summary
- Spec: `docs/specs/107-review-follow-ups.md`
- Test plan: `docs/test-plans/107-review-follow-ups.md`
- PR draft path: `.ai/pr-description/107-review-follow-ups.md`
- David, PM-304 A: four small review follow-ups of packets 095 and 102.
- Requirements covered: AT-101 (C) and AC-27 rule 14 (C). No requirement, API, migration or dependency changes.
- Behaviour change: the live team board screen checks each event and subscription pair once. The pass or fail result of each pair stays the same.
- Security review: no meaningful security impact. The screen runs the same checks in one snapshot and drops only duplicate pairs. The check before send stays (DEC-29.3).

## Changes
- `api/tests/test_live_at101.py`: `test_at101_project_link_case` checks the exact frame lists of watcher 5 and the admin, `view.refetch` included, also after the move (095 nit 2).
- `docs/specs/095-at101-validation.md`: new section "Reload cost of a filtered team board (packet 107)", with the numbers of the 095 log (095 nit 3).
- `e2e/tests/at101-left-board.spec.ts`: the filler comment says why the fillers exist and how many the loop adds, at most 51 (095 nit 4).
- `api/src/pm/live/team_screen.py`: `prepare()` builds its pairs with the new `_unscreened()`, one for each `(event_id, subscription)`. The type alias `Pair` names the pair tuple.
- `api/tests/test_team_screen_pairs.py`: five tests that count the checks of the screen query and compare the results with the old pair list.
- Packet files: spec, test plan, this draft, `docs/changelog/unreleased/107-review-follow-ups.md` and `log/107-review-follow-ups.md`.

## Tests
- [x] AC1: `test_at101_project_link_case` checks the exact frame lists of watcher 5 and the admin, `view.refetch` included. Watcher 5 gets no frame for the move and one `column.changed` create after it. The admin gets one `scope` column reload for the move and one create after it.
- [x] AC2: `docs/specs/095-at101-validation.md` states the reload cost of a filtered team board in the AT-101 run, with the numbers of `log/095-at101-validation.md`.
- [x] AC3: The filler comment in `e2e/tests/at101-left-board.spec.ts` says why the filler cards exist and how many the loop adds.
- [x] AC4: `TeamBoardScreen.prepare()` screens each `(event_id, subscription)` pair once for one outbox read. A test counts the checks of the screen query: 4 for one card field event and four subscriptions, not 16.
- [x] AC5: The pass or fail result of every pair is the same as with the screen before this packet. A test compares both screens for a card field event and for task events.

Negative check: with the old `team_screen.py`, four of the five new screen tests fail. The check counts were `[16]`, `[16, 16]`, `[32]` and `[24, 24]`. The project board case passes with both versions.

## Items for the approver
- The 095 review nits are not in the repository. The brief of PM-304 A sets their text.
- The cost note uses the numbers of the 095 log. Nobody ran AT-101 again for it. The read of 50 cards for tab 3 follows from the code of `liveReload()`, not from a measurement.
- The filler count depends on the earlier Playwright projects of the run. So the comment gives the rule, not one number.

## Not in this PR (Follow-ups)
- The other follow-ups of packets 095 and 102 stay open. Examples are the watch items of 095 and the packet 100 screen items of 102.

## Checks
- `make lint`: pass.
- `make test`: pass. Pytest 5217 passed. Vitest 1473 passed and 4 expected fail. The build and the no-eval check pass.
- `make security`: pass. No known vulnerability.
- `make changelog-check`: pass, 41 fragment files.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main` `e7d1d22`, head the packet commit): "PR validation passed."
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 124 passed, 1 failed, 11 skipped. `at101` passed.
  - The failure was `at108-back-forward.spec.ts:44`, at the sign-in of the viewer (`Signed in as viewer` not visible in 20 seconds). `make test` ran at the same time, at a 1-minute load of about 4 to 5.
  - This packet changes no file of that test or of the sign-in.
  - Rerun of the `at108` project alone, with the same runner: 52 passed, 0 failed. The back-forward test passed. The cleanup left no container.
