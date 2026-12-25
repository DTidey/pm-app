# Test Plan: fix-data-measurement

Path: `docs/test-plans/112-fix-data-measurement.md`

Spec: `docs/specs/112-fix-data-measurement.md`

## What changed

- `api/src/pm/operator/fields_people.py` (new): the 21 people of N-021, with fixed IDs.
- `api/src/pm/operator/increment3_data.py` and `increment3_fixture.py` (new): the Increment 3 small fixture.
- `api/src/pm/operator/scale/fields.py` (new): the FIX-02 field definitions and values.
- `generate.py`, `tasks.py`, `load.py` and `profile.py` in `api/src/pm/operator/scale/` load the field data. The generator version is 5.
- `api/tests/measure/fields.py` and `api/tests/measure/cf10.py` (new), and `api/tests/measure/__main__.py`: `python -m measure fields`.
- `Makefile`: `measure-fields`. `README.md` and `CLAUDE.md` name it.
- `pyproject.toml`: two reviewed import-linter exceptions, for the two new fixture writers.
- `api/tests/person_support.py`: `seed_people()` calls the operator fixture.
- `api/tests/test_lock_inventory.py`: the five lock sites of the fixture writer, on the new path "increment3 fixture".
- No route, query, index, migration, setting or web change.

## How the tests run

- `test_increment3_fixture.py` loads three fixtures into the PostgreSQL 17 test container of `api/tests/conftest.py`:
  - the access fixture, through the `world` fixture
  - the demo fixture
  - the Increment 3 fixture, with the reference time `2026-12-20T09:00:00+00:00`.
- `test_scale_fields.py` calls `generate()` in memory, at divisor 10. `test_skew` uses the full profile, because the skew needs the full sample.
- `test_scale_load.py` (packet 046) loads the field data with the other tables at divisor 10 and at full size.
- `test_measure_fields_tool.py` runs without Docker.
- The full-size measurement runs only with `make measure-fields`.

## Acceptance tests (06)

| AT | Part | Test |
|---|---|---|
| AT-32 | Input data only (FIX-02, Increment 7) | `test_scale_fields.py`, `test_scale_load.py` |
| AT-122 | The 20-person and 21-person cases keep their fixture | `test_person_fixture`, `test_person_values_api.py`, `test_people_api.py` |
| AT-97, AT-99 | The fixture holds the sort data and the due dates. No new AT result | `test_team_board_reads_the_data`, `test_boundary_values` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_seed_is_idempotent`, `test_timestamps_follow_the_reference`, `test_retired_and_restored_fields`, `test_board_orders_differ`, `test_all_nine_types_in_each_tier`, `test_values_are_valid`, `test_boundary_values`, `test_naive_reference_is_refused`, `test_values_follow_the_reference_date` |
| AC2 | `test_person_fixture`, and the packet 094 tests in `test_people_api.py`, `test_person_values_api.py`, `test_board_field_sort_api.py` and `test_people_operational_api.py` |
| AC3 | `test_team_board_reads_the_data`, `test_comments_read`, `test_field_lists`, `test_retired_and_restored_fields` (audit route), `test_person_value_grants_no_access`, `test_retired_field_sort_falls_back` |
| AC4 | `test_definition_counts`, `test_densities`, `test_skew`, `test_values_are_valid` (scale), `test_keys_and_option_ids_are_unique`, `test_no_project_field_targets_a_project`, `test_field_data_is_deterministic`, `test_digest_is_deterministic` |
| AC5 | `test_scale_load.py`: every case, with `field_definition` in the table list and in the refusal text |
| AC6 | `test_makefile_targets`, `test_measure_fields_tool.py`, and the recorded run |
| AC7 | "Measurement record" below |

## FIX-01 bullets and the fixture (generalising check)

This table checks every FIX-01 bullet that names custom field, comment, team board or person-field data. "Out" means outside spec 065 build row I3-20.

| FIX-01 bullet | Fixture item | Result |
|---|---|---|
| 160 comments in the small profile | 12 comments on 8 tasks, one hidden, one of 10,000 characters | Partial. The whole FIX-01 profile is not on main (DEC-50.2) |
| Organisation fields of all nine types for project, task and risk/issue | 12 organisation task fields | Tasks: covered. Projects and risks/issues: out (spec 065 section f) |
| Project custom fields of all nine types on tasks and risks/issues of two projects, one restricted | 9 fields on Website relaunch, 9 on Data warehouse (restricted) | Tasks: covered. Risks/issues: out |
| A retired field with stored values, and a field restored after retirement | Old code (retired), Legacy reference (restored), with their audit rows | Covered |
| "Contributors only" project and risk/issue fields | None | Out: no project or risk/issue fields in Increment 3 |
| "Required when created" project field | None | Out: Increment 4 (CF-05) |
| Single-select project field for grouping (RCF-02) | None | Out: project fields and reports |
| Task fields with "show on cards" on and off, project fields chosen and not chosen | 4 organisation fields on cards, 8 off. Website relaunch chooses 2 of 9 | Covered |
| Coloured select options, an option ready for removal mapping | Palette colours. Priority "Obsolete" on 2 tasks | Covered |
| Person values of enabled, suspended and unauthorised users | Contributor, the suspended person, the viewer on a Data warehouse task | Covered |
| Values at each CF-11 edge, Unicode text and empty values | Text 500, long text 10,000, URL 2,000, numbers 10^15, -10^15 and 0.123456. Tasks without a value | Covered |
| Manual orders on project and team boards that differ for the same tasks | "Write the visitor guide" is first on the Platform team board and second on Kiosk rollout | Covered |
| Due date, priority and labels with past, today and future dates (AT-99) | Due date, Priority, Labels | Covered |
| Person fields single and multiple, a multiple field with 20 people | Reviewer (single), Stakeholders (multiple, 20 people) | Covered |
| Project values on tasks that move to a project whose readers cannot read the source | "Map the source tables" in Data warehouse, with all nine project values | Covered |
| RP-09 text in option labels and custom text fields | Option "=Formula label". Text that starts with `=`, `+`, `-`, `@`, `'`, a tab or a carriage return | Covered. Titles, names and RAG reasons: out |
| N-021: 21 enabled people for the picker | `fields_people.py` | Covered |

## Fixture timestamps (round 3)

The fixture sets every timestamp column of its own rows from the reference time:

- `user` and `team_membership` of the 21 picker people and the suspended person: 60 days before it
- `field_definition.created_at`: 30 days before it
- `field_definition.updated_at`: the last retire or restore time, else `created_at`
- `admin_audit.occurred_at`: 20 days before it (retire) and 10 days before it (restore)
- the operational tasks, their activity entries and the comments, as before.

Some times stay with the database clock. Each one belongs to the code of another packet:

- The demo tasks and their activity use `now()` in the demo fixture (packet 012). The Increment 3 fixture merges values into them and changes no time.
- `project.updated_at` of Website relaunch stays the time of the demo fixture. The card field choice changes no time.
- `seed_picker_people()` without the `joined` time leaves the times to the database. The packet 094 tests call it so, as for the users and memberships of the access fixture.

`test_timestamps_follow_the_reference` checks the fixture times against REFERENCE. `_STATE` of `test_seed_is_idempotent` holds these times too.

## Adversarial cases (beyond the spec edge cases)

- `test_naive_reference_is_refused`: a reference time without a time zone writes nothing.
- `test_person_value_grants_no_access`: the viewer is a person value on a restricted task and still gets 404 (CF-08, AC-26 rule 3).
- `test_retired_field_sort_falls_back`: a sort by the retired field gives the manual order and a notice. The stored values stay.
- `test_board_orders_differ`: a rerun keeps the team board order. It does not swap it back.
- `test_keys_and_option_ids_are_unique`: no key or option ID repeats across the 80 generated fields.
- `test_no_project_field_targets_a_project`: the CF-02 fixture check of FIX-02.
- `test_field_check_refuses_other_data`: the tool refuses a database of generator version 4 with a message, not a `KeyError`.
- `test_empty_or_failed_series_is_a_miss`, `test_notice_is_a_miss` and `test_refuses_shared_databases`:
  - The tool never reports a pass without samples, with another status than 200 or with a field notice.
  - It refuses `pm_app_dev` and `pm_app_demo`.

## Measurement record

One full-size run, 2026-12-25 09:27 UTC, with `make measure-fields` and the default sample sizes. Every number below comes from this run.

### Method

- Database: a new PostgreSQL 17.12 test container (`postgres:17.12`) with TLS, on the local Docker host.
- The schema is at Alembic head `0015`. FIX-02 is at full size, generator version 5, seed 46.
- The tool never uses `pm_app_dev` or `pm_app_demo`.
- The application runs in process. The requests go through ASGI, with the session cookie and the CSRF header of the reader. No HTTP and no network lie between them.
- Readers: `fix02-user-0008` reads the largest project board (5,000 tasks). `fix02-user-0013` is a member of the team with the most tasks.
- One client: one warm-up pass, then 20 samples of each of the 14 board requests.
- Deep pages: the To do column through the cursor, 50 cards a page, up to 30 pages. The series holds the cursor pages only.
- 10 clients at the same time: each client runs the whole mix twice.
- `EXISTS`: `reads_any()` with 50,000 IDs, 3 samples for each of the 30 AT-32 accounts.
- CF-10: the conversion of Priority, single-select to multi-select, on 50,000 tasks, through `run_execution()`.
  - Six edit probes update the affected task with the lowest ID. They have no lock timeout.
  - A second connection samples `pg_stat_activity` and `pg_blocking_pids()` every 20 ms. The step times use the database clock.

### Host and load

- Host `pvectaidev`: 6 CPUs, Python 3.14.11. Other packets ran on the same host at the same time.
- Load average (1, 5 and 15 minutes): 1.46, 1.23 and 1.46 before the run. 1.79, 1.40 and 1.51 after it.

### Board reads (target: 95% within 2,000 ms, C, 04 section 5)

| Series | n | p50 ms | p95 ms | max ms | Cards | Result |
|---|---|---|---|---|---|---|
| Project board, manual order | 20 | 50.9 | 64.8 | 137.3 | 5,000 | Pass |
| Project board, sort number desc | 20 | 84.9 | 90.9 | 93.5 | 5,000 | Pass |
| Project board, sort date asc | 20 | 90.6 | 170.2 | 177.9 | 5,000 | Pass |
| Project board, sort 100-option select | 20 | 79.7 | 84.3 | 106.6 | 5,000 | Pass |
| Project board, sort person | 20 | 124.2 | 130.2 | 133.9 | 5,000 | Pass |
| Project board, sort sparse text | 20 | 82.4 | 90.7 | 167.3 | 5,000 | Pass |
| Project board, number range filter | 20 | 119.7 | 125.0 | 135.7 | 1,067 | Pass |
| Project board, date range filter | 20 | 132.8 | 214.7 | 216.3 | 412 | Pass |
| Project board, most frequent option filter | 20 | 57.9 | 62.5 | 142.6 | 755 | Pass |
| Project board, rarest option filter | 20 | 30.7 | 32.1 | 32.3 | 11 | Pass |
| Project board, range filter, checkbox filter and sort | 20 | 81.1 | 85.3 | 183.8 | 691 | Pass |
| Team board, manual order | 20 | 49.7 | 56.3 | 135.1 | 2,765 | Pass |
| Team board, sort number asc | 20 | 62.3 | 76.9 | 156.3 | 2,765 | Pass |
| Team board, number range filter | 20 | 76.9 | 81.6 | 83.8 | 1,399 | Pass |
| Deep pages, project board, manual order | 29 | 65.9 | 101.7 | 173.0 | 1,500 | Pass |
| Deep pages, project board, sort number desc | 29 | 94.1 | 120.9 | 184.3 | 1,500 | Pass |
| Deep pages, project board, sort 100-option select | 29 | 90.7 | 140.6 | 190.7 | 1,500 | Pass |
| Deep pages, team board, sort date asc | 18 | 63.8 | 74.4 | 74.4 | 935 | Pass |
| 10 clients at the same time, whole mix | 280 | 425.6 | 552.3 | 601.2 | - | Pass |

- Every sample answered `200`. No answer had a field notice, so every sort and filter used its field.
- "Cards" is the matching card count of the board, or of the column for the cursor pages.
- The team board column had 19 pages, so its deep series has 18 cursor pages.
- Result: the reads pass with a wide margin. The measurement gives no reason for an expression index now (spec 065 section f).

### Grouped job event check (target: 1,000 ms send deadline, P)

| Series | n | p50 ms | p95 ms | max ms | Result |
|---|---|---|---|---|---|
| `EXISTS`, all 50,000 task IDs | 90 | 109.5 | 114.4 | 119.6 | Pass |
| `EXISTS`, no readable ID (worst case) | 90 | 131.7 | 137.5 | 154.3 | Pass |

- The run measures one check at a time. Each recipient has its own deadline.
- The run did not measure many recipients of one group at the same time.
- Observation: one retained check with 50,000 IDs takes about 5.8 MB of memory. This is a tuple of 50,000 `uuid.UUID` objects, measured with `tracemalloc`.
- The outbound queue counts each check as `CHECK_BYTES = 64` (`api/src/pm/live/outqueue.py`). Packet 110 asked I3-20 to size it.

### CF-10 job (target for edits: 95% within 1,000 ms, C, 04 section 5)

- 50,000 affected tasks. Outcome `done`. Job time from the start to the commit: 7,958 ms.
- The job transaction, on the database clock (seconds after the job start):

| Step | Start (s) | Duration (s) |
|---|---|---|
| Lock step: `SELECT ... ORDER BY id FOR NO KEY UPDATE` and the mapping in the worker | 0.040 | 0.56 |
| One value `UPDATE` over the 50,000 rows | 0.601 | 4.06 |
| Activity entries, in batches of `INSERT INTO activity` | 4.665 | 3.07 |
| Definition update, outbox rows | 7.736 | 0.19 |
| `COMMIT` | 7.925 | - |

- Edit probes on the task with the lowest affected ID:

| Probe sent after (s) | Wait (ms) | Ends at about (s) |
|---|---|---|
| 0.603 | 7,376.5 | 7.98 |
| 0.603 | 7,360.8 | 7.96 |
| 1.001 | 6,984.4 | 7.99 |
| 2.001 | 5,990.4 | 7.99 |
| 4.664 | 3,308.8 | 7.97 |
| 8.002 | 6.9 | after the commit |

- Per-probe waits (6 probes): 7,376.5, 7,360.8, 6,984.4, 5,990.4, 3,308.8 and 6.9 ms.
- The probes start at fixed offsets, so they are not a sample of edit times. These waits are not a 95% value.
- Result: miss. Every probe sent before the commit waited more than 1,000 ms.
- The step durations include contention from the sampler and the probes. They run in process and share one event loop with the job.
- The sampler saw a probe wait in 1,165 samples. In 281 the job backend blocked it directly. In 884 an earlier probe on the same row blocked it, and that probe waited for the job.
- The probes due at 0.25 and 0.5 seconds started at 0.603 seconds. The job runs on the same event loop, and its mapping of 50,000 rows held the loop. The probe due at 4 seconds started late for the same reason.

Cause:

- `with_for_update(key_share=True)` without `read=True` compiles to `FOR NO KEY UPDATE`. Spec 065 section g, step 7, names the same mode.
- That mode conflicts with the `FOR NO KEY UPDATE` lock of an edit's `UPDATE`. So edits of the affected tasks wait from the lock step at 0.040 seconds to the commit at 7.925 seconds.
- No probe started before 0.603 seconds. The first 0.56 seconds of the window therefore rest on the lock mode, not on a probe.
- PostgreSQL applies ORDER BY before the locking clause, so the lowest ID is locked first. The value `UPDATE` locks every affected row again, so the probe target does not depend on the lock order after 0.601 seconds.
- The two long steps are the value `UPDATE` (4.06 s) and the activity entries (3.07 s). This run does not show why the `UPDATE` takes 4 seconds. Candidates are the GIN index `ix_task_custom_values` and the other task indexes. That cause is unproven.

Effect in production:

- A value edit of an affected task gets the retryable `503` after its 2-second lock bound (packet 110).
- Another edit, for example a title, waits for the commit.

Proposed follow-up, not made here (a decision for David):

- accept the window of about 8 seconds for a rare administrator action, and show "Applying the change" on the task page too
- examine the plans of the value `UPDATE` and of the activity batches on a throwaway database. Then make them shorter inside the one transaction, and measure again
- batching. CF-10 allows it "only if measurement shows a need". The C rule "all old or all new values" needs a DEC for any split.

Outcome (accepted by David on 2026-12-25):

- 2026-12-25 (packet 114): the activity entries became one statement. The job ran 6,309 ms, and the longest probe waited 5,715 ms. The result is still a miss.
- 2026-12-25 (packet 117): David accepts the edit wait for this rare administrator action. Batching and the index change are not made. The task page shows "Waiting for the worker" or "Applying the change" and disables the Set control of the field. A DEC entry for the deviation from 04 section 5 is to record.

## Commands

```bash
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make lint
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make test
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make security
UV_NO_SYNC=1 make changelog-check
flock /dev/shm/pm-e2e.lock make e2e-dev
PYTHONPATH=$PWD/api/src UV_NO_SYNC=1 make measure-fields MEASURE_ARGS="--out /tmp/fields.json"
```
