### Added
- Custom field filters on the project board and the team board (packet `109-field-filter-sort-screens`):
  - option checkboxes for single-select and multi-select fields, Yes or No for checkbox fields, and From and To ranges for date and number fields
  - a person filter with the person picker
  - the project board also offers its project fields, and the team board offers organisation fields only.
- Custom field sorts in Sort by on both boards, with a notice that cards with no value come last (packet `109-field-filter-sort-screens`).

### Changed
- The page address and Back to board keep the custom field filter values and the sort. Date and number ranges stay in page memory (packet `109-field-filter-sort-screens`).
- A board removes a custom field filter or sort that is not available, with a notice. A removed sort returns the manual order (packet `109-field-filter-sort-screens`).
- A retired field in the filters or Sort by of a board now sends `view.refetch` to that board. This applies also to a field that is not on cards (packet `109-field-filter-sort-screens`).
