# Packet 136: Increment 3 catalogue refresh

## 2026-12-27: evidence refresh

- The "Tests" tables of the PR drafts of packets 120, 121, 122, 123 and 135 name 117 cases. Packet 126 adds the AT-130 samples. Each test was read at `7fcc30c` against the setup, action and expected outcome of its case.
- The catalogue check script reads each cited test file at `7fcc30c` and finds each test name and title. A `grep` finds each cited parameter ID.
- Parametrised tests cite the parameter ID after the test, as the catalogue already does (`test_validation` (`blank`)). The check script matches a test name only inside the backticks, so a bracket inside the backticks hides the reference from it.
- AT-08.6 cites `test_only_author_edits` (`owner`). The test also runs with `admin`, who is not another Contributor.
- AT-84.9 to AT-84.11: the bound is `RT01_SECONDS`, 2 seconds. AT-84.12 already cites a test with this bound, and open item 10 makes AT-130 the time measure. So these cases count as proved, with "(bound 2 seconds)" in the cell.
- AT-84.8 and AT-84.13 name LIVE and WEB. The new tests prove the counts and the refetch through the API. The old gap notes asked for "a read after the reconnect" and for an R task, which the tests add. The screen shows the values of that read. Question G2 asks David to confirm.
- AT-84.14 is proved under DEC-55.7 (answer A of Q7). The cell names DEC-55.7.
- AT-104.4 and AT-104.7: main has no scheduled rank maintenance. The setup of AT-104.4 already names "hidden ranks that start a rank repair", so the repair test proves both cases.
- AT-107.17 stays "Gap. Partial:". The packet 122 test checks the rendered views and every storage write of both tabs. It reads no stored query data, and its `caches.open` check cannot fail. Question G1.
- AT-130.11 and AT-130.13: DEC-55.6 names the AT-130 tool, measured again with the new samples, as their evidence. The cells cite the Playwright test and its step. The runner fails a run when a planned change is missing (`test_packet_126_missing_two_board_change_fails`). The shared-host run of packet 126 has no verdict. The quiet-host run of the acceptance run gives the result.
- AT-60.8 stays a gap. Packet 114 proves it (`test_job_entries_removal_to_empty`), and the acceptance run record cites that test. Packet 114 is not one of the packets of this round, so open item 31 names it as a follow-up.
- AT-145.8 cites the packet 135 test. Round 2 records the confirmation of the "can write" reading (see below).

## 2026-12-27: DEC-59.3 preview cases

- DEC-58.1 gives one write case for each bulk action (AT-141.47, AT-141.48). DEC-59.3 extends the rule to the preview, so AT-141.51 and AT-141.52 are the preview twins.
- AT-141.51: `test_bk02_last_of_hundred_hidden` asserts that the preview with the hidden task and the preview with a missing task ID each get `422` with the same `rejected((99, "not_found"))` body. So both previews get the same answer.
- AT-141.52: `test_bk02_replacement_hidden` loops over the hidden task and a missing task ID. Each preview gets `422` with the same body. It removes X with no Y, so the case states that action.
- AT-141.47 now cites the packet 135 test, which compares the two writes on status, headers and body. The F1 note at open item 38 replaces the "waits for item 1" sentence of packet 133 with the closing note.

## 2026-12-27: test plan

- The job brief says "test plan (not for a docs-only packet)". `validate_pr.py` counts the log file as code, so it requires the test plan of the linked spec. Packet 133 has a test plan for the same reason. This packet adds one.

## 2026-12-27: round 2, the "can write" reading of AT-145.8

- The review of `ccabd87` states that David Tidey confirmed the "can write" reading of DEC-52.11 on 2026-12-27. Packet 135 asked the question.
- The round 1 brief asked this packet to repeat the question for the approver. The round 2 instruction is the source of the confirmation.
- AT-145.8 records the confirmation next to its evidence. Open item 14 is closed by it.
- The approver questions G2 and G3 of round 1 are now G1 and G2.

## 2026-12-27: round 3, section 13 and the AT-141.48 commit

- Every section 13 item that names a case was compared with the current case rows.
- Items 4, 7, 14, 22, 26, 27, 38, 39 and 40 stated the evidence before packet 136 in the present tense. Each now names the earlier state, and the packet 136 evidence where it changed.
- The other items make no statement about evidence that the case rows contradict.
- AT-141.48: the F2 note changes its cell, so the cell cites main at `7fcc30c`. The check script of test plan 136 reads its test at `7fcc30c`.
