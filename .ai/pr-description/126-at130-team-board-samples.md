## Summary
- Packet 126 is the measurement packet of DEC-55.6 (answer A, approved by David on 2026-12-25).
- The AT-130 tool (`make measure-at130`) now paints and samples team board changes and changes that affect two boards. These samples are the evidence for AT-130.11 and AT-130.13, and they join the whole sample of AT-130.1.
- Spec: `docs/specs/126-at130-team-board-samples.md`. Test plan: `docs/test-plans/126-at130-team-board-samples.md`.
- The existing kinds, thresholds and output fields do not change. No application code changes.

## Changes
- `e2e/tests/measure/at130.spec.ts`:
  - Team board phase (100 changes): B views the team board. A moves reserved cards to the top of In Progress there, and reorders them to the top of To Do.
  - Two-board phase (100 changes): page B views the largest board and page C of B views the team board. A moves a card that both show. The change paints at the later paint.
  - One live socket state for each browser context of B. A new connection waits for its own subscription.
- `e2e/tests/measure/predicates.mjs`: the paint check "left".
- `e2e/run_measure.py`:
  - the choice of A, B and the team board (AC-18), and 200 reserved team cards
  - the new plan entries
  - the `team_board` and `live_interval.packet_033_kinds` fields
  - one summary line for each kind.
- `tests/test_e2e_measure.py`: 14 new tests. The plan total assertion is 400, not 200.
- Spec, test plan, this PR draft, `docs/changelog/unreleased/126-at130-team-board-samples.md` and `log/126-at130-team-board-samples.md`.

## Acceptance criteria
- [x] AC1: The Playwright spec has a team board phase and a two-board phase. The team board phase paints on the team board of B. The two-board phase paints on the project board page and the team board page of B, and a change paints at the later paint. The check "left" is true only when To Do shows other cards without the target.
- [x] AC2: The plan of the runner and the plan of the spec have the new kinds. At 100 percent, they hold 100 team board changes and 100 two-board changes, with the modes in "Behaviour". The packet 033 entries keep their counts. The reconnect changes stay 5 percent of the whole sample.
- [x] AC3: The result file reports each kind on its own in `live_interval.by_kind`. The whole sample holds every kind (AT-130.1). `live_interval.packet_033_kinds` holds the packet 033 kinds only. The runner prints one summary line for each kind.
- [x] AC4: The sample checks of packet 033 apply to the new kinds:
  - the plan count
  - the one-to-one keys
  - the delayed-response paint before the acknowledgement (spec 033 AC5)
  - the reconnect window.
- [x] AC5: The runner picks A, B and the team board as "Behaviour" items 1 to 3 state. It refuses a run without a common team board, or with fewer than 200 team board cards to reserve. The sealed cursor goes into the path as one encoded query value.
- [x] AC6: The existing kinds, thresholds and output fields do not change. The packet 081 team board subscription of B uses the measured team board. The existing tests of the tool pass, with only the total of the plan raised from 200 to 400.
- [x] AC7: `make measure-at130` runs once on the shared host. The test plan reports the numbers of each kind, the board sizes and the load average. It is evidence only.

## Tests
- `tests/test_e2e_measure.py`: every test passes, with the 14 new `test_packet_126_*` tests.
- Shared-host run of `make measure-at130` (run `7c473403e852`, load average 2.52 at the start, 3.90 at the end). Evidence only:

| Kind | Samples | Median (ms) | p95 (ms) | Max (ms) | Misses |
|---|---|---|---|---|---|
| move | 70 | 545.9 | 2027.4 | 3105.1 | 0 |
| reorder | 30 | 489.0 | 607.1 | 651.0 | 0 |
| edit | 100 | 340.5 | 413.7 | 4664.5 | 0 |
| team-move | 70 | 550.7 | 1944.3 | 3965.4 | 0 |
| team-reorder | 30 | 476.1 | 519.7 | 560.2 | 0 |
| two-board-move | 100 | 586.6 | 1490.2 | 4717.4 | 0 |
| Whole sample | 400 | 536.6 | 1490.2 | 4717.4 | 0 |

- 400 of 400 changes in the sample. 20 of 20 reconnect changes in the window. The packet 081 subscription answered `subscribed` on all 12 connections.
- One problem: a two-board delayed-response change painted 86.9 ms after its acknowledgement. So the run has no verdict. The test plan gives the details.

## Items for the approver
- The two-board change is a team board move of a card that both boards show. A team change puts the card at the bottom of the other team board, past the first page of 50 cards. So the card does not appear on the page of B. Please confirm this reading of "changes that affect two boards".
- Each two-board change has one setup write. A lifts the card to the top of To Do on the project board. So page B shows the card before the move. The setup write is not a sample entry.
- Browser B changes from `fix02-user-0013` (packet 033 runs) to `fix02-user-0020`. Accounts 0008 and 0013 open no common team board (AC-18), and A needs the team board for its drops and reorders. The workload keeps 28 accounts.
- The packet 081 team board subscription of B now uses the measured team board. With B 0020, the old choice (the team of the first reserved card) answered `error`.
- The new kinds join the whole sample of AT-130.1 (DEC-55.6). `packet_033_kinds` keeps the old series for comparison.
- On the shared host, one of the two two-board delayed-response changes painted 86.9 ms after the delayed acknowledgement. The later page paints after both column reads of the team board. If the quiet-host run repeats this, a fix packet as packet 091 is the next step. This packet does not change the check.
- The two-board phase has 100 changes, not 50. With 50 changes, the reconnect share was 5.7 percent, and the p95 fell on a reconnect. 100 changes keep the packet 033 share of 5 percent.
- With exactly 5 percent reconnects, the nearest-rank p95 is the largest value that is not a reconnect. This is the packet 033 rule, unchanged.
- The shared-host numbers are evidence only. The acceptance result comes from the quiet-host run of DEC-50.21 row 7.

## Not in this PR (Follow-ups)
- The quiet-host acceptance run with this tool, and a docs packet that records AT-130.1, AT-130.11 and AT-130.13.
- The project page sample AT-130.12 (Increment 4, DEC-50.3).
- A diagnostic field with the paint of each page of a two-board change, so a late paint names its board.

## Security review
- No meaningful security impact. The tool uses the synthetic sessions of a throwaway stack, IDs only in its environment values, and the encoded sealed cursor. No result row holds a credential.

## Checks
- Round 2 was docs only. It reran `make lint`, `make changelog-check`, `tests/test_e2e_measure.py` and `validate_pr.py`, with the same results. The other results are from round 1.
- `make lint`: pass.
- `make test`: pass (5454 pytest tests, 80 Vitest files with 1571 tests, the web build and the no-eval check).
- `make security`: pass (Bandit, pip-audit and npm audit, no known vulnerability).
- `make changelog-check`: pass.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: pass (143 tests). The cleanup of the run left no container, network, volume, image tag or folder. `make e2e-clean` did not run, because it also removes the runs of other packets on the shared host.
- `.github/scripts/validate_pr.py` with a local event (base `origin/main`, head `HEAD`): pass.
- `flock /dev/shm/pm-e2e.lock make measure-at130`: complete sample, one delayed-response problem, exit 1 (section "Tests").
- The spec type check with the TypeScript compiler of `web/` and `playwright test --list --project at130`: pass.
