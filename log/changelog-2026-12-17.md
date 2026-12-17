# Packet 056, round 3

## Why a binary search and an index key
- The changes come in position order, and each position is unique. So the index of the first change after an inbox position gives exactly the old list of positions.
- A binary search costs about 12 steps for 4,000 changes. The old scan cost 4,000 steps for each inbox.

## Why a shared work budget
- A yield after each item adds one loop turn for each of 50,000 inboxes. A budget of 20,000 units yields every few milliseconds instead.
- Each loop counts its real work: one unit for each inbox or row, and one for each change, team or row that a case copies.

## Generalising check: loops whose cost grows with two sizes
| Place | Cost | Result |
|---|---|---|
| `access.py`, `_Decision._refetches` | inboxes times changes | Binary search and index key. Paced |
| `access.py`, `_Decision._frame_rows` | closures times drain rows | Paced for each row and each sort |
| `access.py`, `_Decision.examine` | subscriptions | Linear. No yield needed |
| `affected.py`, `_notified` | users times notifications | Paced for each row |
| `affected.py`, `_starts` | cases times teams and changes | Paced for each membership row and each case |
| `affected.py`, `inboxes_affected` | cases times changes and notifications | Paced for each case, with the undo and the compare |
| `set_checks.py`, `readable_tasks` and `_readable_boards` | rows of every branch | Paced for each row |
| `set_checks.py`, `batched` | branches times team IDs | Yields before each part, which holds at most 30,000 parameters |
| `set_checks.py`, `permitted_many` and `_readable_old_scopes` | pairs | Linear. No yield needed |
| `access.py`, `_apply` | closures and drain rows | Synchronous on purpose (rule R1). The per-user path had the same step |

## Why the one large branch stays
- An actor in many thousands of teams makes one branch over the parameter limit. The per-user path and `permitted()` send the same statement.
- Array parameters fix it, but they change the shared selectors of every REST read. A separate packet must review their query plans.

# Packet 056, round 4

## Why an index, not a copy
- The cases of one examination all read the same change list, from their own first change. An index gives each case its changes without a copy.
- The undo loop then runs over the shared list, newest first, and yields inside through the Pacer.

## Why the undo test counts and does not time
- A sleep of 10 microseconds in the undo took much longer on the loaded host. A time limit then failed for the wrong reason.
- The test now counts the undo steps that another task sees part done. A loop that yields only before the case shows none.

## Why the pacing is best-effort
- A yield shortens each wait of the event loop. It cannot give a fixed wait time, because one step can still be slow.
- The controls stay the check before send and the fail-closed timer. Streamed bulk reads are a Follow-up (Codex R3 finding 1).

