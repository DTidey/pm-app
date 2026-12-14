// Packet 018 AC16, AC17: the member screen. Add and remove members.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminTeamMembers } from "./AdminTeamMembers";
import { ADMIN, PLATFORM, READ_TOKEN, adminUser, bodyOf, callsTo, headersOf, json, page, stubApi, testGate } from "./testSupport";

const TEAM = `GET /api/v1/teams/${PLATFORM.id}`;
const MEMBERS = `GET /api/v1/teams/${PLATFORM.id}/memberships?limit=200`;
const USERS = "GET /api/v1/users?limit=200";
const ADD = `POST /api/v1/teams/${PLATFORM.id}/memberships`;
const TEAM_BODY = { ...PLATFORM, description: "Core services.", retired: false };
const ADA = adminUser(1, "Ada");
const BOB = adminUser(2, "Bob");
const CAROL = adminUser(3, "Carol", { suspended: true });
const DAN = adminUser(4, "Dan");
const REMOVE_ADA = `DELETE /api/v1/teams/${PLATFORM.id}/memberships/${ADA.id}`;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubTeam(members: () => unknown[], extra: Record<string, () => Response> = {}, team = TEAM_BODY) {
  return stubApi({
    [TEAM]: () => json(team),
    [MEMBERS]: () => json(page(members())),
    [USERS]: () => json(page([ADA, BOB, CAROL, DAN])),
    ...extra,
  });
}

function renderMembers() {
  const onSessionChanged = vi.fn<() => void>();
  const onSignedOut = vi.fn<() => void>();
  render(
    <AdminTeamMembers
      teamId={PLATFORM.id}
      me={ADMIN}
      navigate={vi.fn()}
      onSignedOut={onSignedOut}
      onSessionChanged={onSessionChanged}
    />,
  );
  return { onSessionChanged, onSignedOut };
}

function optionNames(): string[] {
  const select = screen.getByRole("combobox", { name: "Person" });
  return within(select).getAllByRole("option").map((option) => option.textContent ?? "");
}

test("shows the team and its members. The picker offers enabled users who are not members", async () => {
  const fetchMock = stubTeam(() => [ADA, CAROL]);
  renderMembers();
  expect(await screen.findByRole("heading", { name: "Team Platform" })).toBeTruthy();
  expect(screen.getByText("Core services.")).toBeTruthy();
  const rows = screen.getAllByRole("row").slice(1).map((row) => within(row).getAllByRole("cell")[0].textContent);
  expect(rows).toEqual(["Ada", "Carol"]);
  expect(within(screen.getByRole("cell", { name: "Carol" }).closest("tr") as HTMLElement).getByText("Suspended")).toBeTruthy();
  expect(optionNames()).toEqual(["Choose a person", "Bob (bob@example.invalid)", "Dan (dan@example.invalid)"]);
  for (const key of [TEAM, MEMBERS, USERS]) {
    expect(headersOf(callsTo(fetchMock, key)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
  }
});

test("Add member sends the user ID with the CSRF token, then reloads the members", async () => {
  let members = [ADA];
  const fetchMock = stubTeam(() => members, {
    [ADD]: () => {
      members = [ADA, BOB];
      return json(BOB, 201);
    },
  });
  renderMembers();
  const add = await screen.findByRole("button", { name: "Add member" });
  expect((add as HTMLButtonElement).disabled).toBe(true);
  fireEvent.change(screen.getByRole("combobox", { name: "Person" }), { target: { value: BOB.id } });
  fireEvent.click(add);
  expect(await screen.findByText("Bob is now a member.")).toBeTruthy();
  const call = callsTo(fetchMock, ADD)[0];
  expect(bodyOf(call)).toEqual({ user_id: BOB.id });
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(await screen.findByRole("cell", { name: "Bob" })).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, MEMBERS)[1])).toEqual(READ_TOKEN);
  expect(optionNames()).toEqual(["Choose a person", "Dan (dan@example.invalid)"]);
});

// Adversarial: removing the only member needs no confirmation and the reload shows no members
test("Remove sends DELETE with the CSRF token. The reload shows the empty team", async () => {
  let members = [ADA];
  const fetchMock = stubTeam(() => members, {
    [REMOVE_ADA]: () => {
      members = [];
      return new Response(null, { status: 204 });
    },
  });
  renderMembers();
  fireEvent.click(await screen.findByRole("button", { name: "Remove Ada" }));
  expect(await screen.findByText("Ada is no longer a member.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, REMOVE_ADA)[0])["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(await screen.findByText("No members.")).toBeTruthy();
});

test("a retired team shows no add form, but members can be removed", async () => {
  stubTeam(() => [ADA], {}, { ...TEAM_BODY, retired: true });
  renderMembers();
  expect(await screen.findByRole("heading", { name: "Team Platform (retired)" })).toBeTruthy();
  expect(screen.getByText("This team is retired. It cannot get new members.")).toBeTruthy();
  expect(screen.queryByRole("form", { name: "Add member" })).toBeNull();
  expect(screen.getByRole("button", { name: "Remove Ada" })).toBeTruthy();
});

// Adversarial: another administrator retired the team after the page loaded. The server refuses
// the add, the alert says why, and the reload shows the retired team.
test("409 team_retired on add shows its message and reloads the retired team", async () => {
  let retired = false;
  stubApi({
    [TEAM]: () => json({ ...TEAM_BODY, retired }),
    [MEMBERS]: () => json(page([ADA])),
    [USERS]: () => json(page([ADA, BOB])),
    [ADD]: () => {
      retired = true;
      return json({ type: "team_retired" }, 409);
    },
  });
  renderMembers();
  fireEvent.change(await screen.findByRole("combobox", { name: "Person" }), { target: { value: BOB.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add member" }));
  expect((await screen.findByRole("alert")).textContent).toBe("The team is retired.");
  expect(await screen.findByRole("heading", { name: "Team Platform (retired)" })).toBeTruthy();
});

test("422 invalid_reference on add shows its message", async () => {
  stubTeam(() => [ADA], { [ADD]: () => json({ type: "invalid_reference" }, 422) });
  renderMembers();
  fireEvent.change(await screen.findByRole("combobox", { name: "Person" }), { target: { value: DAN.id } });
  fireEvent.click(screen.getByRole("button", { name: "Add member" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "This person cannot be added. Only enabled users can join a team.",
  );
});

test("a missing team shows the not-found message and a link to all teams", async () => {
  stubApi({
    [TEAM]: () => json({ type: "not_found" }, 404),
    [MEMBERS]: () => json({ type: "not_found" }, 404),
    [USERS]: () => json(page([ADA])),
  });
  renderMembers();
  expect((await screen.findByRole("alert")).textContent).toBe("The team was not found.");
  expect(screen.getByRole("link", { name: "All teams" }).getAttribute("href")).toBe("/admin/teams");
  await waitFor(() => expect(screen.queryByRole("form")).toBeNull());
});

// Adversarial (CSP-01): member names with HTML are text, in the table and in the picker
test("member and candidate names with HTML show as text", async () => {
  const evil = adminUser(9, "<img src=x onerror=alert(1)>");
  stubApi({
    [TEAM]: () => json({ ...TEAM_BODY, name: "<i>T</i>" }),
    [MEMBERS]: () => json(page([evil])),
    [USERS]: () => json(page([evil, { ...BOB, name: "<b>Bob</b>" }])),
  });
  renderMembers();
  expect(await screen.findByRole("heading", { name: "Team <i>T</i>" })).toBeTruthy();
  expect(screen.getByRole("cell", { name: "<img src=x onerror=alert(1)>" })).toBeTruthy();
  expect(optionNames()[1]).toBe("<b>Bob</b> (bob@example.invalid)");
  expect(document.querySelector("img, b, i")).toBeNull();
});

// Round 2 (AC13): a 403 on the member screen load asks the App to re-read /me
test("a 403 on the member screen asks the App to re-read /me", async () => {
  stubApi({
    [TEAM]: () => json({ type: "forbidden" }, 403),
    [MEMBERS]: () => json({ type: "forbidden" }, 403),
    [USERS]: () => json({ type: "forbidden" }, 403),
  });
  renderMembers();
  // Round 5: each of the three requests reports its own 403 to the gate.
  await waitFor(() => expect(testGate.lost).toHaveBeenCalledTimes(3));
});

// Round 3 (AC13): the three loads answer together. A 404 on the team (a retired team is
// invisible after a demotion) never hides the 403 of the user list, and a 401 beats both.
test.each([
  ["404, 404, 403", [404, 404, 403], "changed"],
  ["404, 403, 401", [404, 403, 401], "signed-out"],
  ["401, 404, 403", [401, 404, 403], "signed-out"],
  ["403, 404, 200", [403, 404, 200], "changed"],
])("team, members, users answering %s", async (_name, [team, members, users], outcome) => {
  const answer = (status: number) =>
    status === 200 ? json(page([ADA])) : json(status === 401 ? {} : { type: "x" }, status);
  stubApi({ [TEAM]: () => answer(team), [MEMBERS]: () => answer(members), [USERS]: () => answer(users) });
  const { onSignedOut } = renderMembers();
  if (outcome === "changed") {
    await waitFor(() => expect(testGate.lost).toHaveBeenCalled());
    expect(onSignedOut).not.toHaveBeenCalled();
    expect(testGate.signedOut).not.toHaveBeenCalled();
  } else {
    await waitFor(() => expect(onSignedOut).toHaveBeenCalledTimes(1));
    expect(testGate.signedOut).toHaveBeenCalledTimes(1);
  }
});
