# Packet 028, review round 3

## Why three rules instead of one more guard
- Rounds 1 and 2 found new cases of one class: a race between the access watcher, the hub, the fan-out, the queue and the writer.
- Each case was one of three faults:
  - a value read before an `await` and used after it
  - two reads in different snapshots
  - a frame that is not tied to a completed check.
- Spec 028 now states three rules, R1 to R3, and maps every path to them. Each round 3 finding is a case of one rule.

## Why a merge stays in place and only ready items count
- A merge that moved the frame to the tail let a hidden duplicate delay a readable frame. A closure at a ceiling of all items let hidden traffic close the connection.
- Rule R2: a pending item never changes the order or the closure count. So a merge keeps the position, and the slow-client closure counts only ready items.
- The P limit of 500 frames or 1 MiB still decides the closure for ready items. A queue of control frames alone still closes at once. No documented rule changes.
- A merge in place still keeps the position of the first item. When that item was hidden and the merged one is readable, the readable frame leaves earlier than its own position. It never leaves before its own event reached the queue. This is a known limit.

## Why pending items over the ceiling fold into a refetch
- `push()` runs in the synchronous fan-out, so it cannot wait for a screen. Without a bound, distinct pending items (for example `task.left_board` with task IDs) can possibly fill the memory.
- Over the ceiling, a pending item folds into one `view.refetch {sub}` of its subscription with all the folded checks. The refetch leaves only when one check passes, so it shows nothing that the folded frames do not show. One refetch for each subscription bounds the memory.

## Why the hub wait target comes from the decision snapshots
- The target was read before the user snapshots. A team move that committed between the two reads was in the decision but not in the target, so the closure went first.
- A change commits its revision and its events together. A target read in the same snapshot as the decision therefore covers the events of every change that the decision saw.

## Why each change keeps its outbox position
- An inbox that subscribed after a change already reads the state after it. A refetch for that change shows the client nothing new and repeats a past event.
- The hub names each event by its cursor while the receivers run. The watcher stores that position with the payload, and an inbox counts only the changes after its own cutoff.

## Why a subscribe waits for the first hub cursor
- The hub starts at the highest position at its start. A subscribe snapshot before that start can have a lower cutoff, and the events between the two never reach it.
- A wait of at most 5 seconds is simpler for the client than a new error code. After the wait, the connection closes with `unavailable`, and the client reconnects.

## Why the screen copies its checks
- `push()` can merge new checks into an item while the screen waits for PostgreSQL. The old code read the check counts again after the query, so one item used the results of the next one.
- The screen now copies the checks of each item before the query. A result applies only to an item whose checks did not change. A changed item stays pending, and the next screen decides.

# Packet 028, review round 4 (David, PM-85 A)

## Why the examination reads the access changes in its snapshot
- The watcher copied the changes that the hub gave before it opened the user snapshot. A change that committed between the two was in the snapshot but not in the copy, so the state before was wrong.
- Each user snapshot now reads the `access.changed` rows of the outbox after the position up to which each inbox was examined. The hub events only wake the watcher.

## Why a subscribe checks the hub cursor in the step that registers it
- The hub gave events after the subscribe snapshot while the subscription was not in the topic index. Those events reached no one.
- One synchronous step now compares the hub cursor with the cutoff and registers. A cursor past the cutoff means a missed event, so the snapshot runs again. A slow snapshot gets at least one retry. After that, a fixed bound applies, and the connection fails closed.

## Why an item merges only into an item that holds all its checks
- A merge in place kept the position of the first item. When that item was hidden, the readable frame moved ahead of another readable frame.
- When the queued item holds every check of the new item, it leaves whenever the new item leaves, and not later. So that merge changes nothing that the client sees. Any other identical item queues on its own, and the hand-off sends the first one that passes.

## Why the retained checks have a bound
- A folded refetch collected one check for each folded event, with no limit.
- A frame now retains at most 64 checks, and the pending ceiling counts each one. At the bound, the refetch keeps the check of its topic. This is an Open Risk: under load, the refetch can leave for a readable topic whose events were all hidden.

## Why the scope events queue before a late closure
- AC11 needs the scope frame before the closure. A hub later than the 2-second wait let the closure go first.
- The user snapshot reads the frame events of each closing topic after the hub cursor. At apply, the watcher queues those that the hub has not given. The subscription leaves the index in the same step, so each event reaches it once.

## Why a closure has a delivery deadline
- A hand-off can wait on the session row lock with no bound (DEC-37.15). A queued closure then waited too.
- A timer fires 2 seconds after the closure queues. If the closure is still in the queue, the connection closes with `unavailable`. The close request cancels the waiting hand-off.

## Why further cases are Open Risks
- David decided PM-85 A: this is the last round, and further race cases of this class are non-blocking.
- The real control is the check before send under both locks, with the fail-closed deadline. A race case can give an extra frame, an extra refetch or a late closure. It cannot give a frame that the check before send denies.

# Packet 045, KX-06 in the task create form

## Why the form reuses the board people route
- The brief allowed a new candidate read by team and project. For a project task, the candidates do not depend on the team (TK-03.P: "Project-task assignment does not require membership of the responsible team").
- `GET /api/v1/projects/{project_id}/board/people` (packet 024) returns `eligible_project_people(project_id)`. That is the exact candidate set of a project task. It reads its actor in its snapshot (packet 039).
- The form exists only on the project board. A new route duplicates the read, its cursor and its inventory entries for no gain. The team board form (Increment 3) needs the operational candidates, so that route waits for it.

## Why the assignee check comes after the create authority
- A viewer or an actor who cannot create in the project must learn nothing about people. So the order is: role, project, team, `authorize()`, then the people.
- An ineligible and an unknown ID get the same body as the assignee add. So the create tells the actor nothing beyond the eligible list, which the actor reads already.

## Why the `user` rows are locked before the task insert
- The task insert checks the foreign key `created_by` and takes `FOR KEY SHARE` on the actor row. With assignees, a later lock of a lower assignee ID breaks the ID order of DEC-29.4 step 5.
- So `lock_users()` runs after the column locks and before the insert, with the actor and all assignees in one statement. Every later foreign key check finds its row held. The recorder test shows the exact records in both ID orders.
- A create without assignees skips the lock, so its packet 035 records do not change.

## Why the create emits no detail events for its assignees
- The assignee add emits `column.changed {detail}` and `task.changed {detail}` so that open boards and task pages reload.
- No client can hold the page or the card of a task that did not exist before the commit. `column.changed {created}` already reloads the To Do column with the assignees.
- `notifications.changed` stays, because an assignee's inbox and unread count exist already.

## Why 100 assignees at most
- KX-06 sets no limit. A bound keeps one request and one transaction small. BK-01 uses 100 for one bulk selection, so the same number is easy to explain.

## Why Create waits for the notes
- KX-06 says "Show owner/team/visibility implications before the user saves". A form that saves while the notes are missing breaks that rule.
- A failed project read shows a message and "Try again". A window focus reloads it too.

## Why the notes name no grantee
- Every project reader reads the owner and the visibility (`ProjectView`). The grant list is for the owner and administrators only (AC-12). So a restricted project note says "the people and teams with access" without names.

## Packet 045 review round 2: why the form keeps only confirmed people
- The first version hid a person that a reload removed, but kept the person in the state. A later failed reload showed the person again and sent the ID.
- The rule now: the form shows and sends only people that the last successful list confirmed. A `404` or `403` means access loss, so the choice clears.
- A plain failure keeps the last successful list. The server still checks every ID, and the form sends nothing that the server never confirmed.
- The state update runs during render when the people answer changes. This is the React pattern for state that follows an input, and it needs no effect.

## Packet 045 review round 2: why the notes now state each full condition
- A note that shortens a rule tells the user something false. For example, an owner of one project alone cannot move the task to another project.
- So each note states the full AC-15, AC-17, AC-02, AC-03 and AC-04 condition. The owner note also states LIF-03, because the server checks it on every move.

## Packet 045 review round 3: why the project read also clears the people
- The people list belongs to the project. When the project read answers `404` or `403`, the user lost access to the project and so to its people (AC-29).
- A people reload can fail with `500` or still wait. So the form cannot wait for the people read to clear the names.
- After an access loss, a late successful people answer does not show the list again. A people read must follow a successful project read. The form asks for it at once.

## Packet 045 review round 3: why a queued create checks the notes again
- A create can wait in the board queue behind a Refresh. A reload can change the people or the notes in that time.
- The create builds its body when it starts, from refs, as it reads the CSRF token. So it never sends a person that the form removed.
- The user confirmed the notes that the form showed at Create. When they changed, the create sends nothing and asks the user to read them again.
- No new loading state in `useApiData`: the check compares the last successful answers only. The server checks eligibility in the write transaction for the race after the send.

