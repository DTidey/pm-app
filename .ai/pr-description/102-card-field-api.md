## Summary

- Spec: `docs/specs/102-card-field-api.md`
- Test plan: `docs/test-plans/102-card-field-api.md`
- PR draft: `.ai/pr-description/102-card-field-api.md`
- The API packet before packet 100 (I3-15 screens). Packet 100 stopped because three API parts were missing on main. This packet adds only those parts.
- Board answers carry the fields shown on cards and their values (CF-06, KX-02, AC-24 rule 7).
- A change of "show on cards" or of `card_field_keys` writes `column.changed`, so open boards refetch (spec 065 section f, AC-29 rule 2).
- `GET /api/v1/people` serves a new operational task with `record_type=task` alone (AC-26 rule 8, DEC-52.11).
- No migration, no new route, no new dependency and no web change.

## Changes

- `api/src/pm/modules/boards/card_fields.py` (new): the shown definitions of a board (one query) and the card values with the people of every card (at most one query).
- `api/src/pm/modules/boards/schemas.py`: `CardField`, `CardValue` and `BoardCard`. `card_fields` on the four board answers. `TeamBoardCard` extends `BoardCard`.
- `api/src/pm/modules/boards/service.py` and `team_board.py`: the card builders take the shown fields. `read_columns()` builds the cards of the four columns together.
- `api/src/pm/modules/fields/task_values.py`: `people_refs()`, the people lookup of packet 094, shared with the board.
- `api/src/pm/live/outbox.py`, `enums.py`, `fanout.py`, `topics.py`, `registry.py`, `team_screen.py` and `access.py`:
  - `card_fields_changed()` and the change type `fields`
  - the fan-out of a task-less `column.changed` to the open boards, one frame for each column.
- `api/src/pm/modules/fields/service.py`: the events of a "show on cards" change, a `card_field_keys` change and the promotion of a chosen field.
- `api/src/pm/modules/fields/people.py`, `router.py` and `api/src/pm/policy/actions.py`: the operational people search and its authority.

## Tests

- `api/tests/test_card_values_api.py` (new): each card value rule on the four reads, the statement count of an answer, AT-55, AT-56 and AT-107.
- `api/tests/test_card_field_events.py` (new): the outbox events, the fan-out and three live board cases, AT-107 (team board part).
- `api/tests/test_people_operational_api.py` (new): the allowed, refused and inactive cases, the cursor binding and the record type, AT-55 and AT-122.
- `api/tests/test_card_values_speed.py` (new): the board answer time of 200 cards with and without card fields.
- `api/tests/card_value_support.py` (new): helpers.
- Pinned keys, events and locks in `task_support.py`, `team_board_support.py`, `test_board_api.py`, `test_demo_slice.py`, `test_fields_api.py`, `test_task_assignees_api.py` and `test_lock_order_fields.py`.

Paint speed (200 cards, 15 reads each, in-process): median 29.4 ms without card fields, 33.9 ms with six card fields.

## Acceptance criteria

- [x] AC1: The project board and its column page show the organisation fields with "show on cards" and the project fields in `card_field_keys`. The team board and its column page show the organisation fields with "show on cards" only, never a project field. A hidden, retired, foreign or unknown field is absent from `card_fields` and from every card.
- [x] AC2: Each card value is the stored value or null, in the order of `card_fields`. A person value shows each stored person with the current name, and a suspended person as inactive.
- [x] AC3: A board answer reads the card values with one query for the shown fields and at most one query for the people. The statement count does not depend on the number of cards.
- [x] AC4: A "show on cards" change of an active organisation field writes one `column.changed` for every board. The create of an organisation field with the flag on does too. A `card_field_keys` change, and a promotion of a chosen field, write one `column.changed` for that project board. A request that changes nothing, a label change and a change of a retired field write none.
- [x] AC5: The hub gives each affected open board one frame for each column, with the board read check. A `card_field_keys` change reaches no team board and no other project board.
- [x] AC6: `GET /api/v1/people` with `record_type=task` alone answers a Contributor member of a team and an administrator, for an active organisation person field. The answer holds ID, name and team names only, with pages of 20, and no inactive person.
- [x] AC7: A viewer, a Contributor of no team and a member of a retired team only get 404. A project field, a field of another type, a retired field and an unknown field get 404. A cursor of another search context gets 400.
- [x] AC8: A pytest measurement reports the board answer time of 200 cards with and without card fields. The time with card fields stays within the bound. The packet 097 filters and sort and the packet 086 task read still pass.

## Security review

- The card values come from the rows of `visible_tasks()` (POL-01). Each shown field passes `field.read`. A field that the board does not show is absent (AC-25 rule 10). A team board never names a project field (AC-24 rule 7).
- `people` holds ID, name and state only, as the task read does. No email.
- The card field event and its frames hold no value, label, key or count (AC-27 rules 6 and 14). Each frame passes the board read check before send (AC-27 rule 5).
- The operational picker gives 404 for every refusal. Its answer does not change (AC-26 rule 9).
- No secret and no new dependency.

## Items for the approver

- The operational picker checks "can create an operational task in some team", because the request names no team. A `team_id` parameter can allow the exact AC-17 check. We recommend it only if the approver asks for it. The answer holds no team-specific data.
- The card field order is the KX-07 order of the task read: organisation fields, then project fields, each by display order. `card_field_keys` order is not used.
- The move and reorder answers stay `TaskCard` without `card_values`. Only board answers carry card values.
- A card field change gives four `column.changed` frames, one for each column, with the new change type `fields`. No new frame type.
- A label, help text or option change of a shown field writes no event. Open boards show it at their next refetch.
- The create of an organisation field with "show on cards" on writes `column.changed` for every board. The new field adds an entry to `card_fields`.
- No role reads a board without `field.read`, so the hidden-field rule has no API case. A unit test calls `shown_fields()` with a Portfolio viewer instead.

## Not in this PR (Follow-ups)

- Packet 100 (I3-15): the screens, and the purge examination for a retirement, restore or promotion of a shown field.
- Packet 100: whether a label or option change of a shown field needs a board event.
- I3-17: filter screens. I3-19: CF-10 conversion.
- `TeamBoardScreen.prepare()` in `api/src/pm/live/team_screen.py` screens one `(event_id, subscription)` pair four times for a card field event, once for each column frame. The result is the same, but the screen query holds four copies. Remove the duplicates in a later packet.

## Checks

The final checks ran once on the amended tree, from `origin/main` `275fc53`.

- `UV_NO_SYNC=1 make lint test security changelog-check`: passed.
  - `make lint`: passed.
  - `make test`, pytest: 5113 passed (full run, 30 minutes).
  - `make test`, Vitest: 1360 passed and 4 expected fail. The web build and the no-eval check passed.
  - `make security`: passed. pip-audit found no known vulnerabilities. npm audit found 0 vulnerabilities in `web/` and in `e2e/`.
  - `make changelog-check`: passed.
- `flock /dev/shm/pm-e2e.lock make e2e-dev`, after pytest: 120 passed and 11 skipped (11.0 minutes).
- `.github/scripts/validate_pr.py` with a local event (base `origin/main`, head `HEAD`): passed.
