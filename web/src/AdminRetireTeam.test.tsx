// Packet 096 AC7 and AC10: the team retirement checklist (DEC-41.1, BK-02) and the read-only list
// of projects with an inactive owner (ON-02, DEC-52.9).
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminTeamMembers } from "./AdminTeamMembers";
import { AdminUsers } from "./AdminUsers";
import { ADMIN, DATA, PLATFORM, adminUser, bodyOf, callsTo, json, page, stubApi } from "./testSupport";

const TEAM = `GET /api/v1/teams/${PLATFORM.id}`;
const MEMBERS = `GET /api/v1/teams/${PLATFORM.id}/memberships?limit=200`;
const USERS = "GET /api/v1/users?limit=200";
const TEAMS = "GET /api/v1/teams?limit=200";
const OUTSTANDING = `GET /api/v1/teams/${PLATFORM.id}/outstanding-tasks?limit=100`;
const PREVIEW = "POST /api/v1/tasks/bulk/preview";
const WRITE = "POST /api/v1/tasks/bulk";
const RETIRE = `POST /api/v1/teams/${PLATFORM.id}/retire`;
const INACTIVE = "GET /api/v1/admin/inactive-owner-projects?limit=200";
const TEAM_BODY = { ...PLATFORM, description: null, retired: false };
const LEGACY = { id: "0190b000-0000-7000-8000-000000000003", name: "Legacy", description: null, retired: true };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function task(n: number) {
  return {
    id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    display_id: `T-${n}`,
    title: `Task ${n}`,
    status: "todo",
    project: n === 1 ? null : { id: "p", display_id: "P-1", name: "Website" },
    change_revision: n + 10,
  };
}

function answers(...bodies: [unknown, number?][]) {
  let index = 0;
  return () => {
    const [body, status] = bodies[Math.min(index++, bodies.length - 1)];
    return json(body, status ?? 200);
  };
}

function renderTeam() {
  render(
    <AdminTeamMembers
      teamId={PLATFORM.id}
      me={ADMIN}
      navigate={vi.fn()}
      onSignedOut={vi.fn()}
      onSessionChanged={vi.fn()}
    />,
  );
}

function bulkItem(n: number, revision: number) {
  return { task_id: task(n).id, display_id: `T-${n}`, change_revision: revision, changed: true, team: DATA, assignees: [] };
}

test("dec41.1 the checklist moves the selected tasks to another team, repeats, then retires", async () => {
  const [one, two] = [task(1), task(2)];
  const preview = { action: "change_team", count: 2, changed_count: 2, items: [bulkItem(1, 11), bulkItem(2, 12)] };
  const fetchMock = stubApi({
    [TEAM]: answers([TEAM_BODY], [{ ...TEAM_BODY, retired: true }]),
    [MEMBERS]: () => json(page([])),
    [USERS]: () => json(page([])),
    [TEAMS]: () => json(page([TEAM_BODY, { ...DATA, description: null, retired: false }, LEGACY])),
    [OUTSTANDING]: answers([page([one, two])], [page([])]),
    [PREVIEW]: () => json(preview),
    [WRITE]: () => json({ ...preview, items: [bulkItem(1, 12), bulkItem(2, 13)] }),
    [RETIRE]: () => json({ ...TEAM_BODY, retired: true }),
  });
  renderTeam();
  // The checklist sends no request before it opens, so the packet 018 screen keeps its requests.
  fireEvent.click(await screen.findByRole("button", { name: "Open the retirement checklist" }));
  expect(await screen.findByText("2 outstanding tasks. 0 selected.")).toBeTruthy();
  const destination = screen.getByLabelText("Move to team");
  await within(destination).findByRole("option", { name: "Data" });
  // DEC-43: no retired team and not this team
  expect(within(destination).queryByRole("option", { name: "Legacy" })).toBeNull();
  expect(within(destination).queryByRole("option", { name: "Platform" })).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Select the first 2 shown" }));
  fireEvent.change(destination, { target: { value: DATA.id } });
  fireEvent.click(screen.getByRole("button", { name: "Preview move" }));
  const dialog = await screen.findByRole("dialog");
  expect(bodyOf(callsTo(fetchMock, PREVIEW)[0])).toEqual({
    action: "change_team",
    team_id: DATA.id,
    task_ids: [one.id, two.id],
  });
  fireEvent.click(within(dialog).getByRole("button", { name: "Confirm" }));
  await screen.findByText("2 of 2 tasks moved.");
  expect(bodyOf(callsTo(fetchMock, WRITE)[0])).toMatchObject({ change_revisions: [11, 12] });
  await screen.findByText("No outstanding tasks.");
  fireEvent.click(screen.getByRole("button", { name: "Retire team" }));
  await screen.findByText("Team Platform is retired.");
  await waitFor(() => expect(screen.queryByRole("button", { name: "Retire team" })).toBeNull());
});

test("dec41.1 a retirement with outstanding work shows the conflict and reloads the list", async () => {
  const fetchMock = stubApi({
    [TEAM]: () => json(TEAM_BODY),
    [MEMBERS]: () => json(page([])),
    [USERS]: () => json(page([])),
    [TEAMS]: () => json(page([TEAM_BODY])),
    [OUTSTANDING]: answers([page([])], [page([task(3)])]),
    [RETIRE]: () => json({ type: "team_has_outstanding_work", title: "t", status: 409 }, 409),
  });
  renderTeam();
  fireEvent.click(await screen.findByRole("button", { name: "Open the retirement checklist" }));
  await screen.findByText("No outstanding tasks.");
  expect(screen.queryByText("No other active team exists. Create a team first.")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Retire team" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The team has open tasks. Finish them before you retire the team.",
  );
  await screen.findByText("1 outstanding task. 0 selected.");
  expect(callsTo(fetchMock, OUTSTANDING)).toHaveLength(2);
  expect(screen.getByText("No other active team exists. Create a team first.")).toBeTruthy();
});

// Review round 4: a reload that no longer lists a selected task removes it. The count and the cap
// of 100 then read the loaded tasks only.
test("dec41.1 a reload without a selected task drops it from the count and the cap", async () => {
  const first = Array.from({ length: 100 }, (_, n) => task(n + 1));
  const second = [...first.slice(1), task(101)];
  stubApi({
    [TEAM]: () => json(TEAM_BODY),
    [MEMBERS]: () => json(page([])),
    [USERS]: () => json(page([])),
    [TEAMS]: () => json(page([TEAM_BODY, { ...DATA, description: null, retired: false }])),
    [OUTSTANDING]: answers([page(first, "c1", 101)], [page(second, "c2", 100)]),
    [RETIRE]: () => json({ type: "team_has_outstanding_work", title: "t", status: 409 }, 409),
  });
  renderTeam();
  fireEvent.click(await screen.findByRole("button", { name: "Open the retirement checklist" }));
  await screen.findByText("101 outstanding tasks. 0 selected.");
  fireEvent.click(screen.getByRole("button", { name: "Select the first 100 shown" }));
  await screen.findByText("101 outstanding tasks. 100 selected.");
  fireEvent.click(screen.getByRole("button", { name: "Retire team" }));
  // The 409 reload no longer lists T-1. T-101 is new and not selected.
  await screen.findByText("100 outstanding tasks. 99 selected.");
  expect(screen.getByText("1 selected task is no longer shown. It left the selection.")).toBeTruthy();
  const last = screen.getByRole("checkbox", { name: "Select T-101" }) as HTMLInputElement;
  expect(last.checked).toBe(false);
  expect(last.disabled).toBe(false); // 99 loaded selected tasks: the cap has room
  fireEvent.click(last);
  await screen.findByText("100 outstanding tasks. 100 selected.");
  expect((screen.getByRole("checkbox", { name: "Select T-2" }) as HTMLInputElement).checked).toBe(true);
}, 30_000);

test("dec41.1 a retired team has no checklist", async () => {
  stubApi({
    [TEAM]: () => json({ ...TEAM_BODY, retired: true }),
    [MEMBERS]: () => json(page([])),
    [USERS]: () => json(page([])),
  });
  renderTeam();
  await screen.findByText("This team is retired. It cannot get new members.");
  expect(screen.queryByRole("heading", { name: "Retire team" })).toBeNull();
});

test("on02 the users page lists the projects with an inactive owner, read-only", async () => {
  const owner = adminUser(5, "Sam Suspended", { suspended: true });
  const fetchMock = stubApi({
    [USERS]: () => json(page([owner])),
    [INACTIVE]: () =>
      json(
        page([
          {
            id: "0190e000-0000-7000-8000-000000000001",
            display_id: "P-3",
            name: "Website",
            lifecycle_status: "active",
            archived: false,
            owner: { id: owner.id, name: "Sam Suspended" },
            owner_state: "suspended",
          },
          {
            id: "0190e000-0000-7000-8000-000000000002",
            display_id: "P-4",
            name: "Old pilot",
            lifecycle_status: "completed",
            archived: true,
            owner: { id: "v", name: "" },
            owner_state: "not_contributor",
          },
        ]),
      ),
  });
  render(<AdminUsers me={ADMIN} navigate={vi.fn()} onSignedOut={vi.fn()} onSessionChanged={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Show the projects" }));
  const section = screen.getByRole("region", { name: "Projects with an inactive owner" });
  const rows = (await within(section).findAllByRole("row")).slice(1);
  expect(callsTo(fetchMock, INACTIVE)).toHaveLength(1);
  const texts = rows.map((row) => row.textContent);
  expect(texts).toHaveLength(2);
  expect(texts).toContain("Website (P-3)ActiveSam SuspendedSuspendedWebsite: Transfer owner");
  expect(texts).toContain("Old pilot (P-4)Completed, archivedUnnamed userNot a ContributorOld pilot: Transfer owner");
  // No write control. Packet 165 (ON-02, DEC-52.9): each row links to the access section.
  expect(screen.queryByRole("button", { name: /transfer/i })).toBeNull();
  expect(within(section).getAllByRole("link").map((link) => link.textContent)).toEqual([
    "Website: Transfer owner",
    "Old pilot: Transfer owner",
  ]);
});

// AT-143.13 (ON-02, DEC-52.9): the list of AT-143.12 offers no control of any kind. It has no
// button, link, form field, menu or editable cell, so nothing on it changes a project or its
// owner. The users table of the same page keeps its own controls.
test("AT-143.13: the inactive-owner list offers no control that changes a project or its owner", async () => {
  const owner = adminUser(5, "Sam Suspended", { suspended: true });
  const project = (n: number, name: string) => ({
    id: `0190e000-0000-7000-8000-00000000000${n}`,
    display_id: `P-${n}`,
    name,
    lifecycle_status: "active",
    archived: false,
    owner: { id: owner.id, name: "Sam Suspended" },
    owner_state: "suspended",
  });
  stubApi({
    [USERS]: () => json(page([owner])),
    [INACTIVE]: () => json(page([project(3, "Website"), project(4, "Intranet")])),
  });
  render(<AdminUsers me={ADMIN} navigate={vi.fn()} onSignedOut={vi.fn()} onSessionChanged={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Show the projects" }));
  const section = screen.getByRole("region", { name: "Projects with an inactive owner" });
  expect((await within(section).findAllByRole("row")).slice(1)).toHaveLength(2);
  for (const role of ["button", "textbox", "checkbox", "combobox", "radio", "switch", "menu", "menuitem", "spinbutton", "slider"]) {
    expect(within(section).queryAllByRole(role)).toEqual([]);
  }
  const controls = section.querySelectorAll("button, input, select, textarea, form, [contenteditable], [onclick]");
  expect([...controls]).toEqual([]);
  // Packet 165 (ON-02, DEC-52.9): the only links open the access section of each project. A
  // link changes nothing: the transfer happens there, after its confirmation.
  const links = within(section).getAllByRole("link");
  expect(links.map((link) => link.getAttribute("href"))).toEqual([
    `/projects/${project(3, "Website").id}/overview#project-access`,
    `/projects/${project(4, "Intranet").id}/overview#project-access`,
  ]);
  // Positive control: the users table outside the list has its controls.
  expect(screen.getAllByRole("button").length).toBeGreaterThan(0);
});
