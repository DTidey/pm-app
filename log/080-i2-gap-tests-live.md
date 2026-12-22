# Packet 080: Increment 2 Gap tests, part B

## 2026-12-21: scope and split
- DEC-50.21 row 2, part B: 52 cases. Part A (packet 078) runs as its own packet.
- The work has five groups. Each group writes new test files only, so no existing assertion changes:
  - server closure, deadlines and purge control
  - server hand-off and AT-100.2
  - web live views and two tabs
  - web pending feedback
  - browser account switch.
- Hermes removed three AT-102 tests from the closure file. The hand-off file covers the same cases with the commit clock.

## 2026-12-21: the closure clock
- The run record asks for a clock that starts at the commit (section 6, round 3).
- The hand-off file records the time in the SQLAlchemy `commit` event of the removal connection, just before COMMIT goes out. So the measured time is at least the real time.
- The AT-88 tests start the clock before the request. This is earlier than the commit, so the bound is stricter than the case asks for.

## 2026-12-21: pending indicator on the board
- KX-07 (C, DEC-03) asks for a pending state on every write action. The board disables its controls during a held write. It shows no busy marker, progress element or status text (`web/src/Board.tsx`, `web/src/BoardColumn.tsx`, `web/src/ReorderControls.tsx`).
- The run record says that the disabled controls alone do not prove the case. So the indicator tests are expected failures.
- The M5 session of David (DEC-50.8) passed AT-136.1 on the demo stack. The approver decides whether the disabled controls are the pending state of KX-07.

## 2026-12-21: AT-136.11
- UX-01 (P) gives a 100 ms target for the pending feedback of a drag, Move to, a reorder and a task-detail Save.
- Three of the four actions show no pending feedback, so nothing can be timed. A measurement of the task-detail Save alone proves a part, and DEC-50.7 does not select option C.
- The packet adds no test. The PR draft lists the case as a deferral candidate.

## 2026-12-21: web test limits
- The web tests use the live client of the app on a fake socket. One in-memory store answers every request, and the writes of A go through the same routes.
- The two tabs of AT-108.12 are two module copies in one jsdom window. They share the storage and the session channel.
- The application opens no IndexedDB database. AT-108.34 checks that no database exists after the purge.

## 2026-12-22: review round 2
- The Claude review of `9fa50f8` found three tests that proved less than their case. Round 2 adds a new commit and does not amend.
- AT-107.2: the test seeded nothing in browser storage, so its storage checks were not able to fail.
  - The app writes only the column choice there, with IDs only. So no stored R entry exists to purge.
  - The stored query data of the app are in memory: the board answers, the task page answer and the filter options. Tab one now loads the people list of R, so the purge of the options is checked too.
  - The test now records every storage write and cache opening of the run. The title says this, not "the storage".
- AT-107.3: the drop went to the tab wrapper after the columns were gone, so no move was possible.
  - The reloads now answer with the board again. A drop of the old drag on the real In Progress column sends no move. A new drag sends the move.
  - A temporary mutation that kept the board answer at the purge made the old drop send a move, so the test can fail.
  - A mutation of the lost-drag effect in `boardDrag.ts` did not fail the test. The purge unmounts the columns, and the drag state goes with them. This is the real mechanism of the cancel.
- AT-102.4: the test plan described an Intranet control that the test did not have. The test now has it, and the plan line is true.
- Generalising check: two forks read the other new files. They added positive controls for each negative assertion. The test plan lists them.
- AT-66.2: the idle clock writes at most once every 30 seconds, so a fresh session shows no change in any case. The test now sets the clock 10 minutes back first.

## 2026-12-21: AT-108.22 reading
- The test reads the case in two parts. No content of the Cache Storage entry of A shows in a frame of a background tab. The entry is gone before the tab shows B. Both parts pass.
- Packet 071 already records the stricter reading (no entry at the first frame) as an expected failure. Packet 073 changes it. This packet does not repeat it.
