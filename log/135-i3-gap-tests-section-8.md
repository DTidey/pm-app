# Packet 135: Increment 3 Gap tests, section 8 cases

## 2026-12-26: test layout
- The AT-141 API cases go in a new file, `api/tests/test_i3_gap_section8_bulk.py`. AT-140.2 and the AT-142 cases go in `api/tests/test_i3_gap_section8_api.py`. Packet 120 used the same form (`test_i3_gap_bulk_api.py`).
- No existing test proves one of the 24 cases in full on `2033b11`. A search for `AT-14[0-5]` in `api/tests`, `web/src` and `e2e/tests` found no test.
- The web cases are new tests in the files that hold their fixtures. No existing assertion changes.

## 2026-12-26: AT-145.8, the fields that the creator can write
- The field list (`GET /api/v1/fields`) carries no write flag. The server takes a create value only for an active task field of the organisation or of the task's own project. `_available` in `api/src/pm/modules/fields/task_values.py` holds this rule. AC-25 rules 16 and 17 refuse every other key.
- So the field list of the test holds three fields that the creator can read and cannot write:
  - a retired organisation field
  - a retired project field
  - a field of another project.
- "More fields" shows none of them.

## 2026-12-26: AT-141.47, the full answer
- The test compares status, headers and body bytes of the two writes. Only the `date` header can differ by time, so the test leaves it out.
- The existing test `test_bk02_last_of_hundred_hidden` stays unchanged. It compares the write with a preview.

## 2026-12-26: setup choices
- AT-141.7 uses Board pack, set to Cancelled. AT-141.9 and AT-141.10 use Research pipeline, which `contributor` reads through the Platform grant, set to Completed or Cancelled. Each test checks that the project is not archived.
- AT-142.4 uses Finance review and Private budget, the two Planned projects of the access fixture.
- AT-142.9 moves the tasks with the move route as the administrator. The setup is the setup of AT-142.1, copied from `test_bulk_api.py`.
- AT-140.2 removes `contributor` with the assignee removal route. The removal answers 200 with the task.
