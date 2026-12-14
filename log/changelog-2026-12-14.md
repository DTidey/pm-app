# Packet 049, review round 3

## Why AT-05 adds a third person while both assignees are assigned
- In round 2, each actor added a person only after it removed the other assignee. The actor was then the only current assignee.
- A rule for "only the first current assignee adds people" passed. Now each actor adds Admin while both assignees are assigned.

## Why AT-96 compares the whole column
- The round 2 check looked only at the moved card and at the order of the hidden cards. A hidden card that moved ahead of a visible neighbour passed.
- Now the whole column without the moved card must equal the column before, without the moved card.

## Why AT-98 checks the next display number
- In round 2, the test showed only that a later task gets another ID. That does not show that the team change took no number.
- The sequence counts up by one, and no other task is created in the test. So the next task must get the stored number plus one.
- The exact ID search now returns the task ID too, so a hit of another task with the same label fails.

## Why the status check waits for the final text
- The status region can exist before it holds the final message. The test now waits until the text is "T-1 moved to Blocked.".

## Why the spec cites packets 043 and 044
- Round 2 said "no packet" for AT-95 bullet 3, the drag part of AT-139 bullet 2 and the AT-98 project-link part. Packets 043 and 044 test all three on `main`.
