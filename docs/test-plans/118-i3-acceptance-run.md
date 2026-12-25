# Test Plan: i3-acceptance-run

Path: `docs/test-plans/118-i3-acceptance-run.md`

## What changed
- `docs/reviews/increment-3-catalogue-run.md` (new): the state of each of the 548 catalogue cases on `c702e18`.
- `docs/reviews/increment-3-acceptance.md` (new): the gate status, the deliverables, the parents and the measurements. Also the gaps by proposed closing packet and the items for the approver.
- `docs/reviews/increment-3-manual-sessions.md` (new): the session script of the 5 manual cases.
- New spec, this test plan, the PR draft, a changelog fragment and `log/118-i3-acceptance-run.md`.
- No change to code, tests, the catalogue, `docs/requirements/`, `docs/ARCHITECTURE.md`, `docs/adr/`, other specs or `.github/`.

## Acceptance tests (06)
This packet runs the Increment 3 acceptance tests through their atomic child cases (TEST-01). It changes no test. The run record maps each case to its parent:
- 06 parents: AT-04, AT-06, AT-08, AT-09, AT-10, AT-11, AT-29, AT-31, AT-54 to AT-62, AT-64, AT-95, AT-97, AT-99, AT-122, AT-123, AT-130 and AT-139.
- 03 parents: AT-15, AT-16, AT-18, AT-38, AT-41, AT-70 to AT-73, AT-75, AT-78 to AT-84, AT-86, AT-87, AT-92, AT-100, AT-101 and AT-104 to AT-107.

## Runs on the acceptance commit
| Run | Command | Log |
|---|---|---|
| pytest, Vitest, web build and the no-eval check | `UV_NO_SYNC=1 PYTHONPATH=api/src make test`, with `PYTEST_ADDOPTS` for a JUnit report and a base folder in `/dev/shm/p118` | `/dev/shm/p118/make-test-1.log`, `/dev/shm/p118/pytest-junit.xml` |
| Playwright smoke test | `flock /dev/shm/pm-e2e.lock make e2e-dev` | `/dev/shm/p118/e2e-1.log` |
| Test inventories | `pytest --collect-only`, `vitest list --json`, `playwright test --list` | `/dev/shm/p118/pytest-ids.txt`, `vitest-list.json`, `pw-list.txt` |
| `CI` run 51808712030 and `E2E` run 51808712067 | A read-only GET of the public GitHub REST API records of the two runs | The run record, section 2 |

The logs in `/dev/shm/p118` are scratch files of the job. They are not kept. The run record gives the counts.

## Acceptance criteria coverage
| AC | Check |
|---|---|
| AC1 | The run record, section 2, names `c702e18` and each run with its counts. It gives the `CI` and `E2E` run IDs with the result that the job read |
| AC2 | The evidence script: 548 case rows, one state of five in each row, no duplicate. The totals of the run record, section 4, equal the script counts. The per-parent and per-section counts add up to 548 |
| AC3 | The evidence script: each pytest, Vitest and Playwright citation exists in the inventories of `c702e18`. Each cited pytest test has a pass result in the JUnit report. Each cited Playwright test has a pass mark in the e2e log. The diff `db2de8c..c702e18` of the test folders lists the changed tests, and the run record explains each cited one |
| AC4 | `git diff c702e18 -- docs/acceptance/increment-3-catalogue.md` is empty |
| AC5, AC6 | Review checklist: section 3 gives the gate status. Section 4 has one row for each deliverable of the 06 Increment 3 row. Section 5 has one row for each of the 51 parents. Section 6 gives the AT-130, FIX-02 and CF-10 numbers of packets 112 and 114. Section 7 puts each gap in one group. Section 8 has Q1 to Q7 with facts, options and a recommendation, and the other open items |
| AC7 | Session checklist: one session for each of AT-31.10, AT-31.11, AT-31.12, AT-31.13 and AT-31.17. Each step has an action, an expected outcome and empty Result and notes fields. The session fields are date, commit, browser, device and screen reader |
| AC8 | `git diff --stat c702e18` lists only the packet files. The style check of the added Markdown lines looks for long sentences, semicolons, contractions, modals of possibility and Latin abbreviations. The make targets and `validate_pr.py` pass |

## Scripts
The scripts are scratch files of the job in `/dev/shm/p118/tools`. They are not kept. The run record, section 2, gives the method to repeat the checks of AC2 and AC3.

- `parse.py <repository>`: parses each case row of the catalogue and checks each citation against the inventories.
- `render.py <repository> <e2e log> ok`: gives each case its state from the JUnit report and the e2e log. It writes the count tables and the tables of the run record, section 9.

## Adversarial cases
1. A cited title that a later packet renamed is not in the inventory. The parse script reports it. On `c702e18` it reports none of the 447 test citations.
2. A parametrised pytest test: the script requires every parameter set of the test to pass, not only one.
3. A gap that a later packet closed: the diff `db2de8c..c702e18` shows the new tests of packets 114 and 116. `test_job_entries_removal_to_empty` closes AT-60.8. The record gives "(updated)" and the packet.
4. A Playwright test that passes only after a retry: the script keeps the worst result of the test, so a retried failure gives Fail.
5. A case with a partial automated check and a manual session (AT-31.10 to AT-31.13, AT-31.17): the record keeps Manual pending, not Pass.

## Edge cases
- A Playwright case needs the `E2E` run on the commit (DEC-47.11). The run record gives the result that the job read, or says that it did not read it.
- A part that catalogue section 10 places in a later increment has no case. The review record lists it and does not count it.

## Commands
```bash
UV_NO_SYNC=1 PYTHONPATH=api/src make lint
UV_NO_SYNC=1 PYTHONPATH=api/src make test
UV_NO_SYNC=1 PYTHONPATH=api/src make security
UV_NO_SYNC=1 PYTHONPATH=api/src make changelog-check
UV_NO_SYNC=1 PYTHONPATH=api/src flock /dev/shm/pm-e2e.lock make e2e-dev
git diff c702e18 -- docs/acceptance/increment-3-catalogue.md
```

The evidence check of AC2 and AC3 has no kept command. Follow the method of the run record, section 2.
