## Summary

- Spec: `docs/specs/112-fix-data-measurement.md`
- Test plan: `docs/test-plans/112-fix-data-measurement.md`
- PR draft: `.ai/pr-description/112-fix-data-measurement.md`
- Build plan row I3-20 of spec 065 (David, PM-323 A): the Increment 3 fixture data and one recorded measurement. Measure and report only.
- FIX-01: an Increment 3 small fixture on top of the access and demo fixtures. It holds:
  - custom fields of all nine types with values, with a retired and a restored field
  - comments, operational tasks on the team boards and differing board orders
  - the 21 people of N-021.
- FIX-02: the generator writes custom field data with dense and skewed values:
  - 50 organisation task fields
  - 30 project custom fields on the largest board
  - one select field with 100 options.
- Measurement: every board read and the `EXISTS` check pass with a wide margin.
- The CF-10 job blocks edits of its 50,000 tasks for about 7.9 seconds. No code, index or query changes for any number.
- Round 2: step timing of the CF-10 job, a restored field, differing board orders, tool checks, and shorter sentences.
- Round 3: every fixture timestamp comes from the reference time. The tool prints one clear line when the CF-10 job fails.

## Changes

- `api/src/pm/operator/fields_people.py` (new): the 21 people of N-021 with fixed IDs. `api/tests/person_support.py` now calls it.
- `api/src/pm/operator/increment3_data.py` and `increment3_fixture.py` (new): the Increment 3 small fixture rows and writer. `dev-seed` does not call it.
- `api/src/pm/operator/scale/fields.py` (new): the FIX-02 field data.
- `generate.py`, `tasks.py`, `load.py` and `profile.py` load the field data. The generator version is 5.
- `fixture-scale` loads `field_definition` and keeps every refusal.
- `api/tests/measure/fields.py` and `cf10.py` (new), and `api/tests/measure/__main__.py`: `python -m measure fields`.
- `Makefile`: `measure-fields`, outside `make test`, `make e2e-dev` and CI. `README.md` and `CLAUDE.md` name it.
- `pyproject.toml`: two reviewed import-linter exceptions for the two fixture writers, as for the access and demo fixtures.

## Tests

- `api/tests/test_increment3_fixture.py` (new, 15 tests): the small fixture, its API reads and 4 adversarial cases.
- `api/tests/test_scale_fields.py` (new, 7 tests): counts, densities, skew, validity, unique keys, the CF-02 check and determinism.
- `api/tests/test_measure_fields_tool.py` (new, 10 tests, 15 cases). They check the command line, the mix, the verdicts and the field check. They also check the step timing, the exit status and the database guard.
- Changed:
  - `test_scale_profile.py`: the new pinned digest
  - `test_scale_load.py`: the table list and the refusal text with `field_definition`
  - `tests/test_repo_config.py`: the new Make target
  - `test_lock_inventory.py`: the five lock sites of the fixture writer.

## Acceptance criteria

- [x] AC1: The Increment 3 small fixture extends the access and demo fixtures. It writes custom fields of all nine types in both tiers, with a retired and a restored field. It writes values with the FIX-01 edges, comments and operational tasks. A rerun writes nothing and changes nothing. A reference time without a time zone is refused.
- [x] AC2: The person-field fixture of N-021 has 21 enabled people who are eligible for the picker. The packet 094 tests use it from the operator package and pass unchanged.
- [x] AC3: The API reads the small fixture data like data from its own writes. The team board mixes project and operational tasks. It shows the card fields, and filters and sorts by them. The field lists, the audit history and the comments read. A person value grants no access.
- [x] AC4: The FIX-02 generator writes 50 active organisation task fields and 30 project custom fields on the largest board. It writes one select field with 100 options. Each tier has all nine types. The values are valid, dense and skewed as "Generated field data" says. The same seed gives the same rows.
- [x] AC5: `fixture-scale` loads the field data and keeps every refusal. The scaled load in the tests stays a few seconds.
- [x] AC6: `make measure-fields` runs the three measurements on a throwaway database with FIX-02. It refuses a database without the field data. `make test`, `make e2e-dev` and CI do not run it.
- [x] AC7: The test plan records one full-size run: method, host, load and the numbers, with a pass or miss for each target. Each miss has its cause and a proposed follow-up that this packet does not make.

## Measurement results

All numbers come from one run on 2026-12-25 at 09:27 UTC. The load average was 1.46 before and 1.79 after.

- Board reads, one client, 14 requests with 20 samples each: the highest p95 is 214.7 ms (date range filter). Target 2,000 ms: pass.
- Deep pages through the cursor: the highest p95 is 140.6 ms. Pass.
- 10 clients at the same time, 280 samples: p50 425.6 ms, p95 552.3 ms, max 601.2 ms. Pass.
- No board answer had a field notice. The filters matched from 11 to 1,399 cards.
- `EXISTS` over 50,000 IDs, 90 samples each: p95 114.4 ms (all IDs) and 137.5 ms (no readable ID). Target 1,000 ms: pass.
- CF-10 conversion on 50,000 tasks: 7,958 ms in total. Target 1,000 ms: miss.
- Per-probe waits (6 probes at fixed offsets, not a 95% value): 7,376.5, 7,360.8, 6,984.4, 5,990.4, 3,308.8 and 6.9 ms.
- CF-10 steps on the database clock:
  - the lock step (`FOR NO KEY UPDATE`) starts at 0.040 s
  - the value `UPDATE` takes 4.06 s
  - the activity batches take 3.07 s
  - the commit is at 7.925 s.

## Security review

- No route, policy, query or migration change. The fixtures write synthetic rows that the existing policy reads.
- A test shows that a person value grants no access (CF-08, AC-26 rule 3).
- The RP-09 text values are on purpose (FIX-01).
- The measurement refuses `pm_app_dev`, `pm_app_demo` and every database that is not `pm_measure`.
- The step sampler only reads `pg_stat_activity`. No new secret, role or dependency.

## Items for the approver

- Question for David: does `dev-seed` write the Increment 3 fixture, yes or no?
  - This packet does not change `dev-seed`.
  - The e2e smoke test counts demo cards and fields, so extra rows change its specs.
  - The tests load the fixture. The catalogue packet (I3-21) can load it too.
- The CF-10 lock window. Edits of the affected tasks wait about 7.9 seconds at 50,000 tasks.
  - CF-10 (C) requires one transaction, so any split needs a DEC.
  - The test plan lists the options.
- The review of round 1 said the job takes `FOR KEY SHARE`. The code compiles to `FOR NO KEY UPDATE`, as spec 065 says. The log gives the evidence.
- The queue size of a CF-10 check: one check with 50,000 IDs takes about 5.8 MB. `CHECK_BYTES` counts it as 64 bytes.
- The FIX-02 densities and skews are workload assumptions of this packet (spec 112, "Generated field data"). Spec 065 names "dense" and "skewed" without numbers.
- The file names use the slug `fix-data-measurement` of the branch. The brief named `112-cf10-field-change-job`, which is the slug of packet 110.
- The 21 picker people now have fixed IDs instead of random UUIDv7 IDs. The packet 094 tests pass unchanged.

## Not in this PR (Follow-ups)

- A decision on the CF-10 lock window:
  - accept it
  - examine the plans of the value `UPDATE` and the activity batches, then make them shorter inside the one transaction
  - a DEC for batching.
- A real size for a CF-10 check in the outbound queue (`CHECK_BYTES`).
- No expression index: the board reads give no reason for one at FIX-02.
- FIX-02 parts outside spec 065 I3-20:
  - 250,000 comments
  - organisation fields on projects and risks/issues, and project fields on risks/issues
  - the EX-02 export workloads.
- FIX-01 parts outside I3-20, as the test plan lists them. One example is "Contributors only" project fields.
- `dev-seed` wiring of the Increment 3 fixture, after David answers.

## Checks

- `make lint`: passed (ruff, ruff format, mypy, import-linter with 4 contracts kept, tsc, ESLint).
- `make test`, one full run after all round 3 changes: pytest 5,326 passed and 1 failed.
  - The failure is `test_contracts_kept`. It removes `PYTHONPATH`, so `lint-imports` reads `pm` from the main checkout through the shared `.venv`.
  - That code has no `fields_people.py` or `increment3_fixture.py`, so the two new ignores match nothing. On this branch `lint-imports` keeps all 4 contracts.
  - `make test` stops after pytest. Vitest (1,533 passed), the web build and the no-eval check then passed by hand.
- `make security`: passed (Bandit, pip-audit, npm audit in web/ and e2e/).
- `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`: 142 passed, cleanup reported nothing left.
- `make measure-fields`: one full-size run, recorded in the test plan.
- `.github/scripts/validate_pr.py`: passed (fake event: base origin/main `4c90e12`, head HEAD).
