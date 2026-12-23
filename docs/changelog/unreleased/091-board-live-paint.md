### Fixed

- The project board and the team board paint a live move or reorder sooner (packet `091-board-live-paint`, RT-01, AT-130).
  - A live column answer renders at once. Only the cards that changed render again.
  - The held state of the controls renders after the answer. The 300 ms refetch window and the column refetch do not change.
