# Review follow-ups from packets 095 and 102

**Spec file:** `docs/specs/107-review-follow-ups.md`  
**Spec slug:** review-follow-ups  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-24

## Problem statement
- David, PM-304 A: close four small review follow-ups of packets 095 and 102.
- Packet 095 review, nit 2: the AT-101 test drops `view.refetch` frames before it checks the frames of watcher 5 and the admin. It does not check the admin frames after the move at all.
- Packet 095 review, nit 3: spec 095 does not state the reload cost of a filtered team board in the AT-101 run.
- Packet 095 review, nit 4: the comment on the filler cards of the AT-101 browser case does not say why they exist or how many there are.
- Packet 102 PR draft, "Not in this PR (Follow-ups)": `TeamBoardScreen.prepare()` screens one `(event_id, subscription)` pair four times for a card field event, once for each column frame. The screen query holds four copies.
- Goal: exact frame checks, the two notes, and one screen for each pair, with no change to any screen result.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-101 | C | docs/requirements/03-access-control.md | Stricter checks of the frames of watcher 5 and the admin. No change of the test scenario |
| AC-27 rule 14 | C | docs/requirements/03-access-control.md | The team board screen checks each event and subscription pair once. The pass or fail result of each pair stays the same |

The packet changes no requirement, no decision, no API, no migration and no dependency.

## Scope
In scope:
- `api/tests/test_live_at101.py`: exact frame lists for watcher 5 and the admin.
- `docs/specs/095-at101-validation.md`: a section on the reload cost of a filtered team board.
- `e2e/tests/at101-left-board.spec.ts`: the comment on the filler cards.
- `api/src/pm/live/team_screen.py`: one screen pair for each `(event_id, subscription)`.
- `api/tests/test_team_screen_pairs.py`: the tests that count the screen checks.
- The packet files: this spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A migration, a dependency, a requirement, a register entry or a change of spec 065.
- A new AT-101 run. The cost note uses the numbers of the packet 095 log.
- The other follow-ups of packets 095 and 102.

## Assumptions
- The four frames of a card field event on one team board share one check, `topic_check(topic)` in `api/src/pm/live/fanout.py`.
- The screen of a pair gives the same result every time in one snapshot. So one screen gives the result of four screens.
- In the AT-101 test, no access change and no queue fold occurs during the move. So no watcher gets `view.refetch`.

## Proposed behavior / API
- `TeamBoardScreen.prepare()` builds one pair for each `(event_id, subscription)` that has no result yet. A new private method `_unscreened()` builds the list.
- When two frames of one event on one subscription have different checks, the check of the last frame decides. The code before this packet also kept the result of the last frame. No such event exists now.
- No other change of the live hub.

## Acceptance criteria
- AC1: `test_at101_project_link_case` checks the exact frame lists of watcher 5 and the admin, `view.refetch` included. Watcher 5 gets no frame for the move and one `column.changed` create after it. The admin gets one `scope` column reload for the move and one create after it.
- AC2: `docs/specs/095-at101-validation.md` states the reload cost of a filtered team board in the AT-101 run, with the numbers of `log/095-at101-validation.md`.
- AC3: The filler comment in `e2e/tests/at101-left-board.spec.ts` says why the filler cards exist and how many the loop adds.
- AC4: `TeamBoardScreen.prepare()` screens each `(event_id, subscription)` pair once for one outbox read. A test counts the checks of the screen query: 4 for one card field event and four subscriptions, not 16.
- AC5: The pass or fail result of every pair is the same as with the screen before this packet. A test compares both screens for a card field event and for task events.

## Security considerations
- Auth/authz impact: none. The screen runs the same checks with the same actors in one snapshot. It only drops duplicate pairs.
- Input handling or injection risk: none. No new input.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. A frame that fails the screen is still dropped. The check before send still checks every frame under the row lock (DEC-29.3).
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: the stricter AT-101 checks find an unexpected frame to watcher 5, also a `view.refetch`.

## Edge cases
- Two card field events in one outbox read: each event screens each subscription once.
- A task event in the same read keeps its own task check.
- A card field event of one project board gives no team board frame, so the screen runs no query.
- Two subscriptions of one user on one team board are two pairs. Each gets its own screen result.
- A user who is not a member of the team fails the screen once, not four times.

## Test guidance
- AC1 -> `api/tests/test_live_at101.py::test_at101_project_link_case[link]` and `[patch]`.
- AC2 -> review of `docs/specs/095-at101-validation.md`, section "Reload cost of a filtered team board (packet 107)".
- AC3 -> review of `e2e/tests/at101-left-board.spec.ts`. The `at101` project in `make e2e-dev` still passes.
- AC4 -> `api/tests/test_team_screen_pairs.py::test_field_event_screens_each_pair_once` and `test_two_field_events_screen_per_event`.
- AC5 -> `api/tests/test_team_screen_pairs.py::test_result_matches_screen_with_duplicates` and `test_task_events_keep_their_own_check`.

## Decision log
- 2026-12-24: the cost note goes in spec 095, next to the AC9 fix that causes the reloads. The live acceptance record is about RT-01 timings, not about board reads.
- 2026-12-24: a dictionary keyed by `(event_id, subscription)` removes the duplicates. The last frame of a pair sets the check, so the result stays as before, also for an event with different checks.
- 2026-12-24: the screen tests call the screen directly with stand-in connections. A live server test cannot count the checks of one outbox read without a timing dependency.
