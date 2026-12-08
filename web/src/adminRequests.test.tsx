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

// The admin requests that opening each screen sends.
const INITIAL_LOADS: Record<Screen, number> = { users: 1, teams: 1, members: 3 };

// The first /me says administrator. The re-check /me stays pending until the test answers it.
function meThenPending() {
  const recheck = deferred();
  let call = 0;
  const handler: Handler = () => (call++ === 0 ? json(ADMIN) : recheck.promise);
  return { handler, recheck };
}

function expectClosed() {
  expect(screen.getByText("Checking your access.")).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Administration" })).toBeNull();
  expect(screen.queryByRole("heading", { name: /^(Users|Teams|Team .*)$/ })).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
  // Packet 037: the user bar also holds the search form, which is not an admin control.
  expect(screen.queryAllByRole("button").map((button) => button.textContent)).toEqual(["Search", "Sign out"]);
}

// Round 5: counted from the start. After the loss, no admin request goes out: the total stays
// at the screen's first loads plus the failing write, if there is one.
async function expectNoRequestAfterLoss(fetchMock: ReturnType<typeof stubApi>, total: number) {
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  expectClosed();
  expect(adminRequests(fetchMock)).toBe(total);
  await act(async () => window.dispatchEvent(new Event("focus")));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 30)));
  expect(adminRequests(fetchMock)).toBe(total);
}

const CASES = Object.entries(SITES).flatMap(([name, site]) => [
  [name, 401, site] as const,
  [name, 403, site] as const,
]);

test.each(CASES)("%s: answer %i", async (_name, status, site) => {
  window.history.replaceState(null, "", PATHS[site.screen]);
  const answer = status === 401 ? {} : { type: "forbidden" };
  let failures = 0;
  const me = meThenPending();
  const fetchMock = stubApi({
    ...DEFAULTS,
    "GET /api/v1/me": me.handler,
    // One failing answer. After a successful re-check the server answers normally again.
    [site.request]: (init) => (failures++ === 0 ? json(answer, status) : DEFAULTS[site.request]?.(init) ?? json({})),
  });
  render(<App />);
  await site.act?.();
  await waitFor(() => expect(failures).toBe(1));
  if (status === 401) {
    expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Checking your access.")).toBeNull();
    return;
  }
  const total = INITIAL_LOADS[site.screen] + (site.act === undefined ? 0 : 1);
  await expectNoRequestAfterLoss(fetchMock, total);
  // Only a successful administrator /me reopens the screen, which then loads again.
  await act(async () => me.recheck.resolve(json(ADMIN)));
  await waitFor(() => expect(screen.queryByText("Checking your access.")).toBeNull());
  expect(screen.getByRole("link", { name: "Administration" })).toBeTruthy();
  await waitFor(() => expect(adminRequests(fetchMock)).toBeGreaterThan(total));
});

// Round 4 and round 5: an own role change and an own suspension that the server accepts close
// the screens at once. No reload or other admin request follows, also after /me answers.
test.each([
  [
    "own role change",
    `PATCH /api/v1/users/${SELF.id}`,
    { ...SELF, role: "contributor" },
    async () => {
      fireEvent.change(await screen.findByRole("combobox", { name: "Role for Ada Admin" }), {
        target: { value: "contributor" },
      });
      await click("Save role for Ada Admin");
    },
  ],
  [
    "own suspension",
    `POST /api/v1/users/${SELF.id}/suspend`,
    { ...SELF, suspended: true },
    () => click("Suspend Ada Admin"),
  ],
] as const)("%s closes the admin screens and sends nothing more", async (_name, request, saved, action) => {
  window.history.replaceState(null, "", PATHS.users);
  const me = meThenPending();
  const fetchMock = stubApi({
    ...DEFAULTS,
    "GET /api/v1/me": me.handler,
    [request]: () => json(saved),
  });
  render(<App />);
  await action();
  await expectNoRequestAfterLoss(fetchMock, INITIAL_LOADS.users + 1);
  await act(async () => me.recheck.resolve(json({ ...ADMIN, role: "contributor" })));
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(adminRequests(fetchMock)).toBe(INITIAL_LOADS.users + 1);
});
