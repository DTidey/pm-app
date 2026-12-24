// Packet 099 AC1 to AC6: the organisation field screen. The list, the form for each type, each
// refusal next to its control, retire and restore with a confirmation Dialog, and the access rule.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminFields } from "./AdminFields";
import { App } from "./App";
import {
  CREATE,
  ORG_ACTIVE,
  ORG_RETIRED,
  fieldList,
  fieldOf,
  fieldPath,
  problem,
} from "./fieldTestSupport";
import type { FieldDefinition } from "./fieldsApi";
import { ADMIN, type Handler, bodyOf, callsTo, headersOf, json, stubApi, testGate } from "./testSupport";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

const STATUS = fieldOf({ label: "Status colour", type: "single_select", show_on_cards: true, settings: {
  options: [
    { id: "opt_aaaaaa", label: "Green light", colour: "green", order: 0 },
    { id: "opt_bbbbbb", label: "Stop", colour: "red", order: 1 },
  ],
} });
const COST = fieldOf({ label: "Cost", type: "number", contributors_only: true, settings: { decimal_places: 2, unit: "GBP" } });
const OLD = fieldOf({ label: "Old code", state: "retired", revision: 4 });

function renderFields() {
  render(<AdminFields me={ADMIN} navigate={vi.fn()} onSignedOut={vi.fn()} onSessionChanged={vi.fn()} />);
}

function stubFields(extra: Record<string, Handler> = {}, active: FieldDefinition[] = [STATUS, COST]) {
  return stubApi({ [ORG_ACTIVE]: fieldList(active), [ORG_RETIRED]: fieldList([OLD]), ...extra });
}

async function openCreate() {
  fireEvent.click(await screen.findByRole("button", { name: "Create field" }));
  return screen.getByRole("form", { name: "Create field" });
}

function fill(form: HTMLElement, label: string, value: string) {
  fireEvent.change(within(form).getByLabelText(label), { target: { value } });
}

test("AT-54: the Fields screen lists the organisation task fields with label, key, type, state and flags", async () => {
  stubFields();
  renderFields();
  const active = await screen.findByRole("table", { name: "Active organisation fields" });
  const status = within(active).getByRole("row", { name: /Status colour/ });
  expect(within(status).getByText(STATUS.key)).toBeTruthy();
  expect(within(status).getByText("Single select (2 options)")).toBeTruthy();
  expect(within(status).getByText("Active")).toBeTruthy();
  expect(within(status).getByText("Show on cards")).toBeTruthy();
  const cost = within(active).getByRole("row", { name: /Cost/ });
  expect(within(cost).getByText("Contributors only")).toBeTruthy();
  const retired = screen.getByRole("table", { name: "Retired organisation fields" });
  const old = within(retired).getByRole("row", { name: /Old code/ });
  expect(within(old).getByText("Retired")).toBeTruthy();
  expect(within(old).getByRole("button", { name: "Restore Old code" })).toBeTruthy();
  expect(within(old).queryByRole("button", { name: /Edit|Retire/ })).toBeNull();
  // Convert and remove option come with I3-19. Promotion is for project fields only.
  expect(screen.queryByRole("button", { name: /Convert|Remove option|Promote/ })).toBeNull();
  expect(screen.getByRole("navigation", { name: "Administration" })).toBeTruthy();
});

test("AT-54: Create sends a text field with the CSRF token and no key, then reloads the list", async () => {
  const created = fieldOf({ label: "Ticket" });
  const fetchMock = stubFields({ [CREATE]: () => json(created, 201) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", "Ticket");
  fill(form, "Help text (optional)", "The support ticket.");
  fireEvent.click(within(form).getByLabelText("Show on cards"));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await screen.findByText("Field Ticket saved.")).toBeTruthy();
  const call = callsTo(fetchMock, CREATE)[0];
  expect(bodyOf(call)).toEqual({
    record_type: "task",
    label: "Ticket",
    help_text: "The support ticket.",
    type: "text",
    settings: {},
    show_on_cards: true,
    contributors_only: false,
    show_in_summary: false,
  });
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  expect(headersOf(call)["X-PM-Interaction"]).toBe("user");
  await waitFor(() => expect(callsTo(fetchMock, ORG_ACTIVE)).toHaveLength(2));
  expect(screen.queryByRole("form", { name: "Create field" })).toBeNull();
});

test.each([
  ["Long text", "long_text"],
  ["Date", "date"],
  ["Checkbox", "checkbox"],
  ["URL", "url"],
])("AT-54: a %s field has no settings and no required flag (CF-05)", async (name, type) => {
  const fetchMock = stubFields({ [CREATE]: () => json(fieldOf({ label: name, type: type as FieldDefinition["type"] }), 201) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", name);
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: type } });
  expect(within(form).queryByRole("group", { name: "Options" })).toBeNull();
  expect(within(form).queryByLabelText(/required/i)).toBeNull();
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await screen.findByText(`Field ${name} saved.`);
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({ type, settings: {} });
});

test("AT-54: a select field sends its options in order with palette names only (CSP-01)", async () => {
  const fetchMock = stubFields({ [CREATE]: () => json(fieldOf({ label: "Phase", type: "multi_select" }), 201) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", "Phase");
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: "multi_select" } });
  const options = within(form).getByRole("group", { name: "Options" });
  fireEvent.click(within(options).getByRole("button", { name: "Add option" }));
  fireEvent.click(within(options).getByRole("button", { name: "Add option" }));
  fill(options, "Option 1 label", "Build");
  fill(options, "Option 2 label", "Plan");
  const colour = within(options).getByLabelText("Option 2 colour") as HTMLSelectElement;
  expect([...colour.options].map((option) => option.value)).toEqual([
    "grey", "red", "orange", "yellow", "green", "teal", "blue", "purple", "pink",
  ]);
  fireEvent.change(colour, { target: { value: "purple" } });
  fireEvent.click(within(options).getByRole("button", { name: "Move option 2 up" }));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await screen.findByText("Field Phase saved.");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({
    type: "multi_select",
    settings: { options: [{ label: "Plan", colour: "purple" }, { label: "Build", colour: "grey" }] },
  });
});

test("AT-54: a number field sends its decimal places and unit, and a person field its cardinality", async () => {
  const fetchMock = stubFields({ [CREATE]: () => json(fieldOf({ label: "Saved" }), 201) });
  renderFields();
  let form = await openCreate();
  fill(form, "Label", "Effort");
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: "number" } });
  fireEvent.change(within(form).getByLabelText("Decimal places"), { target: { value: "6" } });
  fill(form, "Unit (optional)", "days");
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await screen.findByText("Field Saved saved.");
  form = await openCreate();
  fill(form, "Label", "Reviewers");
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: "person" } });
  fireEvent.change(within(form).getByLabelText("People"), { target: { value: "multiple" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE)).toHaveLength(2));
  const [number, person] = callsTo(fetchMock, CREATE).map(bodyOf);
  expect(number).toMatchObject({ type: "number", settings: { decimal_places: 6, unit: "days" } });
  expect(person).toMatchObject({ type: "person", settings: { cardinality: "multiple" } });
});

test("AT-54: Edit sends only the changed attributes with If-Match. Type and saved options stay", async () => {
  const edited = { ...STATUS, label: "Signal", revision: 2 };
  const fetchMock = stubFields({ [`PATCH ${fieldPath(STATUS)}`]: () => json(edited) });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Edit Status colour" }));
  const form = screen.getByRole("form", { name: "Edit field Status colour" });
  expect((within(form).getByLabelText("Type") as HTMLSelectElement).disabled).toBe(true);
  expect(within(form).queryByRole("button", { name: /Remove/ })).toBeNull();
  fill(form, "Label", "Signal");
  fill(form, "Option 2 label", "Halt");
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect(await screen.findByText("Field Signal saved.")).toBeTruthy();
  const call = callsTo(fetchMock, `PATCH ${fieldPath(STATUS)}`)[0];
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(bodyOf(call)).toEqual({
    label: "Signal",
    settings: {
      options: [
        { id: "opt_aaaaaa", label: "Green light", colour: "green" },
        { id: "opt_bbbbbb", label: "Halt", colour: "red" },
      ],
    },
  });
});

test("AT-54: a person field keeps its cardinality in an edit (CF-16)", async () => {
  const people = fieldOf({ label: "Reviewers", type: "person", settings: { cardinality: "multiple" } });
  const fetchMock = stubFields({ [`PATCH ${fieldPath(people)}`]: () => json(people) }, [people]);
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Edit Reviewers" }));
  const form = screen.getByRole("form", { name: "Edit field Reviewers" });
  const cardinality = within(form).getByLabelText("People") as HTMLSelectElement;
  expect(cardinality.disabled).toBe(true);
  expect(cardinality.value).toBe("multiple");
  fireEvent.click(within(form).getByLabelText("Show in summary"));
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  await screen.findByText("Field Reviewers saved.");
  expect(bodyOf(callsTo(fetchMock, `PATCH ${fieldPath(people)}`)[0])).toEqual({ show_in_summary: true });
});

test("AT-59: a create at the active field limit shows the limit next to Create", async () => {
  stubFields({ [CREATE]: problem("field_limit_reached", 409) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", "Fifty-one");
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  const alert = await within(form).findByRole("alert");
  expect(alert.textContent).toBe("The limit of 50 active organisation task fields is reached. Retire a field first.");
  expect(within(form).getByRole("button", { name: "Create" }).getAttribute("aria-describedby")).toBe(alert.id);
});

test("AT-59: the refusal of the 101st option names the option limit next to the options", async () => {
  stubFields({ [CREATE]: problem("field_settings_not_valid", 422) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", "Many");
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: "single_select" } });
  const options = within(form).getByRole("group", { name: "Options" });
  for (let n = 0; n < 101; n += 1) {
    fireEvent.click(within(options).getByRole("button", { name: "Add option" }));
  }
  fill(options, "Option 1 label", "First");
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  const alert = await within(options).findByRole("alert");
  expect(alert.textContent).toBe("A select field has at most 100 options. This field has 101.");
  expect(options.getAttribute("aria-describedby")).toBe(alert.id);
}, 20_000);

test("AT-59: a label over the limit shows the server message next to Label and keeps every character", async () => {
  const detail = [{ loc: ["body", "label"], msg: "String should have at most 100 characters", type: "string_too_long" }];
  stubFields({ [CREATE]: () => json({ detail }, 422) });
  renderFields();
  const form = await openCreate();
  const long = "L".repeat(101);
  fill(form, "Label", long);
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  const alert = await within(form).findByRole("alert");
  expect(alert.textContent).toBe("String should have at most 100 characters");
  const input = within(form).getByLabelText("Label") as HTMLInputElement;
  expect(input.value).toBe(long);
  expect(input.getAttribute("aria-describedby")).toBe(alert.id);
  expect(input.getAttribute("maxlength")).toBeNull();
});

test("AT-59: a help text refusal shows next to Help text", async () => {
  const detail = [{ loc: ["body", "help_text"], msg: "String should have at most 500 characters", type: "string_too_long" }];
  stubFields({ [CREATE]: () => json({ detail }, 422) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", "Notes");
  fill(form, "Help text (optional)", "h".repeat(501));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  const alert = await within(form).findByRole("alert");
  expect(within(form).getByLabelText("Help text (optional)").getAttribute("aria-describedby")).toBe(alert.id);
});

test("AT-59: refused option labels and units name the setting that breaks the limit", async () => {
  stubFields({ [CREATE]: problem("field_settings_not_valid", 422) });
  renderFields();
  const form = await openCreate();
  fill(form, "Label", "Size");
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: "single_select" } });
  const options = within(form).getByRole("group", { name: "Options" });
  fireEvent.click(within(options).getByRole("button", { name: "Add option" }));
  fireEvent.click(within(options).getByRole("button", { name: "Add option" }));
  fill(options, "Option 1 label", "Small");
  fill(options, "Option 2 label", "x".repeat(101));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect((await within(options).findByRole("alert")).textContent).toBe(
    "The label of option 2 has 101 characters. The limit is 100.",
  );
  fireEvent.change(within(form).getByLabelText("Type"), { target: { value: "number" } });
  fill(form, "Unit (optional)", "u".repeat(21));
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await waitFor(() =>
    expect(within(form).getByRole("alert").textContent).toBe("The unit has 21 characters. The limit is 20."),
  );
  expect(within(form).getByLabelText("Unit (optional)").getAttribute("aria-describedby")).toBe(
    within(form).getByRole("alert").id,
  );
});

test("a revision conflict on edit asks the administrator to open the field again", async () => {
  stubFields({ [`PATCH ${fieldPath(COST)}`]: () => json({ type: "revision_conflict", current: COST }, 409) });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Edit Cost" }));
  const form = screen.getByRole("form", { name: "Edit field Cost" });
  fill(form, "Unit (optional)", "EUR");
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect((await within(form).findByRole("alert")).textContent).toBe(
    "Someone else changed this field. Close this and open it again to see the current values.",
  );
});

test("AT-57: Retire asks for confirmation, then sends the retire and reloads", async () => {
  const retired = { ...COST, state: "retired" as const, revision: 2 };
  const fetchMock = stubFields({ [`POST ${fieldPath(COST, "/retire")}`]: () => json(retired) });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Retire Cost" }));
  const dialog = await screen.findByRole("dialog", { name: "Retire field" });
  expect(dialog.textContent).toContain("Its stored values stay");
  expect(callsTo(fetchMock, `POST ${fieldPath(COST, "/retire")}`)).toHaveLength(0);
  fireEvent.click(within(dialog).getByRole("button", { name: "Retire field" }));
  expect(await screen.findByText("Field Cost is retired.")).toBeTruthy();
  const call = callsTo(fetchMock, `POST ${fieldPath(COST, "/retire")}`)[0];
  expect(headersOf(call)["X-PM-CSRF-Token"]).toBe("csrf-abc");
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await waitFor(() => expect(callsTo(fetchMock, ORG_ACTIVE)).toHaveLength(2));
});

test("AT-57: Cancel in the retire Dialog sends nothing and returns the focus to Retire", async () => {
  const fetchMock = stubFields();
  renderFields();
  const retire = await screen.findByRole("button", { name: "Retire Cost" });
  retire.focus();
  fireEvent.click(retire);
  const dialog = await screen.findByRole("dialog", { name: "Retire field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  await waitFor(() => expect(document.activeElement).toBe(retire));
  expect(fetchMock.mock.calls.filter(([, init]) => init?.method === "POST")).toHaveLength(0);
});

test("AT-57: Restore sends the restore of the retired field", async () => {
  const fetchMock = stubFields({ [`POST ${fieldPath(OLD, "/restore")}`]: () => json({ ...OLD, state: "active" }) });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Restore Old code" }));
  const dialog = await screen.findByRole("dialog", { name: "Restore field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore field" }));
  expect(await screen.findByText("Field Old code is restored.")).toBeTruthy();
  expect(callsTo(fetchMock, `POST ${fieldPath(OLD, "/restore")}`)).toHaveLength(1);
});

test("AT-57, AT-59: a restore at the limit shows the limit in the Dialog and keeps it open", async () => {
  stubFields({ [`POST ${fieldPath(OLD, "/restore")}`]: problem("field_limit_reached", 409) });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Restore Old code" }));
  const dialog = await screen.findByRole("dialog", { name: "Restore field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Restore field" }));
  expect((await within(dialog).findByRole("alert")).textContent).toBe(
    "The limit of 50 active organisation task fields is reached. Retire a field first.",
  );
  expect(screen.getByRole("dialog", { name: "Restore field" })).toBeTruthy();
});

test("an admin 403 on the field list reports the loss of admin access", async () => {
  testGate.lost.mockClear();
  stubApi({ [ORG_ACTIVE]: () => json({ type: "forbidden" }, 403) });
  renderFields();
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(testGate.lost).toHaveBeenCalledTimes(1);
});

test("an administrator finds Fields in the administration navigation", async () => {
  window.history.replaceState(null, "", "/admin/users");
  stubApi({
    "GET /api/v1/me": () => json(ADMIN),
    "GET /api/v1/users?limit=200": () => json({ items: [], total: 0, next_cursor: null }),
    [ORG_ACTIVE]: fieldList([STATUS]),
    [ORG_RETIRED]: fieldList([]),
  });
  render(<App />);
  const nav = await screen.findByRole("navigation", { name: "Administration" });
  const link = within(nav).getByRole("link", { name: "Fields" });
  expect(link.getAttribute("href")).toBe("/admin/fields");
  fireEvent.click(link);
  expect(await screen.findByRole("heading", { name: "Fields" })).toBeTruthy();
  expect(await screen.findByRole("table", { name: "Active organisation fields" })).toBeTruthy();
});

test("a non-administrator gets Page not found at /admin/fields, no Fields entry and no field request", async () => {
  window.history.replaceState(null, "", "/admin/fields");
  const fetchMock = stubApi({ "GET /api/v1/me": () => json({ ...ADMIN, role: "contributor" }) });
  render(<App />);
  expect(await screen.findByRole("heading", { name: /Page not found/ })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Fields" })).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
  expect(screen.queryByRole("button", { name: "Create field" })).toBeNull();
  expect(fetchMock.mock.calls.filter(([input]) => String(input).includes("/fields"))).toHaveLength(0);
});
