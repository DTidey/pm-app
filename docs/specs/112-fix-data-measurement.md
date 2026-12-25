# Add the Increment 3 fixture data and measurements

**Spec file:** `docs/specs/112-fix-data-measurement.md`  
**Spec slug:** fix-data-measurement  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-25

## Problem statement

- Build plan row I3-20 of spec 065 is "FIX-01 and FIX-02 data and measurement". David approved it as PM-323 A: measure and report only.
- FIX-01 (C / P) asks for Increment 3 data in the small profile. DEC-50.2 makes the access fixture and the demo fixture the small profile for now. They hold no custom field, comment or operational task.
- The person-field fixture of N-021 exists only as a test helper of packet 094 (`api/tests/person_support.py`).
- FIX-02 (C / P) asks for custom field definitions and values in the scale profile. The generator of packet 046 has none.
- Spec 065 names three measurements for I3-20:
  - board reads with custom field sorts and range filters, deep pages, skewed and dense data, against the page target of 04 section 5
  - the row-lock time of the CF-10 job for a field on 50,000 tasks
  - the grouped job event `EXISTS` check over 50,000 task IDs, against the 1-second send deadline.
- Goal: the data and one recorded full-size measurement. A miss gets its cause and a proposed follow-up only.
- Affected area: `api/src/pm/operator/`, `api/src/pm/operator/scale/`, `api/tests/measure/`, `Makefile` and the tests of these parts.
- Expected outcome: the tests and the later catalogue packet (I3-21) have FIX-01 Increment 3 data. The FIX-02 load holds the field data. The test plan records the numbers.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| FIX-01 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | Increment 3 data: custom fields of all nine types with values, comments and team board tasks. Fixed data and an injected reference time |
| FIX-01, N-021 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | The person-field fixture of 21 enabled people moves to the operator package. The tests use it unchanged |
| FIX-02 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | 50 active organisation task fields, 30 project custom fields on the largest board, one select field with 100 options, values on the tasks |
| DEC-16 | C | `docs/requirements/07-decision-register.md` | Field data in both tiers of the fixtures |
| CF-02, CF-03, CF-11 | C | `docs/requirements/01-work-management.md` | Applicability, the nine types and the limits of the generated data |
| 04 section 5, page response | C | `docs/requirements/04-non-functional-and-operations.md` | Measured, not changed: 95% of board loads within 2 seconds |
| AT-32 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | Input data only (FIX-02). The AT-32 run is Increment 7 |
| CF-10 | C | `docs/requirements/01-work-management.md` | Measured, not changed: the lock time of the one-transaction job. "Batching only if measurement shows a need" |
| AT-122 | C / P | `docs/requirements/06-delivery-and-acceptance.md` | The 20-person and 21-person cases keep their fixture |
| Spec 065 sections f, g and j | P / New | `docs/specs/065-increment-3-design.md` | "No expression index up front. FIX-02 measurements decide". The `EXISTS` check "I3-20 measures it at 50,000 tasks" |

## Scope

In scope:

- `pm/operator/fields_people.py`: the 21 people of N-021, with fixed IDs. `api/tests/person_support.py` calls it.
- `pm/operator/increment3_data.py` and `increment3_fixture.py`: the Increment 3 small fixture on top of the access and demo fixtures.
- `pm/operator/scale/fields.py`: the field definitions and values of FIX-02. The generator version becomes 5.
- `fixture-scale` loads `field_definition`. Every refusal stays: production, `pm_app_dev`, not at the head, not empty.
- `api/tests/measure/fields.py` and `python -m measure fields`, with the target `make measure-fields`.
- One recorded full-size run in the test plan.

Out of scope / non-goals:

- No migration, no index, no query change and no setting change to make a number pass (PM-323 A).
- No new dependency. No requirement, ADR or DEC change.
- `dev-seed` does not write the Increment 3 fixture. The demo stack and the start state of `make e2e-dev` stay the same. The decision log gives the reason.
- Organisation fields on projects and risks/issues, and project custom fields on risks/issues. Spec 065 section f limits Increment 3 to task fields.
- The FIX-02 comments (250,000) and the EX-02 export workloads. Spec 065 names only the field data for I3-20.
- The catalogue (I3-21) and the acceptance run (I3-23).

## Assumptions

- The small profile of DEC-50.2 is the access fixture and the demo fixture. The Increment 3 fixture extends them and needs them first.
- The densities and skews of the generated values are workload assumptions (FIX-02 "a workload assumption to record"). "Generated field data" lists them.
- The measurement runs the application in process through ASGI, as `measure live` does. The database is a PostgreSQL 17.12 test container with TLS on the local Docker host.

## Proposed behavior / API

### Public interface

- `seed_picker_people(connection, issuer, count=21, actor=None)` in `pm.operator.fields_people`.
- `seed_increment3_fixture(connection, users, issuer, reference)` and `lock_increment3_columns(connection)` in `pm.operator.increment3_fixture`. The result is `Seeded(fields, tasks, comments)`, the counts of new rows.
- `plan_fields()`, `task_values()` and `field_table()` in `pm.operator.scale.fields`. `generate()` calls them.
- `python -m measure fields` with the options `--database-url`, `--rounds`, `--depth`, `--clients`, `--concurrent-rounds`, `--exists-rounds`, `--reference-date` and `--out`.
- `make measure-fields`.

### Small fixture rows (FIX-01)

- 12 organisation task fields:
  - one field of each of the nine types, and a second person field (multiple)
  - one retired text field with stored values
  - one text field that was retired and then restored, with stored values (CF-09).
- The retired and the restored field have the history of the retire and restore routes. Each change has one `admin_audit` row and raised `revision` once.
- 9 project custom fields on Website relaunch and 9 on Data warehouse (restricted). Website relaunch chooses 2 of its fields for cards.
- "Show on cards" on and off. Select options with palette colours. The Priority option "Obsolete" has values on 2 tasks, ready for removal mapping (CF-10).
- Values on 14 tasks. They hold:
  - the CF-11 edges: text 500, long text 10,000 and URL 2,000 characters, numbers 10^15, -10^15 and 0.123456
  - Unicode text and text that starts with `=`, `+`, `-`, `@`, `'`, a tab or a carriage return (RP-09)
  - due dates in the past, today and in the future of the reference date (AT-99)
  - person values of enabled users, of a suspended user and of a user who cannot read the task
  - one person value with 20 people (CF-16).
- 5 operational tasks on the Platform and Data team boards, with their ACT-01 history.
- 12 comments on 8 tasks, with one hidden comment and one body of 10,000 characters.
- Every timestamp of these rows comes from the injected reference time. No row takes the time of the database clock.
- The 21 people of N-021, and one suspended person.

### Generated field data (FIX-02)

- Organisation task fields: 50, all active, all nine types.
  - Five dense fields have a value on every task:
    - Priority: single-select with 4 options, weights 10, 50, 30 and 10
    - Estimate: number
    - Due date: date, within 365 days of the reference date
    - Approved: checkbox, 30% true
    - Owner: person.
  - Component: single-select with 100 options, on 80% of the tasks, Zipf skew (option k has the weight 1/k).
  - 44 sparse fields of the nine types, each on 20% of the tasks. 2% of long text values have 10,000 characters.
  - "Show on cards": Priority, Estimate, Due date, Component, Owner and Labels.
- Project custom fields: 30 on the largest board, all nine types, each on 50% of its tasks.
- A person value names the creator or the assignees of the task. All values use the stored form of ARCHITECTURE.md 5.2.

### Measurement

- Board reads of the largest project board (5,000 tasks) and of the team board with the most tasks, as a workload Contributor who reads them:
  - manual order, sorts by number, date, the 100-option select, person and sparse text
  - number and date range filters, the most frequent and the rarest option, and a range filter with a sort
  - deep pages: the To do column through the cursor, up to 30 pages of 50 cards, in manual order and in field sorts
  - one client in turn, then 10 clients at the same time.
- The grouped job event check: `reads_any()` with 50,000 task IDs, for each of the 30 AT-32 accounts. Two cases: all task IDs, and no readable ID.
- The CF-10 job: the conversion of Priority (single-select to multi-select) on 50,000 tasks, through `run_execution()`.
  - Six edit probes on the affected task with the lowest ID start 0.25 to 8 seconds after the job.
  - A second connection samples `pg_stat_activity` and `pg_blocking_pids()` every 20 ms. This is read-only. It gives the start of each job statement and the backend that blocks each probe.
- The tool reports p50, p95 and maximum, the statuses and the host load before and after.
- It gives a pass or miss for each target. The CF-10 part uses the write target of 1 second.
- A board answer with a field notice is no pass. The report shows the matching card counts of each series.
- It exits with status 0 after a miss. It exits with status 1 when the CF-10 job does not end `done`.

### Errors

- The measurement refuses a URL that does not name a `pm_measure` database.
- It refuses a database without FIX-02 at full size.
- It refuses a database without the field data: 50 organisation fields, 30 project fields on the largest board and one select field with 100 options.

## Acceptance criteria

- AC1: The Increment 3 small fixture extends the access and demo fixtures. It writes custom fields of all nine types in both tiers, with a retired and a restored field. It writes values with the FIX-01 edges, comments and operational tasks. A rerun writes nothing and changes nothing. A reference time without a time zone is refused.
- AC2: The person-field fixture of N-021 has 21 enabled people who are eligible for the picker. The packet 094 tests use it from the operator package and pass unchanged.
- AC3: The API reads the small fixture data like data from its own writes. The team board mixes project and operational tasks. It shows the card fields, and filters and sorts by them. The field lists, the audit history and the comments read. A person value grants no access.
- AC4: The FIX-02 generator writes 50 active organisation task fields and 30 project custom fields on the largest board. It writes one select field with 100 options. Each tier has all nine types. The values are valid, dense and skewed as "Generated field data" says. The same seed gives the same rows.
- AC5: `fixture-scale` loads the field data and keeps every refusal. The scaled load in the tests stays a few seconds.
- AC6: `make measure-fields` runs the three measurements on a throwaway database with FIX-02. It refuses a database without the field data. `make test`, `make e2e-dev` and CI do not run it.
- AC7: The test plan records one full-size run: method, host, load and the numbers, with a pass or miss for each target. Each miss has its cause and a proposed follow-up that this packet does not make.

## Security considerations

- Auth/authz impact: none. No route, policy or query changes. The fixture writes rows that the existing policy reads. A test shows that a person value grants no access (CF-08, AC-26 rule 3).
- Input handling or injection risk: the fixtures hold RP-09 text on purpose, as FIX-01 asks. The measurement builds queries with SQLAlchemy parameters only.
- Secrets or credential handling: none. The measurement uses the throwaway password of packet 033.
- Data exposure or privacy impact: synthetic identities only, with `example.invalid` addresses.
- File system access impact: the measurement writes one JSON result file in the temporary folder or at `--out`.
- Network or external service impact: none. Docker runs a local test container.
- Dependency or supply-chain impact: none. No new package.
- Security notes for reviewers/testers: the measurement refuses `pm_app_dev` and every name that is not `pm_measure`, through the guard of packet 033. `fixture-scale` keeps all refusals.

## Edge cases

- A rerun of the small fixture after a change of a fixture value: the merge writes the fixture value again. The fixture is for empty or fixture-only databases.
- The picker people use fixed IDs. A test that seeds them twice gets the same rows.
- A board read that returns a status other than 200 appears in the statuses of its series.
- The CF-10 part changes the loaded data, so it runs last.

## Test guidance

- AC1 -> `test_increment3_fixture.py`: `test_seed_is_idempotent`, `test_timestamps_follow_the_reference`, `test_retired_and_restored_fields`, `test_all_nine_types_in_each_tier`, `test_values_are_valid`, `test_boundary_values`, `test_naive_reference_is_refused`, `test_values_follow_the_reference_date`
- AC2 -> `test_person_fixture`, and the packet 094 tests `test_people_api.py`, `test_person_values_api.py`, `test_board_field_sort_api.py`, `test_people_operational_api.py`
- AC3 -> `test_team_board_reads_the_data`, `test_comments_read`, `test_field_lists`, `test_person_value_grants_no_access`, `test_retired_field_sort_falls_back`
- AC4 -> `test_scale_fields.py`, and `test_digest_is_deterministic` in `test_scale_profile.py`
- AC5 -> `test_scale_load.py`
- AC6 -> `test_makefile_targets` in `tests/test_repo_config.py`, `test_measure_fields_tool.py`, and the recorded run
- AC7 -> review of the test plan, "Measurement record"

## Decision log

- 2026-12-25: The Increment 3 fixture is a separate module that the tests load, not a part of `dev-seed`. The e2e smoke test starts from the `dev-seed` state, and many of its checks count the demo cards and fields. Spec 065 does not ask for a `dev-seed` change. The PR draft names it for the approver.
- 2026-12-25: The 21 people of packet 094 move to `pm.operator.fields_people` with fixed IDs, so the fixture is not duplicated.
- 2026-12-25 (round 2): a restored field joins the fixture (FIX-01). The CF-10 part of the tool gets step timing, a verdict and an exit status. The tool refuses a database without the field data.
- 2026-12-25: The file names use the slug `fix-data-measurement` of the branch. The brief named `112-cf10-field-change-job`, the slug of packet 110.
