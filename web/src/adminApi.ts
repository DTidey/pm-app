// Packet 018: the administration routes (AC-16). Only service administrators get answers other
// than 403 or 404. The server decides every access question. Round 5: every request goes
// through adminRequest(), which refuses to send while the admin screens are closed and reports
// each 401 and 403 at once.
import { type ApiResult, type Interaction, type Role, currentSession } from "./api";
import { adminRequest } from "./adminSession";

export interface AdminUser {
  id: string;
  name: string;
  email: string | null;
  role: Role;
  suspended: boolean;
}

export interface AdminTeam {
  id: string;
  name: string;
  description: string | null;
  retired: boolean;
}

export interface TeamCreateBody {
  name: string;
  description?: string;
}

export interface TeamUpdateBody {
  name?: string;
  description?: string | null;
}

interface Page<T> {
  items: T[];
  total: number;
  next_cursor: string | null;
}

// The API maximum page size (ARCHITECTURE.md 10.2).
const PAGE_LIMIT = 200;

// Every page of a list, so an administrator sees every user, team and member.
// Packet 051 round 2: every page belongs to the session of the first page.
async function listAll<T>(path: string, interaction: Interaction): Promise<ApiResult<T[]>> {
  const items: T[] = [];
  const session = currentSession();
  let cursor: string | null = null;
  do {
    const after: string = cursor === null ? "" : `&cursor=${encodeURIComponent(cursor)}`;
    const result: ApiResult<Page<T>> = await adminRequest<Page<T>>(
      `${path}?limit=${PAGE_LIMIT}${after}`,
      { interaction, session },
    );
    if (result.kind !== "ok") {
      return result;
    }
    items.push(...result.data.items);
    cursor = result.data.next_cursor;
  } while (cursor !== null);
  return { kind: "ok", data: items };
}

export function listUsers(interaction: Interaction): Promise<ApiResult<AdminUser[]>> {
  return listAll<AdminUser>("/api/v1/users", interaction);
}

export function listTeams(interaction: Interaction): Promise<ApiResult<AdminTeam[]>> {
  return listAll<AdminTeam>("/api/v1/teams", interaction);
}

export function getTeam(teamId: string, interaction: Interaction): Promise<ApiResult<AdminTeam>> {
  return adminRequest<AdminTeam>(`/api/v1/teams/${teamId}`, { interaction });
}

export function listMembers(
  teamId: string,
  interaction: Interaction,
): Promise<ApiResult<AdminUser[]>> {
  return listAll<AdminUser>(`/api/v1/teams/${teamId}/memberships`, interaction);
}

// Every write is a user action (SES-01 item 3) with the CSRF token of the session.
function write<T>(
  path: string,
  method: "POST" | "PATCH" | "DELETE",
  csrfToken: string,
  body?: unknown,
): Promise<ApiResult<T>> {
  return adminRequest<T>(path, { interaction: "user", method, csrfToken, body });
}

export function changeRole(userId: string, role: Role, csrfToken: string) {
  return write<AdminUser>(`/api/v1/users/${userId}`, "PATCH", csrfToken, { role });
}

export function suspendUser(userId: string, csrfToken: string) {
  return write<AdminUser>(`/api/v1/users/${userId}/suspend`, "POST", csrfToken);
}

export function reactivateUser(userId: string, csrfToken: string) {
  return write<AdminUser>(`/api/v1/users/${userId}/reactivate`, "POST", csrfToken);
}

export function createTeam(body: TeamCreateBody, csrfToken: string) {
  return write<AdminTeam>("/api/v1/teams", "POST", csrfToken, body);
}

export function updateTeam(teamId: string, body: TeamUpdateBody, csrfToken: string) {
  return write<AdminTeam>(`/api/v1/teams/${teamId}`, "PATCH", csrfToken, body);
}

export function retireTeam(teamId: string, csrfToken: string) {
  return write<AdminTeam>(`/api/v1/teams/${teamId}/retire`, "POST", csrfToken);
}

export function addMember(teamId: string, userId: string, csrfToken: string) {
  return write<AdminUser>(`/api/v1/teams/${teamId}/memberships`, "POST", csrfToken, {
    user_id: userId,
  });
}

export function removeMember(teamId: string, userId: string, csrfToken: string) {
  return write<undefined>(`/api/v1/teams/${teamId}/memberships/${userId}`, "DELETE", csrfToken);
}
