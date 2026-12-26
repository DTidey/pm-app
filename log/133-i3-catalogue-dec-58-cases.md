# Packet 133: catalogue cases for DEC-58

## 2026-12-26: derivation and evidence

- Each new case comes from a DEC-58 bullet of 06, section 5.15, and the requirement that the bullet names. The new IDs follow the last ID of each parent.
- The evidence was read at `a999ba5`. The check script of test plan 133 reads each cited test at that commit.
- One case for each bulk action: packet 130 split the BK-02 rules that apply to both actions (AT-141.33 and AT-141.34, AT-141.37 and AT-141.38). DEC-58.1 and DEC-58.3 say "a bulk change", so each gives a team change case and a replacement case.
- AT-141.47: `test_bk02_last_of_hundred_hidden` compares three answers with one constant. They are the preview with the hidden task, the preview with a missing task ID and the write with the hidden task. It sends no write with a missing task ID. So the write comparison is a partial gap.
- AT-141.48: `test_bk02_replacement_hidden` loops over the hidden task and a missing task ID. For each, it sends the preview and the write, and asserts the full answer `422` with `not_found` at position 1. It removes X with no Y. DEC-58 does not name this test, so question F2 asks David to accept it.
- AT-141.49: `test_team_change_of_unchanged_task` checks `changed: false`, the task row and the revision. `api/src/pm/modules/tasks/bulk.py` writes activity entries only for the changed plans, but no test reads them for the unchanged task.
- AT-141.50: `test_replacement_notifies_new_assignee` checks the row of the task without X and the outbox event types. It reads the activity entries of the two changed tasks only.
- AT-144.13: `web/src/BoardPosition.test.tsx` "KX-07 usable position: an anchor that left the board gives the stored offset" uses a project board target only. The case is a plain gap, not "Gap. Partial:", because the test covers another board, not a part of this case. It takes the stored offset of 1234 px from AT-144.12, as the twin case.
- No preview case: item 1 of the approver items of packet 132 is open. Question F1 records it. Item 2 (the scope of the 01 section 6.3 sentence) gives no case of its own.
