// Packet 018: the team screen (AC-16). Create, edit and retire teams. There is no control to
// restore a retired team: no rule defines it.
import { useCallback, useRef, useState } from "react";

import { Button } from "@/components/ui/button";

import { type AdminTeam, listTeams, retireTeam } from "./adminApi";
import { AdminNav } from "./AdminNav";
import { type OnSignedOut, type Me, type SessionHandle, isCurrentSession } from "./api";
import { Link } from "./Link";
import { type Navigate, adminTeamPath } from "./route";
import { TeamForm } from "./TeamForm";
import { type AdminWrite, useAdminWrite } from "./useAdminWrite";
import { useApiData } from "./useApiData";
import { TableScroll } from "./TableScroll";

// The open form or confirmation: one at a time. Round 2: each panel has its own number, so a
// completion closes only the panel that started the write.
type Panel = { id: number } & (
  | { kind: "none" }
  | { kind: "create" }
  | { kind: "edit"; team: AdminTeam }
  | { kind: "retire"; team: AdminTeam }
);
type PanelChoice = Panel extends infer P ? (P extends Panel ? Omit<P, "id"> : never) : never;

interface AdminTeamsProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  onSessionChanged: () => void;
}

export function AdminTeams({ me, navigate, onSignedOut, onSessionChanged }: AdminTeamsProps) {
  const { result, reload } = useApiData(listTeams, onSignedOut);
  const writes = useAdminWrite(reload, onSignedOut, onSessionChanged);
  const panels = useRef(0);
  const [panel, setPanel] = useState<Panel>({ id: 0, kind: "none" });
  const [saved, setSaved] = useState("");
  const [formPending, setFormPending] = useState(false);
  // Round 2: no other panel opens while a team write is pending.
  const busy = writes.pending || formPending;

  const open = (next: PanelChoice) => {
    setSaved("");
    setPanel({ ...next, id: ++panels.current } as Panel);
  };
  // Close the panel only when it is still the one that started the write.
  const closePanel = useCallback((id: number) => {
    setPanel((current) => (current.id === id ? { id: ++panels.current, kind: "none" } : current));
  }, []);
  const onSaved = (id: number, team: AdminTeam, session: SessionHandle | null) => {
    closePanel(id);
    setSaved(`Team ${team.name} saved.`);
    // Packet 051 round 3: the follow-up read only in the session of the write.
    if (isCurrentSession(session)) {
      void reload("background");
    }
  };

  return (
    <section aria-labelledby="admin-teams-heading">
      <h2 id="admin-teams-heading">Teams</h2>
      <AdminNav navigate={navigate} />
      <div className="actions">
        {panel.kind !== "create" && (
          <Button variant="outline" type="button" disabled={busy} onClick={() => open({ kind: "create" })}>
            Create team
          </Button>
        )}
      </div>
      <p role="status">{saved || writes.notice}</p>
      {writes.alert !== "" && <p role="alert">{writes.alert}</p>}
      {(panel.kind === "create" || panel.kind === "edit") && (
        <TeamForm
          key={panel.id}
          csrfToken={me.csrf_token}
          team={panel.kind === "edit" ? panel.team : undefined}
          onSaved={(team, session) => onSaved(panel.id, team, session)}
          onCancel={() => closePanel(panel.id)}
          onSignedOut={onSignedOut}
          onPendingChange={setFormPending}
        />
      )}
      {panel.kind === "retire" && (
        <RetireConfirmation
          team={panel.team}
          csrfToken={me.csrf_token}
          writes={writes}
          onClose={() => closePanel(panel.id)}
        />
      )}
      {result === null && <p>Loading.</p>}
      {result !== null && result.kind !== "ok" && result.kind !== "signed-out" && (
        <p role="alert">The teams could not be loaded. Reload the page.</p>
      )}
      {result?.kind === "ok" && (
        <TableScroll label="Teams table">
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
                        <Button
                          variant="outline"
                          size="sm"
                          type="button"
                          aria-label={`Edit ${team.name}`}
                          disabled={busy}
                          onClick={() => open({ kind: "edit", team })}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          type="button"
                          aria-label={`Retire ${team.name}`}
                          disabled={busy}
                          onClick={() => open({ kind: "retire", team })}
                        >
                          Retire
                        </Button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </TableScroll>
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
// `onClose` closes only this confirmation, also when the answer comes late.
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
        <Button variant="outline" type="button" disabled={writes.pending} onClick={() => void confirm()}>
          Retire team
        </Button>
        <Button variant="outline" type="button" disabled={writes.pending} onClick={onClose}>
          Cancel
        </Button>
      </div>
    </div>
  );
}
