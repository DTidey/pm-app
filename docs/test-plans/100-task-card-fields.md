# Test Plan: task-card-fields

**Spec:** `docs/specs/100-task-card-fields.md`

## What changed

- The task page has a "Fields" section with an editor for each of the nine types.
- The person picker searches the people of a field, page by page.
- The create form has a "More fields" section, closed by default.
- Board cards show the filled values of the fields on cards.
- The access examination sends `view.refetch` to the views that showed a retired or restored field. The client closes open field editors on a purge.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-55 | Screen part: each editor saves a valid value, and a refused value shows next to its editor | `AT-55: the $type editor writes its value with If-Match` (eight types), `AT-122: the person editor picks a person and writes the ID with If-Match` (the ninth type), `AT-55: field_value_not_valid shows next to its editor and keeps the draft`, `AT-55: a value refusal of the create shows next to its field`, Playwright `AT-55, AT-56, AT-122` |
| AT-56 | Display part: the task page and the cards show the values. The named check: a create with the KX-06 inputs alone still works | `AT-56: the section lists each field with its label, help text and value`, `AT-56: More fields is closed by default and quick creation sends no value`, `AT-56: the opened section offers both tiers and sends only the filled values`, `AT-56: on a team board the project fields follow the project choice`, `AT-56: a project board card shows its card field values`, `AT-56: a team board card shows the organisation card fields` |
| AT-57 | Retire part on screen: a retired field leaves the open editor | `AT-57: a reload without the edited field closes its editor`, `test_at107_retired_card_field_leaves_task_page_and_boards` |
| AT-107 | Field part: a retirement purges the task page and the board cards that showed the field, and only those | `test_at107_retired_card_field_leaves_task_page_and_boards`, `test_at107_retired_project_field_reaches_its_project_only`, `AT-107: a field purge closes the open editor and discards its draft`, `AT-107: a write answer from before a purge shows no value`, `AT-107: a search answer from before a purge offers nobody`, `AT-107: view.refetch removes the card values before the reload answers` |
| AT-122 | Picker screen: search, pages, single and multiple, the 20-person limit, inactive people | the six `AT-122:` tests in `PersonPicker.test.tsx`, Playwright `AT-55, AT-56, AT-122` |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `AT-56: the section lists each field with its label, help text and value`, `a task without fields has no section, and a reader without the write role has no Set control` |
| AC2 | `AT-55: the $type editor writes its value with If-Match` (eight types), `AT-122: the person editor picks a person and writes the ID with If-Match`, the 19 `customFields.test.ts` cases, `AT-55: field_value_not_valid shows next to its editor and keeps the draft`, `field_key_not_available shows next to its editor`, `a revision conflict keeps the draft and saves against the current revision`, `a forbidden save shows the refusal next to the editor` |
| AC3 | `AT-122: the person editor picks a person and writes the ID with If-Match`, `AT-122: the picker searches by name, page by page, and adds people`, `AT-122: a single person field replaces the chosen person`, `AT-122: a multiple field offers no 21st person`, `AT-122: a stored inactive person shows as inactive and is never offered again`, `AT-122: the picker of a new task names the project, or the operational record`, `a refused search offers nobody` |
| AC4 | `AT-56: More fields is closed by default and quick creation sends no value`, `AT-56: the opened section offers both tiers and sends only the filled values`, `AT-55: a value refusal of the create shows next to its field`, `AT-56: on a team board the project fields follow the project choice`, `a failed field read keeps quick creation`, `AT-56: a project change holds Create until the fields load, so no value drops unseen`, `a failed field read with a filled value holds Create` |
| AC5 | `AT-56: a project board card shows its card field values`, `AT-56: a team board card shows the organisation card fields`, `a live column reload with the same card fields renders no unchanged card again`, `a card field change shows the new field after the column refetch` |
| AC6 | `AT-107: view.refetch removes the card values before the reload answers` |
| AC7 | `AT-107: a field purge closes the open editor and discards its draft`, `AT-107: a write answer from before a purge shows no value`, `AT-107: a search answer from before a purge offers nobody`, `AT-57: a reload without the edited field closes its editor`, `AT-107: a project move frame removes the project field values and the open editor`, `AT-107: a purge message of another tab closes the open editor`, `AT-107: view.refetch removes the values and closes the open editor` |
| AC8 | `test_at107_retired_card_field_leaves_task_page_and_boards`, `test_at107_retired_project_field_reaches_its_project_only`, `test_retired_project_field_off_cards_spares_the_board`, `test_sortable_field_off_cards_sends_no_board_control`, `test_retired_long_text_off_cards_sends_no_board_frame`, `test_contributors_only_change_sends_no_control`, `test_retirement_before_subscribe_sends_nothing`, `test_administrator_task_page_gets_field_control` |
| AC9 | Playwright `AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field` (`e2e/tests/task-card-fields.spec.ts`) |

## Brief item 7 mapping

| Brief item 7 | Tests |
|---|---|
| Vitest for each editor (nine types) | `AT-55: the $type editor writes its value with If-Match` for text, long text, URL, number, date, single-select, multi-select and checkbox. `AT-122: the person editor picks a person and writes the ID with If-Match` for person |
| Vitest for each refusal | `AT-55: field_value_not_valid shows next to its editor and keeps the draft`, `field_key_not_available shows next to its editor`, `a revision conflict keeps the draft and saves against the current revision`, `a forbidden save shows the refusal next to the editor`, `AT-55: a value refusal of the create shows next to its field` |
| Vitest for the picker | the seven tests of `PersonPicker.test.tsx` |
| Vitest for the create form section | the seven tests of `MoreFields.test.tsx` |
| Vitest for card display | `AT-56: a project board card shows its card field values`, `AT-56: a team board card shows the organisation card fields`, `a live column reload with the same card fields renders no unchanged card again`, `a card field change shows the new field after the column refetch` |
| Vitest for every purge case: a project move (CF-17) | `AT-107: a project move frame removes the project field values and the open editor` |
| Vitest for every purge case: another tab | `AT-107: a purge message of another tab closes the open editor` |
| Vitest for every purge case: `view.refetch` on the task page | `AT-107: view.refetch removes the values and closes the open editor` |
| Vitest for every purge case: `view.refetch` on a board | `AT-107: view.refetch removes the card values before the reload answers` |
| Vitest for each editor with a stored value that the field no longer allows | `AT-55: a removed option of a multi-select shows as a row that the user can clear`, `AT-55: a removed option of a single-select shows as a choice that the user can clear`, `a stored number of another form shows in the number editor`, `AT-122: a stored inactive person shows as inactive and is never offered again` |
| Vitest for the pending state of a field save | `a field save during another write ends its pending state` |
| Vitest for a failed field read in the create form | `a failed field read with a filled value holds Create`, `a failed field read can discard the field values, and Create works` |
| pytest for the changes read of a board | `test_board_changes_read_starts_at_field_position` |
| Vitest for every purge case: open editor values | `AT-107: a field purge closes the open editor and discards its draft`, `AT-57: a reload without the edited field closes its editor` |
| Vitest for every purge case: answers from before a purge | `AT-107: a write answer from before a purge shows no value`, `AT-107: a search answer from before a purge offers nobody` |
| pytest: a retired field leaves an open task page and a board card | `test_at107_retired_card_field_leaves_task_page_and_boards` |
| pytest: a team board during a project field retirement gets no control | `test_at107_retired_project_field_reaches_its_project_only` |
| pytest: a task page during a `contributors_only` change gets no control | `test_contributors_only_change_sends_no_control` |
| pytest: a sortable field with card display off sends no control before I3-17 | `test_sortable_field_off_cards_sends_no_board_control` |
| pytest: a retired long-text field with "show on cards" off sends no board frame | `test_retired_long_text_off_cards_sends_no_board_frame` |
| Playwright: edit fields, pick a person, a card that shows a field | `AT-55, AT-56, AT-122: edit fields on the task page, pick a person, and see a card field` |

## Stored values that the field no longer allows

| Editor | Stored value | Behaviour |
|---|---|---|
| single-select | a removed option | a "(removed option)" choice. "Not set" clears it |
| multi-select | a removed option | a checked "(removed option)" row. The user unchecks it |
| person | an inactive person | the name with "(inactive)" and a Remove button |
| number | a value of another form | the stored text in the input |
| text, long text, URL, date | a value over a limit | the stored text in the input. A save gets the refusal next to the editor |
| checkbox | a value that is not a boolean | the box shows unchecked. The task page shows the stored text. The next save writes Yes or No |

The checkbox case is the only one where the editor does not show the stored form. Type changes come with CF-10 (I3-19).

## Value conversion check

- `customFields.ts` converts a draft in `valueOf()` only. Text, long text, URL and date drafts go as typed.
- A number draft becomes a number only when it is a plain decimal of at most 15 significant digits. Any other draft goes as typed, and the server refuses it.
- The select, checkbox and person drafts hold option IDs, a boolean or user IDs. They are not typed text, so no conversion changes them.

## Adversarial cases

- A text value that holds HTML shows as text on the task page and on a card (`AT-56: the section lists ...`, `AT-56: a project board card ...`).
- A number that does not parse goes to the server as typed, and the refusal keeps it in the editor (`AT-55: field_value_not_valid ...`).
- A card value of a key that the board does not show stays absent (`AT-56: a project board card ...`).
- A retirement before the subscribe sends no control frame (`test_retirement_before_subscribe_sends_nothing`).
- The task page of an administrator gets the field control, although the comment purge skips administrators (`test_administrator_task_page_gets_field_control`).
- A failed field read in the create form keeps quick creation (`a failed field read keeps quick creation`).
- Hex, binary and octal number text and a long decimal go to the server as typed (`customFields.test.ts`).
- A stale search answer ends the search state and offers nobody (`AT-107: a search answer from before a purge offers nobody`).
- The paint test fails when the board passes a new card field list on each answer. This was checked by a temporary change of `Board.tsx`.

## Commands

- `npm --prefix web test`
- `uv run pytest api/tests/test_field_purge_examination.py -q`
- `make lint`, `make test`, `make security`, `make changelog-check`
- `flock /dev/shm/pm-e2e.lock make e2e-dev`
