### Added
- Custom field filters on the project board and the team board (packet `109-field-filter-sort-screens`):
  - option checkboxes for single-select and multi-select fields, Yes or No for checkbox fields, and From and To ranges for date and number fields
  - a person filter with the person picker
  - the project board also offers its project fields, and the team board offers organisation fields only.
- Custom field sorts in Sort by on both boards, with a notice that cards with no value come last (packet `109-field-filter-sort-screens`).

### Changed
- The page address and Back to board keep the custom field filter values and the sort. Date and number ranges stay in page memory (packet `109-field-filter-sort-screens`).
- A board removes a custom field filter or sort that is no longer available, with a notice, and returns to the manual order for a removed sort (packet `109-field-filter-sort-screens`).
- A retired field that a board offers in its filters or Sort by now sends `view.refetch` to that board, also when the field is not on cards (packet `109-field-filter-sort-screens`).
