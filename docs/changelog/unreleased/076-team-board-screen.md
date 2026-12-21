### Added
- The team board screen, build packet I3-02 of spec 065 (packet `076-team-board-screen`):
  - `/teams/{team_id}` shows one team board with project and operational work together. A card names its project or shows "Operational"
  - `/teams` lists the team boards that the actor can open. Contributors and administrators get a "Team boards" link in the user bar
  - the team board filters by title or ID, assignment, project and Project/Operational origin. A chosen project shows that operational work is hidden
  - Sort by, the Done window, Move to and the phone layout work as on the project board. The address and "Back to board" keep the sort and the filters
  - a team board that the actor cannot open shows the same "not found" message as a missing team. A change to the Portfolio viewer role removes an open team board at once. A denied read of the board team in the create form clears the board too
  - the filter choices load again after Refresh, a window focus, a create and a move. A value that the server refuses, or that the choices dropped, leaves the filter. Any role change reloads an open team board.
- Create task on a team board preselects the team and requires a project or "Operational (no project)". The projects are the open projects that the actor can see. "Operational" is a choice only for a team whose board the actor can open. A denied or dropped choice goes at once, and Refresh checks an open form again. A team board form preselects only its own team, also after a drop or a failed reload. A create that waits sends nothing when the project or team changed (packet `076-team-board-screen`).

### Changed
- The project board and the team board share one board screen with a board target. The project board keeps its requests and its behaviour (packet `076-team-board-screen`).
