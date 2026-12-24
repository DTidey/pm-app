# Test Plan: card-field-api

**Spec:** `docs/specs/102-card-field-api.md`

## What changed

- The four board reads carry `card_fields` and, on each card, `card_values`.
- A change of "show on cards" or of `card_field_keys` writes `column.changed` without a task. The hub gives each affected open board one frame for each column.
- `GET /api/v1/people` accepts `record_type=task` alone, for a new operational task.
- A pytest measurement of the board answer time with and without card fields.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-55 | Inactive person part: a suspended person stays stored and shows as inactive on cards. Picker part: the operational picker lists enabled users only | `test_at55_inactive_person_on_cards`, `test_operational_search_excludes_inactive` |
| AT-56 | Display part: an organisation field with "show on cards" shows on project and team board cards, and not with the setting off. Chosen project fields show on project board cards only | `test_at56_shown_fields_on_every_read`, `test_at56_show_on_cards_off_and_on`, `test_project_field_never_on_team_board`, `test_card_keys_change_next_read` |
| AT-107 | Team board part: no value of a card that the reader cannot read, no card field for a reader without `field.read`, and no card field frame to a board that the change does not affect | `test_at107_unreadable_card_has_no_values`, `test_at107_viewer_reads_no_board`, `test_shown_fields_denied_field_read`, `test_card_keys_reach_project_board_only`, `test_card_keys_of_restricted_project` |
| AT-122 | Picker part: the operational picker answer holds ID, name and team names only. Person display on cards with name and state, no email | `test_operational_search_allowed`, `test_at55_inactive_person_on_cards` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `test_at107_viewer_reads_no_board`, `test_shown_fields_denied_field_read`, `test_at56_shown_fields_on_every_read`, `test_at56_show_on_cards_off_and_on`, `test_project_field_never_on_team_board`, `test_retired_fields_leave_cards`, `test_foreign_and_unknown_keys_absent`, `test_card_keys_change_next_read` |
| AC2 | `test_empty_and_typed_values`, `test_at55_inactive_person_on_cards`, `test_at107_unreadable_card_has_no_values`, `test_wrong_person_form_never_fails` |
| AC3 | `test_statements_do_not_grow_with_cards`, `test_card_values_add_bounded_statements` |
| AC4 | `test_create_on_cards_writes_board_event`, `test_show_on_cards_writes_board_event`, `test_card_keys_write_project_event`, `test_promotion_of_chosen_field`, `test_at78_revision_bumps` (updated) |
| AC5 | `test_project_event_fans_out_to_its_board`, `test_organisation_event_fans_out_to_every_board`, `test_only_watched_limits_frames_to_one_topic`, `test_card_keys_reach_project_board_only`, `test_show_on_cards_reaches_every_board`, `test_card_keys_of_restricted_project` |
| AC6 | `test_operational_search_allowed`, `test_operational_search_excludes_inactive` |
| AC7 | `test_operational_search_refused`, `test_operational_search_needs_organisation_person_field`, `test_operational_cursor_is_bound`, `test_operational_search_record_type`, `test_query_names_one_record` (packet 094, unchanged) |
| AC8 | `test_board_answer_time_with_card_fields`, and the unchanged files `test_board_field_filters_api.py`, `test_board_field_sort_api.py`, `test_board_field_reads_api.py`, `test_field_values_api.py`, `test_person_values_api.py` and `test_people_api.py` |

The card value tests are in `api/tests/test_card_values_api.py`. The event and fan-out tests are in `api/tests/test_card_field_events.py`. The picker tests are in `api/tests/test_people_operational_api.py`. The measurement is in `api/tests/test_card_values_speed.py`. `test_at78_revision_bumps` is in `api/tests/test_fields_api.py`.

## Adversarial cases (beyond the spec edge cases)

- A key of another project, written into `card_field_keys` outside the API, and a stored value under an unknown key: both absent (`test_foreign_and_unknown_keys_absent`).
- A restricted project card holds a shown value. The team board of a reader who cannot read the card holds no trace of the value (`test_at107_unreadable_card_has_no_values`).
- A person value with an ID that names no user, next to a suspended and an active person (`test_at55_inactive_person_on_cards`).
- The statement count of a board answer with 2 and with 40 cards with person values, on the four reads (`test_statements_do_not_grow_with_cards`).
- A stored person value is a string, a number, an object or a list with elements of other forms. The board read passes and names only the valid person (`test_wrong_person_form_never_fails`).
- A "show on cards" change of a retired field and an unchanged flag: no event (`test_show_on_cards_writes_board_event`).
- `only_watched()` limits an all-boards event to one board topic, and gives a task topic no frame (`test_only_watched_limits_frames_to_one_topic`). The test does not run the drain query of `AccessWatcher`. That query selects by `project_id` or `team_id`, so it never selects an all-boards event.
- No role reads a board without `field.read` (`_field_read()`, `_team_board()` and `project.board.read` in `pm/policy/actions.py`). The viewer gets 403 on a project board and 404 on a team board (`test_at107_viewer_reads_no_board`). `shown_fields()` with a viewer returns no field (`test_shown_fields_denied_field_read`).
- A member of a retired team only, and a Contributor of no team, ask the operational picker: 404 (`test_operational_search_refused`).
- A cursor of the project picker used on the operational picker, and the reverse: 400 (`test_operational_cursor_is_bound`).

## Paint-speed measurement

- `test_board_answer_time_with_card_fields` prints the two medians. Run it with `-s` to see them.
- Result on the build host, 2026-12-24: median 29.4 ms without card fields and 33.9 ms with six card fields, 15 reads each, 200 cards.

## Inventories

- No new route, so the read snapshot, session binding and viewer exposure inventories do not change.
- The pinned answer keys in `api/tests/task_support.py` and `api/tests/team_board_support.py` hold `card_fields` and `card_values`. `test_board_api.py` checks board cards against `BOARD_CARD_KEYS`.
- `test_demo_slice.py` compares a board card with the move answer without `card_values`.
- `test_at78_revision_bumps` expects `column.changed` for a "show on cards" change, a `card_field_keys` change and the promotion of a chosen field.
- `test_cards_show_assignees` in `test_task_assignees_api.py` checks board cards against `BOARD_CARD_KEYS`.
- `test_field_card_fields` in `test_lock_order_fields.py` expects the outbox lock after the project row, because the change now writes an event.
- `test_field_create_on_cards` in `test_lock_order_fields.py` expects the outbox lock after the advisory lock of the set, for a create with "show on cards" on.
