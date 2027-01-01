// Packet 018: the user screen (AC-16). Change the role, suspend and reactivate.
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { NativeSelect } from "@/components/ui/native-select";

import { type AdminUser, changeRole, listUsers, reactivateUser, suspendUser } from "./adminApi";
import { InactiveOwners } from "./AdminInactiveOwners";
import { AdminNav } from "./AdminNav";
import { type OnSignedOut, type Me, ROLE_LABELS, type Role } from "./api";
import type { Navigate } from "./route";
import { type AdminWrite, useAdminWrite } from "./useAdminWrite";
import { useApiData } from "./useApiData";
import { TableScroll } from "./TableScroll";

const ROLES = Object.keys(ROLE_LABELS) as Role[];

interface AdminUsersProps {
  me: Me;
  navigate: Navigate;
  onSignedOut: OnSignedOut;
  // The App closes the admin screens and re-reads /me (round 4 rule), after an own demotion or
  // an own suspension. adminRequest() reports every 401 and 403 itself.
  onSessionChanged: () => void;
}

export function AdminUsers({ me, navigate, onSignedOut, onSessionChanged }: AdminUsersProps) {
  const { result, reload } = useApiData(listUsers, onSignedOut);
  const writes = useAdminWrite(reload, onSignedOut, onSessionChanged);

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
        <TableScroll label="Users table">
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
                />
              ))}
            </tbody>
          </table>
        </TableScroll>
      )}
      {/* Packet 096 (ON-02, DEC-52.9): read-only, for the handover of owned projects. */}
      <InactiveOwners navigate={navigate} onSignedOut={onSignedOut} />
    </section>
  );
}

interface UserRowProps {
  user: AdminUser;
  me: Me;
  writes: AdminWrite;
}

function UserRow({ user, me, writes }: UserRowProps) {
  const [role, setRole] = useState<Role>(user.role);
  const name = user.name || user.email || "Unnamed user";
  const csrf = me.csrf_token;
  // Round 5: the server's answer tells whether the write ended the user's own admin access.
  // useAdminWrite then reports the loss before anything else and reloads nothing.
  const losesOwnAccess = (saved: AdminUser) =>
    saved.id === me.id && (saved.suspended || saved.role !== "service_administrator");

  const saveRole = async () => {
    const saved = await writes.run(
      () => changeRole(user.id, role, csrf),
      (changed) => `${name} is now ${ROLE_LABELS[changed.role]}.`,
      losesOwnAccess,
    );
    // A refused change shows the server's role again. An accepted one remounts the row.
    if (!saved) {
      setRole(user.role);
    }
  };
  const suspend = () =>
    writes.run(
      () => suspendUser(user.id, csrf),
      () => `${name} is suspended. Their sessions have ended.`,
      losesOwnAccess,
    );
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
          <NativeSelect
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
          </NativeSelect>
          <Button
            variant="outline"
            type="button"
            aria-label={`Save role for ${name}`}
            disabled={writes.pending || role === user.role}
            onClick={() => void saveRole()}
          >
            Save role
          </Button>
        </div>
      </td>
      <td>{user.suspended ? "Suspended" : "Active"}</td>
      <td>
        {user.suspended ? (
          <Button
            variant="outline"
            type="button"
            aria-label={`Reactivate ${name}`}
            disabled={writes.pending}
            onClick={() => void reactivate()}
          >
            Reactivate
          </Button>
        ) : (
          <Button
            variant="outline"
            type="button"
            aria-label={`Suspend ${name}`}
            disabled={writes.pending}
            onClick={() => void suspend()}
          >
            Suspend
          </Button>
        )}
      </td>
    </tr>
  );
}
