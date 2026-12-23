### Added

- Select mode on the project board and the team board (packet `096-bulk-selection-screens`, BK-01, BK-02, DEC-52.8).
  - A writer selects up to 100 loaded cards and replaces or removes a person, or changes the responsible team.
  - The preview opens in a Dialog with Cancel and Confirm. Confirm sends the preview revisions.
  - A reload removes a card that is no longer shown from the selection, with a notice. A purge clears the selection.
- The team retirement checklist on the administration team page (packet `096-bulk-selection-screens`, DEC-41.1).
- The `needs_active_assignee` card flag and the board filter value `assignment=needs_active` (packet `096-bulk-selection-screens`, ON-03, DEC-52.9).
- `GET /api/v1/admin/inactive-owner-projects` and its read-only list on the users page (packet `096-bulk-selection-screens`, ON-02, DEC-52.9).
- The Checkbox and Dialog components (packet `096-bulk-selection-screens`, DEC-52.12). The Dialog adds no `<style>` element.
