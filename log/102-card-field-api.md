# Packet 102: card field values and the operational picker in the API (before I3-15)

## 2026-12-24: card values on board answers

- Shape: the answer lists the shown fields once, in `card_fields`, with the label, the type and the settings. Each card holds only `card_values`, with the key, the stored value and the people. A full field description on each card repeats the options of a select field on every card. With 100 options and 200 cards, that is a large answer on the paint path of packet 091.
- Empty and absent: a shown field with no value is present with `value` null, as in the task read of packet 086. A field that the board does not show is absent. So null means empty, and absence means "not on this board".
- Readers: on tasks, every reader of the task reads its fields (AC-25 rules 4 and 8). A Portfolio viewer reads no board (AC-02). So the only absent cases are fields that the board does not show. These are:
  - "show on cards" off
  - a project field not in `card_field_keys`, or on a team board
  - a retired field, a key of another project and an unknown key.
- `field.read` still runs for each shown field, as in the packet 097 field check.
- Order: organisation fields first, then project fields, each by display order and ID. This is the KX-07 order of the task read. `card_field_keys` keeps the order of the PUT body, but no document gives that order a meaning. Item for the approver.
- Card type: `BoardCard` extends `TaskCard` with `card_values`. The brief names `TaskCard` "on the project board". The move and reorder answers also return `TaskCard`, and they name no board, so they cannot know which fields the board shows. An empty list there reads as "this card shows no field". The web client reloads after every write (packet 091), so it never takes card fields from a write answer.
- One query: the shown definitions take one query for each answer. The people take one query for the whole answer, only when a shown person field holds a value. For this, `read_columns()` now reads the rows of the four columns first and builds all cards together. The assignees then also take one query for the answer, not one for each column. The cards and the totals are unchanged.
- People: `people_refs()` in `fields/task_values.py` is the lookup of packet 094, split out so the task read and the board share it. The task read behaviour is unchanged.
- Wrong stored forms: one bad person value on one card must not fail the whole board. The board takes only list elements that are strings in the user ID form, as the packet 097 filters do. The task read of packet 086 keeps its own code, which this packet does not change.
- Drain: the drain of a closing subscription reads the outbox by `project_id` or `team_id`. An organisation event has neither, so a closing subscription does not get it. The subscription closes, so it needs no refetch.

## 2026-12-24: `column.changed` for card field changes

- Spec 084 moved this event to I3-15, because the hub fanned out `column.changed` only for a task. Packet 081 has landed, so `pm.live.fanout` is free to change.
- Event: `column.changed` without `task_id`. The payload keys are a subset of the existing allowed keys, so the outbox table and `PAYLOAD_KEYS` do not change. No migration.
- Affected views (AC-29 rule 2):
  - "show on cards" of an organisation field: every project board and every team board shows organisation fields, so every open board is affected.
  - `card_field_keys`: only that project board. Team boards never show project fields (AC-24 rule 7).
  - Promotion: the key leaves `card_field_keys`. When the key was there, the project board changes, so the promotion writes the project event too. The access examination of packet 100 handles the other promotion effects.
- Fan-out: the hub expands the event for each open board, as DEC-52.14 decides for the CF-10 job. One event for every project in the organisation holds the outbox lock longer for no gain. `event_frames()` gets a `watched` argument, the open topics of a kind in the topic index. The registry, the team board screen and the drain of a closing subscription pass their own.
- Frames: one `column.changed` for each column, with the new change type `fields`. The web board refetches every column that a frame names, inside its 300 ms window (packet 091). So the screens need no new frame type, and the current client already refetches.
- Checks: each frame has the board read check of its topic, the same check as a subscribe (AC-27 rules 2 and 5). Team board frames go through the packet 081 screen with that check.
- No event for a label, help text or option change of a shown field. Spec 065 names only "show on cards" and `card_field_keys`. The next refetch shows the new label. Follow-up for packet 100 to decide.
- Round 2: a create with "show on cards" on now writes the all-boards event. The new field adds an entry to `card_fields`, so open boards were stale without it. The lock order is the set lock, then the outbox lock (`test_field_create_on_cards`).

## 2026-12-24: the people search of a new operational task

- Spec 094 left it as a follow-up: spec 065 names a project for a new task, and an operational task has none.
- Form: `record_type=task` with neither `task_id` nor `project_id`. The brief asks for this form. A `team_id` parameter lets the check name the exact team. Spec 065 and the brief do not name it.
- Authority: the actor can create an operational task in some team (AC-07, AC-17). That is an administrator, or an enabled Contributor with a team that is not retired. `Actor.team_ids` holds only teams that are not retired. The picker lists every enabled user, with no team-specific data, so the "some team" check discloses nothing more than the exact check. Item for the approver.
- Field: an active organisation person field on tasks. The existing check of packet 094 already refuses a project field when the request names no project.
- Cursor: the context is `people:<field_id>:operational`. A project cursor does not open it, and the reverse.

## 2026-12-24: paint speed

- `test_board_answer_time_with_card_fields` reads a project board of 200 cards, 50 in each column, in-process through the ASGI client and PostgreSQL 17 in testcontainers.
- The test toggles "show on cards" of six fields with SQL between reads, so both sides read the same rows. 15 reads of each side after one warm-up read, alternating.
- First run, 2026-12-24: median 29.4 ms without card fields, 33.9 ms with six card fields.
- The bound is loose (twice the time without, plus 20 ms), because the host runs other jobs. AT-130 and its sample do not change.

## 2026-12-24: tests of other packets changed

- The pinned key sets in `task_support.py` and `team_board_support.py` gain `card_fields` and `card_values`.
- `test_demo_slice.py`: the board card has `card_values`, the move answer does not.
- `test_fields_api.py::test_at78_revision_bumps`: a "show on cards" change, a `card_field_keys` change and the promotion of a chosen field now write `column.changed`. The disclosure revision rule does not change.
- `test_task_assignees_api.py::test_cards_show_assignees`: board cards hold `card_values`.
- `test_lock_order_fields.py::test_field_card_fields`: the card fields write now takes the outbox advisory lock last, after the project row. This is the DEC-29.4 order that every write with an event follows (`publish()` runs just before the commit).

## 2026-12-24: review round 2

- Hidden field: no role reads a board without `field.read`. `project.board.read` and `_team_board()` need a Contributor or an administrator, and so does `_field_read()`. An API case with an empty list therefore does not exist. The viewer gets the board refusal, and a unit test calls `shown_fields()` with a viewer.
- Create with "show on cards": the event is added, as the reviewer asked. It needs nothing outside the packet scope.
- Drain: the test of `only_watched()` does not run the drain query. The spec and the test plan now say so. The test is renamed `test_only_watched_limits_frames_to_one_topic`.
- Claims check: `test_one_query_per_answer` is renamed `test_statements_do_not_grow_with_cards`, because it compares statement counts. The comments of `test_card_values_add_bounded_statements` and `test_card_keys_of_restricted_project` now state only what they check.
- Follow-up: the team board screen screens one pair four times for a card field event. It is in the PR draft follow-ups.
