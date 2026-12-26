# AT-130 team board and two-board samples

**Spec file:** `docs/specs/126-at130-team-board-samples.md`  
**Spec slug:** at130-team-board-samples  
**Status:** In Progress  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-26

## Problem statement
- DEC-50.3 places the team board sample and the two-board sample of AT-130 in Increment 3. No measurement on main samples them.
- The AT-130 tool of packet 033 paints only project board changes and task detail changes. Packet 081 added a team board subscription of browser B, but no team board paint.
- So AT-130.11 and AT-130.13 are Gap in the Increment 3 catalogue run.
- DEC-55.6 (answer A, 2026-12-25) asks for a measurement packet. The tool paints team board changes and changes that affect two boards. The acceptance run then measures AT-130.1 again with these samples.
- David approved this packet on 2026-12-25 with DEC-55.6.
- Goal: the tool adds two new phases to the AT-130 sample, with the same measure, the same statistics and the same sample checks.
- Expected outcome: the result file reports each new kind on its own. The whole sample of AT-130.1 holds the new kinds. The existing kinds, thresholds and output fields do not change.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| RT-01 | C | docs/requirements/01-work-management.md | Measured on team boards and on two boards. Not changed |
| Live update delivery row | C | docs/requirements/04-non-functional-and-operations.md, section 5 | The measure of the new samples. Not changed |
| AT-130 (AT-130.1, AT-130.11, AT-130.13) | C | docs/requirements/06-delivery-and-acceptance.md, section 5.14 | The tool samples team board changes and changes that affect two boards |
| D-01 | C (DEC-17, RT-01 part) | docs/requirements/01-work-management.md | A change through one view shows in the other view. The two-board sample measures it |
| AC-18 | C | docs/requirements/03-access-control.md | Used: browsers A and B are Contributor members of the measured team. Not changed |
| DEC-50.3 | C | docs/requirements/07-decision-register.md, section 5.30 | The team board and two-board samples of Increment 3 |
| DEC-55.6 | C | docs/requirements/07-decision-register.md | The measurement packet of answer A |
| DEC-50.21 row 7 | C | docs/requirements/07-decision-register.md | The later quiet-host run uses this tool |

## Scope
In scope:
- `e2e/tests/measure/at130.spec.ts`: a team board phase and a two-board phase. The live socket state of each browser context of B.
- `e2e/tests/measure/predicates.mjs`: the paint check "left".
- `e2e/run_measure.py`: the choice of the team board, its reserved cards, the plan of the new kinds and the summary of each kind.
- `tests/test_e2e_measure.py`: the tests of the new code.
- This spec, the test plan, the PR draft, a changelog fragment and a log file.

Out of scope / non-goals:
- A change to RT-01, the live update delivery row, the AT-130 thresholds, a requirement, a DEC, a catalogue case or a review record.
- A change to application code, a migration or a dependency.
- The project page sample AT-130.12 (Increment 4, DEC-50.3).
- The official acceptance measurement. A later quiet-host run gives it (DEC-50.21 row 7).

## Assumptions
- FIX-02 at full size, seed 46, is the data of the run, as in packet 033.
- The team board of the run is a board that browsers A and B both open (AC-18). A team board drop and a team board reorder of A need that board (packet 044). The page of B needs it too.
- The run on this shared host is evidence only. The numbers are not the acceptance result.
- A two-board change paints when the last page of B shows it. A miss on one page is a miss of the change.

## Proposed behavior / API
### Public interface
- `make measure-at130` keeps its command and its arguments.
- New Playwright environment values from the runner: `PM_E2E_TEAM` (the team board) and `PM_E2E_TEAM_RESERVED` (its reserved cards).
- New result fields: `team_board` (team, column totals, To Do cards of the largest board, reserved cards) and `live_interval.packet_033_kinds`.
- New keys in `live_interval.by_kind`: `team-move`, `team-reorder` and `two-board-move`.

### Behaviour
1. The runner picks browsers A and B. They are the first pair of readers of the largest board, in reader order, that open a common team board. When the first two readers share one, A and B do not change.
2. The runner picks the common team board with the most To Do cards of the largest board.
3. It reserves the first 200 of these cards, in team board order, without the 120 reserved project board cards. The workload never writes the reserved cards.
4. Team board phase (100 changes at 100 percent): B views the team board. A moves a reserved card to the top of In Progress on the team board (check "moved"). A reorders a reserved card to the top of To Do (check "top").
   - The mix is the mix of the project board phase: 60 moves, 30 reorders, 5 reconnect moves, 3 delayed-request moves and 2 delayed-response moves.
5. Two-board phase (100 changes at 100 percent): page B views the largest board. Page C, a second browser context of B, views the team board.
   - A first lifts a reserved team card to the top of To Do on the project board. This setup write is not a sample entry. The step waits until page B shows the card first.
   - Then A moves the card to the top of In Progress on the team board. The project board puts it at the bottom of In Progress (packet 044).
   - Page B checks "left": the card left To Do, and To Do shows other cards. Page C checks "moved".
   - The paint of the change is the later paint. The mix is 90 normal, 5 reconnect, 3 delayed-request and 2 delayed-response moves.
   - A reconnect change drops the socket of both pages. The close time is the later close. The end of the reconnect window is the earlier new subscription.
6. Each new change goes through the same steps as a packet 033 change: arm, save, paint or miss, and one `PM-MEASURE` line. The runner applies the same checks to every kind.
7. A new connection of a browser context of B starts with no confirmed topic. So a page that B opens again waits for its new subscription before the next change.
8. The runner prints one summary line for each kind after the result path.
9. The packet 081 team board subscription of B uses the measured team board. Before, it used the team of the first reserved card. B can lose access to that team when the pair of item 1 changes, and the subscription then got an error.

### Inputs / outputs
- Inputs: the FIX-02 data, the sessions of A and B, the runner environment.
- Outputs: `e2e/test-results/<run id>/at130-result.json` with the new fields, and the summary lines.
- Error handling: the runner refuses the run before the browsers start in these cases:
  - no two readers open a common team board
  - no common team board shows To Do cards of the largest board
  - the team board has fewer than 200 cards to reserve.

## Acceptance criteria
- AC1: The Playwright spec has a team board phase and a two-board phase. The team board phase paints on the team board of B. The two-board phase paints on the project board page and the team board page of B, and a change paints at the later paint. The check "left" is true only when To Do shows other cards without the target.
- AC2: The plan of the runner and the plan of the spec have the new kinds. At 100 percent, they hold 100 team board changes and 100 two-board changes, with the modes in "Behaviour". The packet 033 entries keep their counts. The reconnect changes stay 5 percent of the whole sample.
- AC3: The result file reports each kind on its own in `live_interval.by_kind`. The whole sample holds every kind (AT-130.1). `live_interval.packet_033_kinds` holds the packet 033 kinds only. The runner prints one summary line for each kind.
- AC4: The sample checks of packet 033 apply to the new kinds:
  - the plan count
  - the one-to-one keys
  - the delayed-response paint before the acknowledgement (spec 033 AC5)
  - the reconnect window.
- AC5: The runner picks A, B and the team board as "Behaviour" items 1 to 3 state. It refuses a run without a common team board, or with fewer than 200 team board cards to reserve. The sealed cursor goes into the path as one encoded query value.
- AC6: The existing kinds, thresholds and output fields do not change. The packet 081 team board subscription of B uses the measured team board. The existing tests of the tool pass, with only the total of the plan raised from 200 to 400.
- AC7: `make measure-at130` runs once on the shared host. The test plan reports the numbers of each kind, the board sizes and the load average. It is evidence only.

## Security considerations
- Auth/authz impact: none. The tool uses the existing synthetic sessions of the run. A and B write and read only through the API, with its access checks (AC-18 for the team board).
- Input handling or injection risk: low. The team ID and the card IDs come from API answers of the run's own stack. The runner URL-encodes the sealed cursor.
- Secrets or credential handling: no change. No result row holds a token, cookie or CSRF value. The new environment values hold IDs only.
- Data exposure or privacy impact: none. The data is the synthetic FIX-02 profile on a throwaway stack.
- File system access impact: none. The result goes to the existing run folder.
- Network or external service impact: none. The run stays on the throwaway stack of the e2e harness.
- Dependency or supply-chain impact: none. No new dependency.
- Security notes for reviewers/testers: the tool is not part of `make test`, `make e2e-dev` or CI.

## Edge cases
- A delayed-response two-board change must paint on both pages before the acknowledgement of A. Else the sample is invalid.
- A reconnect two-board change counts only when A saved after both sockets closed and before the first new subscription.
- A team reorder never picks the first reserved card, so the check "top" is not true before the change.
- A setup lift that the API refuses counts as a failed attempt of the step. Three failed attempts fail the run.
- An empty To Do column during a load does not satisfy "left".

## Test guidance
- The test plan maps each AC to its tests and states the shared-host numbers.

## Follow-ups
- The quiet-host acceptance run of DEC-50.21 row 7 with this tool. A docs packet records the AT-130.1, AT-130.11 and AT-130.13 results.
- A diagnostic field with the paint of each page of a two-board change, so a late paint names its board.

## Open risks
- The two-board phase uses one setup write for each change. The setup changes the project board order, but the workload never reorders the largest board, so no measured check depends on it.
- The team board paint shares the screen code of the project board (packet 091). A slow team board read can make the delayed-response check fail. The run reports it as a problem, and the tool does not hide it. The second shared-host run had one such two-board change, 86.9 ms late.

## Decision log
- 2026-12-26: the two-board change is a team board move of a card that both boards show. A team change moves the card to the bottom of the other team board, past the first page of 50 cards. So the card does not appear on the page of B.
- 2026-12-26: page C is a second browser context of B, not a second page of the same context. Each context keeps its own socket route, so a reconnect change can drop both sockets.
- 2026-12-26: the first shared-host run picked A `fix02-user-0008` and B `fix02-user-0020`. Earlier runs used B `fix02-user-0013`, but 0008 and 0013 open no common team board. The packet 081 subscription of B to the team of the first reserved card then got an error. So that subscription now uses the measured team board.
- 2026-12-26: the first shared-host run had 50 two-board changes, with 5 reconnects. So 20 of 350 changes (5.7 percent) were reconnects. Each reconnect takes 3 to 5 seconds (client backoff), so the p95 fell on a reconnect. The two-board phase now has 100 changes with the packet 033 mix, and the reconnect share is 5 percent, as in packet 033.
- 2026-12-26: the new kinds join the whole sample of AT-130.1, as DEC-55.6 asks. `packet_033_kinds` keeps a series that compares with the earlier runs.
