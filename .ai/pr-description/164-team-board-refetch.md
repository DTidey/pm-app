## Summary

- Spec: `docs/specs/164-team-board-refetch.md`
- Test plan: `docs/test-plans/164-team-board-refetch.md`
- PR draft path: `.ai/pr-description/164-team-board-refetch.md`
- Follow-up to packet 158 (grant management API). It closes the known gap of its AC10: spec 147 section d (live effects), AC-29 rule 2, AT-107.
- Requirements covered: AC-29 rule 2, AC-27 rules 5, 14, 17 and 18, AC-10 note 6, DEC-45.15, DEC-55.4, DEC-62.18 and AT-107.
- Behaviour change:
  - The race: an archive removes the last cards of a project from a team board, and the user loses the project before live delivery. Before this PR, the departures dropped and the board kept the private cards until a reload.
  - Rule 1: the check before send or the over-limit screen can deny a team board frame, alone or inside a fold. The board then gets one standalone `view.refetch {sub}`. It replaces every queued frame and fold of that board. It never folds.
  - A check that fails only in its `off_team` part is not a denial. The task is then on the board again, for example after a restore.
  - A board whose topic check fails has no denial. The user lost the whole board, so no refetch is queued, and the watcher closes it.
  - Only a frame that passed the hub screen counts.
  - Rule 2: the access watcher counts the projects of team board departures after the subscribe cutoff as places of the board. An archive before the board opened never counts.
  - A refetch carries no data. The board read applies current access. In the race window a board can get one extra refetch.

## Changes

- API (`api/src/pm/live/` only):
  - `screen.py`: `team_denials()`. `BatchScreen.superseded`, and every frame of a superseded board in the batch drops. `screen_queue()` gets the `supersede` callback. The screens read one result for each check (`_results`).
  - `outqueue.py`: `Queued.superseding` and `OutQueue.supersede()`. The refetch skips the fold step. A later frame at the fold ceiling goes into it.
  - `connection.py`: `LiveConnection._supersede()`, called after each hand-off and after the over-limit screen.
  - `team_affected.py`: `_departed_places()`, and `Case` holds the subscribe cutoff.
  - `access.py`: the team board cases give the cutoff.
- Web: no change. `useLiveBoard.ts` already purges the board and reads it again on `view.refetch`.
- Tests:
  - New: `api/tests/test_team_board_refetch.py` (routes, hub and watcher against PostgreSQL) and `api/tests/test_team_board_refetch_queue.py` (queue, screens and connection with fixed check results).
  - New support: `api/tests/handoff_hold_support.py` (a controlled pause of the hand-off).
  - Appended: `test_live_team_queue.py::test_revocation_then_readable_frame_supersedes` (the I3-05 case with the production callbacks).
  - Changed, each with one exact outcome:
    - `test_live_team_fold.py::test_revocation_after_fold_same_as_single_change`: the hand-off is held until the watcher refetch is queued. `[1000]` gives exactly one `view.refetch` (AC5 replaces the spec 065 round 7 outcome). `[0]` is unchanged.
    - `test_live_team_board.py::test_revocation_after_screen_drops_frame`: the hand-off is held until both refetch paths are queued. Exactly one `view.refetch` leaves.
    - `test_live_dropped_frame.py` patches `_results` in place of `_passes`.
- Packet files: the spec, the test plan, this draft, `docs/changelog/unreleased/164-team-board-refetch.md` and `log/164-team-board-refetch.md`.
- Packet 158 code: nothing removed. Main holds no fine-grained code for this race. The undo branches of packet 158 serve every AT-107 path.
- No migration, no new dependency. No change to a requirement document, the register, ARCHITECTURE.md, an ADR or spec 147.

## Tests

- [x] AC1: A single or bulk archive removes the last card of a project from a team board. Then the last grant of the user goes before live delivery. The board gets one `view.refetch {sub}`. A watcher who keeps the project gets the departure and no refetch.
- [x] AC2: The AC1 race with the `access.changed` and the `task.left_board` of a single archive in different hub batches gives the refetch.
- [x] AC3: The AC1 race with a visibility change to restricted, in place of the grant removal, gives the refetch.
- [x] AC4: A departure that passed its hub screen and is denied at the check before send gives one standalone refetch. Every other frame of that subscription in the batch and in the queue drops.
- [x] AC5: A team fold with one surviving change in another column and a denied departure gives only the refetch. No partial fold leaves.
- [x] AC6: A team fold that took more changes than it keeps, with every kept change denied, gives the refetch.
- [x] AC7: A denied change inside a fold, while a readable change merges into it during the over-limit screen, gives the refetch. The readable change is not lost.
- [x] AC8: An archive before the board opened, then the grant loss, gives no refetch.
- [x] AC9: A board that never showed the cards of the project, and keeps its access, gets no refetch.
- [x] AC10: An archive, then a restore, with no access change, gives no refetch.
- [x] AC11: A queue holds at most one standalone refetch for each subscription after the rule. A later team frame at the ceiling does not fold the refetch into a team fold.
- [x] AC12: Every packet 158 AC10 test still passes.

Validation run (logs in `/dev/shm/p164`):

The checks ran on commit `e84cc2c2`. After them, the final commit changes only Markdown: this draft and the packet log.

| Check | Result |
|---|---|
| `make lint` | Pass |
| `make test` | Pass: pytest 6205 passed, Vitest 1745 passed in 88 files, the web build and the no-eval check |
| `make security` | Pass: Bandit no issue, pip-audit no known vulnerability, npm audit 0 in `web/` and `e2e/` |
| `make changelog-check` | Pass: 17 fragment files |
| `uv run --no-sync alembic heads` | One head, `0020`, the same as main |
| `flock /dev/shm/pm-e2e.lock make e2e-dev` | Pass: 153 passed, 0 failed |
| `validate_pr.py` (base `2fa5515`, head the final commit) | Pass |

- New tests: 23 pass (9 route tests, 12 queue tests and 2 appended cases in `test_live_team_queue.py`). Against the five source files of main, 13 of the first 18 fail. The guard tests pass on both.
- The changed packet 081 tests passed three times in a row alone.

### The AT-108 browser tests

Earlier full runs failed tests of the `at108` project. These are all the runs of that project that reached the tests:

| Commit | Runs | Failed runs |
|---|---|---|
| Round 1 `312a6fd7` | 2 (1 full suite, 1 alone) | 2: `at108-restored-tab` and `at108-back-forward`, both at sign-in |
| Round 2 `1b8744cd` | 4 (1 full suite, 3 alone) | 2: `at108-account-switch` both times |
| Round 3 `ce20d80b`, alone, interleaved with main | 5 | 2: `at108-two-tabs` and `at108-back-forward`, both at sign-in |
| Main `2fa5515`, round 2, alone | 3 | 0 |
| Main `2fa5515`, round 3, alone, interleaved with the branch | 5 | 1: `at108-restored-tab` at sign-in |
| Final `e84cc2c2`, full suite | 1 | 0 |

- One more round 2 run stopped at an image pull error of Docker Hub before the tests. It is not counted.
- Only the interleaved round 3 runs share the same host load: branch 2 failed runs in 5, main 1 in 5. In round 3, `at108-account-switch` passed all 5 branch runs.
- `rate_limit` comes only from `MessageGate.refusal()`. It counts the messages that the client sends, more than 20 in one second. Server frames never count.
- The API log of every round 3 run shows exactly 2 `rate_limit` closes, on the branch and on main. They come at the same point of the account switch flow.
- No `at108` test opens a team board. For such a connection, every path of this packet does no extra query, frame or Pacer step. The log lists each path.
- Conclusion: the evidence shows no link between this packet and the `at108` failures. No test is hidden, skipped or retried. Follow-ups lists the unstable tests.

### Security review

- [x] Security considerations were reviewed and updated in the linked spec
- [ ] Auth/authz behavior changed
- [ ] Input validation, data exposure, file access, network access, or dependencies changed
- Reviewer focus:
  - The check before send still drops every denied frame (AC-27 rule 5). The refetch has the topic check of the board at send time.
  - A denied frame of one board never touches another board of the connection.
  - The hub screen still drops a hidden burst before it queues (AC-27 rule 14). Rule 1 counts only frames that passed the hub screen. An unscreened frame gives no refetch.
  - A board loss gives no refetch: a board whose topic check fails has no denial, so no refetch is queued.

## Open risks

- An extra `view.refetch` in the race window, and after a grant loss on a project with a departure since the board opened. Each costs one board read.
- Rule 2 reads the `task.left_board` rows after the lowest cutoff of the examined boards. A board that stays open for a long time widens that range, up to the outbox retention. No index covers `task.left_board`: the read uses the primary key range.

## Not in this PR (Follow-ups)

- David: record the AT-107 exception in the decision register. Spec 147 section d says "a watcher who keeps them gets nothing". Under spec 164 a board can get a rare extra `view.refetch` in the race window. The refetch carries no data.
- ARCHITECTURE.md 6.4 and 6.8: record rule 1 (a denied team board frame supersedes its subscription) and rule 2 (departed places since the cutoff).
- Spec 158: mark the AC10 gap as closed by packet 164.
- The `at108` browser tests are unstable under host load, on main too. `at108-account-switch` fails when the routine `rate_limit` close and its reconnect reload fall inside its window of held reads. The other failures are sign-in waits. Investigate both.
- Spec 065 section a, round 7: note that packet 164 replaces one outcome. That outcome is "a revocation after the fold gives the same frame as the single change alone". A fold with a denied change now gives exactly one refetch.
