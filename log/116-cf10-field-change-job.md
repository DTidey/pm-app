# Packet 116: live check size and CF-10 review points

## 2026-12-25: compact IDs, not only an honest count

- With the old tuple of `uuid.UUID`, an honest count is about 5.8 MB for one 50,000-ID check. That is more than the pending ceiling of 2 MiB alone.
- With that count, every such frame of a slow client folds at once into a `view.refetch` that collapses to its topic check. The CF-10 frame then never reaches the client as a `column.changed`.
- With 16 bytes for each ID, one check counts 800,064 bytes. Two pending frames fit, and the third folds, as for any other frame at the ceiling.
- The count is `CHECK_BYTES + 16 * IDs`. The 64 bytes stay for every check, so `RESERVE_BYTES` and the ceilings of spec 028 do not change. A topic check has no IDs, so the reserve still holds one topic-only refetch for each subscription.

## 2026-12-25: equality by digest

- Packet 116 brief: no change to which checks are equal. The old tuple compared the IDs in order. The digest covers the same bytes in the same order, so the IDs stay unsorted.
- Equality compares the 32-byte SHA-256 digests only. A byte comparison after an equal digest brings back a cost in proportion to the IDs. Two equal checks, the common case, pay that cost too. SHA-256 has no known collision.
- Python 3.14 keeps the hash of a tuple after its first computation. So the old code paid about 2.5 ms for the first hash of each new check only. Each comparison of two distinct equal checks still cost about 2.8 ms. The hub builds new `Check` objects in `TeamBoardScreen.prepare()` and again in `registry.py`, so each screen lookup paid one hash and one comparison.

## 2026-12-25: the IDs for the `EXISTS` query

- `reads_any()` binds `uuid.UUID` objects. psycopg sends them in binary, about 16 ms for 50,000.
- `unpacked()` rebuilds the objects, about 39 ms for 50,000. It gives the event loop a turn after each 5,000 IDs, about 3.5 ms each. The loop therefore never waits for the whole list.
- A text array with a cast in SQL avoids the objects. It changes the statement that packet 112 measured, so it is not in this packet.

## 2026-12-25: the collapse order

- `_collapse_refetches()` sorted by `weight`, the count of checks. A refetch with one 800 KB check came after refetches with many 64-byte checks. So several refetches collapsed before the one that frees the room.
- It now sorts by `check_cost`. For checks without IDs, `check_cost` is 64 times the count, and the sort is stable, so the order does not change for them. `test_largest_check_cost_collapses_first` failed with the old key.

## 2026-12-25: what the count does not cover

- The pending ceiling bounds the memory of pending CF-10 checks only. It does not bound the memory of all checks of a slow client.

- A team fold never collapses (packet 081). A team fold that takes a third 50,000-ID frame goes over the ceiling, and `_fold()` returns false. That is the fail-closed path that the code already had. The connection closes as a slow client, and the client reconnects and refetches. Before this packet, the fold kept the checks and about 17 MB.
- The checks of ready items count toward no limit, before and after this packet. A ready item passed a writer screen, and the screen runs only when the whole queue is over 500 frames or 1 MiB of frames. A count of them changes the slow-client closure of spec 028, which counts frames. We recommend a follow-up item if a measurement shows ready CF-10 frames that wait.
- The project board check and the team board check of one group share one `TaskIds` object. A queue counts each of them in full, so its count is an upper bound.

## 2026-12-25: measurement commands

- The numbers in the test plan come from short scripts with `time.perf_counter()`, `timeit.repeat()` (best of 7) and `tracemalloc`, on this host, on Python 3.14.11.
- Before: the `Check` of `HEAD` `db2de8c` with a tuple of 50,000 `uuid.UUID`. After: the `Check` of this packet.

## 2026-12-25: the review points of #175

- `test_three_runs_across_two_job_ids_end_failed`: the test was right. A death before the claim writes nothing. So `attempts` 3 on the job row is the only trace of runs 1 and 2 of job 1. The comment now says this. It also explains `runs` 4: 1 claim of job 1, 2 claims of job 2 and the refused run of job 2. The run-count code does not change (spec 065 section g).
- The "every state" test uses a number to text conversion, so the stored values change visibly. A text to long text conversion keeps the same values.
- The "Closed" state: the test sets the project status `completed`, and the task to Done and archived. The other task is in the archived Intranet refresh project.
- The option ID pattern: `Path(max_length=16, pattern=OPTION_ID_PATTERN)`. The length check stays, and the pattern makes the answer for a malformed ID the standard `422`.
