# Packet 126: AT-130 team board and two-board samples

## 2026-12-26: choice of the two-board change
- DEC-55.6 asks for changes that affect two boards. Two candidates exist on main.
- A team change (`PATCH` with `team_id`) puts the card at the bottom of the To Do column of the new team board (`edit.py`, `bottom_rank`). The FIX-02 team boards hold hundreds of To Do cards, so the card is past the first page of 50 cards. So the card does not appear on the page of B.
- A move with a drop position places the card at its position on the drop board. On the other board, the card goes to the bottom (packet 044, DEC-27). So a team board drop to the top of In Progress shows on the team board at once.
- The project board shows the same move as the card that leaves To Do. That needs the card on the first page of To Do of B before the move. So each step first lifts the card to the top of To Do on the project board. This setup write is not a sample entry.
- The check "left" requires that To Do still shows other cards. A column that a load empties for a moment then does not count as a paint.

## 2026-12-26: the team board and the accounts
- AC-18: only Contributor members of a team open its board. A team board drop and a team board reorder of A also need the team board (`_checked_drop`, `placement.py`).
- So the runner picks the first pair of largest-board readers that share a team board. When the first two readers share one, they keep their roles. The runner refuses the run otherwise, before the browsers start.
- The reserved team cards are To Do cards of the largest board on that team board. A and B both read and write the largest board, so no write of A is refused for access, and B sees every reserved card.
- The workload reorders project boards only (`workload.py`, `_write`). So it never reorders the team board, and the "top" check of a team reorder is not disturbed. Its moves have no drop position, so they go to the bottom of each column.

## 2026-12-26: the live socket state of B
- Packet 033 kept one socket route and one topic set for the context of B. Page C needs its own route, so a reconnect change can close both sockets. The state moved into one `Live` object for each context.
- A new connection now clears the confirmed topics of its context. Before, B subscribed to a board in an earlier phase and went back to it later. The stale entry then let the next change start before the new subscription. The packet 033 phases each open new topics, so their behaviour does not change.
- The reconnect window of a two-board change ends at the earlier new subscription of the two pages. That is the stricter reading: A saved while both pages were still disconnected.

## 2026-12-26: the plan sizes
- Team board phase: 100 changes with the mix of the project board phase, so the numbers compare.
- Two-board phase: first 50 changes, then 100 (see the next entry).
- 170 reserved team cards leave To Do (70 team moves and 100 two-board moves). The runner reserves 200, so the reorders keep room. The measured team board holds 376 To Do cards of the largest board.

## 2026-12-26: browser B and the packet 081 subscription
- The first shared-host run picked A `fix02-user-0008` and B `fix02-user-0020`. The packet 033 runs used B `fix02-user-0013` (`docs/reviews/live-acceptance-measurement.md`). Accounts 0008 and 0013 open no common team board, so the pair rule moved B to the next reader.
- The packet 081 subscription of B to the team of the first reserved card then answered `error`. B is not a member of that team. The measured team board is a board that B opens by construction. So the subscription now uses it, and the hub keeps a team board watcher during the whole run.
- The other choice was a third account as the team board observer. That account leaves the AT-32 workload with 27 accounts, not 28. A change of B keeps the workload size.

## 2026-12-26: first shared-host run and the reconnect share
- Run `4e38ac145d01` (code before the two entries above): a valid sample, 350 of 350 changes, no miss, no problem. Every delayed-response change painted before its acknowledgement.
- The whole-sample p95 was 2032.6 ms. 20 of 350 changes (5.7 percent) were reconnects, and each took 2.6 to 5.3 seconds (client backoff after the drop). So the nearest-rank p95 fell on a reconnect.
- The packet 033 plan has 10 reconnects in 200 changes, exactly 5 percent. The two-board plan of 50 changes with 5 reconnects raised the share. The measure did not change, but the mix did.
- So the two-board phase now has 100 changes with the packet 033 mix (90, 5, 3, 2). Every phase then has 5 percent reconnects, and the whole sample too. A test keeps the share.
- The run took 7.9 minutes in the browser, so 50 more two-board changes fit well within the limit of the Playwright project.

## 2026-12-26: second shared-host run
- Run `7c473403e852` with the final code: 400 of 400 changes, no miss, 20 of 20 reconnects in the window. The packet 081 subscription answered `subscribed` on all 12 connections, and B got 253 team board frames on it.
- One problem: a two-board delayed-response change painted 86.9 ms after its acknowledgement (save 862 ms, later paint 949 ms after the start). The runner gives no verdict, as spec 033 requires. The tool records only the later paint, so the run does not show which page was late.
- The host load average was about 4 at the end. The run is evidence only. I did not run it again to look for a passing sample, because that hides the result.
- Without the problem, the whole-sample p95 is 1490.2 ms, a two-board delayed-request change. Reconnects are exactly 5 percent, so the nearest-rank p95 is the largest value that is not a reconnect. The project board kinds alone (`packet_033_kinds`) have a p95 of 689.0 ms.
