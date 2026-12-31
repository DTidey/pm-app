### Added

- The project page shows the written updates to every reader of the project (packet `160-written-updates-screen`).
  - The latest update shows with its author and its age in days, or "No written update".
  - The published updates show newest first, with an "Edited" marker after a correction, in pages of 50.
  - The owner and administrators publish on a project that is not archived. They correct and withdraw with a reason in every project state.
  - Administrators show the withdrawn updates with their reasons, restore them and read the revisions of each update.
- An open project page reads the updates again on a live `updates` or `withdrawn` change (packet `160-written-updates-screen`).
  - A withdrawn update leaves every open page with no reload.
