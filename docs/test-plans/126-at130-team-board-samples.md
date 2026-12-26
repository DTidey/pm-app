# Test Plan: at130-team-board-samples

Path: `docs/test-plans/126-at130-team-board-samples.md`

## What changed
- The AT-130 tool (`make measure-at130`) has two more phases (DEC-55.6):
  - a team board phase with 100 changes at 100 percent
  - a two-board phase with 100 changes at 100 percent.
- `e2e/tests/measure/at130.spec.ts`: the new phases, one live socket state for each browser context of B, and paint checks on more than one page.
- `e2e/tests/measure/predicates.mjs`: the paint check "left".
- `e2e/run_measure.py`:
  - the choice of A, B and the team board, and the reserved team cards
  - the plan of the new kinds
  - the `team_board` and `packet_033_kinds` result fields
  - one summary line for each kind.
- `tests/test_e2e_measure.py`: tests of the new code. One existing assertion changes: the plan total is 400, not 200.
- No application code, requirement, DEC, catalogue case, review record or dependency changes.

## Acceptance tests (06)
- AT-130 (C, live-update metric): AT-130.1, AT-130.11 and AT-130.13.
- The tests of this packet prove the tool. The shared-host run gives evidence only. The quiet-host run of DEC-50.21 row 7 gives the acceptance result.

| AC | Case | Test | Result |
|---|---|---|---|
| AC1 | AT-130.11, AT-130.13 | `tests/test_e2e_measure.py::test_packet_126_spec_phases` (source guard: it checks strings in the TypeScript source only) | Pass |
| AC1 | AT-130.13 | `tests/test_e2e_measure.py::test_packet_126_left_check_in_node` | Pass |
| AC2 | AT-130.1 | `tests/test_e2e_measure.py::test_packet_126_plan` | Pass |
| AC2 | AT-130.1 | `tests/test_e2e_measure.py::test_packet_126_spec_plan_matches_the_runner` | Pass |
| AC3 | AT-130.1, AT-130.11, AT-130.13 | `tests/test_e2e_measure.py::test_packet_126_summary_by_kind` | Pass |
| AC3 | AT-130.11, AT-130.13 | `tests/test_e2e_measure.py::test_packet_126_kind_log_lines` | Pass |
| AC4 | AT-130.5 | `tests/test_e2e_measure.py::test_packet_126_late_two_board_delayed_response_fails` | Pass |
| AC4 | AT-130.7 | `tests/test_e2e_measure.py::test_packet_126_team_reconnect_outside_the_window_fails` | Pass |
| AC4 | AT-130.8 | `tests/test_e2e_measure.py::test_packet_126_missing_two_board_change_fails` | Pass |
| AC5 | None | `tests/test_e2e_measure.py::test_packet_126_pick_pair`, `test_packet_126_no_shared_team_board`, `test_packet_126_pick_team` | Pass |
| AC5 | None | `tests/test_e2e_measure.py::test_packet_126_cursor_is_encoded`, `test_packet_126_team_setup_refuses_a_small_team_board` | Pass |
| AC6 | AT-130.1 to AT-130.10, AT-130.14 | every existing test of `tests/test_e2e_measure.py`, `tests/test_e2e_runner.py` and `tests/test_repo_config.py` | Pass |
| AC7 | AT-130.1, AT-130.11, AT-130.13 | `make measure-at130` once on the shared host, section "Shared-host run" | Run: a complete sample. One problem (a two-board delayed-response change), so no verdict |

- AC1: `test_packet_126_spec_phases` is a source guard. It does not run a browser.
- The browser behaviour of AC1 has two proofs:
  - the Node test of the "left" check (`test_packet_126_left_check_in_node`)
  - the one `make measure-at130` run in section "Shared-host run".

## Adversarial cases
- A two-board delayed-response change that paints after the acknowledgement makes the sample invalid.
- A team board reconnect change that A saved before the socket closed makes the sample invalid.
- A missing two-board change makes the sample invalid, also when the rest of the sample is complete.
- Readers that share no team board, or one reader only, give no pair. The runner refuses the run.
- A team board with 90 cards to reserve refuses the run before the browsers start.
- A sealed cursor with `+`, `/`, `=` and `&project=` stays one encoded query value.
- An empty To Do column does not satisfy "left".

## Board sizes
- Largest project board: 5,000 tasks (FIX-02, seed 46). The first 120 To Do cards are the reserved project board cards, as in packet 033.
- Measured team board `019907bb-00c0-7e99-ae5a-c548c643a8cd`, as browser B reads it with the default Done window:
  - To Do 895, In Progress 765, Blocked 287, Done 659. That is 2,606 cards.
  - 376 To Do cards are of the largest board. The runner reserves the first 200 of them.
- The team board and the project board show the first 50 cards of each column. B therefore sees the top of each column only.

## Shared-host run
Run `7c473403e852` on 2026-12-26, with the final code of this packet. Other jobs share the host, so these numbers are evidence only.

- Load average: 2.52 at the start and 3.90 (5-minute value 4.10) at the end.
- Accounts: A `fix02-user-0008`, B `fix02-user-0020`, 28 workload accounts (3,754 requests, 621 writes in 595 seconds).
- Browsers: 1 passed in 9.9 minutes. The packet 081 team board subscription of B answered `subscribed` on all 12 connections.
- Completeness: 400 of 400 changes in the sample, no refused write. 20 of 20 reconnect changes in the reconnect window.

| Kind | Samples | Median (ms) | p95 (ms) | Max (ms) | Misses |
|---|---|---|---|---|---|
| move (project board) | 70 | 545.9 | 2027.4 | 3105.1 | 0 |
| reorder (project board) | 30 | 489.0 | 607.1 | 651.0 | 0 |
| edit (task detail) | 100 | 340.5 | 413.7 | 4664.5 | 0 |
| team-move | 70 | 550.7 | 1944.3 | 3965.4 | 0 |
| team-reorder | 30 | 476.1 | 519.7 | 560.2 | 0 |
| two-board-move | 100 | 586.6 | 1490.2 | 4717.4 | 0 |
| Whole sample | 400 | 536.6 | 1490.2 | 4717.4 | 0 |
| Without reconnects | 380 | 526.3 | 655.0 | 1490.2 | 0 |

- Normal mode only: team-move median 551.7 ms (max 714.3). two-board-move median 586.3 ms (max 947.8).
- Each reconnect change took 1.7 to 4.7 seconds (client backoff after the drop). They are 5 percent of the sample. So the p95 is the largest value that is not a reconnect, a two-board delayed-request change of 1490.2 ms.
- Problem: one of the two two-board delayed-response changes painted 86.9 ms after its acknowledgement. The save took 862 ms, and the later paint came 949 ms after the start. So the runner gives no verdict (`pass` is null). The other 7 delayed-response changes painted before the acknowledgement.
- Save time: median 42.9 ms, p95 198.7 ms, max 1023.2 ms. The maximum is a delayed-response save with its injected 750 ms delay.

An earlier run on the same day (`4e38ac145d01`, load average 3.29 at the end) had 50 two-board changes. It gave a valid sample with no problem, but 5.7 percent reconnects. Its whole-sample p95 was 2032.6 ms. The log file explains the change of the plan.

## Commands
- `uv run --no-sync pytest tests/test_e2e_measure.py -q` (with `UV_NO_SYNC=1`).
- The spec type check with the TypeScript compiler of `web/`, and `playwright test --list --project at130`.
- `flock /dev/shm/pm-e2e.lock make measure-at130`.
- `make lint`, `make test`, `make security`, `make changelog-check` and `flock /dev/shm/pm-e2e.lock make e2e-dev`.

## Risks not covered
- The shared host has other jobs. The numbers of the run are not the acceptance result.
- The tests of this packet do not start a stack. Only `make measure-at130` runs the new phases in a browser.
