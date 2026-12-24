# AT-101 validation on the live team board

**Spec file:** `docs/specs/095-at101-validation.md`  
**Spec slug:** at101-validation  
**Status:** Done  
**Owner:** Hermes (for David Tidey)  
**Date:** 2026-12-23

## Problem statement
- AT-101 (C) in `docs/requirements/03-access-control.md` has no test that runs it as written.
- DEC-45, build-plan condition 3, sets a later validation packet for AT-101 with its project-link case. It is the gate of R-002 and N-005.
- Spec 065, build plan row I3-22, names this packet: "AT-101 as written, with its project-link case and the N-005 reconnect case". It depends on I3-05, the live team board (packet 081).
- Packet 081 tests the parts of the departure one at a time. No test runs the five watchers of AT-101 together, and no test runs the N-005 reconnect case on a team board.
- Goal: automated tests that check every expected result of AT-101 and the N-005 reconnect case. A case that fails on `main` gets the smallest fix in the live path.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| AT-101 | C | docs/requirements/03-access-control.md | The whole test, project-link case (DEC-45, condition 3) |
| AC-27 rule 12 | C | docs/requirements/03-access-control.md | The departure goes to each watcher who reads the task in its old scope |
| DEC-29.1 | C | docs/requirements/07-decision-register.md | No replay after a reconnect. The client refetches its open views |
| R-002 | C (DEC-37.12, DEC-45.15) | docs/requirements/07-decision-register.md | The replacement gate: AT-101 with its project-link case |
| N-005 | C (DEC-37.12, DEC-45.15) | docs/requirements/07-decision-register.md | The replacement gate: the AT-101 reconnect case |

The packet changes no requirement, no decision, no API and no migration. It fixes one defect of the web client in the live path (AC9).

## Scope
In scope:
- `api/tests/test_live_at101.py`: the server cases of AT-101 and the N-005 reconnect case, with the pytest live harness (a real Uvicorn server and WebSocket clients).
- `e2e/tests/at101-left-board.spec.ts`: the browser case of AT-101, with Playwright on the throwaway e2e stack.
- `e2e/playwright.config.ts`: the project `at101` for the new browser test.
- `web/src/useBoard.ts`, `web/src/TeamBoardLive.test.tsx` and `web/src/BoardLive.test.tsx`: the fix of the defect that the browser case found (AC9), and its Vitest cases.
- The packet files: this spec, the test plan, the PR draft, the changelog fragment and the log file.

Out of scope / non-goals:
- A migration, a dependency, a requirement, a register entry or a change of spec 065.
- The other AT cases, for example AT-86, AT-100 and AT-107. Packet 081 tests them.
- The team-change case of the spec 025 plan. `test_live_team_board.py::test_at86_team_change_departure` already covers it as additional coverage (DEC-45, condition 3).

## Assumptions
- The fixture of `pm.operator.access_fixture` gives the scenario:
  - Project A is Private budget, restricted to the owner.
  - The destination is Finance review. The owner and the contributor do not read it.
  - The admin reads both, so the admin makes the move.
- In the pytest cases, watchers 2 to 4 are new Contributor members of Platform with a person grant to Private budget. Watcher 5 is a new Contributor member of Platform with no grant.
- In the browser case, the e2e stack has the four synthetic users only. So watchers 1 to 4 are four tabs of the owner, and watcher 5 is the contributor.
- The server does not know what a client loaded. Watchers 1 to 3 differ only in their REST reads. So the browser case checks the load, filter and page states of the client.
- "Watcher 4 loaded T and then reconnected" has two readings. The tests run both:
  - Watcher 4 is connected during the move, receives the departure, and then reconnects.
  - A tab of the watcher is disconnected during the move and reconnects after it (the N-005 case).

## Proposed behavior / API
- The tests check the behaviour of `main`:
  - `record_link()` in `api/src/pm/modules/tasks/link.py` writes `task.left_board` for the project board and the team board.
  - `_board_check()` in `api/src/pm/live/fanout.py` sends it to each subscriber who reads the task in its old scope and not on the board now.
- If a case fails on `main`, the fix is the smallest change in the live path. A fix larger than about 100 lines, or one that needs an API contract change, stops the packet with a report.
- Defect found by the browser case (watcher 3):
  - `liveColumns()` in `web/src/useBoard.ts` reloads only the column that shows the departed card.
  - When the card is on a page that the board did not load, no column reloads. The column total keeps counting T.
  - On `main`, the To Do heading of watcher 3 stayed at 74 after the departure. The expected value was 73.
- Fix: when no loaded column shows the departed card, the client reloads each column that has a next page. Only such a column can hold the card. The reload is the existing background column reload, so it sends no activity marker.

## Acceptance criteria
- AC1: An automated test runs AT-101 as written, project-link case. Watchers 1 to 4 read T. Watcher 1 loaded T. Watcher 2 has a filter that excludes T. Watcher 3 did not load the page of T. Watcher 4 loaded T. Watcher 5 is on the same team board and cannot read A. T moves to a project that none of them reads. Watchers 1 to 4 each receive `task.left_board` for T on the team board.
- AC2: Watcher 4 then reconnects. It receives no replay of the departure and no frame that names T. Its new subscription is live. Its refetch omits T.
- AC3: The refetch of each of watchers 1 to 4 omits T in its own view. The views are the full board, the filtered board and the next page of watcher 3. The task read answers as for a missing task.
- AC4: Watcher 5 receives no frame that names T. Its connection is live during the move.
- AC5: No frame names the destination project or carries a field value, for example a title.
- AC6: The N-005 reconnect case: two tabs of one watcher have the same team board topic and different loaded cards. One tab is disconnected during the move. Both tabs reconnect, receive no replay, and their refetches omit T.
- AC7: The browser case runs AT-101 in Playwright on the e2e stack, with the load, filter, page and reconnect states of the web client.
- AC8: The test names name AT-101. Every case passes on `main`, or the PR draft lists the defect and its fix under "Items for the approver".
- AC9: A `task.left_board` frame for a card on a page that the board did not load reloads each column with a next page. The column total then omits the card.

## Reload cost of a filtered team board (packet 107)
The fix of AC9 reloads columns that possibly do not hold the departed card. The client cannot tell a card behind a filter from a card on an unloaded page. The numbers come from `log/095-at101-validation.md`. Nobody ran AT-101 again for this note.
- One departure is one `task.left_board` frame for each tab. All four tabs of the owner received exactly one.
- Tab 2 (filtered): before the move, it loaded every filtered page. No column had a next page, so the departure reloaded no column. The cost was zero reads.
- Tab 3 (unfiltered, page of T not loaded): the To Do total went from 74 to 73. The server page size is 50. So the To Do reload read the 50 loaded cards again, in the existing background column read.
- Worst case for a filtered team board: the board has four columns. A filtered board with a next page in each column reloads all four columns for one departure. Each read covers the loaded cards of its column.
- A filter that excludes T gives the same reads as an unloaded page. The reads go through the REST API, which applies POL-01.

## Security considerations
- No meaningful security impact. The packet adds tests and one client reload. It changes no API, no access rule and no migration.
- The fix sends more background column reads through the REST API, which applies POL-01. A stale total no longer counts a task that the watcher cannot read now.
- The tests check a disclosure rule (AC-27 rule 12, AT-101). A watcher who cannot read the task gets no frame that names it. No frame names the destination.
- The browser test passes every live frame through the test unchanged. It reads the frames in the test process only, on the throwaway stack.

## Edge cases
- The move through the general update with `project_id` runs the same link change as the link endpoint. The pytest case runs both write paths.
- A second move between two projects that the watchers do not read sends them nothing.
- The admin reads T in both scopes. It keeps the card and gets the column reload, not the departure.
- No later Playwright project depends on an absolute card count of the Platform team board or of Intranet refresh, so the filler tasks stay.
- T is past the first To Do page without a filter. So the browser case loads every filtered page of watcher 2 before it checks that T is absent.
- A departure that arrives during a drag waits until the drop. The drop then reloads each column with a next page.
- When no column has a next page, every card is loaded. The departure of a card that no column shows then reloads no column.
- The project board uses the same `liveColumns()` code, so the fix also applies to the project board.

## Test guidance
- AC1 -> `test_live_at101.py::test_at101_project_link_case[link]` and `[patch]`. `at101-left-board.spec.ts` "AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it".
- AC2 -> `test_at101_project_link_case`. The browser step "watcher 4 reconnects: no replay, and its refetch omits T".
- AC3 -> `test_at101_project_link_case` (`_refetches_omit`). The browser steps of watchers 1 to 4.
- AC4 -> `test_at101_project_link_case`, `test_at101_second_move_sends_nothing`. The browser step of watcher 5.
- AC5 -> `test_at101_project_link_case`. The browser step of watcher 5 checks the frames of every tab.
- AC6 -> `test_live_at101.py::test_at101_n005_reconnect_two_tabs`.
- AC7 -> `e2e/tests/at101-left-board.spec.ts`, project `at101`, in `make e2e-dev`.
- AC8 -> the test names. The PR draft, "Items for the approver".
- AC9 -> `web/src/TeamBoardLive.test.tsx`: "AT-101: task.left_board of an unloaded card reloads the column with a next page", the held case after a drag and the case without a next page. `web/src/BoardLive.test.tsx`: the project board case. The browser step of watcher 3.

## Decision log
- 2026-12-23: watchers 2 to 4 of the pytest cases are distinct users. So the test checks AT-101 for four readers, not four tabs of one reader. The browser case uses four tabs of the owner, because the e2e stack has four synthetic users only.
- 2026-12-23: the stale total of watcher 3 is a defect of the client, not of the server. The server sends the departure, as AT-101 says. The client did no refetch, against DEC-29.1. The fix reloads only the columns that can hold the card.
- 2026-12-23: every check that a view omits T has a positive control. The same view, or the same view without the filter, holds T before the move.
- 2026-12-23: the N-005 case is a separate test. It follows the N-005 finding text: "Test two tabs with identical topics and different loaded cards."
