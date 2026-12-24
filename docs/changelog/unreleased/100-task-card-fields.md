### Added
- Custom fields on the task page (packet `100-task-card-fields`):
  - a "Fields" section with the label, help text and value of each field
  - an editor for each of the nine field types, with each server refusal next to its editor
  - a person picker with name search, pages, single and multiple people, and inactive people shown as inactive.
- A "More fields" section in the create form, closed by default, with the organisation fields and the fields of the chosen project (packet `100-task-card-fields`).
- The values of the fields shown on cards, on project board and team board cards (packet `100-task-card-fields`).

### Changed
- A field retirement or restore sends `view.refetch` only to the open task pages and boards that showed the field (packet `100-task-card-fields`).
- A purge of the field values now also closes an open field editor and discards its draft (packet `100-task-card-fields`).
