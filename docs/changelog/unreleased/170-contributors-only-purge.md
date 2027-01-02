### Fixed

- A project or risk/issue field that an open project page showed can become "Contributors only" or readable again. A Portfolio viewer with that page then gets `view.refetch`. Contributor and administrator pages get nothing (packet `170-contributors-only-purge`).
- The "Contributors only" mark change of a task field no longer refetches every open project page (packet `170-contributors-only-purge`).

### Changed

- A retired or restored project or risk/issue field refetches the open project pages that showed it. It no longer refetches task pages or boards (packet `170-contributors-only-purge`).

### Security

- A Portfolio viewer gets no live frame for a change of a field that the viewer cannot read. A retirement and a restore carry the mark at the change for this check (packet `170-contributors-only-purge`).
- A viewer project page with a field always refetches when the field becomes hidden. This includes a field retired and then marked in one examination (packet `170-contributors-only-purge`).
