### Fixed

- A team board now gets `view.refetch` and purges the private cards after an archive and an access loss in one race (packet `164-team-board-refetch`). In that race, an archive removes the last cards of a project, and the user loses that project before live delivery.
  - A team board frame that the access check denies gives one standalone `view.refetch` that replaces every queued frame of that board.
  - The access watcher also counts the projects of cards that left the board after it opened.
  - In this race window, a board can get one extra `view.refetch`. It carries no data.
