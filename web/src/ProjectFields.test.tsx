// Packet 099 AC2, AC4, AC7: "Project fields" on the project board for the owner and
// administrators. The card choices (CF-06), the project tier of the form, retire and restore, and
// the promotion preview (AT-61, AC-24 rule 10).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import {
  CARD_FIELDS,
  CREATE,
  PROJECT_ACTIVE,
  PROJECT_RETIRED,
  fieldList,
  fieldOf,
  fieldPath,
  problem,
  projectFieldOf,
} from "./fieldTestSupport";
import type { FieldDefinition } from "./fieldsApi";
import { ProjectFields } from "./ProjectFields";
import {
  ADMIN,
  CONTRIBUTOR,
  OWNER,
  PROJECT_ID,
  PROJECT_READ,
  VIEWER,
  type Handler,
  board,
  bodyOf,
  callsTo,
  headersOf,
  json,
  projectSummary,
  stubApi,
  testGate,
} from "./testSupport";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
const ORG = fieldOf({ label: "Org size" });
const PHASE = projectFieldOf({
  label: "Phase",
  type: "single_select",
  revision: 3,
  settings: { options: [{ id: "opt_cccccc", label: "Alpha", colour: "teal", order: 0 }] },
});
const RISK = projectFieldOf({ label: "Risk note", type: "long_text" });
const GONE = projectFieldOf({ label: "Gone", state: "retired" });
const PROMOTION = `GET ${fieldPath(PHASE, "/promotion")}`;
const PROMOTE = `POST ${fieldPath(PHASE, "/promote")}`;

function preview(extra: Record<string, unknown> = {}, field: FieldDefinition = PHASE) {
  return {
    field,
    statement: "The label and the options become visible across the organisation. Stored values stay on their tasks.",
    active_organisation_fields: 12,
    limit_reached: false,
    ...extra,
  };
}

function stubProject(extra: Record<string, Handler> = {}) {
  return stubApi({
    [PROJECT_READ]: () => json(projectSummary()),
    // The API sends the organisation fields first. The project panel shows the project tier only.
    [PROJECT_ACTIVE]: fieldList([ORG, PHASE, RISK], [RISK.key]),
    [PROJECT_RETIRED]: fieldList([GONE]),
    ...extra,
  });
}

function renderPanel(me: Me = OWNER_ME) {
  render(<ProjectFields projectId={PROJECT_ID} me={me} onSignedOut={vi.fn()} />);
}

async function openPanel() {
  fireEvent.click(screen.getByRole("button", { name: "Project fields" }));
  return screen.findByRole("region", { name: "Project fields on tasks" });
}

test("the section is closed and reads nothing until the owner opens it", async () => {
  const fetchMock = stubProject();
  renderPanel();
  expect(screen.getByRole("button", { name: "Project fields" }).getAttribute("aria-expanded")).toBe("false");
  expect(fetchMock).not.toHaveBeenCalled();
  const panel = await openPanel();
  const active = await within(panel).findByRole("table", { name: "Active project fields" });
  expect(within(active).queryByRole("row", { name: /Org size/ })).toBeNull();
  // CF-06: the card choice of the project shows as the "Show on cards" flag.
  expect(within(within(active).getByRole("row", { name: /Risk note/ })).getByText("Show on cards")).toBeTruthy();
  expect(within(within(active).getByRole("row", { name: /Phase/ })).getByText("None")).toBeTruthy();
  expect(within(panel).getByRole("row", { name: /Gone/ })).toBeTruthy();
  // AC-23 rule 4: only an administrator promotes.
  expect(within(panel).queryByRole("button", { name: /Promote/ })).toBeNull();
});

test("AT-54: the owner creates a project field. The body names the project and has no Show on cards", async () => {
  const fetchMock = stubProject({ [CREATE]: () => json(projectFieldOf({ label: "Budget line" }), 201) });
  renderPanel();
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Create field" }));
  const form = within(panel).getByRole("form", { name: "Create field" });
  expect(within(form).queryByLabelText("Show on cards")).toBeNull();
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Budget line" } });
  fireEvent.click(within(form).getByLabelText("Contributors only"));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await within(panel).findByText("Field Budget line saved.")).toBeTruthy();
  const call = callsTo(fetchMock, CREATE)[0];
  expect(bodyOf(call)).toEqual({
    record_type: "task",
    project_id: PROJECT_ID,
    label: "Budget line",
    type: "text",
    settings: {},
    contributors_only: true,
    show_in_summary: false,
  });
  // A project request is no admin request: a 403 here never closes the admin screens.
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
});

test("AT-59: the 31st project field shows the project limit next to Create", async () => {
  stubProject({ [CREATE]: problem("field_limit_reached", 409) });
  renderPanel();
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Create field" }));
  const form = within(panel).getByRole("form", { name: "Create field" });
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Thirty-one" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect((await within(form).findByRole("alert")).textContent).toBe(
    "The limit of 30 active project fields of this project is reached. Retire a field first.",
  );
});

test("a refused project write (an archived project) names the authority rule, and no admin loss is reported", async () => {
  testGate.lost.mockClear();
  stubProject({ [`POST ${fieldPath(RISK, "/retire")}`]: () => json({ type: "forbidden" }, 403) });
  renderPanel();
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Retire Risk note" }));
  const dialog = await screen.findByRole("dialog", { name: "Retire field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Retire field" }));
  expect((await within(dialog).findByRole("alert")).textContent).toContain(
    "Only the project owner or a service administrator can change project fields.",
  );
  expect(testGate.lost).not.toHaveBeenCalled();
});

test("AT-57: the owner retires and restores a project field", async () => {
  const fetchMock = stubProject({
    [`POST ${fieldPath(RISK, "/retire")}`]: () => json({ ...RISK, state: "retired" }),
    [`POST ${fieldPath(GONE, "/restore")}`]: () => json({ ...GONE, state: "active" }),
  });
  renderPanel();
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Retire Risk note" }));
  let dialog = await screen.findByRole("dialog", { name: "Retire field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Retire field" }));
  expect(await within(panel).findByText("Field Risk note is retired.")).toBeTruthy();
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  fireEvent.click(within(panel).getByRole("button", { name: "Restore Gone" }));
  dialog = await screen.findByRole("dialog", { name: "Restore field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore field" }));
  expect(await within(panel).findByText("Field Gone is restored.")).toBeTruthy();
  expect(callsTo(fetchMock, `POST ${fieldPath(GONE, "/restore")}`)).toHaveLength(1);
});

test("CF-06: Save card fields keeps the earlier choices first, then adds new ones in list order", async () => {
  const fetchMock = stubProject({ [CARD_FIELDS]: () => json({ project_id: PROJECT_ID, keys: [RISK.key, PHASE.key] }) });
  renderPanel();
  const panel = await openPanel();
  const cards = await within(panel).findByRole("form", { name: "Fields on the board cards" });
  expect((within(cards).getByLabelText("Risk note") as HTMLInputElement).checked).toBe(true);
  fireEvent.click(within(cards).getByLabelText("Phase"));
  fireEvent.click(within(cards).getByRole("button", { name: "Save card fields" }));
  expect(await within(cards).findByText("Card fields saved.")).toBeTruthy();
  const call = callsTo(fetchMock, CARD_FIELDS)[0];
  expect(bodyOf(call)).toEqual({ keys: [RISK.key, PHASE.key] });
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
});

test("CF-06: a refused card key shows next to the card choices", async () => {
  stubProject({ [CARD_FIELDS]: problem("field_key_not_available", 422) });
  renderPanel();
  const panel = await openPanel();
  const cards = await within(panel).findByRole("form", { name: "Fields on the board cards" });
  fireEvent.click(within(cards).getByRole("button", { name: "Save card fields" }));
  const alert = await within(cards).findByRole("alert");
  expect(alert.textContent).toBe("A chosen field is no longer available. Check the list and try again.");
  expect(within(cards).getByRole("group", { name: "Show on cards" }).getAttribute("aria-describedby")).toBe(alert.id);
});

test("a Contributor who does not own the project gets a message, no form and no field request", async () => {
  const fetchMock = stubProject();
  renderPanel(CONTRIBUTOR);
  fireEvent.click(screen.getByRole("button", { name: "Project fields" }));
  expect(await screen.findByText("Only the project owner and service administrators manage the project fields.")).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Create field" })).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
  expect(fetchMock.mock.calls.filter(([input]) => String(input).includes("/fields"))).toHaveLength(0);
});

test("AT-61: an administrator sees the promotion preview and promotes with the revision of the preview", async () => {
  const fetchMock = stubProject({
    [PROMOTION]: () => json(preview()),
    [PROMOTE]: () => json({ ...PHASE, tier: "organisation", project_id: null, revision: 4 }),
  });
  renderPanel(ADMIN);
  const panel = await openPanel();
  expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(0);
  fireEvent.click(await within(panel).findByRole("button", { name: "Promote Phase" }));
  const dialog = await screen.findByRole("dialog", { name: "Promote to an organisation field" });
  expect(await within(dialog).findByText(/become visible across the organisation/)).toBeTruthy();
  expect(within(dialog).getByText("Label: Phase")).toBeTruthy();
  expect(within(within(dialog).getByRole("list", { name: "Options" })).getByText("Alpha")).toBeTruthy();
  expect(within(dialog).getByText("Active organisation task fields: 12 of 50.")).toBeTruthy();
  fireEvent.click(within(dialog).getByRole("button", { name: "Promote field" }));
  expect(await within(panel).findByText("Field Phase is now an organisation field.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, PROMOTE)[0])["If-Match"]).toBe('"3"');
});

test("AT-61: a promotion at the organisation limit is blocked in the preview", async () => {
  const fetchMock = stubProject({ [PROMOTION]: () => json(preview({ active_organisation_fields: 50, limit_reached: true })) });
  renderPanel(ADMIN);
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Promote Phase" }));
  const dialog = await screen.findByRole("dialog", { name: "Promote to an organisation field" });
  expect((await within(dialog).findByRole("alert")).textContent).toContain("The limit of 50 active organisation task fields is reached.");
  const confirm = within(dialog).getByRole("button", { name: "Promote field" }) as HTMLButtonElement;
  expect(confirm.disabled).toBe(true);
  fireEvent.click(confirm);
  expect(callsTo(fetchMock, PROMOTE)).toHaveLength(0);
});

test("AT-61, AT-59: a promotion refused at the organisation limit names the organisation limit", async () => {
  stubProject({ [PROMOTION]: () => json(preview()), [PROMOTE]: problem("field_limit_reached", 409) });
  renderPanel(ADMIN);
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Promote Phase" }));
  const dialog = await screen.findByRole("dialog", { name: "Promote to an organisation field" });
  await within(dialog).findByText("Label: Phase");
  fireEvent.click(within(dialog).getByRole("button", { name: "Promote field" }));
  expect((await within(dialog).findByRole("alert")).textContent).toBe(
    "The limit of 50 active organisation task fields is reached. Retire a field first.",
  );
});

test("AT-61: a promotion refused with 403 names the promotion authority, not the project owner rule", async () => {
  stubProject({ [PROMOTION]: () => json(preview()), [PROMOTE]: () => json({ type: "forbidden" }, 403) });
  renderPanel(ADMIN);
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Promote Phase" }));
  const dialog = await screen.findByRole("dialog", { name: "Promote to an organisation field" });
  await within(dialog).findByText("Label: Phase");
  fireEvent.click(within(dialog).getByRole("button", { name: "Promote field" }));
  expect((await within(dialog).findByRole("alert")).textContent).toBe(
    "Only a service administrator can promote a project field. The fields of an archived project do not change.",
  );
});

test("AT-61: a field change after the preview gives a new preview before the promotion", async () => {
  let previews = 0;
  const changed = { ...PHASE, label: "Stage", revision: 4 };
  const fetchMock = stubProject({
    [PROMOTION]: () => json(previews++ === 0 ? preview() : preview({}, changed)),
    [PROMOTE]: () => json({ type: "revision_conflict", current: changed }, 409),
  });
  renderPanel(ADMIN);
  const panel = await openPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Promote Phase" }));
  const dialog = await screen.findByRole("dialog", { name: "Promote to an organisation field" });
  await within(dialog).findByText("Label: Phase");
  fireEvent.click(within(dialog).getByRole("button", { name: "Promote field" }));
  expect(await within(dialog).findByText("Label: Stage")).toBeTruthy();
  expect(within(dialog).getByRole("alert").textContent).toBe(
    "The field changed after the preview. Check the new preview, then promote again.",
  );
  expect(callsTo(fetchMock, PROMOTION)).toHaveLength(2);
});

const BOARD_READ = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;

function renderBoard(me: Me) {
  return render(<Board projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

test("the project owner sees the Project fields control on the board", async () => {
  const fetchMock = stubApi({ [BOARD_READ]: () => json(board([])), [PROJECT_READ]: () => json(projectSummary()) });
  renderBoard(OWNER_ME);
  expect(await screen.findByRole("button", { name: "Project fields" })).toBeTruthy();
  expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(1);
});

test("an administrator sees the Project fields control with no owner read", async () => {
  const fetchMock = stubApi({ [BOARD_READ]: () => json(board([])) });
  renderBoard(ADMIN);
  expect(await screen.findByRole("button", { name: "Project fields" })).toBeTruthy();
  expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(0);
});

test("a Contributor who does not own the project sees no Project fields control on the board", async () => {
  const fetchMock = stubApi({ [BOARD_READ]: () => json(board([])), [PROJECT_READ]: () => json(projectSummary()) });
  renderBoard(CONTRIBUTOR);
  await screen.findByRole("button", { name: "Refresh" });
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(1));
  await act(async () => Promise.resolve());
  expect(screen.queryByRole("button", { name: "Project fields" })).toBeNull();
});

test("a failed owner read shows no Project fields control", async () => {
  stubApi({ [BOARD_READ]: () => json(board([])), [PROJECT_READ]: () => json({ type: "failed" }, 500) });
  renderBoard(OWNER_ME);
  await screen.findByRole("button", { name: "Refresh" });
  await act(async () => Promise.resolve());
  expect(screen.queryByRole("button", { name: "Project fields" })).toBeNull();
});

test("a Portfolio viewer gets no Project fields control and no owner read", async () => {
  const fetchMock = stubApi({ [BOARD_READ]: () => json(board([])) });
  renderBoard(VIEWER);
  await screen.findByRole("button", { name: "Refresh" });
  expect(screen.queryByRole("button", { name: "Project fields" })).toBeNull();
  expect(callsTo(fetchMock, PROJECT_READ)).toHaveLength(0);
});
