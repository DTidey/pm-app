# Live check size and CF-10 review points

**Spec file:** `docs/specs/116-cf10-field-change-job.md`  
**Spec slug:** cf10-field-change-job  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-25

## Problem statement

- Packet 110 (PR #175) added the CF-10 field change job and its live frames. Packet 112 measured them. David approved these follow-up items.
- Item 1, the size of a live check:
  - A CF-10 `Check` can name up to 50,000 task IDs (spec 065 section g).
  - Packet 112 measured about 5.8 MB for one retained check. The check held a tuple of 50,000 `uuid.UUID` objects.
  - `OutQueue` counted each retained check as `CHECK_BYTES = 64` toward the byte ceiling. So the ceiling did not bound the memory of a slow client that gets several CF-10 events.
- Item 2, the hash and the equality of a check (review of #175, finding 3):
  - `TeamBoardScreen` keys its results on `(event, subscription, check)`. `OutQueue._merge` and `Queued.merge` compare checks.
  - Each hash or comparison of a big check took time in proportion to its IDs, on the hub event loop.
  - Measured before this packet: the first hash of a 50,000-ID check took 2.5 ms. Python 3.14 keeps a tuple hash after that. Each comparison of two equal checks took 2.8 ms every time.
- Item 3, three review points of #175:
  - The comment of `test_three_runs_across_two_job_ids_end_failed` did not say why the test has one claim in job 1, or why `runs` ends at 4.
  - No test covered the spec 110 edge case "an organisation field change updates tasks in every state".
  - The option ID path parameter of `POST /api/v1/fields/{field_id}/options/{option_id}/remove` checked its length only.
- Goal: honest queue accounting for CF-10 checks, hash and equality in constant time, and the three review points closed.
- Affected area: `api/src/pm/live/checks.py`, `outqueue.py`, `fanout.py`, `api/src/pm/modules/fields/router.py`, and tests.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| ARCHITECTURE.md 6.8, DEC-45.12 | P | `docs/ARCHITECTURE.md`, `docs/requirements/07-decision-register.md` | Not changed. The queue limit stays 500 frames or 1 MiB |
| Spec 028, the outbound queue, round 4 | New | `docs/specs/028-live-subscriptions.md` | The pending ceiling stays 1,000 or 2 MiB. A check still counts one unit and 64 bytes. A CF-10 check now also counts 16 bytes for each task ID |
| AC-27 rules 7, 14 and 18 | C / P | `docs/requirements/03-access-control.md` | Not changed. Which checks pass, merge, fold and screen stays the same |
| Spec 065 section g, the grouped job event | New | `docs/specs/065-increment-3-design.md` | The check holds the same task IDs in the same order, in a compact form. The `EXISTS` query is the same |
| CF-10 | C | `docs/requirements/01-work-management.md` | A test proves that an organisation field change converts tasks in every state |
| LIF-03 | C | `docs/requirements/01-work-management.md` | Not changed. The test covers a Done and archived task in a Closed project, and a task of an archived project |
| CF-10, the option removal route of packet 110 | C | `docs/requirements/01-work-management.md`, `docs/specs/110-cf10-field-change-job.md` | A malformed option ID now gets the standard request validation answer, `422`. An unknown option stays `404` |

## Scope

In scope:

- A compact form of the task IDs of a CF-10 check, `TaskIds`, with a digest for hash and equality.
- The queue counts each retained check by its size.
- Over the ceiling, the refetch with the largest check cost collapses first.
- The three review points of #175.

Out of scope:

- Any migration, index, dependency, requirement, ADR or DEC change.
- The run count, the claim, the fencing, the lock mode and the CF-10 transaction. `apply.py` and `field_change.py` do not change.
- Any web change. The field list refetch while a change is active is a later item.
- The checks of ready items. Refer to "Open risks".

## Assumptions

- A CF-10 frame names at most 50,000 task IDs (spec 065 section g).
- SHA-256 has no known collision. Two different lists of IDs therefore never get one digest.

## Proposed behavior / API

### Public interface

- `pm.live.checks.TaskIds`: a frozen value that holds task IDs as 16 bytes each, in their order.
  - `TaskIds.of(ids)` builds it. `len()`, iteration and `part(start, stop)` give the IDs back as `uuid.UUID`.
  - `nbytes` is the size of the IDs, 16 for each ID.
  - The SHA-256 digest of the bytes stands for them in hash and equality. `__post_init__()` computes it once, when it builds the value.
- `pm.live.checks.unpacked(ids)`: the IDs as a list of `uuid.UUID` for the `EXISTS` query. It gives the event loop a turn after each part of 5,000 IDs.
- `Check.changed` is now a `TaskIds`. Its default is `NO_TASKS`, which has no IDs.
- `pm.live.outqueue.check_bytes(check)`: `CHECK_BYTES` (64) and `check.changed.nbytes`.
- `Queued.check_cost`: the sum of `check_bytes()` over the retained checks. `Queued.cost` is the frame size and `check_cost`.
- `remove_option()` route: `option_id` uses `Path(max_length=16, pattern=OPTION_ID_PATTERN)`.

### Inputs / outputs

- A 50,000-ID check holds about 0.8 MB, not 5.8 MB. It counts 800,064 bytes toward the pending ceiling, not 64.
- Two pending 50,000-ID frames fit under the pending ceiling of 2 MiB less the reserve. A third folds into the `view.refetch` of its subscription. That refetch then collapses to its topic check, so the queue stays within the ceiling.
- A screened team board frame never collapses (packet 081). A team fold that takes a third 50,000-ID frame goes over the ceiling. The push then fails closed, as the code already does, and the connection closes as a slow client. The client reconnects and refetches.
- A malformed option ID gets `422` with `{"detail": [{"type": "string_pattern_mismatch", "loc": ["path", "option_id"], "msg": ...}]}`. No change starts. A well-formed ID that is not an option of the field still gets `404`.

### Examples

```python
ids = TaskIds.of(task_ids)  # one copy, shared by the project and team board checks
check = Check(board=project_id, changed=ids, change_scope=scope)
assert check_bytes(check) == 64 + 16 * len(task_ids)
```

## Acceptance criteria

- AC1: The outbound queue counts each retained check as 64 bytes and 16 bytes for each CF-10 task ID. A retained 50,000-ID check holds less than 1 MB. Pending 50,000-ID frames fold at the ceiling, and the queue stays within it. A team fold over the ceiling closes the connection as a slow client. Over the ceiling, the refetch with the largest check cost collapses first. The `EXISTS` query gets the same IDs in the same order, and the event loop gets a turn after each 5,000 IDs.
- AC2: Two checks with the same IDs in the same order are equal and one dictionary key. Different IDs, another order or another scope give a different check. After creation, a hash and a comparison of a 50,000-ID check take constant time.
- AC3: The comment of `test_three_runs_across_two_job_ids_end_failed` says what the test models and why `runs` ends at 4. The run-count code does not change.
- AC4: An organisation field change converts a Done and archived task in a Closed project, and a task of an archived project. Each gets its activity entry.
- AC5: A malformed option ID in the option removal path gets `422` and starts no change. A well-formed unknown option ID still gets `404`.

## Security considerations

- Auth/authz impact: none. The access rules of every check are the same. Which checks are equal does not change, so the screen, the merge and the fold decide as before.
- Input handling or injection risk: the route now checks the option ID path parameter against `OPTION_ID_PATTERN` before the service reads it. The `EXISTS` query keeps its one bound array parameter.
- Secrets or credential handling: none.
- Data exposure or privacy impact: none. The digest stays in the server and never goes into a frame or a log. A slow-client closure gives the client no data. The client refetches through the policy checks.
- File system access impact: none.
- Network or external service impact: none.
- Dependency or supply-chain impact: none. `hashlib` is in the standard library.
- Security notes for reviewers/testers: the pending ceiling now bounds the memory of pending CF-10 checks. The checks of ready items still count toward no limit (refer to "Open risks").

## Edge cases

- A check without CF-10 IDs counts 64 bytes, as before.
- An empty `TaskIds.of([])` equals the default `NO_TASKS`.
- Bytes that are not whole 16-byte IDs raise `ValueError`.
- The project board check and the team board check of one group share one `TaskIds` object. Each queued check counts it in full, so the count is an upper bound.
- Option IDs with upper-case letters, the letters `i`, `l`, `o` and `u`, or the wrong length are malformed.

## Test guidance

- AC1 -> `test_check_memory`, `test_check_counts_its_ids`, `test_big_checks_fold_at_the_ceiling`, `test_big_team_fold_closes_as_slow_client`, `test_largest_check_cost_collapses_first`, `test_unpacked_gives_turns`, `test_live_queue_bounds.py`, `test_live_team_queue.py`, `test_field_change_live.py`
- AC2 -> `test_equal_ids_give_one_key`, `test_no_ids_is_the_default`, `test_partial_id_refused`, `test_hash_and_equality_take_constant_time`
- AC3 -> `test_three_runs_across_two_job_ids_end_failed`
- AC4 -> `test_organisation_change_reaches_every_state`
- AC5 -> `test_malformed_option_id_rejected`, `test_option_removal_requests`

## Open risks

- The checks of ready items do not count toward any limit. This was also true before this packet. A ready item is an item that a writer screen passed. The hand-off sends it soon. The log file gives the detail.
- `unpacked()` rebuilds 50,000 `uuid.UUID` objects for each recipient check, about 39 ms in parts of about 3.5 ms. psycopg already spent about 16 ms to send them.
- `unpacked()` gives the loop a turn with `asyncio.sleep(0)` while its caller holds a database transaction.
  - In the hand-off path, that transaction holds the row lock of the check before send.
  - On a busy event loop, each turn can last longer than the CPU work of one part.
  - So the row lock can stay longer than the CPU work alone takes. This packet does not change that path.

## Decision log

- 2026-12-25: the IDs stay in their order. A sorted form makes two checks equal that were not equal before.
- 2026-12-25: equality uses the digest only. A byte comparison after an equal digest costs time in proportion to the IDs again.
- 2026-12-25: the collapse order uses the check cost, not the check count. For checks without CF-10 IDs, both give the same order.
