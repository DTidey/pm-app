# Test Plan: review-follow-ups

Path: `docs/test-plans/107-review-follow-ups.md`

## What changed
- `api/tests/test_live_at101.py::test_at101_project_link_case` checks the exact frame lists of watcher 5 and the admin, `view.refetch` included. It also checks the admin frames after the move.
- `api/src/pm/live/team_screen.py`: `prepare()` screens each `(event_id, subscription)` pair once. The new method `_unscreened()` builds the pairs.
- New file `api/tests/test_team_screen_pairs.py`: five tests of the screen. A recorder around `permitted_many()` counts the checks of each screen query.
- `docs/specs/095-at101-validation.md` and `e2e/tests/at101-left-board.spec.ts`: a note and a comment only.

## Acceptance tests (06)
- AT-101 (C, 03-access-control): part. The frames of watcher 5 and of the admin control.

| AT | Part | Level | Test |
|---|---|---|---|
| AT-101 | Watcher 5 gets no frame for the move, `view.refetch` included. The admin gets one column reload. Both get the later create | API, WebSocket | `api/tests/test_live_at101.py::test_at101_project_link_case[link]` and `[patch]` |
| AT-101 | The browser case still passes with the new comment | Playwright | `e2e/tests/at101-left-board.spec.ts`, project `at101` |

The screen tests have no AT. They check AC-27 rule 14 (C): the team board screen of each pair.

## Acceptance criteria coverage
- AC1: `test_at101_project_link_case[link]` and `[patch]`.
- AC2: review of spec 095, section "Reload cost of a filtered team board (packet 107)".
- AC3: review of the filler comment. `make e2e-dev` runs the `at101` project.
- AC4: `test_field_event_screens_each_pair_once` (4 checks in one query) and `test_two_field_events_screen_per_event` (8 checks).
- AC5: `test_result_matches_screen_with_duplicates` and `test_task_events_keep_their_own_check`. Each compares the new screen with `_screen()` on the pair list of the code before this packet.

## Adversarial cases
- Two card field events in one read: the pair is per event, so 8 checks, not 4 and not 32.
- Task events in the same read keep their own task check. Their tasks do not exist, so they fail for every watcher.
- A card field event of one project board only: no team board frame, no screen query.
- A user who is not a member of Platform fails the screen. The two tabs of the contributor get two separate results.

## Negative check
- With the code of `team_screen.py` before this packet, four of the five new tests fail. The counts were `[16]`, `[16, 16]`, `[32]` and `[24, 24]`. The project board case passes with both versions, as expected.

## Commands
- `uv run --no-sync pytest api/tests/test_team_screen_pairs.py api/tests/test_live_at101.py -q`
- `make lint`, `make test`, `make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
