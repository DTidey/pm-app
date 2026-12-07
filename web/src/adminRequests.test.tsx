// Packet 018 round 3 (AC13): every administration request site, table-driven. A 401 calls
// onSignedOut and never onSessionChanged. A 403 calls onSessionChanged and never onSignedOut.
// A new admin request site belongs in this table.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminTeamMembers } from "./AdminTeamMembers";
import { AdminTeams } from "./AdminTeams";
import { AdminUsers } from "./AdminUsers";
import { ADMIN, DATA, type Handler, adminUser, json, page, stubApi } from "./testSupport";

const GRACE = adminUser(1, "Grace Hopper", { role: "service_administrator" });
const LINUS = adminUser(2, "Linus", { suspended: true });
const DAN = adminUser(3, "Dan");
const TEAM = { ...DATA, description: null, retired: false };

const USERS = "GET /api/v1/users?limit=200";
const TEAMS = "GET /api/v1/teams?limit=200";
const TEAM_GET = `GET /api/v1/teams/${DATA.id}`;
const MEMBERS = `GET /api/v1/teams/${DATA.id}/memberships?limit=200`;

const DEFAULTS: Record<string, Handler> = {
  [USERS]: () => json(page([GRACE, LINUS, DAN])),
  [TEAMS]: () => json(page([TEAM])),
  [TEAM_GET]: () => json(TEAM),
  [MEMBERS]: () => json(page([GRACE])),
};

type Screen = "users" | "teams" | "members";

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
});

function renderScreen(which: Screen) {
  const props = { me: ADMIN, navigate: vi.fn(), onSignedOut: vi.fn(), onSessionChanged: vi.fn() };
  if (which === "users") render(<AdminUsers {...props} />);
  if (which === "teams") render(<AdminTeams {...props} />);
  if (which === "members") render(<AdminTeamMembers teamId={DATA.id} {...props} />);
  return props;
}

const CASES = Object.entries(SITES).flatMap(([name, site]) => [
  [name, 401, site] as const,
  [name, 403, site] as const,
]);

test.each(CASES)("%s: answer %i", async (_name, status, site) => {
  const answer = status === 401 ? {} : { type: "forbidden" };
  // A load answers once with the failure. Later reloads answer normally.
  let failed = false;
  stubApi({
    ...DEFAULTS,
    [site.request]: (init) => {
      if (site.act === undefined && failed) {
        return DEFAULTS[site.request](init);
      }
      failed = true;
      return json(answer, status);
    },
  });
  const props = renderScreen(site.screen);
  await site.act?.();
  await waitFor(() => expect(failed).toBe(true));
  if (status === 401) {
    await waitFor(() => expect(props.onSignedOut).toHaveBeenCalled());
    expect(props.onSessionChanged).not.toHaveBeenCalled();
  } else {
    await waitFor(() => expect(props.onSessionChanged).toHaveBeenCalled());
    expect(props.onSignedOut).not.toHaveBeenCalled();
  }
});
