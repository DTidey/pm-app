// Packet 018 round 3 and round 4 (AC13): every administration request site, table-driven, at
// App level. A 401 takes the signed-out path. A 403, an own role change and an own suspension
// close the admin screens at once (fail closed) while /me is read again. A new admin request
// site belongs in this table.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { ADMIN, DATA, type Handler, adminUser, deferred, json, page, stubApi } from "./testSupport";

const SELF = adminUser(9, "Ada Admin", { id: ADMIN.id, role: "service_administrator" });
const GRACE = adminUser(1, "Grace Hopper", { role: "service_administrator" });
const LINUS = adminUser(2, "Linus", { suspended: true });
const DAN = adminUser(3, "Dan");
const TEAM = { ...DATA, description: null, retired: false };

const USERS = "GET /api/v1/users?limit=200";
const TEAMS = "GET /api/v1/teams?limit=200";
const TEAM_GET = `GET /api/v1/teams/${DATA.id}`;
const MEMBERS = `GET /api/v1/teams/${DATA.id}/memberships?limit=200`;

const DEFAULTS: Record<string, Handler> = {
  [USERS]: () => json(page([SELF, GRACE, LINUS, DAN])),
  [TEAMS]: () => json(page([TEAM])),
  [TEAM_GET]: () => json(TEAM),
  [MEMBERS]: () => json(page([GRACE])),
};

type Screen = "users" | "teams" | "members";

const PATHS: Record<Screen, string> = {
  users: "/admin/users",
  teams: "/admin/teams",
  members: `/admin/teams/${DATA.id}`,
};

interface Site {
  request: string;
  screen: Screen;
  act?: () => Promise<void>;
}

async function click(name: string) {
  fireEvent.click(await screen.findByRole("button", { name }));
}

const SITES: Record<string, Site> = {
  "user list load": { request: USERS, screen: "users" },
  "role change": {
    request: `PATCH /api/v1/users/${GRACE.id}`,
    screen: "users",
    act: async () => {
      fireEvent.change(await screen.findByRole("combobox", { name: "Role for Grace Hopper" }), {
        target: { value: "contributor" },
      });
      await click("Save role for Grace Hopper");
    },
  },
  suspend: { request: `POST /api/v1/users/${GRACE.id}/suspend`, screen: "users", act: () => click("Suspend Grace Hopper") },
  reactivate: { request: `POST /api/v1/users/${LINUS.id}/reactivate`, screen: "users", act: () => click("Reactivate Linus") },
  "team list load": { request: TEAMS, screen: "teams" },
  "team create (TeamForm)": {
    request: "POST /api/v1/teams",
    screen: "teams",
    act: async () => {
      await click("Create team");
      const form = screen.getByRole("form", { name: "Create team" });
      fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "New" } });
      fireEvent.click(within(form).getByRole("button", { name: "Create" }));
    },
  },
  "team edit (TeamForm)": {
    request: `PATCH /api/v1/teams/${DATA.id}`,
    screen: "teams",
    act: async () => {
      await click("Edit Data");
      fireEvent.click(screen.getByRole("button", { name: "Save" }));
    },
  },
  "team retire (RetireConfirmation)": {
    request: `POST /api/v1/teams/${DATA.id}/retire`,
    screen: "teams",
    act: async () => {
      await click("Retire Data");
      await click("Retire team");
    },
  },
  "member screen: team load": { request: TEAM_GET, screen: "members" },
  "member screen: member list load": { request: MEMBERS, screen: "members" },
  "member screen: user list load": { request: USERS, screen: "members" },
  "member add": {
    request: `POST /api/v1/teams/${DATA.id}/memberships`,
    screen: "members",
    act: async () => {
      fireEvent.change(await screen.findByRole("combobox", { name: "Person" }), {
        target: { value: DAN.id },
      });
      await click("Add member");
    },
  },
  "member remove": {
    request: `DELETE /api/v1/teams/${DATA.id}/memberships/${GRACE.id}`,
    screen: "members",
    act: () => click("Remove Grace Hopper"),
  },
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function adminRequests(fetchMock: ReturnType<typeof stubApi>): number {
  return fetchMock.mock.calls.filter(([input]) => /\/api\/v1\/(users|teams)/.test(String(input)))
    .length;
}

// The re-check /me stays pending, so the test sees the closed state that a slow /me gives.
function meThenPending(): Handler {
  const pending = deferred();
  let call = 0;
  return () => (call++ === 0 ? json(ADMIN) : pending.promise);
}

async function expectClosedWhileChecking(fetchMock: ReturnType<typeof stubApi>) {
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  expect(screen.queryByRole("link", { name: "Administration" })).toBeNull();
  expect(screen.queryByRole("heading", { name: /^(Users|Teams|Team .*)$/ })).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
  expect(screen.queryAllByRole("button").map((button) => button.textContent)).toEqual(["Sign out"]);
  const before = adminRequests(fetchMock);
  await act(async () => new Promise((resolve) => setTimeout(resolve, 30)));
  expect(adminRequests(fetchMock)).toBe(before);
}

const CASES = Object.entries(SITES).flatMap(([name, site]) => [
  [name, 401, site] as const,
  [name, 403, site] as const,
]);

test.each(CASES)("%s: answer %i", async (_name, status, site) => {
  window.history.replaceState(null, "", PATHS[site.screen]);
  const answer = status === 401 ? {} : { type: "forbidden" };
  let failed = false;
  const fetchMock = stubApi({
    ...DEFAULTS,
    "GET /api/v1/me": meThenPending(),
    [site.request]: () => {
      failed = true;
      return json(answer, status);
    },
  });
  render(<App />);
  await site.act?.();
  await waitFor(() => expect(failed).toBe(true));
  if (status === 401) {
    expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Checking your access.")).toBeNull();
  } else {
    await expectClosedWhileChecking(fetchMock);
  }
});

// Round 4: an own role change and an own suspension that the server accepts also close the
// screens at once, before /me answers.
test.each([
  [
    "own role change",
    `PATCH /api/v1/users/${SELF.id}`,
    async () => {
      fireEvent.change(await screen.findByRole("combobox", { name: "Role for Ada Admin" }), {
        target: { value: "contributor" },
      });
      await click("Save role for Ada Admin");
    },
  ],
  ["own suspension", `POST /api/v1/users/${SELF.id}/suspend`, () => click("Suspend Ada Admin")],
] as const)("%s closes the admin screens", async (_name, request, action) => {
  window.history.replaceState(null, "", PATHS.users);
  const fetchMock = stubApi({
    ...DEFAULTS,
    "GET /api/v1/me": meThenPending(),
    [request]: () => json({ ...SELF, role: "contributor" }),
  });
  render(<App />);
  await action();
  await expectClosedWhileChecking(fetchMock);
});
