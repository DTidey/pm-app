// Packet 018: the member screen of one team (AC-16). Add and remove members.
// Packet 096 (DEC-41.1): the team retirement checklist of a team that is not retired.
import { type FormEvent, useCallback, useState } from "react";

import {
  type AdminTeam,
  type AdminUser,
  addMember,
  getTeam,
  listMembers,
  listUsers,
  removeMember,
} from "./adminApi";
import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import { AdminNav } from "./AdminNav";
import { RetireTeam } from "./AdminRetireTeam";
import { firstFailure } from "./adminSession";
import type { ApiResult, Interaction, Me } from "./api";
import { Link } from "./Link";
import { ADMIN_TEAMS_PATH, type Navigate } from "./route";
import { type AdminWrite, useAdminWrite } from "./useAdminWrite";
import { useApiData } from "./useApiData";
import { TableScroll } from "./TableScroll";
import type { OnSignedOut } from "./api";

interface TeamData {
  team: AdminTeam;
  members: AdminUser[];
  users: AdminUser[];
}

// The team, its members and every user, as one answer for the data. Round 5: each request
// reports its own 401 or 403 the moment it answers (adminRequest), so a stalled request never
// delays the rule. For the data, a 401 wins, then a 403, then the first other failure.
async function loadTeamData(teamId: string, interaction: Interaction): Promise<ApiResult<TeamData>> {
  const [team, members, users] = await Promise.all([
    getTeam(teamId, interaction),
    listMembers(teamId, interaction),
    listUsers(interaction),
  ]);
  const failure = firstFailure([team, members, users]);
  if (failure !== null || team.kind !== "ok" || members.kind !== "ok" || users.kind !== "ok") {
    return failure ?? { kind: "failed" };
  }
  return { kind: "ok", data: { team: team.data, members: members.data, users: users.data } };
}

function displayName(user: AdminUser): string {
  return user.name || user.email || "Unnamed user";
}

interface AdminTeamMembersProps {
  teamId: string;
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  onSessionChanged: () => void;
}

export function AdminTeamMembers({
  teamId,
  me,
  navigate,
  onSignedOut,
  onSessionChanged,
}: AdminTeamMembersProps) {
  const load = useCallback((interaction: Interaction) => loadTeamData(teamId, interaction), [teamId]);
  const { result, reload } = useApiData(load, onSignedOut);
  const writes = useAdminWrite(reload, onSignedOut, onSessionChanged);

  return (
    <section aria-labelledby="admin-team-heading">
      <AdminNav navigate={navigate} />
      {result === null && (
        <>
          <h2 id="admin-team-heading">Team</h2>
          <p>Loading.</p>
        </>
      )}
      {result !== null && result.kind !== "ok" && (
        <>
          <h2 id="admin-team-heading">Team</h2>
          {result.kind === "not-found" && <p role="alert">The team was not found.</p>}
          {result.kind !== "not-found" && result.kind !== "signed-out" && (
            <p role="alert">The team could not be loaded. Reload the page.</p>
          )}
          <p>
            <Link to={ADMIN_TEAMS_PATH} navigate={navigate}>
              All teams
            </Link>
          </p>
        </>
      )}
      {result?.kind === "ok" && (
        <TeamMembers
          data={result.data}
          csrfToken={me.csrf_token}
          writes={writes}
          onSignedOut={onSignedOut}
        />
      )}
    </section>
  );
}

interface TeamMembersProps {
  data: TeamData;
  csrfToken: string;
  writes: AdminWrite;
  onSignedOut?: OnSignedOut;
}

function TeamMembers({ data, csrfToken, writes, onSignedOut }: TeamMembersProps) {
  const { team, members } = data;
  const remove = (user: AdminUser) =>
    writes.run(
      () => removeMember(team.id, user.id, csrfToken),
      () => `${displayName(user)} is no longer a member.`,
    );

  return (
    <>
      <h2 id="admin-team-heading">
        Team {team.name}
        {team.retired ? " (retired)" : ""}
      </h2>
      {team.description && <p>{team.description}</p>}
      <p role="status">{writes.notice}</p>
      {writes.alert !== "" && <p role="alert">{writes.alert}</p>}
      {team.retired ? (
        <p>This team is retired. It cannot get new members.</p>
      ) : (
        // The key resets the select after every reload of the member list.
        <AddMember key={members.map((m) => m.id).join()} data={data} csrfToken={csrfToken} writes={writes} />
      )}
      <MemberTable members={members} pending={writes.pending} onRemove={(user) => void remove(user)} />
      {!team.retired && onSignedOut !== undefined && (
        <RetireTeam team={team} csrfToken={csrfToken} writes={writes} onSignedOut={onSignedOut} />
      )}
    </>
  );
}

interface MemberTableProps {
  members: AdminUser[];
  pending: boolean;
  onRemove: (user: AdminUser) => void;
}

// Packet 096: the member table of packet 018, unchanged, in its own component (AGENTS.md size).
function MemberTable({ members, pending, onRemove }: MemberTableProps) {
  if (members.length === 0) {
    return <p>No members.</p>;
  }
  return (
    <TableScroll label="Members table">
      <table>
        <thead>
          <tr>
            <th scope="col">Name</th>
            <th scope="col">Email</th>
            <th scope="col">Status</th>
            <th scope="col">Membership</th>
          </tr>
        </thead>
        <tbody>
          {members.map((user) => (
            <tr key={user.id}>
              <td>{displayName(user)}</td>
              <td>{user.email ?? ""}</td>
              <td>{user.suspended ? "Suspended" : "Active"}</td>
              <td>
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  aria-label={`Remove ${displayName(user)}`}
                  disabled={pending}
                  onClick={() => onRemove(user)}
                >
                  Remove
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableScroll>
  );
}

// The picker lists enabled users who are not members yet (the server refuses the others).
function AddMember({ data, csrfToken, writes }: TeamMembersProps) {
  const [userId, setUserId] = useState("");
  const memberIds = new Set(data.members.map((user) => user.id));
  const candidates = data.users.filter((user) => !user.suspended && !memberIds.has(user.id));

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const user = candidates.find((candidate) => candidate.id === userId);
    if (user === undefined) {
      return;
    }
    void writes.run(
      () => addMember(data.team.id, user.id, csrfToken),
      () => `${displayName(user)} is now a member.`,
    );
  };

  return (
    <form className="panel" aria-labelledby="add-member-heading" onSubmit={submit}>
      <h3 id="add-member-heading">Add member</h3>
      <div className="field">
        <label htmlFor="add-member-user">Person</label>
        <NativeSelect id="add-member-user" value={userId} onChange={(e) => setUserId(e.target.value)}>
          <option value="">Choose a person</option>
          {candidates.map((user) => (
            <option key={user.id} value={user.id}>
              {displayName(user)}
              {user.email ? ` (${user.email})` : ""}
            </option>
          ))}
        </NativeSelect>
      </div>
      <div className="actions">
        <Button type="submit" disabled={writes.pending || userId === ""}>
          Add member
        </Button>
      </div>
    </form>
  );
}
