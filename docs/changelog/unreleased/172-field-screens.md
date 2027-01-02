### Added

- The Fields admin screen manages organisation fields on projects and on risks/issues, with "Required when created" (packet `172-field-screens`).
- The "Project fields" section of the board manages project custom fields on risks/issues. The card choice stays for task fields only (packet `172-field-screens`).
- The project create form and the risk/issue create Dialog show the active custom fields and mark the required ones (packet `172-field-screens`).
- The project list shows the readable custom values of each project (packet `172-field-screens`).

### Changed

- A project or risk/issue edit that misses a required value names the field (packet `172-field-screens`).

### Security

- A project purge in any tab also hides the custom values of that project in the project list of every tab (packet `172-field-screens`).
