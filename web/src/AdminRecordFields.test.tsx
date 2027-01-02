// Packet 172 AC1, AC2 (spec 147 section f, I4-16b): the Fields admin screen for the record types
// project and risk/issue. AT-54.14, AT-54.15, AT-56.32, and the flag rule of CF-05 and CF-06.
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminFields } from "./AdminFields";
import { CREATE, ORG_ACTIVE, ORG_RETIRED, fieldList, fieldOf, fieldPath, problem } from "./fieldTestSupport";
import type { FieldDefinition } from "./fieldsApi";
import { ADMIN, type Handler, bodyOf, callsTo, json, stubApi } from "./testSupport";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const PROJECT_ACTIVE = "GET /api/v1/fields?record_type=project&state=active";
const PROJECT_RETIRED = "GET /api/v1/fields?record_type=project&state=retired";
const RISK_ACTIVE = "GET /api/v1/fields?record_type=risk_issue&state=active";
const RISK_RETIRED = "GET /api/v1/fields?record_type=risk_issue&state=retired";

const TASK_FIELD = fieldOf({ label: "Ticket" });
const BUDGET = fieldOf({ label: "Budget code", record_type: "project", required_on_create: true, revision: 2 });
const SPONSOR = fieldOf({ label: "Sponsor", record_type: "project" });
const IMPACT = fieldOf({ label: "Impact", record_type: "risk_issue", contributors_only: true });

function stubAll(extra: Record<string, Handler> = {}, project: FieldDefinition[] = [BUDGET, SPONSOR]) {
  return stubApi({
    [ORG_ACTIVE]: fieldList([TASK_FIELD]),
    [ORG_RETIRED]: fieldList([]),
    [PROJECT_ACTIVE]: fieldList(project),
    [PROJECT_RETIRED]: fieldList([]),
    [RISK_ACTIVE]: fieldList([IMPACT]),
    [RISK_RETIRED]: fieldList([]),
    ...extra,
  });
}

function renderFields() {
  render(<AdminFields me={ADMIN} navigate={vi.fn()} onSignedOut={vi.fn()} onSessionChanged={vi.fn()} />);
}

function choose(recordType: "task" | "project" | "risk_issue") {
  fireEvent.change(screen.getByLabelText("Record type"), { target: { value: recordType } });
}

async function openCreate() {
  fireEvent.click(await screen.findByRole("button", { name: "Create field" }));
  return screen.getByRole("form", { name: "Create field" });
}

test("AC1: the record type choice offers tasks, projects and risks and issues, tasks first", async () => {
  const fetchMock = stubAll();
  renderFields();
  const choice = screen.getByLabelText<HTMLSelectElement>("Record type");
  expect([...choice.options].map((option) => option.textContent)).toEqual(["Tasks", "Projects", "Risks and issues"]);
  expect(choice.value).toBe("task");
  expect(await screen.findByRole("table", { name: "Active organisation fields" })).toBeTruthy();
  // Only the chosen record type is read.
  expect(callsTo(fetchMock, PROJECT_ACTIVE)).toHaveLength(0);
  expect(callsTo(fetchMock, RISK_ACTIVE)).toHaveLength(0);
});

test("AC1, AT-54.14: the projects choice lists the organisation project fields with the required flag", async () => {
  stubAll();
  renderFields();
  choose("project");
  const active = await screen.findByRole("table", { name: "Active organisation project fields" });
  const budget = within(active).getByRole("row", { name: /Budget code/ });
  expect(within(budget).getByText("Required when created")).toBeTruthy();
  expect(within(within(active).getByRole("row", { name: /Sponsor/ })).getByText("None")).toBeTruthy();
  expect(within(active).queryByRole("row", { name: /Ticket/ })).toBeNull();
  expect(screen.getByText("Organisation fields on projects. They show on every project.")).toBeTruthy();
});

test("AC1, AC2, AT-54.14, AT-56.32: a project field create offers Required when created, not Show on cards", async () => {
  const created = fieldOf({ label: "Cost centre", record_type: "project", required_on_create: true });
  const fetchMock = stubAll({ [CREATE]: () => json(created, 201) });
  renderFields();
  choose("project");
  const form = await openCreate();
  expect(within(form).queryByLabelText("Show on cards")).toBeNull();
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Cost centre" } });
  fireEvent.click(within(form).getByLabelText("Required when created"));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await screen.findByText("Field Cost centre saved.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    record_type: "project",
    label: "Cost centre",
    type: "text",
    settings: {},
    required_on_create: true,
    contributors_only: false,
    show_in_summary: false,
  });
});

test("AC1, AT-54.15: the risks and issues choice creates an organisation risk/issue field", async () => {
  const created = fieldOf({ label: "Likelihood", record_type: "risk_issue" });
  const fetchMock = stubAll({ [CREATE]: () => json(created, 201) });
  renderFields();
  choose("risk_issue");
  const active = await screen.findByRole("table", { name: "Active organisation risk/issue fields" });
  expect(within(within(active).getByRole("row", { name: /Impact/ })).getByText("Contributors only")).toBeTruthy();
  const form = await openCreate();
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Likelihood" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await screen.findByText("Field Likelihood saved.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({ record_type: "risk_issue", required_on_create: false });
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("show_on_cards");
});

test("AC2: an edit that clears Required when created sends only that flag with If-Match", async () => {
  const edit = `PATCH ${fieldPath(BUDGET)}`;
  const fetchMock = stubAll({ [edit]: () => json({ ...BUDGET, required_on_create: false, revision: 3 }) });
  renderFields();
  choose("project");
  fireEvent.click(await screen.findByRole("button", { name: "Edit Budget code" }));
  const form = screen.getByRole("form", { name: "Edit field Budget code" });
  const flag = within(form).getByLabelText<HTMLInputElement>("Required when created");
  expect(flag.checked).toBe(true);
  fireEvent.click(flag);
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Field Budget code saved.")).toBeTruthy();
  const call = callsTo(fetchMock, edit)[0];
  expect(bodyOf(call)).toEqual({ required_on_create: false });
  expect((call[1]?.headers as Record<string, string>)["If-Match"]).toBe('"2"');
});

test("AC2: an organisation task field still offers Show on cards and no Required when created", async () => {
  stubAll();
  renderFields();
  const form = await openCreate();
  expect(within(form).getByLabelText("Show on cards")).toBeTruthy();
  expect(within(form).queryByLabelText("Required when created")).toBeNull();
});

test("AC1: the organisation limit of a project field names the project set", async () => {
  stubAll({ [CREATE]: problem("field_limit_reached", 409) });
  renderFields();
  choose("project");
  const form = await openCreate();
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Fifty-one" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect((await within(form).findByRole("alert")).textContent).toBe(
    "The limit of 50 active organisation project fields is reached. Retire a field first.",
  );
});

test("adversarial: a switch of the record type drops the open form, so a draft never goes to another record type", async () => {
  const fetchMock = stubAll();
  renderFields();
  const form = await openCreate();
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Half typed" } });
  choose("risk_issue");
  await screen.findByRole("table", { name: "Active organisation risk/issue fields" });
  expect(screen.queryByRole("form", { name: "Create field" })).toBeNull();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
});

test("adversarial: a field label with HTML tags shows as text", async () => {
  stubAll({}, [fieldOf({ label: "<b>Bold</b>", record_type: "project" })]);
  renderFields();
  choose("project");
  const active = await screen.findByRole("table", { name: "Active organisation project fields" });
  expect(within(active).getByText("<b>Bold</b>")).toBeTruthy();
  expect(active.querySelector("b")).toBeNull();
});
