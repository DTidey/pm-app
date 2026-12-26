# Packet 131: DEC-57, Increment 2 acceptance

## 2026-12-26: numbering, sources and placement

- DEC-57 is the next free number. No "DEC-57 is reserved" line exists in the requirement documents. Section 5.36 follows section 5.35 (DEC-56).
- Commit check: `git merge-base --is-ancestor a0fbc40 9a86c0d` exits 0. `git log --oneline a0fbc40..9a86c0d` lists the merges of packets 120, 121, 122, 123, 124 and 125.
- `git diff --name-only a0fbc40 9a86c0d`, without `docs/`, `log/` and `.ai/`, lists only test files: `api/tests/`, `e2e/tests/`, `tests/`, `web/scripts/eslint-config.test.mjs` and `web/src/*.test.tsx`. So no screen or control of M4 or M7 changes. Nothing to stop on.
- The set-up of the screen reader rerun (packet 128) asks for `9a86c0d` or later. The session ran on `a0fbc40`. The records state this fact and the check above. The PR draft lists it for the approver.
- Counts: a script counted the state column of section 9 of the run record. It gives 428 Pass, 2 Manual pending, 1 Gap, 4 Deferred and 7 Out of Increment 2, as section 11.5 states. With DEC-57.1 and DEC-57.2: 430 Pass, 0 Manual pending, 0 Gap, 5 Deferred of 435. AT-136 has three Deferred children after DEC-57 (AT-136.8, AT-136.11, AT-136.29), so its status is Pass by the rules of section 2.2. AT-31 is Pass. So 45 of 45 parent tests are Pass.
- The run record keeps the state column of the run on `9a86c0d`. The answer lines give the states after DEC-57. A change of the state column also needs changes in sections 4.1, 4.2 and 6.4 of the run record. The brief does not list them.
- The brief names two deferrals for the acceptance. Three earlier deferrals (AT-108.33, AT-136.8 and AT-136.29) are also open. DEC-57.5 keeps the brief words "the deferrals of the close-out". The "Facts checked" list and section 12 name all five, so no record suggests that only two deferrals exist.
- 06: the acceptance note goes after the DEC-37.16 note in section 2.1, because that note states the condition for the demo slice. The Increment 2 row of section 2.3 does not change.
- Section 5.35: the confirmation notes go at the end of the two derived-content bullets, which hold the readings. The table rows of DEC-56.2 and DEC-56.4 do not change.
- Packet 033 record, section 8: the first version copied the M4, M7 and M8 results. `make test` then failed in `tests/test_live_measurement_record.py::test_manual_items_not_run`. That packet 033 test requires the sentence "No item is marked as run." and empty result fields. A change of that test is outside the approved scope exception (range strings only). So section 8 stays as on main, and the PR draft lists the copy for the approver.
- Tests: the two doc tests pin the DEC-56 ranges. Only the range strings change, as the brief allows. Their comments still name packet 124.

## 2026-12-26: review round 2, STE and nits

- STE rule GR-7: the added lines in section 5.36 and the PR draft used "He" and "his". They now use "David Tidey" or a neutral wording. No added line holds "he", "his", "him", "she" or "her".
- Nit 1: section 1 of the run record states that the state column and the counts give the run on `9a86c0d`. The answer lines give the current state.
- Nit 2: the PR draft states the age of the M7 evidence as facts. The M1 and M2 repeats ran on `8eb6ac7`, before packet 105. `a0fbc40` holds the merge of PR #170. The M7 result does not change.
- Nit 3: one full `make test` run passes: pytest 5454 passed, Vitest 1571 passed, the build and the no-eval check pass.
- `diff --check` reports the two-space hard line breaks of the spec and test plan headers. The spec template uses them, so they stay.
