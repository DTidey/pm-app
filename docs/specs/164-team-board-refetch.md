# Refetch team boards after an archive and a grant loss

**Spec file:** `docs/specs/164-team-board-refetch.md`  
**Spec slug:** team-board-refetch  
**Status:** In Progress  
**Owner:** DTidey  
**Date:** 2026-12-31

## Problem statement

- Packet 158 merged with a known gap in its AC10. The gap is a race between an archive and a grant loss.
- The race:
  1. An archive (single or bulk) removes the last cards of a project from a team board.
  2. The user's last grant on that project goes before the live delivery of the departures.
  3. The `task.left_board` frames then fail the access check and drop.
  4. The access watcher examines only the projects of unarchived tasks. It does not see the project, so it sends no `view.refetch`.
  5. The open board keeps private cards until a reload.
- Two fine-grained fix rounds on packet 158 did not converge. Each round found new edge cases in folds, task order and merges during a check.
- This packet replaces the fine-grained screening with one conservative rule. The rule has two parts: a denied team board frame gives a refetch, and the watcher counts the projects of departures since the board opened.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AC-29 rule 2 | C | 03-access-control | A team board with partial loss gets `view.refetch {sub}`, also in the archive race |
| AC-27 rule 5 | C | 03-access-control | The check before send still drops every frame that fails. The refetch carries no data |
| AC-27 rule 14 | C | 03-access-control | The queue order of the hub frames does not change. Only frames of the refetched subscription go |
| AC-27 rules 17 and 18 | C | 03-access-control | The watcher re-check of team boards also counts recently departed projects |
| AC-10 note 6 | C | 03-access-control | The archive of a task does not change its access. The departure frame still needs the check |
| DEC-45.15, DEC-55.4 | C | 07-decision-register | The AT-107 grant removal part of Increment 4 |
| DEC-62.18 | C | 07-decision-register | Spec 147 section d, live effects (I4-09a and I4-09b) |
| AT-107 | C | 06-delivery-and-acceptance | A team board watcher who loses cards of a project gets `view.refetch`. Exception: see "Decision log" |

## Scope

In scope:

- The refetch rule for a denied team board frame, in `api/src/pm/live/screen.py`, `api/src/pm/live/outqueue.py` and `api/src/pm/live/connection.py`.
- The departed places of the watcher, in `api/src/pm/live/team_affected.py` and `api/src/pm/live/access.py`.
- Pytest tests for the race and its edge cases.

Out of scope / non-goals:

- The archive services of packets 157 and 161, the grant routes and the hub.
- Any migration and any new dependency.
- The web client. `useLiveBoard.ts` already purges the board and reads it again on `view.refetch`.
- Changes to the requirement documents, the register, ARCHITECTURE.md, the ADRs and spec 147. "Follow-ups" in the PR draft lists them.

## Assumptions

- Packet 158 is on main (commit `2fa5515`).
- A `task.left_board` event on a team board names the team and the old project link of the task (`pm.live.fanout._left_scope()`). An archive and a move both write it.
- The departure check of a team board frame has an `off_team` part. It fails when the task is on the board again for the recipient, for example after a restore. A `column.changed` frame then reloads the card.

## Proposed behavior / API

### Public interface

- `pm.live.screen`:
  - `BatchScreen.superseded`: the team board subscriptions of the batch with a denied frame.
  - `screen_queue()` gets a `supersede` callback with the same subscriptions.
  - `team_denials()`: the subscriptions with a denied team board frame among checked items.
- `pm.live.outqueue`:
  - `Queued.superseding`: a standalone `view.refetch` of this rule.
  - `OutQueue.supersede()`: remove the queued frames of one subscription and add one standalone refetch.
- `pm.live.connection.LiveConnection._supersede()`: the connection side of the rule.
- `pm.live.team_affected`:
  - `Case` gets the subscribe cutoff of the board.
  - `_departed_places()`: new. For each team, the project links that a team board departure after a position names, each with its latest outbox position.
  - `_team_places()` does not change. `team_boards_affected()` joins both results for each case.

### Rule 1: a denied frame gives a refetch

- A team board frame is a frame of an open team board subscription that passed the hub screen. It holds a screen revision. It is an event frame or a team fold.
- A frame that the hub did not screen does not count. It can carry a hidden event, and its denial must change nothing that the user sees (AC-27 rule 14). Rule 2 covers the race for such a frame.
- A check of a team board frame is denied when both are true:
  - the check fails
  - the same check without its `off_team` part fails too.
- A check that fails only in `off_team` is not denied. The task is on the board again, and its own `column.changed` reloads it.
- A team fold that took more changes than it keeps is also denied when none of its kept changes pass. Its unkept changes can be readable, and nothing else carries them.
- A board whose topic check fails in the same screen has no denial. The user lost the whole board. The rule queues no refetch, and the watcher closes the subscription (AC-27 rule 18).
- Both screens apply the rule:
  - the check before send of a hand-off (`BatchScreen`)
  - the screen of an over-limit queue (`screen_queue()`).
- When a screen finds a denied check in a team board frame:
  - every frame of that subscription in the hand-off batch drops. A fold with one surviving change does not leave as that change.
  - after the screen, every queued frame and fold of that subscription goes from the queue.
  - the queue gets one standalone `view.refetch {sub}` at its end, with the topic check of the board.
- The standalone refetch:
  - is never folded. It does not go through the pending ceiling, because the reserve holds one refetch for each subscription.
  - takes a later frame of its subscription that reaches the fold ceiling. That frame then needs no queue room, because the refetch reads the board again.
  - is the only refetch of its subscription in the queue after the rule runs.
- A denied frame never makes a team fold count as its own refetch. The fold result still uses only the changes that pass.
- A screen that sees a denied check in its snapshot applies the rule also when the item merged new checks during the query. The refetch reads the whole board, so the merged change is not lost.
- A denied frame of a subscription that is no longer open, or is closing, gives no refetch. The `subscription.closed` frame of the watcher purges the board.

### Rule 2: departed places of the watcher

- The places of a team board case are:
  - each project link of an unarchived task of the team, and its operational work (as before)
  - each project link that a `task.left_board` event on that team board names, at an outbox position after the subscribe cutoff of the board.
- A departure at or before the cutoff never counts. The board did not show that card.
- The other parts of `team_boards_affected()` do not change. A place counts when its readability differs between the state before and the state after the changes.

### Rule 3: a refetch carries no data

- The client reads the board again through the normal read routes. These routes apply current access.
- An extra refetch therefore shows nothing new. Under this rule a board can get an extra refetch:
  - when a frame was denied, but the board did not show its card
  - when a project of a departure since the board opened loses access, after the client already removed the card.

### Inputs / outputs

- Inputs: no new input. The rule reads the queued frames and the outbox.
- Outputs: `view.refetch {sub}` on a team board subscription. No other frame changes.
- Error handling: no new error. A failed screen closes the connection with `unavailable`, as before.

### Examples

```text
board opens (cutoff 100)
archive of the last Research card      -> task.left_board at 101
removal of the Platform grant          -> access.changed at 103
hub screens the departure: fails       -> nothing queues
watcher: places {Intranet, Research}   -> Research readable before, not after -> view.refetch
```

## Acceptance criteria

- AC1: A single or bulk archive removes the last card of a project from a team board. Then the last grant of the user goes before live delivery. The board gets one `view.refetch {sub}`. A watcher who keeps the project gets the departure and no refetch.
- AC2: The AC1 race with the `access.changed` and the `task.left_board` of a single archive in different hub batches gives the refetch.
- AC3: The AC1 race with a visibility change to restricted, in place of the grant removal, gives the refetch.
- AC4: A departure that passed its hub screen and is denied at the check before send gives one standalone refetch. Every other frame of that subscription in the batch and in the queue drops.
- AC5: A team fold with one surviving change in another column and a denied departure gives only the refetch. No partial fold leaves.
- AC6: A team fold that took more changes than it keeps, with every kept change denied, gives the refetch.
- AC7: A denied change inside a fold, while a readable change merges into it during the over-limit screen, gives the refetch. The readable change is not lost.
- AC8: An archive before the board opened, then the grant loss, gives no refetch.
- AC9: A board that never showed the cards of the project, and keeps its access, gets no refetch.
- AC10: An archive, then a restore, with no access change, gives no refetch.
- AC11: A queue holds at most one standalone refetch for each subscription after the rule. A later team frame at the ceiling does not fold the refetch into a team fold.
- AC12: Every packet 158 AC10 test still passes.

## Security considerations

- Auth/authz impact: none new. The check before send still drops each denied frame (AC-27 rule 5). The refetch frame has the topic check of the board, at send time.
- Input handling or injection risk: none. No new input.
- Secrets or credential handling: none.
- Data exposure or privacy impact: the rule removes stale private cards from open boards. A refetch carries no data. Its only information is "reload this board". The rule sends it only for a frame that passed the hub screen, or for an access change that the watcher already examines.
- File system access impact: none.
- Network or external service impact: possibly one extra `view.refetch` and one extra board read in the race window.
- Dependency or supply-chain impact: none.
- Security notes for reviewers/testers: check that a denied frame of another subscription does not purge this board. Check that a hidden burst of unreadable events gives no refetch (AC-27 rule 14). The hub screen still drops those before they queue.

## Edge cases

- A team frame that queued without a hub screen: no refetch on its denial (AC-27 rule 14).
- The user lost the whole board: the topic check of the board fails, so the frames drop and no refetch is queued.
- A frame of a closed or closing subscription: no refetch.
- A failed check of a task page frame: the packet 077 rule closes the task subscription, as before.
- A failed check only in `off_team`: no refetch (AC10).
- A refetch already in the queue for that subscription: it goes, and one new refetch goes to the end.
- A departure of a move to another team: it counts as a departed place too. This gives possibly an extra refetch, never a missed one.
- A purged outbox row: a departure older than the outbox retention does not count. Its frame left long before, when the user still had access.

## Test guidance

- AC1 -> `test_team_board_refetch.py::test_ac10_at107_archive_then_grant_loss_refetches` (single and bulk)
- AC2 -> `test_team_board_refetch.py::test_ac10_at107_departure_in_later_hub_batch_refetches`
- AC3 -> `test_team_board_refetch.py::test_ac10_at107_archive_then_restricted_refetches`
- AC4 -> `test_team_board_refetch.py::test_ac10_at107_denied_at_hand_off_refetches` (single and bulk), `test_team_board_refetch_queue.py::test_ac10_at107_denied_at_hand_off_drops_every_frame_of_the_board`, `test_live_team_queue.py::test_revocation_then_readable_frame_supersedes`
- AC5 -> `test_team_board_refetch_queue.py::test_ac10_at107_fold_with_one_survivor_refetches_only`
- AC6 -> `test_team_board_refetch_queue.py::test_ac10_at107_overflow_fold_all_denied_refetches`, `test_ac10_at107_overflow_fold_off_team_only_refetches`
- AC7 -> `test_team_board_refetch_queue.py::test_ac10_at107_merge_during_screen_keeps_change`
- AC8 -> `test_team_board_refetch.py::test_ac10_at107_archive_before_open_no_refetch`
- AC9 -> `test_team_board_refetch.py::test_ac10_at107_board_without_cards_no_refetch`
- AC10 -> `test_team_board_refetch.py::test_ac10_at107_archive_then_restore_no_refetch`, `test_team_board_refetch_queue.py::test_ac10_at107_off_team_only_no_refetch` (KEPT and LOST)
- AC11 -> `test_team_board_refetch_queue.py::test_ac10_at107_one_refetch_never_folded`, `test_ac10_at107_one_refetch_at_ceiling_through_enqueue`, `test_ac10_at107_other_subscription_untouched`, `test_ac10_at107_board_loss_gives_no_refetch_loop`, `test_ac10_at107_unscreened_frame_gives_no_refetch`
- AC12 -> `test_project_grants_access.py` (the packet 158 AC10 tests), unchanged

## Decision log

- 2026-12-31: one conservative rule replaces the fine-grained screening of dropped departures. The fine-grained rounds of packet 158 lost task order, folds and merged changes. A refetch reads the whole board, so it covers all of these.
- 2026-12-31: AT-107 exception. Spec 147 section d says "a watcher who keeps them gets nothing". Under this rule a board can get a rare extra `view.refetch` in the race window. Two cases: a frame was denied, or a project of a recent departure lost access. The refetch carries no data, and the reread applies current access, so the board shows nothing new. The PR draft asks David to record this exception in the register.
- 2026-12-31: rule 1 replaces one test outcome of spec 065 section a, round 7. That outcome is "a revocation after the fold gives the same frame as the single change alone". A team fold with a denied change now gives exactly one refetch, as AC5 requires. Both runs still end in one board read. The folded changes passed the hub screen, so no hidden event shows (AC-27 rule 14). `test_live_team_fold.py::test_revocation_after_fold_same_as_single_change` checks the new outcome.
- 2026-12-31 (round 2): a board whose topic check fails has no denial. The screen asks the topic check of each board with a failed check in the same query as the `off_team` retries. Without this, a board loss queues a refetch that only drops at send.
- 2026-12-31: a failed `off_team` part alone is not a denial. Without this, every restore after an archive gives a refetch (AC10).
- 2026-12-31: the departed places come from the outbox, not from the task row. The outbox position compares directly with the subscribe cutoff. The task row has no position.
- 2026-12-31: a move to another team counts as a departure too. The payload does not tell an archive from a move, and a move in the same race also drops its departure.
