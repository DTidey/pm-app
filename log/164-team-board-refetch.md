# Packet 164: team board refetch after an archive and an access loss

## 2026-12-31: one conservative rule

- Packet 158 merged with a gap in its AC10. Two fine-grained fix rounds did not converge. Each round lost something in a new edge case:
  - a team fold with one surviving change counted as a full refetch
  - a full fold dropped later departures
  - project scopes lost the task order of the departures
  - a merge during the permission query dropped a readable change
  - a departure readable only in its new scope purged the old board.
- This packet does not screen the dropped departures. It uses two coarse parts:
  - rule 1: any denied team board frame gives one standalone `view.refetch` that replaces every queued frame of the board
  - rule 2: the watcher counts the projects of departures after the subscribe cutoff as places of the board.
- A refetch reads the whole board through the read routes, so it covers every lost change. The cost is a rare extra refetch in the race window. The spec records this as an exception to AT-107. The PR draft asks for a register entry.

## 2026-12-31: what counts as a denial

- A departure check has an `off_team` part. It fails when the task is on the board again for the recipient, for example after a restore.
- Such a failure is not a loss. The restore sends its own `column.changed`. Without this exception, every archive and restore pair on an open board gives a refetch. AC10 forbids that.
- So the screen checks each failed team board check again without `off_team`. A check that passes then is not denied. This second query runs only when a team board check failed.
- A board whose topic check fails is not a denial either. The user lost the whole board, and the watcher closes the subscription. Round 2 makes the code match this text (see below).
- A team fold that took more changes than it keeps is a denial when none of its kept changes pass. Its unkept changes can still be readable, and before this packet they were lost with the fold. This holds also when the kept changes fail only in `off_team`.
- Only a frame that passed the hub screen counts. It holds a screen revision: a screened event frame or a team fold.
- A frame that queued without a hub screen does not count. Its subscription opened during the three screen rounds of the hub. Such a frame can carry an event that the user never read. A refetch on its denial makes a hidden burst visible (AC-27 rule 14). The first draft of this packet counted it, and the self-review removed it. Rule 2 still covers the archive race for such a frame.

## 2026-12-31: the queue side

- `OutQueue.supersede()` drops the queued frames of the subscription after the in-flight ones and appends one refetch with the topic check. The connection calls it after a hand-off (in-flight is then 0) and after the over-limit screen.
- In a hand-off, `BatchScreen.permitted()` already knows every result before the first send. So every frame of a superseded subscription in the batch is set to not allowed, before and after the denied frame. No partial fold leaves.
- The refetch never folds. `supersede()` appends it directly, so it never goes through `push()` and its fold step. The queue reserve (`RESERVE_FRAMES`, `RESERVE_BYTES`) holds one topic-only refetch for each subscription. The rule also drops every other frame of the subscription first.
- A later frame of the subscription that reaches the fold ceiling goes into the pending refetch and adds nothing. The refetch reads the board after that change too. This keeps one refetch for each subscription.
- The over-limit screen applies the rule from its snapshot results also when the item merged new checks during the query. Before, such an item kept no result. The refetch covers the merged change.

## 2026-12-31: the watcher side

- The departed places come from the outbox (`task.left_board` with `team` in `boards`), not from the task row. The outbox position compares directly with `Subscription.cutoff`. The task row has no position.
- The query reads `pos > min(cutoff)` for the teams of the examination. It uses the primary key range, as the read of the access changes does. Each case then keeps only the departures after its own cutoff.
- The payload does not tell an archive from a move. A move to another team in the same race also drops its departure, so a move counts too. That gives possibly an extra refetch, never a missed one.
- The departed places do not depend on the hub cursor. The abandoned attempt read the cursor before the snapshot. That attempt needed a new `Subscription` field and still missed one batch order.

## 2026-12-31: packet 158 code

- Main holds no fine-grained code for this race. The abandoned attempt (`1256c02`) never merged. The undo branches of packet 158 in `pm.live.affected` serve every AT-107 path, so they stay. Nothing is removed.
- Every packet 158 AC10 test in `test_project_grants_access.py` passes unchanged.

## 2026-12-31: changed existing tests

- `test_live_dropped_frame.py`: the screens now read one result for each check (`_results`), because rule 1 needs the result of each check of a fold. The test patches `_results` in place of `_passes`.
- `test_live_team_board.py::test_revocation_after_screen_drops_frame`: the denied `column.changed` now gives a refetch too. The watcher refetch of the membership removal can leave first, so the test accepted one or two refetches. Round 2 replaces this with an exact assertion (see below).

- `test_live_team_fold.py::test_revocation_after_fold_same_as_single_change[1000]`: the full `make test` found it. Spec 065 round 7 asked that a fold after a revocation give the same frames as the single change alone: `column.changed`, then the watcher refetch. Rule 1 and AC5 forbid a partial fold, so the burst run now gets only `view.refetch`. The watcher refetch merged into the standalone refetch or followed it, so the test accepted one or two. Round 2 replaces this with an exact assertion (see below). Both runs end in one board read, and the folded changes passed the hub screen, so AC-27 rule 14 holds. The `[0]` run is unchanged. Spec 065 is not edited. The PR draft lists the follow-up.

## 2026-12-31: tests that fail without the fix

- With the five source files of main, 13 of the first 18 new tests fail:
  - the six route tests of rules 1 and 2 (AC1 to AC4)
  - seven queue tests (AC4 to AC7, AC11).
- `test_ac10_at107_unscreened_frame_gives_no_refetch` came later with the self-review. It is a guard test.
- The guard tests pass on main and with the fix: AC8, AC9, AC10, the `off_team` only case and the board loss case. They prove that the rule adds no refetch where none belongs.

## 2026-12-31: round 2 review

- Commit subject: the first subject had 73 characters. The new subject has 68.
- Board loss: the first code skipped only a check equal to the bare topic check. Every event frame check also holds `team_board`, so on a board loss each frame was still denied. A superseding refetch was then queued and dropped at send by its own topic check.
  - Now `team_denials()` asks the topic check of each board with a failed check, in the same query as the `off_team` retries. A board whose topic check fails has no denial, so no refetch is queued.
  - This costs no extra query: the retries already needed one.
  - `test_ac10_at107_board_loss_gives_no_refetch_loop` checks the empty queue after one hand-off and one dropped frame.
- Exact assertions: two packet 081 tests accepted one or two refetches. That form cannot catch a lost watcher refetch or a duplicate refetch.
  - I chose a deterministic order with a controlled pause: `HeldHandOff` holds the hand-off before its lock until the watcher refetch is in the queue. Then both refetch paths are queued before the screen runs.
  - The denied frame supersedes the board, so the queued watcher refetch goes, and exactly one refetch leaves. Each test now asserts the exact frame list.
  - Without a denied frame (`burst` 0), the hold changes nothing: `column.changed`, then the watcher refetch.
  - Each test passed three times in a row alone.
- Production callbacks: `test_revocation_then_readable_frame` passes no `supersede` callback. A new appended case runs the same scenario on a real `LiveConnection` with its callbacks. The readable frame is replaced by one standalone refetch.
- Old scope in the fake: `_Rules` now passes the task part when the task is readable now or in its old scope. `permitted_for()` does the same. The `KEPT` departures now pass only through their old scope. The same departure from `LOST` is denied.
- Spec "Public interface": `_departed_places()` is a separate function. `_team_places()` does not change.

## 2027-01-01: round 3 review

- `push()` tested `not item.superseding`, but no superseding item reaches `push()`. `supersede()` appends it directly. The dead condition is gone.
- The real protection is the `target.superseding` branch of `_fold()`. `test_ac10_at107_one_refetch_at_ceiling_through_enqueue` drives it through `enqueue()` at the fold ceiling. Without that branch the test fails (checked by a temporary mutation).

### The `rate_limit` closes in the AT-108 browser tests

- The only source of `rate_limit` is `MessageGate.refusal()` (`protocol.py`). It counts the messages that the client sends on one connection: more than 20 in one second closes it with 1008.
- Server frames never count. The web client sends a message only when a screen subscribes, unsubscribes or renews after `subscription.closed` (`web/src/live.ts`). `view.refetch` gives a purge and a reload, and no message.
- No `at108` test opens a team board. For a connection with no team board subscription, every path of this packet does no extra work:
  - `BatchScreen.permitted()` and `_screen_items()`: the same one query. `team_denials()` loops over the items once, finds no team board frame and returns before any query.
  - `LiveConnection._supersede()`: called with an empty list after each hand-off and over-limit screen. No frame.
  - `OutQueue._fold()`: one more attribute test when a fold target exists.
  - `OutQueue.supersede()`: never called.
  - The watcher: `_team_refetches()`, `team_boards_affected()` and `_departed_places()` run only for open team board subscriptions. No query, no frame and no Pacer step.
- For each round 3 run, a script kept a read-only copy of the API log (`docker logs` of the throwaway stack of that run). Every run shows exactly 2 `rate_limit` closes, on the branch and on main. They come at the same point of the account switch flow, about one second after a tab connects.
- So the close is a normal part of that flow on main too. `at108-account-switch` fails only when the reconnect and the reload after it fall inside its window of held task reads.

### All runs of the `at108` project that reached the tests

| Commit | Runs | Failed runs |
|---|---|---|
| Round 1 `312a6fd7` | 2 (1 full suite, 1 alone) | 2: `at108-restored-tab` and `at108-back-forward`, both at sign-in |
| Round 2 `1b8744cd` | 4 (1 full suite, 3 alone) | 2: `at108-account-switch` both times |
| Round 3 `ce20d80b`, alone, interleaved with main | 5 | 2: `at108-two-tabs` and `at108-back-forward`, both at sign-in |
| Main `2fa5515`, round 2, alone | 3 | 0 |
| Main `2fa5515`, round 3, alone, interleaved with the branch | 5 | 1: `at108-restored-tab` at sign-in |
| Final `e84cc2c2`, full suite | 1 | 0 |

- One more round 2 run stopped at an image pull error before the tests. It is not counted.
- Totals up to round 3: branch 6 failed runs in 11, main 1 in 8. The full suite on the final commit passed 153 of 153. Only the interleaved round 3 runs share the same host load: branch 2 in 5, main 1 in 5.
- In round 3, `at108-account-switch` passed all 5 branch runs. Each round 3 failure on both trees is a sign-in wait for the Dex flow, with no live connection involved.
- Other jobs ran on the host at the same time, for example the e2e runs of other packets. Branch run 5 took 8.4 minutes against about 4.3 for the others.
- Conclusion: the evidence shows no link between this packet and the `at108` failures. The project is unstable on main too. No test is hidden, skipped or retried.
