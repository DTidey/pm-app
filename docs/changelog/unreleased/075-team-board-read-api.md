### Added
- The read API of the team boards, build packet I3-01 of spec 065 (packet `075-team-board-read-api`):
  - `GET /api/v1/teams/{team_id}/board` and `GET /api/v1/teams/{team_id}/board/columns/{status}` give the columns, totals, Done window, Sort by and Load more of a team board, with project and operational work together
  - `GET /api/v1/teams/{team_id}/board/people` and `GET /api/v1/teams/{team_id}/board/projects` give the choices of the assignment and project filters
  - `GET /api/v1/team-boards` lists the teams whose board the actor can open
  - the filters `project` (repeated, at most 50) and `origin` (`project` or `operational`). A project filter excludes operational work
  - a team board card names its project, or has a null project for operational work.
- Access rules of the team board: Contributor members and administrators open it. A Portfolio viewer, a nonmember and a member of a retired team get the answer of a missing record, before any check of a cursor or a filter. A restricted project task that the reader cannot read is absent from the cards, totals, choices and pages (packet `075-team-board-read-api`).

### Changed
- The board service reads the project board and the team board through one scope with a board kind. The column cursor binds the board kind. The project board responses and the project board cursor format do not change (packet `075-team-board-read-api`).
