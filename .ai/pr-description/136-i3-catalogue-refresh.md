## Summary

Spec: `docs/specs/136-i3-catalogue-refresh.md`

This packet refreshes the evidence of `docs/acceptance/increment-3-catalogue.md` with the gap test packets 120, 121, 122, 123, 126 and 135. It adds the two DEC-59.3 preview cases of AT-141 and records the answer to question F2 of spec 133. It changes no code, test or requirement. Hermes started the packet on 2026-12-27 under the scheduling rule of David.

| Packet | Cases now with a test on main | Cases that keep a partial gap |
|---|---|---|
| 120 | 37 | 0 |
| 121 | 21 | 0 |
| 122 | 24 | 1 (AT-107.17) |
| 123 | 10 | 0 |
| 126 | 2 (AT-130.11, AT-130.13) | 0 |
| 135 | 24 | 0 |
| **Total** | **118** | **1** |

| Count | Before (`7fcc30c`) | After |
|---|---|---|
| Parents | 57 | 57 |
| Child cases | 669 | 671 |
| Basis C | 633 | 635 |
| Basis P | 36 | 36 |
| A test on main | 544 | 664 |
| Manual | 5 | 5 |
| Gaps | 120 | 2 (AT-60.8, AT-107.17) |

New cases (DEC-59.3, both C, Not run):

| Case | Action | Evidence |
|---|---|---|
| AT-141.51 | Preview of the bulk team change, with a hidden task and with a missing task ID | `api/tests/test_bulk_api.py::test_bk02_last_of_hundred_hidden` |
| AT-141.52 | Preview of the bulk assignee replacement that removes X, with a hidden task and with a missing task ID | `api/tests/test_bulk_api.py::test_bk02_replacement_hidden` |

Security review disposition: no meaningful security impact. The packet changes no code. AT-141.51 and AT-141.52 restate the C non-disclosure rule of DEC-58.1 and DEC-59.3. No case widens access.

Acceptance criteria:

- [x] AC1: each case of the gap test packets 120, 121, 122, 123, 126 and 135 cites its test on main at `7fcc30c`. The test must exist and assert the full expected outcome. Otherwise the case keeps "Gap. Partial:" with the new test. No setup, action, expected outcome, basis, source or state of an existing case changes.
- [x] AC2: section 8 holds AT-141.51 and AT-141.52, one DEC-59.3 preview case for each bulk action. Each case has the eight fields of section 2.3 and the state Not run. Each evidence cell names a test on main that asserts the outcome, or says "Gap" or "Gap. Partial:".
- [x] AC3: AT-141.48 records that David Tidey accepted `test_bk02_replacement_hidden` as its evidence on 2026-12-26 (spec 133, F2, answer A). Open item 38 closes F1 and F2.
- [x] AC4: AT-145.8 cites the packet 135 test and records the confirmation of David Tidey of the meaning of "can write" in DEC-52.11 (2026-12-27). Open item 14 is closed by this confirmation.
- [x] AC5: section 9 gives 57 parents and 671 child cases. They are 635 C and 36 P, with 664 tests on main, 5 manual and 2 gaps. Section 11 lists exactly the 2 gaps. Section 13 notes the answered open items.
- [x] AC6: the packet changes no file under `docs/requirements/`, `docs/reviews/`, `docs/adr/`, `api/`, `web/`, `e2e/`, `tests/` or `.github/`.

## Changes

- `docs/acceptance/increment-3-catalogue.md`:
  - 120 evidence cells change, all at `7fcc30c`: the 119 refreshed cases and the F2 note of AT-141.48.
  - 118 cases change from a gap to a test on main. AT-107.17 keeps "Gap. Partial:" with the new test.
  - Section 8: AT-141.51 and AT-141.52. AT-141.48 records the F2 answer. AT-145.8 records the confirmation of David Tidey of the "can write" reading (2026-12-27).
  - Header revision row, section 2.4 and the section 8 introduction: packet 136 and `7fcc30c`.
  - Section 9: the AT-141 row, the totals and a packet 136 note with the refreshed cases by packet.
  - Section 11: 118 rows removed. The AT-107.17 row names what is still missing.
  - Section 13: notes at open items 4, 7, 8, 22, 26, 27, 31, 38, 39 and 40. Each note states the evidence before and after packet 136. Open item 14 is closed by the confirmation of David Tidey of 2026-12-27.
- New: `docs/specs/136-i3-catalogue-refresh.md`, `docs/test-plans/136-i3-catalogue-refresh.md`, this PR draft, `docs/changelog/unreleased/136-i3-catalogue-refresh.md` and `log/136-i3-catalogue-refresh.md`.

## Tests

No test changes. The packet has a test plan because `validate_pr.py` counts `log/*.md` as code. The validator then requires the test plan of the linked spec, as for packet 133. The test plan holds the catalogue check script, adapted from test plan 133, and a row comparison script.

- The check script reads each cited test at its commit. The packet 136 cells use `7fcc30c`.
- The row comparison proves that only evidence cells change.
- Each cited test was read against its case. The log gives the reading of each case that needed a judgement.

## Items for the approver

Questions for David (spec, "Questions for David"):

- G1. AT-107.17, the stored query data. The packet 122 test checks the rendered views and every storage write of both tabs. It reads no stored query data directly, and its `caches.open` check cannot fail. Options: A. a later test packet reads the stored query data. B. accept the present evidence. Recommendation: A.
- G2. AT-84.8 and AT-84.13 name LIVE and WEB. The packet 122 tests prove the counts and the refetch through the API, and the catalogue cites them as full evidence. Options: A. accept the API read as the outcome. B. a later test packet adds a screen check, and the cases become partial gaps. Recommendation: A, because the screen shows the values of that read.

Readings to confirm:

- AT-84.9 to AT-84.11 use the 2-second bound of `RT01_SECONDS`, as AT-84.12 does (open item 10).
- AT-84.14 follows DEC-55.7: the column invalidation and the refetch are the board outcome.
- AT-104.4 and AT-104.7: the rank repair by a hidden write stands in for the rank maintenance. Main has no scheduled maintenance.
- AT-130.11 and AT-130.13 cite the AT-130 tool, as DEC-55.6 states. The shared-host run of packet 126 has no verdict. The quiet-host run of the acceptance run gives the result.
- AT-71.6 and AT-71.8 get `404`, and AT-71.10 gets `401`. Packet 120 asks whether these answers are a denial in the sense of AC-24. The catalogue cites the tests as the evidence of "The request is denied".

## Not in this PR (Follow-ups)

- AT-60.8: a later catalogue packet can cite `api/tests/test_field_change_activity.py::test_job_entries_removal_to_empty` (packet 114). It is outside the packets of this round.
- AT-107.17: a test that reads the stored query data, if David chooses option A of G1.
- The answers to G1 and G2 and to the approver items of packets 120 to 123, 126 and 135.
- The Increment 3 acceptance run with the refreshed evidence and the two new cases.

## Checks

All checks ran with `UV_NO_SYNC=1` and `PYTHONPATH=api/src`. Host load average at the start of `make test`: 0.94.

- Catalogue check script of test plan 136: `parents 57, cases 671`, basis C 635 and P 36, 664 tests on main, 5 manual and 2 gaps, `problems: 0`.
- The same script with every commit at `7fcc30c`: 0 problems. With the packet 136 cells at `a999ba5`: 24 problems, the 24 tests of packet 135.
- Row comparison of test plan 136: 120 changed evidence cells, the added cases AT-141.51 and AT-141.52, no other cell changed.
- `grep` of each cited parameter ID in its test file at `7fcc30c`: every ID found.
- `make lint`: ruff, ruff format, mypy, import-linter, tsc and ESLint pass. The first run asked ruff format to reformat the Python blocks of the test plan. The committed test plan holds the formatted blocks.
- `make test`: pytest 5474 passed in 24 minutes 28 seconds. Vitest 1575 passed in 80 files. The web build and the no-eval check pass.
- `make changelog-check`: 72 fragment files and the Unreleased section pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
- `make security` and `make e2e-dev` did not run. The packet changes documents only.

Round 2 (review of `ccabd87`). The round 2 commit records the "can write" confirmation and closes open item 14. These checks ran again:

- Catalogue check script of test plan 136: the same counts, `problems: 0`. Row comparison: the same result, no problem.
- `make lint`: pass.
- `make test`: pytest 5474 passed in 24 minutes 19 seconds. Vitest 1575 passed in 80 files. The web build and the no-eval check pass. Host load average at the start: 0.86.
- `make changelog-check`: 72 fragment files and the Unreleased section pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."

Round 3 (review of `347b3d8`). The round 3 commit aligns open items 4, 7, 14, 22, 26, 27, 38, 39 and 40 with the case rows. It moves the AT-141.48 cell to `7fcc30c` and splits long sentences. These checks ran again:

- Catalogue check script of test plan 136, with AT-141.48 in the packet 136 set: the same counts, `problems: 0`.
- Row comparison: 120 changed evidence cells, the added cases AT-141.51 and AT-141.52, no problem.
- `make lint`: pass.
- `make test`: pytest 5474 passed in 24 minutes 23 seconds. Vitest 1575 passed in 80 files. The web build and the no-eval check pass. Host load average at the start: 1.29.
- `make changelog-check`: 72 fragment files and the Unreleased section pass.
- `.github/scripts/validate_pr.py` with a fake event (base `origin/main`, head `HEAD`): "PR validation passed."
