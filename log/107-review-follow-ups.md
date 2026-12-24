# Packet 107: review follow-ups from packets 095 and 102

## 2026-12-24: sources of the follow-ups

- David, PM-304 A, gives the four items. The 095 review nits 2 to 4 are not in the repository. The brief text sets them.
- The packet 102 item is in `.ai/pr-description/102-card-field-api.md`, "Not in this PR (Follow-ups)".

## 2026-12-24: exact frame lists in the AT-101 test

- The test used `without_refetch()` for watcher 5 and the admin. So an unexpected `view.refetch` to watcher 5 passed. The admin frames after the move had no check.
- In this test, the grants and memberships exist before the connections open, and the queue stays far below its limit. So no `view.refetch` is due. The exact lists pass in the first run.
- Watchers 1 to 4 keep `without_refetch()`. The nit names watcher 5 and the admin only.

## 2026-12-24: reload cost note

- The note goes in spec 095, next to AC9, because the AC9 fix causes the reloads. `docs/reviews/live-acceptance-measurement.md` measures RT-01 timings, not board reads.
- Numbers from `log/095-at101-validation.md`: tab 3 To Do 74 to 73, page size 50, tab 2 loaded every filtered page before the move.
- The read of 50 cards for tab 3 comes from the code: `liveReload()` reads the loaded range of the column again (`reloadColumn(ctx, status, range)`).
- No new AT-101 run, as the brief says.

## 2026-12-24: filler count

- The loop adds fillers until the first To Do page of the owner has a next cursor. The page size is `DEFAULT_LIMIT = 50` in `api/src/pm/common/pagination.py`. So the loop adds 51 minus the To Do cards that the owner already sees, at most 51.
- The exact count depends on the earlier Playwright projects of the run, so the comment gives the rule, not one number.

## 2026-12-24: one screen for each pair

- `_field_boards()` gives four `Outgoing` items for each topic, with one `topic_check(topic)`. `prepare()` made one pair for each frame and watcher, so each pair occurred four times.
- Fix: a dictionary keyed by `(event_id, subscription)`. A later frame of the same pair replaces the value. The code before also kept the result of the last pair, because `_screen()` writes `_results` in pair order. So the result stays the same, also for an event with different checks for one pair.
- Rejected: a set of `(event_id, subscription, check)`. It keeps duplicates when the checks differ, and the key `(event_id, subscription)` of `_results` already sets the unit.
- The tests call `TeamBoardScreen` directly with a real `TopicIndex` and stand-in connections. The registry reads only `connection.user_id` in the screen. A live test cannot fix which events share one outbox read.
- The reference screen in the tests calls `_screen()` with the pair list of the old code. So the comparison uses the same snapshot code.
- Negative check: with the old `team_screen.py`, four of the five tests fail (`[16]`, `[16, 16]`, `[32]`, `[24, 24]`). I copied the old file in with `git show` and restored the new file with `cp`.

## 2026-12-24: final checks

- `make lint`, `make security`, `make changelog-check` and the PR validator pass.
- `make test`: pytest 5217 passed. Vitest 1473 passed and 4 expected fail. The build and the no-eval check pass.
- `make e2e-dev` ran at the same time as `make test`: 124 passed, 1 failed, 11 skipped. `at101` passed.
  - The failure was `at108-back-forward.spec.ts:44`, at the sign-in of the viewer. The 1-minute load was about 4 to 5.
  - This packet changes no file of that test or of the sign-in.
  - The `at108` project alone, with the same runner: 52 passed, 0 failed.
