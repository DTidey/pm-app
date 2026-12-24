### Added
- A pending state on project board and team board cards (packet `105-i2-close-out-web`). While a Move to, a drop or a reorder waits for its answer, the card shows "Saving." and is busy. The saved notice or the failure alert replaces it.
- A Playwright measurement of the UX-01 feedback target, AT-136.11 (packet `105-i2-close-out-web`). It times Move to, drag drop, keyboard reorder and the task-detail Save at 1280 and 375 CSS pixels.

### Changed
- During a board request, the Move to and reorder buttons are inactive (`aria-disabled`) and keep the focus. During their own write, the project form Create, the task form Create and the task editor Save also keep the focus (packet `105-i2-close-out-web`).

### Fixed
- Some actions no longer put the focus on the page (packet `105-i2-close-out-web`). Each gives the focus to a defined control. The actions are Create project, the project form Create, a Move to, a keyboard reorder, the task editor Save, Edit and Clear filters.
- Each change of another user gives a new announcement in the task editor, also when the "Changed by" text is the same (packet `105-i2-close-out-web`).
- After a Save conflict, the task editor lists the current values next to the kept draft (packet `105-i2-close-out-web`).
- A native date field shows the page focus outline (packet `105-i2-close-out-web`).
