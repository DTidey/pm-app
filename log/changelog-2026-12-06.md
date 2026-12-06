# Packet 014, review round 3: no vacuous race result

Packet: `docs/specs/014-check-before-send-spike.md`

## Why reject counts instead of clamping them

- Round 2 clamped `SPIKE_V11_REVOKES` to the number of connections. With 30 or more revocations, every user lost its grant. No control user was left, so the delivery controls disappeared.
- With 0 revocations, the drop controls disappeared, and the four violation counts stayed zero.
- A clamp hides a configuration that cannot test the claim. `RaceConfig` now stops the case with a `ValueError` instead. It needs at least 1 repetition, 1 frame and 1 revocation, and at most connections - 1 revocations.
- The paced run of case f revokes at most 5 users, and always keeps 1 control user.

## Why the evaluator also checks

- The configuration check covers the inputs. The evaluator checks the outcome of each repetition. A run can still lose its controls, for example when every check is denied.
- The evaluator adds a coverage failure for no frame, no revocation and no control user. `race_verdict()` gives Partial when no repetition was evaluated, so an empty loop is never a Pass.
- The regressions use synthetic outcomes, so they need no Docker. A mixed synthetic run gives Pass, as the positive control of the fakes.

## Why these bounds

- The access change stand-in had no connect or statement bound. A stalled database stopped the race loop with no result.
- The measured lock wait of an access change reached 19.4 seconds in round 2 and 25.8 seconds in round 3. The 60-second statement bound leaves more than 2x margin.
- One default repetition took about 21 seconds. The 300-second repetition bound covers the producer, the revocations and the drain together.
- A timeout or a failed access change is recorded in `RaceStats.aborted`, and the repetition is not evaluated. `race_verdict()` gives Fail.

## Mutation results

- M8 (no repetition bound): the regression still failed, but only after 69 seconds. The 60-second access change bound stopped the repetition first. That is also a Fail, with another reason.
- M9 (no statement bound): the first version of the regression hung. An outer `timeout` stopped it after 150 seconds. The regression now has its own 5-second bound, so it fails in 14 seconds.
- After the hung run, the testcontainers reaper (Ryuk) removed the PostgreSQL container within about 30 seconds.

## Round 3 measurements

- Only `make spike-0008-v11` ran again, at commit `97fe069`. The full `make spike-0008` result for the packet 010 points comes from round 2 (commit `b241a7c`).
- Case f gave higher check times than in round 2, for example p50 9.04 ms against 7.47 ms for 1 connection. Other jobs ran on the host.

# Packet 014, review round 4: full violation evidence and no leaked tasks

## Why every violation goes to the JSON

- AC5 asks for the counts and every violation. Round 3 kept 5 examples from 2 of the 4 criteria.
- `v11.json` now holds the four lists in full. Each entry gives the criterion, the repetition, the full user, project and event IDs, and the compared times.
- The file grows with the violations. Case e wrote 1,598 entries in round 4, and the file is 1.3 MB.
- Other truncations found and removed: the coverage failures (10), the user IDs (8 characters) and the aborted error text (200 characters).
- Kept: the frame reason keeps the first line of the error, up to 120 characters. AC4 and AC12 need only the error class, which is in it.
- Kept: timings as percentiles. AC7 asks only for p50 and p95, and case g lists every closure time.

## Why the race tasks stop on every exit path

- `asyncio.gather()` does not cancel the other awaitables when one raises. After a failed revocation, the producer kept running into the cleanup.
- The producer and the revoker are now named tasks. A `finally` block cancels them and waits at most 5 seconds. A task that does not stop raises an error, so a leak is never silent.
- The same bounded stop now applies to these tasks:
  - the writers and the LISTEN task of the hub
  - the observed-revision poller
  - the revocation tasks of case b and the batch case.
- The regression uses a scripted random source. The revocation then fails at once, while the producer still has most of its frames to send.

# Packet 014, review round 5: no lost violation evidence

## Why the paced run writes the full summary

- Round 4 wrote only one aggregate count for the paced run of case f. A late frame there had no entry in `v11.json`.
- The paced result now uses `stats.summary()`, as case d does. The aggregate is `violations_total`, so nobody can mistake it for a list.
- Checked result sites built from `RaceStats`: case d, case d2, case e and the paced run of case f. All four now carry the full lists.
- Cases a, b, c, g and h, the batch case and the adversarial cases use no `RaceStats`. They assert each frame directly and record its outcome.

## Why an aborted repetition is still evaluated

- Round 4 returned before `evaluate()` on a timeout or a failed access change. A leak before the failure was lost.
- After the bounded task cleanup, the writers get at most 5 seconds to decide the queued frames. Then the repetition is evaluated against the revocations that committed.
- The coverage checks do not apply to an aborted repetition. `partial_repetitions_evaluated` counts it, and `undecided_frames_at_abort` counts the frames still queued.
- The verdict stays Fail, the original error stays in `aborted`, and the loop still stops after the aborted repetition.
- Other early exits: cases d, d2 and e and the paced run now record their results in a `finally` block. An unexpected error goes to `aborted` and is raised again.

# Packet 014, review round 6: every exit path, a final snapshot

## Exit paths of the race loop

Each path evaluates on a final snapshot and records the result:

- Success: the drain completes, then the full evaluation runs with the coverage checks.
- Timeout and database error: the error goes to `aborted`. The bounded drain runs, the writers stop, then the partial evaluation runs.
- Any other exception and cancellation: the same steps as an abort. Then the error is raised again. `record_unexpected()` records it once, so `run_checked_race()` and case e do not record it twice.
- A task that does not stop in time: it is recorded as an unexpected error, and the partial evaluation still runs.
- Cases d, d2 and e and the paced run write their results in a `finally` block, also when the error is raised again.

## Why the writers stop before the aborted snapshot

- After the drain bound, a writer can still run. It can hand over a queued frame after the snapshot, and that frame never reaches `v11.json`.
- The writers now stop within the bound before the evaluation. A frame cancelled in flight is never handed over and counts in `undecided_frames_at_abort`.
- The loop stops after an aborted repetition, so no later repetition needs these writers.

## The outbox grant

- The test role gets `SELECT` on the spike `outbox` table. Only the packet 010 hub gap read uses it, in case g.
- The writer and the entitlement never read the outbox. We chose the smaller change: the spec, the results record and the README now state the grant.
