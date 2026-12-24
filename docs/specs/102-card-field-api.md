# Add card field values and the operational person picker to the API

**Spec file:** `docs/specs/102-card-field-api.md`  
**Spec slug:** card-field-api  
**Status:** Draft  
**Owner:** DTidey  
**Date:** 2026-12-24

## Problem statement

- Packet 100 (I3-15, the custom field screens) stopped before any code. Three API parts that the screens need are missing on main.
- Part 1: the board answers do not carry the values of the fields shown on cards (CF-06, KX-02).
- Part 2: a change of "show on cards" or of `project.card_field_keys` writes no `column.changed`. Spec 084 moved this event to I3-15.
- Part 3: the people search has no form for a new operational task. Spec 094 left it as a follow-up for I3-15.
- Goal: this packet adds only these three API parts. Packet 100 then reruns on top of it.
- Affected area: `api/src/pm/modules/boards/`, `api/src/pm/modules/fields/`, `api/src/pm/live/` and the `field.people.read` policy rule.

## Requirements covered

| ID | Status (C/P/O) | Document | What this packet does |
|---|---|---|---|
| CF-06 | C | `docs/requirements/01-work-management.md` | Project board cards show the organisation fields with "show on cards" and the chosen project fields. Team board cards show organisation fields only |
| KX-02 | C | `docs/requirements/01-work-management.md` | Cards also show the custom fields selected under CF-06 |
| AC-24 rule 7 | C | `docs/requirements/03-access-control.md` | A team board never offers a project custom field |
| AC-25 rule 10 | C | `docs/requirements/03-access-control.md` | A field that the actor cannot read is absent, never empty |
| CF-08, CF-16 | C | `docs/requirements/01-work-management.md` | A stored person shows with the current name. An inactive person shows as inactive. The picker lists enabled users with ID, name and team names only |
| AC-26 rules 1, 8 and 9 | C | `docs/requirements/03-access-control.md` | The picker checks the authority for that field on that record. Other requests get the missing-record answer |
| AC-29 rule 2, AC-27 rules 2, 5 and 6 | C | `docs/requirements/03-access-control.md` | Only the views that a card field change affects get the event. Each frame has the board read check and holds identifiers and a coarse change type |
| DEC-52.11 | C | `docs/requirements/07-decision-register.md` | The create form offers the optional fields that the creator can write. A person field needs the picker also for a new operational task |
| Spec 065 section f, "Definitions: routes and authority" | P (DEC-52.16) | `docs/specs/065-increment-3-design.md` | A change of `show_on_cards` or `card_field_keys` writes `column.changed` on the affected boards |
| Spec 065 section f, "Person fields and the picker" | P (DEC-52.16) | `docs/specs/065-increment-3-design.md` | The picker request for a new task. This packet adds the operational form |
| AT-55, AT-56, AT-107, AT-122 | C / P, C, C, C / P | `docs/requirements/06-delivery-and-acceptance.md` | The card display, inactive person, team board and picker parts named in the test plan |

The statements marked "New (P)" below are new P statements of this packet. DEC-52.16 allows a build packet to set P statements in its own spec.

## Scope

In scope:

- Card field definitions and card values on the four board reads: the project board, its column page, the team board and its column page.
- `column.changed` without a task for a change of the fields shown on cards, and its fan-out in the hub.
- `GET /api/v1/people` with `record_type=task` and neither `task_id` nor `project_id`.
- A paint-speed measurement of the board answer with and without card fields (pytest, in-process).

Out of scope:

- Any web change. Packet 100 builds the screens.
- The purge examination changes of packet 100. A retirement, restore or promotion of a shown field reaches open boards through that examination, not through this packet.
- CF-10 conversion (I3-19). Filter screens (I3-17).
- Any migration, any new dependency, any change to the requirements, the register or spec 065.

## Assumptions

- On tasks, every reader of the task reads its fields (AC-25 rules 4 and 8, packet 086). A board reader reads every card on the board. So a board shows every shown field that `field.read` allows on that board.
- A retired field is absent from the cards (CF-09). The stored values stay.
- No role reads a board without `field.read`. All three rules need a Contributor or an administrator in `api/src/pm/policy/actions.py`:
  - `project.board.read` (the `_RULES` entry, `actor.is_contributor`)
  - `team.board.read` (`_team_board()`, a Contributor member or an administrator)
  - `field.read` (`_field_read()`, `actor.is_contributor`, lines 271 to 278).
- So a Portfolio viewer gets the board refusal (403 or 404), never an empty card field list. A unit test calls `shown_fields()` with a viewer to check the `field.read` filter itself.
- A change of the label, the help text or the options of a shown field changes no card layout. It reaches open boards at their next refetch. This packet writes no event for it (spec 065 lists only "show on cards" and `card_field_keys`).

## Design

### Card fields on board answers (CF-06, KX-02, AC-24 rule 7)

- New (P): each of the four board answers holds `card_fields`, the list of the fields that the board shows on cards. Each entry holds `field_id`, `key`, `tier`, `label`, `type`, `settings` and `display_order`.
  - Project board: the active organisation task fields with "show on cards", then the active project custom fields of that project whose keys are in `project.card_field_keys`.
  - Team board: the active organisation task fields with "show on cards" only. Never a project field.
  - Each list is in the KX-07 order of the task read: organisation fields first, then project fields, each by display order and ID.
  - Each field passes `field.read` on the board, as the packet 097 field check does.
- New (P): each board card holds `card_values`, one entry for each entry of `card_fields`, in the same order. Each entry holds `key`, `value` and `people`.
  - `value` is the stored value, or null when the key is absent (empty), as in the task read.
  - `people` holds the stored people of a person field, each with `id`, `name` and `active`. It is null for the other types. A stored ID that names no user shows no person.
  - A field that the board does not show is absent from the card. Examples are a hidden field, a retired field, a key of another project and an unknown key.
- New (P): the board card type is `BoardCard`, a `TaskCard` with `card_values`. The team board card `TeamBoardCard` extends it. The write answers of a move and a reorder stay `TaskCard`, because they name no board. The client reloads after a write (packet 091).
- New (P): one query reads the shown definitions for each answer. One query reads the people of every card of the answer, and only when a shown person field holds a value. The values come from the card rows.
- New (P): the four columns of a board answer build their cards together. So the assignees take one query for the whole answer, not one for each column.
- The cursors, the digests, the packet 097 filters and sort and the column totals do not change. The board answers have no ETag.

### `column.changed` for card field changes (spec 065 section f, AC-29 rule 2)

- New (P): the event is `column.changed` without `task_id`, `team_id` or `column`. Its `change` is the new coarse change type `fields`.
- A "show on cards" change of an active organisation field writes one event with `boards` `["project", "team"]`. It affects every board, because every board shows organisation fields.
- The create of an organisation field with "show on cards" on writes the same event. The new field adds an entry to `card_fields` on every board. A new field is always active.
- A change of `card_field_keys` writes one event with `project_id` and `boards` `["project"]`. It affects that project board only.
- New (P): a promotion of a field whose key is in `card_field_keys` writes the same project event. The promotion removes the key from that list.
- A request that changes nothing writes nothing. A "show on cards" change of a retired field writes nothing, because a retired field is on no card.
- The event is no access change. It does not bump `disclosure_revision`.
- New (P): the hub gives each affected board one frame for each column, `todo`, `in_progress`, `blocked` and `done`. The client then refetches each column through the board read (DEC-29). The current web client does this with no change.
  - A project event goes to the subscriptions of that project board.
  - An event without `project_id` goes to every project board and team board that has an open subscription now.
- Each frame has the board read check of its topic: `project.board.read` or `team.board.read` (AC-27 rules 2 and 5). The team board frames pass the packet 081 screen.
- Each frame holds `type`, `sub`, `column` and `change` only (AC-27 rules 6 and 14).
- The drain of a closing subscription (`AccessWatcher._frame_statement()`) reads the outbox by `project_id` or `team_id`.
  - A project event holds `project_id`, so the drain of a closing subscription of that project board selects it.
  - An all-boards event has no `project_id` and no `team_id`, so the drain never selects it. The subscription closes, so it needs no refetch.
  - The tests check only `only_watched()`, the `watched` argument of the drain. They do not run the drain query.

### People search of a new operational task (AC-26 rule 8, DEC-52.11)

- New (P): `GET /api/v1/people?field_id=&record_type=task` with neither `task_id` nor `project_id` is the search of a new operational task.
- The accepted request forms are now:
  - `task_id` alone, for an existing task
  - `record_type` and `project_id`, for a new project task
  - `record_type` alone, for a new operational task.
- Any other combination gets 422 before any read, as before. Another record type gets `422 record_type_not_available`.
- New (P): authority. The actor can create an operational task (AC-07, AC-17). That is an administrator, or an enabled Contributor who is a member of a team that is not retired.
  - The request names no team, so the rule checks "some team". The picker answer holds no team-specific data, so this discloses nothing more.
- The field must be an active organisation person field on tasks. An operational task holds no project custom field (CF-07).
- Every refusal gets the missing-record answer (404). These refusals are:
  - a viewer, a Contributor of no team and a member of a retired team only
  - a project field, a field of another type, a retired field and an unknown field.
- The answer does not change: ID, name and team names only, 20 for each page, no inactive person, no total.
- New (P): the cursor context names the field and `operational`. A cursor of a project search does not open the operational search, and the reverse.

### Paint speed (packet 091)

- A pytest test reads a project board of 200 cards, 50 in each column, with no field on cards and with six fields on cards. Every card holds a value of each field.
- The reads alternate, 15 of each after one warm-up read. The test prints both medians.
- The bound is loose for a loaded host: the median with card fields is at most twice the median without, plus 20 ms.
- No change to AT-130, its thresholds or its sample.

### Lock order and inventories

- No new lock path. The board reads run in `actor_snapshot()` (packet 039). The field writes add an outbox event to their existing transaction.
- No new route, so the route inventories do not change. The pinned answer key sets in the tests gain `card_fields` and `card_values`.

## Acceptance criteria

- AC1: The project board and its column page show the organisation fields with "show on cards" and the project fields in `card_field_keys`. The team board and its column page show the organisation fields with "show on cards" only, never a project field. A hidden, retired, foreign or unknown field is absent from `card_fields` and from every card.
- AC2: Each card value is the stored value or null, in the order of `card_fields`. A person value shows each stored person with the current name, and a suspended person as inactive.
- AC3: A board answer reads the card values with one query for the shown fields and at most one query for the people. The statement count does not depend on the number of cards.
- AC4: A "show on cards" change of an active organisation field writes one `column.changed` for every board. The create of an organisation field with the flag on does too. A `card_field_keys` change, and a promotion of a chosen field, write one `column.changed` for that project board. A request that changes nothing, a label change and a change of a retired field write none.
- AC5: The hub gives each affected open board one frame for each column, with the board read check. A `card_field_keys` change reaches no team board and no other project board.
- AC6: `GET /api/v1/people` with `record_type=task` alone answers a Contributor member of a team and an administrator, for an active organisation person field. The answer holds ID, name and team names only, with pages of 20, and no inactive person.
- AC7: A viewer, a Contributor of no team and a member of a retired team only get 404. A project field, a field of another type, a retired field and an unknown field get 404. A cursor of another search context gets 400.
- AC8: A pytest measurement reports the board answer time of 200 cards with and without card fields. The time with card fields stays within the bound. The packet 097 filters and sort and the packet 086 task read still pass.

## Security considerations

- Authorisation: the card values come from the card rows of `visible_tasks()` (POL-01). A card that the reader cannot read is absent, so its values never leave the server. Each shown field passes `field.read` on the board.
- Data exposure: a field that the board does not show is absent from the answer (AC-25 rule 10). A team board never names a project field (AC-24 rule 7). `people` holds the ID, the name and the state of a stored person, as the task read does. No email.
- Live events: the event and its frames hold no value, label, key, title or count (AC-27 rules 6 and 14). Each frame passes the board read check before send (AC-27 rule 5). A `card_field_keys` change reaches only that project board (AC-29 rule 2).
- Picker: every refusal gets 404, so the answer does not tell a missing field from a refused actor. The answer holds no email, role, account state or membership (AC-26 rule 9).
- Resource use: one query for the definitions and one for the people of an answer. A card field event gives four frames for each open board, and each board refetches through the normal read.
- Secrets and logs: no change. No new dependency.

## Edge cases

- `card_field_keys` holds a key of another project, written outside the API: the board shows nothing for it.
- A card holds a value under a key that the board does not show: the value is absent.
- A shown person field holds an ID that names no user: the value keeps the ID, and `people` leaves it out.
- A shown field with no value: the entry is present with `value` null. A person field then has `people` `[]`.
- A stored person value of another form, for example a string or a list with a number: the read passes. `value` keeps the stored form, and `people` names only the elements in the user ID form.
- An operational card on the team board shows the organisation fields only, as every team board card does.
- A "show on cards" change while no board is open: the hub gives no frame.

## Test guidance

- AC1 to AC3 -> `api/tests/test_card_values_api.py`.
- AC4 and AC5 -> `api/tests/test_card_field_events.py`.
- AC6 and AC7 -> `api/tests/test_people_operational_api.py`.
- AC8 -> `api/tests/test_card_values_speed.py`, and the existing files `test_board_field_filters_api.py`, `test_board_field_sort_api.py`, `test_board_field_reads_api.py`, `test_field_values_api.py` and `test_person_values_api.py`.
- Each test names its AT ID where one applies: AT-55, AT-56, AT-107 or AT-122.

## Decision log

- 2026-12-24: The definitions of the shown fields come once in each answer, `card_fields`. Each card holds only the values. A full field description on every card repeats the options for every card of 200. The reason is in `log/102-card-field-api.md`.
- 2026-12-24: The board card type is `BoardCard`. The move and reorder answers stay `TaskCard`, because they name no board.
- 2026-12-24: One `column.changed` frame for each column, with the new change type `fields`. The web client refetches each named column. So packet 100 needs no new frame type.
- 2026-12-24: The operational picker checks "can create an operational task in some team". The request names no team. Item for the approver.
- 2026-12-24: Retirement, restore and promotion reach the boards through the access examination of packet 100. This packet adds the promotion event only for a key in `card_field_keys`, because that is a change of `card_field_keys`.
