// Packet 013 AC1: the URL scheme.
import { expect, test } from "vitest";

import { parseRoute, projectPath } from "./route";

const ID = "0190a000-0000-7000-8000-000000000001";

test.each(["/", "/projects", "/projects/"])("%s is the project list", (path) => {
  expect(parseRoute(path)).toEqual({ name: "projects" });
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
