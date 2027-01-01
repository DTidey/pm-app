// Packet 013: the URL scheme on the History API, without a routing library.
// The page address holds IDs only (DEC-29.5).
import { useCallback, useEffect, useState } from "react";

import { isPositionKey } from "./boardPosition";
import { sessionFrozen } from "./sessionFreeze";

export type Route =
  | { name: "home" }
  | { name: "my-tasks" }
  | { name: "inbox" }
  | { name: "projects" }
  | { name: "search" }
  | { name: "board"; projectId: string }
  | { name: "project"; projectId: string }
  | { name: "team-boards" }
  | { name: "team-board"; teamId: string }
  // Packet 167 (DEC-62.6): the archived task lists of a project and a team.
  | { name: "project-archived"; projectId: string }
  | { name: "team-archived"; teamId: string }
  | { name: "task"; taskId: string }
  | { name: "admin-users" }
  | { name: "admin-teams" }
  | { name: "admin-team"; teamId: string }
  | { name: "admin-fields" }
  | { name: "not-found" };

export const PROJECTS_PATH = "/projects";
// Packet 024 (MY-01): My tasks, also the landing page "/" of Contributors and administrators.
export const MY_TASKS_PATH = "/my-tasks";
// Packet 037 (FND-01): the search results. The term is never in the address (DEC-29.5).
export const SEARCH_PATH = "/search";
// Packet 031 (NT-03): the notification inbox. The filter is never in the address.
export const INBOX_PATH = "/inbox";
// Packet 018: the administration screens.
export const ADMIN_USERS_PATH = "/admin/users";
export const ADMIN_TEAMS_PATH = "/admin/teams";
// Packet 099 (CF-01, DEC-15): the organisation task fields.
export const ADMIN_FIELDS_PATH = "/admin/fields";
// Packet 076 (KB-02): the team boards that the actor can open, and one team board.
export const TEAM_BOARDS_PATH = "/teams";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const BOARD_PATH = /^\/projects\/([^/]+)\/?$/;
// Packet 152 (DEC-62.1): the project page. The board stays at the project path.
const PROJECT_OVERVIEW_PATH = /^\/projects\/([^/]+)\/overview\/?$/;
// Packet 019 (KX-07): the stable address of a task.
const TASK_PATH = /^\/tasks\/([^/]+)\/?$/;
const ADMIN_TEAM_PATH = /^\/admin\/teams\/([^/]+)\/?$/;
const TEAM_BOARD_PATH = /^\/teams\/([^/]+)\/?$/;
// Packet 167 (DEC-62.6): the archived task lists. The address holds the ID only.
const PROJECT_ARCHIVED_PATH = /^\/projects\/([^/]+)\/archived\/?$/;
const TEAM_ARCHIVED_PATH = /^\/teams\/([^/]+)\/archived\/?$/;

// A path with or without one trailing slash.
function isPath(pathname: string, path: string): boolean {
  return pathname === path || pathname === `${path}/`;
}

// The ID of a path that matches `pattern`, in lower case, or null when it is not a UUID.
function idOf(pattern: RegExp, pathname: string): string | null {
  const match = pattern.exec(pathname);
  return match !== null && UUID.test(match[1]) ? match[1].toLowerCase() : null;
}

export function parseRoute(pathname: string): Route {
  if (pathname === "/") {
    return { name: "home" };
  }
  if (isPath(pathname, MY_TASKS_PATH)) {
    return { name: "my-tasks" };
  }
  if (isPath(pathname, PROJECTS_PATH)) {
    return { name: "projects" };
  }
  if (isPath(pathname, SEARCH_PATH)) {
    return { name: "search" };
  }
  if (isPath(pathname, INBOX_PATH)) {
    return { name: "inbox" };
  }
  if (isPath(pathname, "/admin") || isPath(pathname, ADMIN_USERS_PATH)) {
    return { name: "admin-users" };
  }
  if (isPath(pathname, ADMIN_TEAMS_PATH)) {
    return { name: "admin-teams" };
  }
  if (isPath(pathname, ADMIN_FIELDS_PATH)) {
    return { name: "admin-fields" };
  }
  if (isPath(pathname, TEAM_BOARDS_PATH)) {
    return { name: "team-boards" };
  }
  const projectId = idOf(BOARD_PATH, pathname);
  if (projectId !== null) {
    return { name: "board", projectId };
  }
  const overviewId = idOf(PROJECT_OVERVIEW_PATH, pathname);
  if (overviewId !== null) {
    return { name: "project", projectId: overviewId };
  }
  const taskId = idOf(TASK_PATH, pathname);
  if (taskId !== null) {
    return { name: "task", taskId };
  }
  const teamId = idOf(ADMIN_TEAM_PATH, pathname);
  if (teamId !== null) {
    return { name: "admin-team", teamId };
  }
  const boardTeamId = idOf(TEAM_BOARD_PATH, pathname);
  if (boardTeamId !== null) {
    return { name: "team-board", teamId: boardTeamId };
  }
  const archivedProjectId = idOf(PROJECT_ARCHIVED_PATH, pathname);
  if (archivedProjectId !== null) {
    return { name: "project-archived", projectId: archivedProjectId };
  }
  const archivedTeamId = idOf(TEAM_ARCHIVED_PATH, pathname);
  if (archivedTeamId !== null) {
    return { name: "team-archived", teamId: archivedTeamId };
  }
  return { name: "not-found" };
}

export function isAdminRoute(route: Route): boolean {
  return (
    route.name === "admin-users" ||
    route.name === "admin-teams" ||
    route.name === "admin-team" ||
    route.name === "admin-fields"
  );
}

export function adminTeamPath(teamId: string): string {
  return `${ADMIN_TEAMS_PATH}/${teamId}`;
}

export function projectPath(projectId: string): string {
  return `${PROJECTS_PATH}/${projectId}`;
}

export function projectOverviewPath(projectId: string): string {
  return `${projectPath(projectId)}/overview`;
}

// Packet 165 (ON-02): the address fragment of the access section of the project page.
export const ACCESS_HASH = "#project-access";

export function teamBoardPath(teamId: string): string {
  return `${TEAM_BOARDS_PATH}/${teamId}`;
}

export function projectArchivedPath(projectId: string): string {
  return `${projectPath(projectId)}/archived`;
}

export function teamArchivedPath(teamId: string): string {
  return `${teamBoardPath(teamId)}/archived`;
}

export function taskPath(taskId: string): string {
  return `/tasks/${taskId}`;
}

// Packet 019 (KX-07, KX-11): the history state of a task page that the board opened. It holds the
// project ID and the board sort keys only (DEC-29.5), so "Back to board" restores the sort.
// Packet 024: the query also holds the filter keys, never the text (KX-07). The same state on a
// board entry marks a return to the board, so the board restores its text from page memory.
// Packet 079 (KX-07 usable position, DEC-52.15): `position` is the random key of the board visit
// in the session-bound position store (boardPosition.ts). It is no count and no offset.
export interface BoardReturn {
  projectId: string;
  query: string;
  position?: string;
}

// Packet 076 (KX-07): the same history state for a task page that a team board opened. It holds
// the team ID and the board sort and filter keys only (DEC-29.5).
export interface TeamBoardReturn {
  teamId: string;
  query: string;
  position?: string;
}

// Packet 079: the position key of a history state, only when it has the key form.
function positionOf(state: object): { position?: string } {
  const { position } = state as { position?: unknown };
  return isPositionKey(position) ? { position } : {};
}

export type ReturnState = BoardReturn | TeamBoardReturn;

export type Navigate = (path: string, state?: ReturnState) => void;

// Packet 073 round 2 (AT-108.1, DEC-29.5): from a session end until the App commits the next
// view, no screen of the old session writes the history (sessionFreeze.ts). The writes below and
// `navigate()` do nothing then.
// Packet 034 round 4 (PM-33 A, AC-29): every history write that carries a filter or a board
// return names the account that wrote it. After an account switch, an entry of another account
// loses its query and its state before a screen reads them, so B never gets A's filters.
// Round 5 (PM-37 A): undefined until the first confirmed session answer, null when signed out.
let historyAccount: string | null | undefined = undefined;

export function setHistoryAccount(account: string | null): void {
  historyAccount = account;
}

function withAccount(state: unknown): unknown {
  if (typeof historyAccount !== "string") {
    return state;
  }
  const base = typeof state === "object" && state !== null ? state : {};
  return { ...base, account: historyAccount };
}

function entryAccount(): string | null {
  const state: unknown = window.history.state;
  if (typeof state !== "object" || state === null) {
    return null;
  }
  const { account } = state as { account?: unknown };
  return typeof account === "string" ? account : null;
}

// Drop the query and the state of the current entry when another account wrote it, or when an
// account wrote it and the session is confirmed signed out (round 5). Before the first confirmed
// answer, nothing is known, so nothing drops. Returns true when it dropped them.
export function dropForeignEntry(): boolean {
  const owner = entryAccount();
  if (historyAccount === undefined || owner === null || owner === historyAccount) {
    return false;
  }
  window.history.replaceState(null, "", window.location.pathname);
  return true;
}

// The board return of the current history entry, or null when the entry has none.
export function boardReturn(): BoardReturn | null {
  const state: unknown = window.history.state;
  if (typeof state !== "object" || state === null) {
    return null;
  }
  const { projectId, query } = state as Partial<BoardReturn>;
  return typeof projectId === "string" && typeof query === "string"
    ? { projectId, query, ...positionOf(state) }
    : null;
}

// Packet 043 (round 3): the task page keeps the project of the task at its first load in its
// own history entry, merged with the board return. A remount (Back, then Forward) reads it
// again, so a project-link move or a detachment does not lose the board that opened the task.
// The entry holds IDs only (DEC-29.5). Undefined when the entry holds none for this task.
export function taskOpening(taskId: string): string | null | undefined {
  const state: unknown = window.history.state;
  if (typeof state !== "object" || state === null) {
    return undefined;
  }
  const { openingTaskId, openingProjectId } = state as { openingTaskId?: unknown; openingProjectId?: unknown };
  if (openingTaskId !== taskId) {
    return undefined;
  }
  return typeof openingProjectId === "string" || openingProjectId === null ? openingProjectId : undefined;
}

// Packet 076: the team board return of the current history entry, or null when it has none.
export function teamBoardReturn(): TeamBoardReturn | null {
  const state: unknown = window.history.state;
  if (typeof state !== "object" || state === null) {
    return null;
  }
  const { teamId, query } = state as Partial<TeamBoardReturn>;
  return typeof teamId === "string" && typeof query === "string"
    ? { teamId, query, ...positionOf(state) }
    : null;
}

export function rememberTaskOpening(taskId: string, projectId: string | null): void {
  if (sessionFrozen()) {
    return;
  }
  const state: unknown = window.history.state;
  const base = typeof state === "object" && state !== null ? state : {};
  const next = { ...base, openingTaskId: taskId, openingProjectId: projectId };
  window.history.replaceState(withAccount(next), "", window.location.href);
}

// Packet 024: the board marks its own history entry before it opens a task, so the browser Back
// button is a return (KX-07). The address does not change.
export function markBoardEntry(state: ReturnState): void {
  if (sessionFrozen()) {
    return;
  }
  window.history.replaceState(withAccount(state), "", window.location.href);
}

// Packet 017 (KX-11): the board keeps its sort in the query of the current address. The entry
// is replaced, not added, so Back still leaves the board. The path stays the same.
export function replaceQuery(query: string): void {
  if (sessionFrozen()) {
    return;
  }
  const path = window.location.pathname;
  const state = withAccount(window.history.state);
  window.history.replaceState(state, "", query === "" ? path : `${path}?${query}`);
}

// The current route, and a navigate function that adds a history entry. Back and Forward
// fire `popstate`, which updates the route.
// Packet 024, review round 2: the third value counts the visits. Each navigation and each Back or
// Forward adds 1, also when only the query changes. A screen that reads its state from the query
// (My tasks) uses it as its key, so it reads the address again. `replaceQuery()` adds nothing.
export function useRoute(): [Route, Navigate, number] {
  const [location, setLocation] = useState(() => ({ pathname: window.location.pathname, visit: 0 }));

  useEffect(() => {
    const onPopState = () => {
      // Round 4: before a screen reads the address, an entry of another account loses its query.
      dropForeignEntry();
      setLocation((current) => ({ pathname: window.location.pathname, visit: current.visit + 1 }));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const navigate = useCallback((path: string, state?: ReturnState) => {
    if (sessionFrozen()) {
      return;
    }
    window.history.pushState(withAccount(state ?? null), "", path);
    setLocation((current) => ({ pathname: window.location.pathname, visit: current.visit + 1 }));
  }, []);

  return [parseRoute(location.pathname), navigate, location.visit];
}
