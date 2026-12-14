# Packet 049, review round 3

## Why AT-05 adds a third person while both assignees are assigned
- In round 2, each actor added a person only after it removed the other assignee. The actor was then the only current assignee.
- A rule for "only the first current assignee adds people" passed. Now each actor adds Admin while both assignees are assigned.

## Why AT-96 compares the whole column
- The round 2 check looked only at the moved card and at the order of the hidden cards. A hidden card that moved ahead of a visible neighbour passed.
- Now the whole column without the moved card must equal the column before, without the moved card.

## Why AT-98 checks the task ID of the search hit
- The exact ID search now returns the task ID too, so a hit of another task with the same label fails.
- Round 3 also required the next task to get the next number. Round 4 removes that check.

## Why the status check waits for the final text
- The status region can exist before it holds the final message. The test now waits until the text is "T-1 moved to Blocked.".

## Why the spec cites packets 043 and 044
- Round 2 said "no packet" for AT-95 bullet 3, the drag part of AT-139 bullet 2 and the AT-98 project-link part. Packets 043 and 044 test all three on `main`.

# Packet 049, review round 4 (final, PM-111 A)

## Why the AT-98 test checks no number of another task
- ARCHITECTURE.md, display numbers: "Sequence gaps (for example after a rolled-back transaction) are allowed."
- So a valid build can give the next task a higher number than plus one. The test keeps the stored number of the moved task and its display ID.

## Why AT-05 checks the stored team
- The test asks for team Data. If the task lands on Platform, the membership of Contributor can hide a lead rule. The test now reads the stored team first.

## Why AT-95 checks the orders right before the first removal
- An order change during the adds then looks like an effect of the first removal. The test now reads both orders after the adds.
