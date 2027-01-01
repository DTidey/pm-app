### Added

- The project page shows the risks and issues register to every reader of the project (packet `162-risks-issues-screen`).
  - The register shows the `RI-` ID, kind, title, status, responsible person and update time of each record, newest first, with kind and status filters.
  - The page shows the unresolved risk and issue counts.
  - The detail of a record shows every field and the "Edited" marker of a correction.
  - The owner and administrators create risks and issues and change their kind, status and responsible person on a project that is not archived.
  - The owner and administrators correct the text and withdraw a record with a reason in every project state, and read its history.
  - Administrators show the withdrawn records with their reasons, restore them and read the revisions of each record.
- An open project page reads the register and the counts again on a live `risks_issues` or `withdrawn` change (packet `162-risks-issues-screen`).
  - A withdrawn record leaves every open page with no reload.
