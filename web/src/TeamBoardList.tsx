// Packet 076: the team boards that the actor can open (AC-18), at /teams. The list comes from
// GET /api/v1/team-boards: the member teams of a Contributor, every team that is not retired for an
// administrator, and none for a Portfolio viewer. Each name opens the team board.
import { Button } from "@/components/ui/button";

import type { OnSignedOut } from "./api";
import { listTeamBoards } from "./boardApi";
import { Link } from "./Link";
import { type Navigate, TEAM_BOARDS_PATH, teamBoardPath } from "./route";
import { useApiData } from "./useApiData";

interface TeamBoardListProps {
  navigate: Navigate;
  onSignedOut: OnSignedOut;
}

export function TeamBoardList({ navigate, onSignedOut }: TeamBoardListProps) {
  const { result, reload } = useApiData(listTeamBoards, onSignedOut);
  return (
    <section aria-labelledby="team-boards-heading">
      <h2 id="team-boards-heading">Team boards</h2>
      <div className="actions">
        <Button variant="outline" type="button" onClick={() => void reload("user")}>
          Refresh
        </Button>
      </div>
      {result === null && <p>Loading.</p>}
      {result !== null && result.kind !== "ok" && result.kind !== "signed-out" && (
        <p role="alert">The team boards could not be loaded. Try Refresh.</p>
      )}
      {result?.kind === "ok" && result.data.length === 0 && <p>You have no team boards.</p>}
      {result?.kind === "ok" && result.data.length > 0 && (
        <ul>
          {result.data.map((team) => (
            <li key={team.id}>
              <Link to={teamBoardPath(team.id)} navigate={navigate}>
                {team.name}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

// Round 2 (AC-02, PM-50 A): a Portfolio viewer can open no team board. These screens send no
// request and show what the API answers a viewer: no boards, and "not found" for one board.
export function NoTeamBoards() {
  return (
    <section aria-labelledby="team-boards-heading">
      <h2 id="team-boards-heading">Team boards</h2>
      <p>You have no team boards.</p>
    </section>
  );
}

export function TeamBoardNotFound({ navigate }: { navigate: Navigate }) {
  return (
    <section aria-labelledby="board-heading">
      <p>
        <Link to={TEAM_BOARDS_PATH} navigate={navigate}>
          All team boards
        </Link>
      </p>
      <h2 id="board-heading" tabIndex={-1}>
        Board
      </h2>
      <p role="alert">This team board was not found.</p>
    </section>
  );
}
