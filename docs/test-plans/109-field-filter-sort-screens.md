# Test Plan: field-filter-sort-screens

**Spec:** `docs/specs/109-field-filter-sort-screens.md`

## What changed

- Both boards offer custom field filters in the filter bar and custom field sorts in Sort by.
- The address and the return state hold the `cf.` values and the sort. The ranges stay in page memory.
- The board removes an unavailable filter or sort with a notice. A purge drops the offered fields at once.
- The access examination counts the board filters and Sort by when it decides which boards get `view.refetch`.

## Acceptance tests (06)

| AT | Part in this packet | Tests |
|---|---|---|
| AT-61 | Board filter screen: each filterable type on the project board, and an option filter on the team board | `AT-61, AT-99: the six filter controls send their parameters, and the address holds no range`, Playwright `AT-61, AT-97, AT-99` |
| AT-97 | Custom field Sort by on both boards, empty values last. The team board offers no project field | `AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person`, `AC-24 rule 7: the team board never offers a project field`, Playwright `AT-61, AT-97, AT-99` |
| AT-99 | Filter and sort controls on screen. A multi-select field is not in Sort by | `AT-61, AT-99: the six filter controls send their parameters, and the address holds no range`, `AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person` |
| AT-107 | Field part: a retirement removes the filter options, the filter value and the sort of the field | `AT-107: a retired field loses its options, its filter value and its sort after view.refetch`, `test_sortable_field_off_cards_sends_board_control` |
| AT-31.1 | Keyboard-only use of the new controls | `AT-31.1: the field controls are labelled native controls`, `AT-31.1: the focus stays in the range form after Enter and after the Set button`, Playwright `AT-61, AT-97, AT-99` (focus, then Space, Enter or type-ahead) |

## Acceptance criteria coverage

| AC | Tests |
|---|---|
| AC1 | `AT-61, AT-99: the six filter controls send their parameters, and the address holds no range`, `DEC-29.5: a range goes to the API, never to the address` |
| AC2 | `AT-97: Sort by offers the standard options and the sortable fields, and sorts by a person`, `AC4: the address keeps the values and the sort, in one canonical form` |
| AC3 | `AC-24 rule 7: the team board never offers a project field`, `a project field in a team board address leaves with a notice`, `AC-24 rule 7: a team board keeps organisation fields only, and no retired field` |
| AC4 | `KX-07: the address and the return state round trip, and the ranges come back on a return`, `AC4: the address keeps the values and the sort, in one canonical form`, `DEC-29.5: the page memory of the ranges round trips and refuses a malformed entry` |
| AC5 | `a malformed custom field sort in the address (%s) gives the manual order with a notice` (four addresses), `a field notice removes the filter and the sort, and the board returns to the manual order`, `a refused custom field filter shows the refusal and resets that filter only`, `a refused custom field sort returns the manual order with the refusal`, `an option that the field no longer has leaves after invalid_reference`, `a malformed cf. parameter in the address leaves with a notice`, `AC5, AC-29 rule 3: unavailable filters and sorts leave`, `AC5 adversarial: malformed names, keys, sorts and long values are not read` |
| AC6 | `Decision 13: at 10 custom field filters the other fields are disabled`, `Decision 13: the address gives at most 10 custom field filters` |
| AC7 | `AT-107: a retired field loses its options, its filter value and its sort after view.refetch`, `a failed field refresh keeps the loaded field controls`, `a fields frame reads the offered fields again once`, `KX-01: the summary names the fields, and only counts them while the fields are not loaded` |
| AC8 | `AT-31.1: the field controls are labelled native controls`, `AT-31.1: the focus stays in the range form after Enter and after the Set button`, Playwright range step (the focus stays after Enter, then Tab reaches To), Playwright step `KX-09: at 375 CSS px the filter and sort controls fit the page` |
| AC9 | `test_sortable_field_off_cards_sends_board_control`, `test_filter_only_field_off_cards_sends_board_control`, `test_retired_project_field_off_cards_reaches_its_board`, `test_retired_project_long_text_off_cards_spares_the_board`, `test_retired_long_text_off_cards_sends_no_board_frame`, `test_at107_retired_project_field_reaches_its_project_only` |
| AC10 | Playwright `AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board` (`e2e/tests/field-filter-sort.spec.ts`) |

## Adversarial cases

- A project field key and sort in a team board address: both leave with one notice, and the team board never sends the key.
- A 422 that names one key out of two: only that key leaves, and the other filter stays.
- A refused sort with no field filter: only the sort notice, with no false filter notice.
- `invalid_reference` with one removed option and one current option: only the removed option leaves.
- Malformed names (`cf.BAD`, a key with `i`, an empty value, a value of 41 characters) and a range bound in an address: the board does not read them and says so.
- A malformed page memory entry: no range comes back.
- A `cf.` sort with a bad key, with no key, or with a bad direction gives the manual order. The board shows the sort notice. A standard unknown sort stays silent.
- A range apply with the old remount key: the focus test fails. With the fix, it passes.
- A filter-only type (multi-select) with card display off: its retirement still reaches every board.
- A project long-text field off cards: its retirement spares the board.

## Changed existing tests

- `test_sortable_field_off_cards_sends_no_board_control` becomes `test_sortable_field_off_cards_sends_board_control`. Spec 065 round 7 names this change for I3-17.
- `test_retired_project_field_off_cards_spares_the_board` becomes `test_retired_project_field_off_cards_reaches_its_board`, because a number field is in the project board filters and Sort by.
- `BoardDrop.test.tsx` and `BoardLive.test.tsx`: the request lists leave out the field read, as they leave out the owner read of packet 099.

## Round 3 refactor

- The split of `FieldFilter`, `useBoardFields`, `SortControl`, `useLiveBoard` and the field part of `BoardScreen` changes no behaviour.
- The existing tests cover it: every `Board*`, `TeamBoard*`, `AppLive` and packet 109 Vitest file passes after the split.

## Round 4: merge and fix

- The merge of `origin/main` (`b62ef58`) brings packet 105. The `Board*`, `BoardPending`, `CloseOutFocus`, `PendingFeedback`, `TeamBoard*`, `TaskDetail` and packet 109 Vitest files pass after the merge.
- `a failed field refresh keeps the loaded field controls`: a failed refresh of the field list keeps the shown fields. The test fails without the fix.

## How to run

- `npm --prefix web test -- src/BoardFieldFilters.test.tsx src/boardFieldFilters.test.ts`
- `uv run --no-sync pytest api/tests/test_field_purge_examination.py -q`
- `flock /dev/shm/pm-e2e.lock make e2e-dev` (Playwright project `field-filter-sort`)
