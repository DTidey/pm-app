// Packet 018: the team screen (AC-16). Create, edit and retire teams. There is no control to
// restore a retired team: no rule defines it.
import { useState } from "react";

import { type AdminTeam, listTeams, retireTeam } from "./adminApi";
import { AdminNav } from "./AdminNav";
import type { Me } from "./api";
import { Link } from "./Link";
import { type Navigate, adminTeamPath } from "./route";
import { TeamForm } from "./TeamForm";
import { type AdminWrite, useAdminWrite } from "./useAdminWrite";
import { useApiData } from "./useApiData";

// The open form or confirmation: one at a time.
type Panel =
  | { kind: "none" }
  | { kind: "create" }
  | { kind: "edit"; team: AdminTeam }
  | { kind: "retire"; team: AdminTeam };

interface AdminTeamsProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
}

export function AdminTeams({ me, navigate, onSignedOut }: AdminTeamsProps) {
  const { result, reload } = useApiData(listTeams, onSignedOut);
  const writes = useAdminWrite(reload, onSignedOut);
  const [panel, setPanel] = useState<Panel>({ kind: "none" });
  const [saved, setSaved] = useState("");

  const onSaved = (team: AdminTeam) => {
    setPanel({ kind: "none" });
    setSaved(`Team ${team.name} saved.`);
    void reload("background");
  };
  const open = (next: Panel) => {
    setSaved("");
    setPanel(next);
  };

  return (
    <section aria-labelledby="admin-teams-heading">
      <h2 id="admin-teams-heading">Teams</h2>
      <AdminNav navigate={navigate} />
      <div className="actions">
        {panel.kind !== "create" && (
          <button type="button" onClick={() => open({ kind: "create" })}>
            Create team
          </button>
        )}
      </div>
      <p role="status">{saved || writes.notice}</p>
      {writes.alert !== "" && <p role="alert">{writes.alert}</p>}
      {(panel.kind === "create" || panel.kind === "edit") && (
        <TeamForm
          key={panel.kind === "edit" ? panel.team.id : "create"}
          csrfToken={me.csrf_token}
          team={panel.kind === "edit" ? panel.team : undefined}
          onSaved={onSaved}
          onCancel={() => setPanel({ kind: "none" })}
          onSignedOut={onSignedOut}
        />
      )}
      {panel.kind === "retire" && (
        <RetireConfirmation
          team={panel.team}
          csrfToken={me.csrf_token}
          writes={writes}
          onClose={() => setPanel({ kind: "none" })}
        />
      )}
      {result === null && <p>Loading.</p>}
      {result !== null && result.kind !== "ok" && result.kind !== "signed-out" && (
        <p role="alert">The teams could not be loaded. Reload the page.</p>
      )}
      {result?.kind === "ok" && (
        <table>
          <thead>
            <tr>
              <th scope="col">Name</th>
              <th scope="col">Description</th>
              <th scope="col">Status</th>
              <th scope="col">Actions</th>
            </tr>
          </thead>
          <tbody>
            {result.data.map((team) => (
              <tr key={team.id}>
                <td>
                  <Link to={adminTeamPath(team.id)} navigate={navigate}>
                    {team.name}
                  </Link>
                </td>
                <td>{team.description ?? ""}</td>
                <td>{team.retired ? "Retired" : "Active"}</td>
                <td>
                  {!team.retired && (
                    <div className="actions">
                      <button
                        type="button"
                        aria-label={`Edit ${team.name}`}
                        onClick={() => open({ kind: "edit", team })}
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        aria-label={`Retire ${team.name}`}
                        onClick={() => open({ kind: "retire", team })}
                      >
                        Retire
                      </button>
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

interface RetireConfirmationProps {
  team: AdminTeam;
  csrfToken: string;
  writes: AdminWrite;
  onClose: () => void;
}

// DEC-32.1, DEC-33: retiring removes access through the team at once, so it needs a second step.
function RetireConfirmation({ team, csrfToken, writes, onClose }: RetireConfirmationProps) {
  const confirm = async () => {
    await writes.run(
      () => retireTeam(team.id, csrfToken),
      (retired) => `Team ${retired.name} is retired.`,
    );
    onClose();
  };
  return (
    <div className="panel" role="group" aria-labelledby="retire-heading">
      <h3 id="retire-heading">Retire team {team.name}?</h3>
      <p>Members lose access through this team at once. A retired team cannot be restored.</p>
      <div className="actions">
        <button type="button" disabled={writes.pending} onClick={() => void confirm()}>
          Retire team
        </button>
        <button type="button" disabled={writes.pending} onClick={onClose}>
          Cancel
        </button>
      </div>
    </div>
  );
}
