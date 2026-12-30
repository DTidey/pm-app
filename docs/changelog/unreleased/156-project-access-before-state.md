### Added

- A project access before-state for the access actor (packet `156-project-access-before-state`).
  - It holds the grants that a change removed or added, and the visibility and owner that a change replaced.
  - The project, task and old scope selectors honour it. Later packets use it to find the views that a grant, visibility or owner change reduces.
  - Without a before-state, every selector gives the same result as before.
