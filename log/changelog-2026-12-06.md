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
