// Packet 013 AC1: the URL scheme.
import { expect, test } from "vitest";

import {
  adminTeamPath,
  boardReturn,
  isAdminRoute,
  markBoardEntry,
  parseRoute,
  projectOverviewPath,
  projectPath,
  replaceQuery,
  taskPath,
} from "./route";

const ID = "0190a000-0000-7000-8000-000000000001";

test.each(["/projects", "/projects/"])("%s is the project list", (path) => {
  expect(parseRoute(path)).toEqual({ name: "projects" });
});

// Packet 024 AC14 (MY-01): "/" is the landing page, and /my-tasks is My tasks.
test("/ is the landing page, and /my-tasks is My tasks", () => {
  expect(parseRoute("/")).toEqual({ name: "home" });
  expect(parseRoute("/my-tasks")).toEqual({ name: "my-tasks" });
  expect(parseRoute("/my-tasks/")).toEqual({ name: "my-tasks" });
  expect(parseRoute("/my-tasks/x")).toEqual({ name: "not-found" });
});

// Packet 037 AC9 (FND-01): /search is the results page. A term in the address is not read.
test("/search is the search results page", () => {
  expect(parseRoute("/search")).toEqual({ name: "search" });
  expect(parseRoute("/search/")).toEqual({ name: "search" });
  expect(parseRoute("/search/T-1")).toEqual({ name: "not-found" });
});

// Packet 031 (NT-03): /inbox is the inbox. The filter is never in the address.
test("/inbox is the inbox", () => {
  expect(parseRoute("/inbox")).toEqual({ name: "inbox" });
  expect(parseRoute("/inbox/")).toEqual({ name: "inbox" });
  expect(parseRoute("/inbox/x")).toEqual({ name: "not-found" });
});

// Packet 024 AC13 (KX-07): the board marks its own entry and keeps the address
test("markBoardEntry sets the board state and keeps the address", () => {
  window.history.replaceState(null, "", `/projects/${ID}?sort=title&dir=asc&team=${ID}`);
  markBoardEntry({ projectId: ID, query: "sort=title&dir=asc" });
  expect(boardReturn()).toEqual({ projectId: ID, query: "sort=title&dir=asc" });
  expect(window.location.search).toBe(`?sort=title&dir=asc&team=${ID}`);
  window.history.replaceState(null, "", "/");
});

test("a board path with a UUID is the board, with the ID in lower case", () => {
  expect(parseRoute(`/projects/${ID}`)).toEqual({ name: "board", projectId: ID });
  expect(parseRoute(`/projects/${ID.toUpperCase()}/`)).toEqual({ name: "board", projectId: ID });
  expect(projectPath(ID)).toBe(`/projects/${ID}`);
});

// Adversarial: nothing that is not a UUID reaches an API path.
test.each([
  "/projects/abc",
  "/projects/42",
  `/projects/${ID}/board`,
  `/projects/${ID}x`,
  "/projects/..%2Fapi%2Fv1%2Fme",
  "/auth/signed-out",
  "/tasks",
])("%s is not found", (path) => {
  expect(parseRoute(path)).toEqual({ name: "not-found" });
});

// Packet 018 AC13: the administration paths.
test.each(["/admin", "/admin/", "/admin/users", "/admin/users/"])("%s is the user screen", (path) => {
  expect(parseRoute(path)).toEqual({ name: "admin-users" });
});

test.each(["/admin/teams", "/admin/teams/"])("%s is the team screen", (path) => {
  expect(parseRoute(path)).toEqual({ name: "admin-teams" });
});

// Packet 099: the organisation field screen, an admin route.
test.each(["/admin/fields", "/admin/fields/"])("%s is the field screen", (path) => {
  expect(parseRoute(path)).toEqual({ name: "admin-fields" });
  expect(isAdminRoute(parseRoute(path))).toBe(true);
});

test.each(["/admin/fields/x", "/admin/field"])("%s is not the field screen", (path) => {
  expect(parseRoute(path)).toEqual({ name: "not-found" });
});

test("a team path with a UUID is the member screen, with the ID in lower case", () => {
  expect(parseRoute(`/admin/teams/${ID.toUpperCase()}`)).toEqual({ name: "admin-team", teamId: ID });
  expect(adminTeamPath(ID)).toBe(`/admin/teams/${ID}`);
  expect(isAdminRoute(parseRoute(adminTeamPath(ID)))).toBe(true);
  expect(isAdminRoute(parseRoute("/projects"))).toBe(false);
});

// Adversarial: nothing that is not a UUID reaches an admin API path.
test.each([
  "/admin/teams/abc",
  `/admin/teams/${ID}/memberships`,
  "/admin/teams/..%2F..%2Fapi%2Fv1%2Fusers",
  "/admin/users/x",
  "/administration",
  "/admin/projects",
])("%s is not found", (path) => {
  expect(parseRoute(path)).toEqual({ name: "not-found" });
});

// Packet 017 AC15: the sort replaces the query of the current entry. The path stays.
test("replaceQuery replaces the query and keeps the path and the history length", () => {
  window.history.pushState(null, "", "/projects/0190a000-0000-7000-8000-000000000001");
  const length = window.history.length;
  replaceQuery("sort=title&dir=desc");
  expect(window.location.pathname).toBe("/projects/0190a000-0000-7000-8000-000000000001");
  expect(window.location.search).toBe("?sort=title&dir=desc");
  replaceQuery("");
  expect(window.location.search).toBe("");
  expect(window.history.length).toBe(length);
});

// Packet 019 AC16 (KX-07): the stable task address, with the ID in lower case
test("a task path with a UUID is the task page", () => {
  expect(parseRoute(`/tasks/${ID.toUpperCase()}/`)).toEqual({ name: "task", taskId: ID });
  expect(parseRoute(taskPath(ID))).toEqual({ name: "task", taskId: ID });
});

// Packet 019 AC16 adversarial: nothing that is not a UUID reaches a task API path
test.each(["/tasks", "/tasks/abc", `/tasks/${ID}/activity`, "/tasks/..%2Fapi%2Fv1%2Fusers", `/task/${ID}`])(
  "%s is not found",
  (path) => {
    expect(parseRoute(path)).toEqual({ name: "not-found" });
  },
);

// Packet 019 AC16: the board return reads only a project ID and a query string from history
test.each([
  [{ projectId: "p", query: "sort=title&dir=asc" }, { projectId: "p", query: "sort=title&dir=asc" }],
  [{ projectId: "p" }, null],
  [{ projectId: 7, query: "" }, null],
  ["text", null],
  [null, null],
])("boardReturn of %j", (state, expected) => {
  window.history.replaceState(state, "", "/tasks/x");
  expect(boardReturn()).toEqual(expected);
});

// Packet 152 AC1 (DEC-62.1): the project page is /projects/{id}/overview. The board path stays.
test("the overview path of a UUID is the project page, with the ID in lower case", () => {
  expect(parseRoute(`/projects/${ID}/overview`)).toEqual({ name: "project", projectId: ID });
  expect(parseRoute(`/projects/${ID.toUpperCase()}/overview/`)).toEqual({ name: "project", projectId: ID });
  expect(projectOverviewPath(ID)).toBe(`/projects/${ID}/overview`);
  expect(parseRoute(`/projects/${ID}`)).toEqual({ name: "board", projectId: ID });
});

// Packet 152 AC1 adversarial: no other form of the overview path reaches an API path.
test.each([
  "/projects/abc/overview",
  `/projects/${ID}/overview/x`,
  `/projects/${ID}/Overview`,
  `/projects/${ID}/overview//`,
  "/projects/overview",
])("%s is not the project page", (path) => {
  expect(parseRoute(path)).toEqual({ name: "not-found" });
});
