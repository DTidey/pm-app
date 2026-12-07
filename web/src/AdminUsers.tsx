// Packet 018: the user screen (AC-16). Change the role, suspend and reactivate.
import { useState } from "react";

import { type AdminUser, changeRole, listUsers, reactivateUser, suspendUser } from "./adminApi";
import { AdminNav } from "./AdminNav";
import { type Me, ROLE_LABELS, type Role } from "./api";
import type { Navigate } from "./route";
import { type AdminWrite, useAdminWrite, useRefreshOnForbidden } from "./useAdminWrite";
import { useApiData } from "./useApiData";

const ROLES = Object.keys(ROLE_LABELS) as Role[];

interface AdminUsersProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: () => void;
  // Round 2: the App re-reads /me, for example after the user changed their own role.
  onSessionChanged: () => void;
}

export function AdminUsers({ me, navigate, onSignedOut, onSessionChanged }: AdminUsersProps) {
  const { result, reload } = useApiData(listUsers, onSignedOut);
  const writes = useAdminWrite(reload, onSignedOut, onSessionChanged);
  useRefreshOnForbidden(result, onSessionChanged);

  return (
    <section aria-labelledby="admin-users-heading">
      <h2 id="admin-users-heading">Users</h2>
      <AdminNav navigate={navigate} />
      <p role="status">{writes.notice}</p>
      {writes.alert !== "" && <p role="alert">{writes.alert}</p>}
      {result === null && <p>Loading.</p>}
      {result !== null && result.kind !== "ok" && result.kind !== "signed-out" && (
        <p role="alert">The users could not be loaded. Reload the page.</p>
      )}
      {result?.kind === "ok" && (
        <table>
          <thead>
            <tr>
              <th scope="col">Name</th>
              <th scope="col">Email</th>
              <th scope="col">Role</th>
              <th scope="col">Status</th>
              <th scope="col">Access</th>
            </tr>
          </thead>
          <tbody>
            {result.data.map((user) => (
              // The key holds the role, so a reload with a new role resets the select.
              <UserRow
                key={`${user.id}:${user.role}`}
                user={user}
                me={me}
                writes={writes}
                onSessionChanged={onSessionChanged}
              />
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

interface UserRowProps {
  user: AdminUser;
  me: Me;
  writes: AdminWrite;
  onSessionChanged: () => void;
}

function UserRow({ user, me, writes, onSessionChanged }: UserRowProps) {
  const [role, setRole] = useState<Role>(user.role);
  const name = user.name || user.email || "Unnamed user";
  const csrf = me.csrf_token;
  // Round 2: a change to the signed-in user's own role or suspension changes the session.
  const self = user.id === me.id;

  const saveRole = async () => {
    const saved = await writes.run(
      () => changeRole(user.id, role, csrf),
      (changed) => `${name} is now ${ROLE_LABELS[changed.role]}.`,
    );
    // A refused change shows the server's role again. An accepted one remounts the row.
    if (!saved) {
      setRole(user.role);
    } else if (self) {
      onSessionChanged();
    }
  };
  const suspend = async () => {
    const suspended = await writes.run(
      () => suspendUser(user.id, csrf),
      () => `${name} is suspended. Their sessions have ended.`,
    );
    if (suspended && self) {
      onSessionChanged();
    }
  };
  const reactivate = () =>
    writes.run(
      () => reactivateUser(user.id, csrf),
      () => `${name} is active again. They must sign in again.`,
    );

  return (
    <tr>
      <td>{name}</td>
      <td>{user.email ?? ""}</td>
      <td>
        <div className="actions">
          <select
            aria-label={`Role for ${name}`}
            value={role}
            disabled={writes.pending}
            onChange={(event) => setRole(event.target.value as Role)}
          >
            {ROLES.map((value) => (
              <option key={value} value={value}>
                {ROLE_LABELS[value]}
              </option>
            ))}
          </select>
          <button
            type="button"
            aria-label={`Save role for ${name}`}
            disabled={writes.pending || role === user.role}
            onClick={() => void saveRole()}
          >
            Save role
          </button>
        </div>
      </td>
      <td>{user.suspended ? "Suspended" : "Active"}</td>
      <td>
        {user.suspended ? (
          <button
            type="button"
            aria-label={`Reactivate ${name}`}
            disabled={writes.pending}
            onClick={() => void reactivate()}
          >
            Reactivate
          </button>
        ) : (
          <button
            type="button"
            aria-label={`Suspend ${name}`}
            disabled={writes.pending}
            onClick={() => void suspend()}
          >
            Suspend
          </button>
        )}
      </td>
    </tr>
  );
}
