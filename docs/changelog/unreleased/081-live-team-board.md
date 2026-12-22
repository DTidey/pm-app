### Added
- The live team board, build packet I3-05 of spec 065 (packet `081-live-team-board`):
  - the topic `team-board:{team_id}` for Contributor members of the team and administrators
  - a change of a readable task reaches the team board within about 1 second
  - a task that leaves a team board, through a team change or a project-link move, leaves it live
  - a team board watcher gets no frame and no queue effect of a task that the watcher cannot read
  - a readable burst to a slow team board watcher folds into one `view.refetch`, or into one change when only one stays readable at delivery
  - a user who loses one project but keeps the team board gets a purge and a reload of that board

### Changed
- `task.left_board` on a project board also reaches a watcher who reads the task only in its old project (AC-27 rule 12, packet `081-live-team-board`).
- The AT-130 measurement adds a team board subscription of browser B, so the run includes the team board screen (packet `081-live-team-board`).
