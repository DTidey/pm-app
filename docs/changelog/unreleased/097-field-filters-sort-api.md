### Added
- Custom field filters and Sort by on the project board and the team board API, build packet I3-16 of spec 065 (packet `097-field-filters-sort-api`):
  - `cf.<key>` for single-select, multi-select, person and checkbox values, with OR within a field
  - `cf.<key>.from` and `cf.<key>.to` for inclusive date and number ranges
  - `sort=cf.<key>` for text, URL, number, date, checkbox, single-select and person fields, with empty values last in both directions
  - at most 10 custom field filters for each request
  - a stored value of another JSON type or form counts as empty, never as an error
  - `field_notice` on the board answers, for a retired, unknown or unavailable field that the board ignored.

### Changed
- My tasks and search refuse custom field filter and sort parameters with 422 (packet `097-field-filters-sort-api`).
