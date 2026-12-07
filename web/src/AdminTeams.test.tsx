// Packet 018 AC15, AC17: the team screen. Create, edit and retire with a confirmation step.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminTeams } from "./AdminTeams";
import {
  ADMIN,
  type Handler,
  DATA,
  PLATFORM,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  page,
  stubApi,
} from "./testSupport";

const LIST = "GET /api/v1/teams?limit=200";
const PLATFORM_TEAM = { ...PLATFORM, description: "Core services.", retired: false };
const DATA_TEAM = { ...DATA, description: null, retired: false };
const LEGACY = { id: "0190b000-0000-7000-8000-000000000003", name: "Legacy", description: null, retired: true };
const RETIRE = `POST /api/v1/teams/${DATA.id}/retire`;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderTeams() {
  const navigate = vi.fn<(path: string) => void>();
  const onSessionChanged = vi.fn<() => void>();
  render(
    <AdminTeams
      me={ADMIN}
      navigate={navigate}
      onSignedOut={vi.fn()}
      onSessionChanged={onSessionChanged}
    />,
  );
  return { navigate, onSessionChanged };
}

function stubTeams(extra: Record<string, Handler> = {}) {
  return stubApi({ [LIST]: () => json(page([DATA_TEAM, LEGACY, PLATFORM_TEAM])), ...extra });
}

test("lists every team with a link, description and status. A retired team has no controls", async () => {
  stubTeams();
  const { navigate } = renderTeams();
  const link = await screen.findByRole("link", { name: "Platform" });
  expect(link.getAttribute("href")).toBe(`/admin/teams/${PLATFORM.id}`);
  link.click();
  expect(navigate).toHaveBeenCalledWith(`/admin/teams/${PLATFORM.id}`);
  const legacy = screen.getByRole("link", { name: "Legacy" }).closest("tr") as HTMLElement;
  expect(within(legacy).getByRole("cell", { name: "Retired" })).toBeTruthy();
  expect(within(legacy).queryByRole("button")).toBeNull();
  expect(screen.getByText("Core services.")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Edit Data" })).toBeTruthy();
  // No control restores a retired team (no rule defines it).
  expect(screen.queryByRole("button", { name: /restore|reactivate|un-retire/i })).toBeNull();
});

test("Create team sends the name only, with the CSRF token, then reloads", async () => {
  const created = { id: "0190b000-0000-7000-8000-000000000009", name: "Research", description: null, retired: false };
  const fetchMock = stubTeams({ "POST /api/v1/teams": () => json(created, 201) });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Create team" }));
  const form = screen.getByRole("form", { name: "Create team" });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Research" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await screen.findByText("Team Research saved.")).toBeTruthy();
  const call = callsTo(fetchMock, "POST /api/v1/teams")[0];
  expect(bodyOf(call)).toEqual({ name: "Research" });
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  expect(screen.queryByRole("form", { name: "Create team" })).toBeNull();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
});

test("a filled description goes into the create body", async () => {
  const fetchMock = stubTeams({ "POST /api/v1/teams": () => json({ ...DATA_TEAM, name: "R" }, 201) });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Create team" }));
  const form = screen.getByRole("form", { name: "Create team" });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "R" } });
  fireEvent.change(within(form).getByLabelText("Description (optional)"), { target: { value: "Lab" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await screen.findByText("Team R saved.");
  expect(bodyOf(callsTo(fetchMock, "POST /api/v1/teams")[0])).toEqual({ name: "R", description: "Lab" });
});

test("409 team_name_taken shows at the name field, and 422 shows the field messages", async () => {
  let answer = json({ type: "team_name_taken", status: 409 }, 409);
  stubTeams({ "POST /api/v1/teams": () => answer });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Create team" }));
  const form = screen.getByRole("form", { name: "Create team" });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "data" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  const nameError = await within(form).findByRole("alert");
  expect(nameError.textContent).toBe("A team with this name exists.");
  expect(within(form).getByLabelText("Name").getAttribute("aria-describedby")).toBe(nameError.id);
  answer = json({ detail: [{ loc: ["body", "description"], msg: "Too long" }] }, 422);
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await waitFor(() => expect(within(form).getByRole("alert").textContent).toBe("Too long"));
  expect(within(form).getByRole("alert").id).toBe("team-create-description-error");
});

test("Edit sends the name and clears an empty description with null", async () => {
  const fetchMock = stubTeams({
    [`PATCH /api/v1/teams/${PLATFORM.id}`]: () => json({ ...PLATFORM_TEAM, name: "Platform ops" }),
  });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Edit Platform" }));
  const form = screen.getByRole("form", { name: "Edit team Platform" });
  expect((within(form).getByLabelText("Name") as HTMLInputElement).value).toBe("Platform");
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Platform ops" } });
  fireEvent.change(within(form).getByLabelText("Description (optional)"), { target: { value: "" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Team Platform ops saved.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, `PATCH /api/v1/teams/${PLATFORM.id}`)[0])).toEqual({
    name: "Platform ops",
    description: null,
  });
});

test("Retire sends nothing before the confirmation, and Cancel sends nothing", async () => {
  const fetchMock = stubTeams();
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Retire Data" }));
  const dialog = screen.getByRole("group", { name: "Retire team Data?" });
  expect(dialog.textContent).toContain("Members lose access through this team at once.");
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  expect(screen.queryByRole("group", { name: "Retire team Data?" })).toBeNull();
  expect(callsTo(fetchMock, RETIRE)).toHaveLength(0);
});

test("Retire team sends the retire route with the CSRF token, then reloads", async () => {
  const fetchMock = stubTeams({ [RETIRE]: () => json({ ...DATA_TEAM, retired: true }) });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Retire Data" }));
  fireEvent.click(screen.getByRole("button", { name: "Retire team" }));
  expect(await screen.findByText("Team Data is retired.")).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, RETIRE)[0])["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(screen.queryByRole("group", { name: "Retire team Data?" })).toBeNull();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
});

test("409 team_has_outstanding_work shows its message in an alert and reloads", async () => {
  const fetchMock = stubTeams({ [RETIRE]: () => json({ type: "team_has_outstanding_work" }, 409) });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Retire Data" }));
  fireEvent.click(screen.getByRole("button", { name: "Retire team" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The team has open tasks. Finish them before you retire the team.",
  );
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
});

// Adversarial (CSP-01): a team name and a description with HTML are text
test("a team name and description with HTML show as text", async () => {
  stubApi({
    [LIST]: () =>
      json(page([{ ...DATA_TEAM, name: "<script>alert(1)</script>", description: "<b>bold</b>" }])),
  });
  renderTeams();
  expect(await screen.findByRole("link", { name: "<script>alert(1)</script>" })).toBeTruthy();
  expect(screen.getByText("<b>bold</b>")).toBeTruthy();
  expect(document.querySelector("b, script")).toBeNull();
});

// ---- Round 2 (AC15): a write completion never closes another panel or drops its draft ----

function panelButtonsDisabled(): boolean[] {
  return ["Edit Data", "Retire Data", "Edit Platform", "Retire Platform"].map(
    (name) => (screen.getByRole("button", { name }) as HTMLButtonElement).disabled,
  );
}

test("while a team save is pending, no other panel opens, and the answer closes only its form", async () => {
  const pending = deferred();
  const fetchMock = stubTeams({ [`PATCH /api/v1/teams/${PLATFORM.id}`]: () => pending.promise });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Edit Platform" }));
  const form = screen.getByRole("form", { name: "Edit team Platform" });
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Platform ops" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  // The switch to team B is impossible while A's save is pending.
  expect(panelButtonsDisabled()).toEqual([true, true, true, true]);
  expect((screen.getByRole("button", { name: "Create team" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Edit Data" }));
  expect(screen.queryByRole("form", { name: "Edit team Data" })).toBeNull();
  await act(async () => pending.resolve(json({ ...PLATFORM_TEAM, name: "Platform ops" })));
  expect(await screen.findByText("Team Platform ops saved.")).toBeTruthy();
  expect(screen.queryByRole("form")).toBeNull();
  expect(panelButtonsDisabled()).toEqual([false, false, false, false]);
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  // Now team B's form opens, and its draft stays until its own save.
  fireEvent.click(screen.getByRole("button", { name: "Edit Data" }));
  const dataForm = screen.getByRole("form", { name: "Edit team Data" });
  fireEvent.change(within(dataForm).getByLabelText("Name"), { target: { value: "Data draft" } });
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect((within(dataForm).getByLabelText("Name") as HTMLInputElement).value).toBe("Data draft");
});

test("while a retirement is pending, no other panel opens, and the answer closes only its confirmation", async () => {
  const pending = deferred();
  stubTeams({ [RETIRE]: () => pending.promise });
  renderTeams();
  fireEvent.click(await screen.findByRole("button", { name: "Retire Data" }));
  fireEvent.click(screen.getByRole("button", { name: "Retire team" }));
  expect(panelButtonsDisabled()).toEqual([true, true, true, true]);
  expect((screen.getByRole("button", { name: "Create team" }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.click(screen.getByRole("button", { name: "Edit Platform" }));
  expect(screen.queryByRole("form", { name: "Edit team Platform" })).toBeNull();
  await act(async () => pending.resolve(json({ ...DATA_TEAM, retired: true })));
  expect(await screen.findByText("Team Data is retired.")).toBeTruthy();
  expect(screen.queryByRole("group", { name: "Retire team Data?" })).toBeNull();
});

// Round 2 (AC13): a 403 on the team list asks the App to re-read /me
test("a 403 on the team list asks the App to re-read /me", async () => {
  stubApi({ [LIST]: () => json({ type: "forbidden" }, 403) });
  const { onSessionChanged } = renderTeams();
  await waitFor(() => expect(onSessionChanged).toHaveBeenCalledTimes(1));
});
