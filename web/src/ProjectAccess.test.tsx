// Packet 165 AC10 to AC13: the access section of the project page (spec 147 section d, I4-11).
// AT-14 (grant management), AT-19 and AT-143 (owner transfer screen), AC-12 (only the owner and
// administrators), CON-01 (conflict), DEC-62.15 (retryable 503), AC-29 (live purge).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { AdminUsers } from "./AdminUsers";
import type { Me } from "./api";
import { LiveClient } from "./live";
import { LiveContext } from "./liveContext";
import { FakeServer } from "./liveTestSupport";
import { ProjectOverview } from "./ProjectOverview";
import { ProjectPurgeContext, ProjectPurges } from "./projectPurge";
import {
  ADMIN,
  CONTRIBUTOR,
  OWNER,
  PROJECT_ID,
  VIEWER,
  bodyOf,
  callsTo,
  headersOf,
  json,
  NOT_RATED_RAG,
  page,
  stubApi,
} from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const BASE = `/api/v1/projects/${PROJECT_ID}`;
const GRANT = { id: "g1", grantee_type: "team", grantee: { id: "t1", name: "Data" } };
const VIEW = {
  id: PROJECT_ID,
  display_id: "P-7",
  name: "Website relaunch",
  owner: OWNER,
  visibility: "organisation",
  lifecycle_status: "active",
  archived: false,
  description: null,
  start_date: null,
  target_date: null,
  priority: "high",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
  rag: NOT_RATED_RAG,
};
const MANAGED = { ...VIEW, revision: 3, grants: [GRANT] };
const RESTRICTED = { ...MANAGED, visibility: "restricted" };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
const SAM = { id: "u-sam", name: "Sam Contributor" };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

function renderPage(me: Me = OWNER_ME) {
  render(<ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function reads(...answers: object[]) {
  let index = 0;
  return () => json(answers[Math.min(index++, answers.length - 1)]);
}

async function section() {
  return screen.findByRole("region", { name: "Access" });
}

function dialog() {
  return screen.getByRole("dialog");
}

function click(name: string | RegExp, within_: HTMLElement | null = null) {
  const scope = within_ === null ? screen : within(within_);
  fireEvent.click(scope.getByRole("button", { name }));
}

async function search(label: string, text: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value: text } });
  click("Search", screen.getByLabelText(label).closest(".field") as HTMLElement);
}

// AC10 (AC-12, AT-14 negative access): a Portfolio viewer and a Contributor who is not the owner get
// the viewer schema. The page shows no access section, no grant list and no access control
test("AT-14.20: viewers and other Contributors see no access controls", async () => {
  for (const me of [VIEWER, CONTRIBUTOR]) {
    stubApi({ [READ]: () => json(VIEW) });
    renderPage(me);
    await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
    expect(screen.queryByRole("region", { name: "Access" })).toBeNull();
    expect(screen.queryByRole("button", { name: /Transfer owner|Restrict|Remove access/ })).toBeNull();
    cleanup();
  }
});

// AC10 (AC-12, AC-03): the owner and an administrator see the visibility, the grants and the
// owner. On an organisation project the section says that grants take effect when restricted
test("AT-14.18, AT-14.19: the owner and an administrator see the access section", async () => {
  for (const me of [OWNER_ME, ADMIN]) {
    stubApi({ [READ]: () => json(MANAGED) });
    renderPage(me);
    const access = await section();
    expect(within(access).getByText(/Every user of the organisation can read the project/)).toBeTruthy();
    expect(within(access).getByText("Grants take effect when the project is restricted.")).toBeTruthy();
    const grants = within(access).getByRole("list", { name: "Grants" });
    expect(within(grants).getByRole("listitem").textContent).toContain("TeamData");
    expect(within(access).getByRole("button", { name: "Transfer owner" })).toBeTruthy();
    expect(within(access).getByRole("button", { name: "Restrict the project" })).toBeTruthy();
    cleanup();
  }
});

// AT-14.18 to AT-14.20 on a restricted project (AC-12, AC-03): the owner sees the grant list and
// the controls, with no note about organisation visibility. Viewers and other Contributors who
// read the project through a grant see no access section
test("AT-14.18 to AT-14.20: the access section of a restricted project", async () => {
  for (const me of [VIEWER, CONTRIBUTOR]) {
    stubApi({ [READ]: () => json({ ...VIEW, visibility: "restricted" }) });
    renderPage(me);
    await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
    expect(screen.queryByRole("region", { name: "Access" })).toBeNull();
    expect(screen.queryByRole("button", { name: /Transfer owner|Open to the organisation|Remove access/ })).toBeNull();
    cleanup();
  }
  stubApi({ [READ]: () => json(RESTRICTED) });
  renderPage();
  const access = await section();
  expect(within(access).getByText(/Only the owner, the administrators and the grants below give access/)).toBeTruthy();
  expect(within(access).queryByText("Grants take effect when the project is restricted.")).toBeNull();
  expect(within(within(access).getByRole("list", { name: "Grants" })).getByRole("listitem").textContent).toContain("Data");
  for (const name of ["Remove access of Data", "Open to the organisation", "Transfer owner", "Search"]) {
    expect(within(access).getByRole("button", { name })).toBeTruthy();
  }
});

// LIF-03 (AC-12): access management works on an archived project. The page shows it as archived,
// and the access controls stay
test("LIF-03: an archived project keeps the access controls", async () => {
  stubApi({ [READ]: () => json({ ...MANAGED, archived: true }) });
  renderPage();
  const access = await section();
  expect(screen.getByText("Project archived")).toBeTruthy();
  for (const name of ["Remove access of Data", "Restrict the project", "Transfer owner", "Search"]) {
    expect(within(access).getByRole("button", { name })).toBeTruthy();
  }
});

// AC11 (AT-14, AC-12): the owner searches users and adds a grant. The request names the user. The
// page reads the project again, and the status names the grantee
test("AT-14: the owner adds a user grant through the search", async () => {
  const fetchMock = stubApi({
    [READ]: reads(MANAGED, { ...MANAGED, grants: [GRANT, { id: "g2", grantee_type: "user", grantee: SAM }] }),
    [`GET ${BASE}/grant-candidates?kind=user&q=sam`]: () => json(page([SAM])),
    [`POST ${BASE}/grants`]: () => json({ id: "g2", grantee_type: "user", grantee: SAM }, 201),
  });
  renderPage();
  await section();
  await search("Find a user", "sam");
  click("Add Sam Contributor", await screen.findByRole("list", { name: "Find a user results" }));
  await screen.findByText("Access granted to the user Sam Contributor.");
  expect(bodyOf(callsTo(fetchMock, `POST ${BASE}/grants`)[0])).toEqual({ user_id: SAM.id });
  expect(headersOf(callsTo(fetchMock, `POST ${BASE}/grants`)[0])["X-PM-Interaction"]).toBe("user");
  await waitFor(() => expect(within(screen.getByRole("list", { name: "Grants" })).getAllByRole("listitem")).toHaveLength(2));
});

// AC11 (AT-14, DEC-32.1): a team grant names the team. A duplicate (409 grant_exists) and a retired
// team (409 team_retired) show their cause, and nothing else changes
test("AT-14: a team grant, a duplicate and a retired team", async () => {
  let answer = 0;
  const answers = [json({ type: "grant_exists" }, 409), json({ type: "team_retired" }, 409)];
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [`GET ${BASE}/grant-candidates?kind=team&q=da`]: () => json(page([{ id: "t1", name: "Data" }])),
    [`POST ${BASE}/grants`]: () => answers[answer++],
  });
  renderPage();
  await section();
  fireEvent.change(screen.getByLabelText("Grant access to"), { target: { value: "team" } });
  await search("Find a team", "da");
  const results = await screen.findByRole("list", { name: "Find a team results" });
  click("Add Data", results);
  await screen.findByText("This user or team already has a grant.");
  click("Add Data", results);
  await screen.findByText("The team is retired. Choose another team.");
  expect(bodyOf(callsTo(fetchMock, `POST ${BASE}/grants`)[0])).toEqual({ team_id: "t1" });
});

// AC11 (AT-14): the removal asks first, then deletes the grant and reads the project again
test("AT-14: the owner removes a grant after the confirmation", async () => {
  const fetchMock = stubApi({
    [READ]: reads(MANAGED, { ...MANAGED, grants: [] }),
    [`DELETE ${BASE}/grants/g1`]: () => new Response(null, { status: 204 }),
  });
  renderPage();
  await section();
  click("Remove access of Data");
  expect(within(dialog()).getByText(/Remove the grant of the team Data\?/)).toBeTruthy();
  click("Remove access", dialog());
  await screen.findByText("Access removed from the team Data.");
  expect(callsTo(fetchMock, `DELETE ${BASE}/grants/g1`)).toHaveLength(1);
  await screen.findByText("No grants.");
});

// AC11 (DEC-62.15): a removal behind a long lock gets the retryable 503. The dialog stays open with
// the retry message, and a second press succeeds
test("a 503 retry keeps the removal dialog, and a retry succeeds", async () => {
  let calls = 0;
  stubApi({
    [READ]: () => json(MANAGED),
    [`DELETE ${BASE}/grants/g1`]: () =>
      ++calls === 1 ? json({ type: "write_conflict_retry" }, 503) : new Response(null, { status: 204 }),
  });
  renderPage();
  await section();
  click("Remove access of Data");
  click("Remove access", dialog());
  expect(await within(dialog()).findByText("The server was busy, and nothing changed. Try again.")).toBeTruthy();
  click("Remove access", dialog());
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
});

// AC12 (AC-03, spec 147 section d): the confirmation of a change to restricted names the grants
// that keep access and says that every other user loses it. It shows no count. The request sends
// the revision of the read in If-Match
test("the visibility change names the grants that keep access", async () => {
  const fetchMock = stubApi({
    [READ]: reads(MANAGED, RESTRICTED),
    [`PUT ${BASE}/visibility`]: () => json({ ...RESTRICTED, revision: 4 }),
  });
  renderPage();
  await section();
  click("Restrict the project");
  const text = within(dialog()).getByText(/After the change/).textContent ?? "";
  expect(text).toContain("these grants: the team Data");
  expect(text).toContain("Every other user loses access");
  expect(text).not.toMatch(/\d+ users?/);
  click("Change to Restricted", dialog());
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  const call = callsTo(fetchMock, `PUT ${BASE}/visibility`)[0];
  expect(bodyOf(call)).toEqual({ visibility: "restricted" });
  expect(headersOf(call)["If-Match"]).toBe('"3"');
});

// AC12 (CON-01): a stale revision gets 409. The dialog stays with the conflict message, and the page
// reads the project again
test("a visibility conflict keeps the dialog and reads the project again", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [`PUT ${BASE}/visibility`]: () => json({ type: "revision_conflict", current: MANAGED }, 409),
  });
  renderPage();
  await section();
  await waitFor(() => expect(callsTo(fetchMock, READ).length).toBeGreaterThan(0));
  const before = callsTo(fetchMock, READ).length;
  click("Restrict the project");
  click("Change to Restricted", dialog());
  expect(await within(dialog()).findByText(/The project changed while you worked/)).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, READ).length).toBeGreaterThan(before));
});

// AC13 (AT-19, AT-143, DEC-62.3): the owner chooses an active Contributor. The confirmation of a
// restricted project says that the previous owner loses access, and that no grant is added. The
// request sends If-Match and the user. The confirm button acts only after a choice
test("AT-19.20, AT-19.21: the owner transfers a restricted project after the confirmation", async () => {
  const fetchMock = stubApi({
    [READ]: reads(RESTRICTED, { ...VIEW, visibility: "restricted", owner: SAM }),
    [`GET ${BASE}/owner-candidates?q=sam`]: () => json(page([SAM])),
    [`PUT ${BASE}/owner`]: () => new Response(null, { status: 204, headers: { ETag: '"4"' } }),
  });
  renderPage();
  await section();
  click("Transfer owner");
  const confirm = within(dialog()).getByRole("button", { name: "Transfer" });
  expect(confirm.getAttribute("aria-disabled")).toBe("true");
  fireEvent.click(confirm);
  expect(callsTo(fetchMock, `PUT ${BASE}/owner`)).toHaveLength(0);
  await search("Find a Contributor or administrator", "sam");
  click("Choose Sam Contributor", await screen.findByRole("list", { name: "Find a Contributor or administrator results" }));
  const text = within(dialog()).getByText(/becomes the owner/).textContent ?? "";
  expect(text).toContain("Olive Owner loses access to this restricted project unless another grant or route applies.");
  expect(text).toContain("The transfer adds no grant for Olive Owner.");
  click("Transfer to Sam Contributor", dialog());
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  const call = callsTo(fetchMock, `PUT ${BASE}/owner`)[0];
  expect(bodyOf(call)).toEqual({ user_id: SAM.id });
  expect(headersOf(call)["If-Match"]).toBe('"3"');
  // AT-19.21: the page shows the new owner. The former owner reads the viewer schema, so the
  // section closes
  await waitFor(() => expect(screen.getByLabelText("Project information").textContent).toContain(SAM.name));
  expect(screen.queryByRole("region", { name: "Access" })).toBeNull();
});

// AC13 (D-02, spec 147 section d): a target that is no longer eligible (422 invalid_reference) and
// the current owner (422 owner_unchanged) show their cause in the open dialog
test("AT-19: the transfer refusals show their cause", async () => {
  const answers = [json({ type: "invalid_reference" }, 422), json({ type: "owner_unchanged" }, 422)];
  let index = 0;
  stubApi({
    [READ]: () => json(MANAGED),
    [`GET ${BASE}/owner-candidates`]: () => json(page([SAM])),
    [`PUT ${BASE}/owner`]: () => answers[index++],
  });
  renderPage(ADMIN);
  await section();
  click("Transfer owner");
  click("Search", dialog());
  click("Choose Sam Contributor", await screen.findByRole("list", { name: "Find a Contributor or administrator results" }));
  click("Transfer to Sam Contributor", dialog());
  expect(await within(dialog()).findByText(/This user cannot be the owner/)).toBeTruthy();
  click("Transfer to Sam Contributor", dialog());
  expect(await within(dialog()).findByText("This user is already the owner.")).toBeTruthy();
  expect(within(dialog()).getByText(/keeps read access as an organisation reader/)).toBeTruthy();
});

// AC13 (ON-02, DEC-52.9): an address with `#project-access` moves the focus to the access section
test("ON-02: the access address focuses the access section", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}/overview#project-access`);
  stubApi({ [READ]: () => json(MANAGED) });
  renderPage(ADMIN);
  await section();
  await waitFor(() => expect(document.activeElement?.textContent).toBe("Access"));
});

// AC13 (ON-02, DEC-52.9, AT-143): the "Transfer owner" action of the administrator list opens the
// access section of that project. It sends no write
test("AT-143.25, AT-143.26: Transfer owner of the administrator list opens the access section", async () => {
  const project = {
    id: "0190e000-0000-7000-8000-000000000003",
    display_id: "P-3",
    name: "Website",
    lifecycle_status: "active",
    archived: false,
    owner: { id: "s", name: "Sam Suspended" },
    owner_state: "suspended",
  };
  const fetchMock = stubApi({
    "GET /api/v1/users?limit=200": () => json(page([])),
    "GET /api/v1/admin/inactive-owner-projects?limit=200": () => json(page([project])),
  });
  const navigate = vi.fn();
  render(<AdminUsers me={ADMIN} navigate={navigate} onSignedOut={vi.fn()} onSessionChanged={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Show the projects" }));
  const link = await screen.findByRole("link", { name: /Transfer owner/ });
  expect(link.textContent).toBe("Website: Transfer owner");
  fireEvent.click(link);
  expect(navigate).toHaveBeenCalledWith(`/projects/${project.id}/overview#project-access`);
  expect(fetchMock.mock.calls.every(([, init]) => (init?.method ?? "GET") === "GET")).toBe(true);
});

// ---- Live (spec 147 section h, AC-29) ----

let clients: LiveClient[] = [];

beforeEach(() => {
  vi.stubGlobal("BroadcastChannel", undefined);
});

afterEach(() => {
  clients.forEach((client) => client.dispose());
  clients = [];
});

async function livePage(me: Me) {
  const server = new FakeServer();
  const client = new LiveClient({
    csrfToken: CONTRIBUTOR.csrf_token,
    url: "wss://pm.localhost:8443/api/v1/live",
    socket: server.factory,
    random: () => 0,
    onSessionEnded: vi.fn(),
    onCheckSession: vi.fn(),
  });
  clients.push(client);
  client.start();
  render(
    <ProjectPurgeContext.Provider value={new ProjectPurges()}>
      <LiveContext.Provider value={client}>
        <ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />
      </LiveContext.Provider>
    </ProjectPurgeContext.Provider>,
  );
  await section();
  return server.accept();
}

const TOPIC = `project:${PROJECT_ID}`;

// AC13 (spec 147 sections d and h): a `detail` change (an owner transfer by another tab) reads the
// project again, and the section shows the new owner
test("a detail change refreshes the access section", async () => {
  const fetchMock = stubApi({ [READ]: reads(MANAGED, MANAGED, { ...MANAGED, owner: SAM }) });
  const socket = await livePage(ADMIN);
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  socket.frame({ type: "project.changed", sub: socket.subOf(TOPIC), project_id: PROJECT_ID, change: "detail" });
  const access = await section();
  await waitFor(() => expect(within(access).getByText(SAM.name)).toBeTruthy());
});

// AC13 (AC-29 rules 1 and 2, I4-10 purge): a `view.refetch` after a downgrade purges the page at
// once. The open transfer dialog closes, and the reload with the viewer schema shows no section
test("view.refetch closes the section and its open dialog", async () => {
  const fetchMock = stubApi({ [READ]: reads(MANAGED, MANAGED, VIEW) });
  const socket = await livePage(OWNER_ME);
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  click("Transfer owner");
  expect(screen.getByRole("dialog")).toBeTruthy();
  act(() => socket.frame({ type: "view.refetch", sub: socket.subOf(TOPIC) }));
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(screen.queryByRole("region", { name: "Access" })).toBeNull();
  await screen.findByRole("heading", { level: 2, name: "Website relaunch (P-7)" });
  expect(screen.queryByRole("region", { name: "Access" })).toBeNull();
});

// AC13 (AC-27 rule 17, AC-29): `subscription.closed {access}` closes the section, and the reload
// shows the not-found message
test("subscription.closed closes the section", async () => {
  const fetchMock = stubApi({
    [READ]: (() => {
      let n = 0;
      return () => (++n <= 2 ? json(MANAGED) : json({ detail: "Not Found" }, 404));
    })(),
  });
  const socket = await livePage(OWNER_ME);
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  act(() => socket.frame({ type: "subscription.closed", sub: socket.subOf(TOPIC), reason: "access" }));
  expect(screen.queryByRole("region", { name: "Access" })).toBeNull();
  await screen.findByText("This project was not found.");
});

// ---- Review round: every write against every refusal, the focus rules and the saved view ----

type Write = "add" | "remove" | "visibility" | "transfer";

const WRITE_ROUTES: Record<Write, string> = {
  add: `POST ${BASE}/grants`,
  remove: `DELETE ${BASE}/grants/g1`,
  visibility: `PUT ${BASE}/visibility`,
  transfer: `PUT ${BASE}/owner`,
};

// Starts the write and presses its confirm button. Returns where the refusal message shows.
async function drive(write: Write): Promise<HTMLElement> {
  if (write === "add") {
    await search("Find a user", "sam");
    click("Add Sam Contributor", await screen.findByRole("list", { name: "Find a user results" }));
    return section();
  }
  if (write === "remove") {
    click("Remove access of Data");
    click("Remove access", dialog());
  } else if (write === "visibility") {
    click("Restrict the project");
    click("Change to Restricted", dialog());
  } else {
    click("Transfer owner");
    click("Search", dialog());
    click("Choose Sam Contributor", await screen.findByRole("list", { name: "Find a Contributor or administrator results" }));
    click("Transfer to Sam Contributor", dialog());
  }
  return dialog();
}

const REFUSALS: [Write, string, () => Response, string, boolean][] = [
  ["add", "422", () => json({ type: "invalid_reference" }, 422), "This user or team is not available. Search again.", false],
  ["add", "503", () => json({ type: "write_conflict_retry" }, 503), "The server was busy, and nothing changed. Try again.", false],
  ["add", "403", () => json({ type: "forbidden" }, 403), "You cannot manage the access of this project.", true],
  ["add", "404", () => json({ detail: "Not Found" }, 404), "You cannot manage the access of this project.", true],
  ["remove", "403", () => json({ type: "forbidden" }, 403), "You cannot manage the access of this project.", true],
  ["remove", "404", () => json({ detail: "Not Found" }, 404), "You cannot manage the access of this project.", true],
  ["visibility", "503", () => json({ type: "write_conflict_retry" }, 503), "The server was busy, and nothing changed. Try again.", false],
  ["visibility", "403", () => json({ type: "forbidden" }, 403), "You cannot manage the access of this project.", true],
  ["visibility", "404", () => json({ detail: "Not Found" }, 404), "You cannot manage the access of this project.", true],
  ["transfer", "409", () => json({ type: "revision_conflict", current: MANAGED }, 409), "The project changed while you worked.", true],
  ["transfer", "503", () => json({ type: "write_conflict_retry" }, 503), "The server was busy, and nothing changed. Try again.", false],
  ["transfer", "403", () => json({ type: "forbidden" }, 403), "You cannot manage the access of this project.", true],
  ["transfer", "404", () => json({ detail: "Not Found" }, 404), "You cannot manage the access of this project.", true],
];

// AC11, AC12 (CON-01, DEC-62.15, AC-12): each write keeps its control and names the cause of a
// refusal. A conflict and a denial read the project again. A 503 does not, and a retry succeeds
test.each(REFUSALS)("the %s write answers %s with its message", async (write, _status, answer, message, reloads) => {
  let calls = 0;
  const ok = write === "add" ? json({ id: "g2", grantee_type: "user", grantee: SAM }, 201) : write === "visibility" ? json({ ...RESTRICTED, revision: 4 }) : new Response(null, { status: 204 });
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [`GET ${BASE}/grant-candidates?kind=user&q=sam`]: () => json(page([SAM])),
    [`GET ${BASE}/owner-candidates`]: () => json(page([SAM])),
    [WRITE_ROUTES[write]]: () => (++calls === 1 ? answer() : ok.clone()),
  });
  renderPage(ADMIN);
  await section();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(1));
  const place = await drive(write);
  expect(await within(place).findByText(new RegExp(message.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")))).toBeTruthy();
  if (reloads) {
    await waitFor(() => expect(callsTo(fetchMock, READ).length).toBeGreaterThan(1));
  } else {
    expect(callsTo(fetchMock, READ)).toHaveLength(1);
  }
  if (write !== "add") {
    expect(screen.getByRole("dialog")).toBeTruthy(); // the dialog stays open
  }
  if (_status === "503" && write !== "add") {
    click(/^(Remove access|Change to Restricted|Transfer to Sam Contributor)$/, dialog());
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  }
});

// Review round (ON-02): the address fragment moves the focus once. It leaves the address, so a
// remount after a `view.refetch` purge does not take the focus again
test("ON-02: a remount after a purge does not take the focus again", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}/overview#project-access`);
  const fetchMock = stubApi({ [READ]: () => json(MANAGED) });
  const socket = await livePage(ADMIN);
  await waitFor(() => expect(document.activeElement?.textContent).toBe("Access"));
  expect(window.location.hash).toBe("");
  expect(window.location.pathname).toBe(`/projects/${PROJECT_ID}/overview`);
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  const refresh = screen.getByRole("link", { name: "All projects" }); // outside the purged part
  refresh.focus();
  act(() => socket.frame({ type: "view.refetch", sub: socket.subOf(TOPIC) }));
  await section();
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(3));
  expect(document.activeElement).toBe(refresh);
});

// Review round (WCAG 2.4.3): after a saved removal the row goes, so the focus returns to the
// "Grants" heading. A cancelled removal returns it to the Remove button of that row
test("the focus after a removal goes to the Grants heading, after a cancel to the row", async () => {
  stubApi({
    [READ]: reads(MANAGED, { ...MANAGED, grants: [] }),
    [`DELETE ${BASE}/grants/g1`]: () => new Response(null, { status: 204 }),
  });
  renderPage();
  await section();
  click("Remove access of Data");
  click("Cancel", dialog());
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("button", { name: "Remove access of Data" })));
  click("Remove access of Data");
  click("Remove access", dialog());
  await screen.findByText("No grants.");
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { level: 4, name: "Grants" })));
});

// Review round (CON-01): the visibility answer is the manager view. The page shows it at once,
// so a second change before the reload answers sends the new revision
test("the visibility answer shows at once, and a second change sends its revision", async () => {
  let reads_ = 0;
  const held = new Promise<Response>(() => undefined); // the reload after the save never answers
  const fetchMock = stubApi({
    [READ]: () => (++reads_ === 1 ? json(MANAGED) : held),
    [`PUT ${BASE}/visibility`]: (init) => {
      const restricting = String(init?.body).includes("restricted");
      return json(restricting ? { ...RESTRICTED, revision: 4 } : { ...MANAGED, revision: 5 });
    },
  });
  renderPage();
  await section();
  click("Restrict the project");
  click("Change to Restricted", dialog());
  await screen.findByRole("button", { name: "Open to the organisation" });
  expect(screen.getByLabelText("Project information").textContent).toContain("Restricted");
  click("Open to the organisation");
  click("Change to Organisation", dialog());
  await waitFor(() => expect(callsTo(fetchMock, `PUT ${BASE}/visibility`)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, `PUT ${BASE}/visibility`)[1])["If-Match"]).toBe('"4"');
});
