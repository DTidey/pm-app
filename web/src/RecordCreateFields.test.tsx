// Packet 172 AC4, AC5 (spec 147 section f, I4-16b, CF-05, CF-09): the fields of the project create
// form and of the risk/issue create Dialog, and the CF-05 refusal of the next ordinary edit.
// AT-56.31 (the form marks a required field), AT-56 bullets 2 and 4, AT-57.15, AT-57.19, AT-57.22.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fieldOf, projectFieldOf } from "./fieldTestSupport";
import type { FieldDefinition } from "./fieldsApi";
import { searchPeople } from "./peopleApi";
import { ProjectEditForm } from "./ProjectEditForm";
import { ProjectList } from "./ProjectList";
import type { ProjectDetail } from "./projectsApi";
import type { RecordFieldValue } from "./RecordFields";
import { type RiskDialogProps, RiskIssueDialog } from "./RiskIssueDialogs";
import type { RiskIssueView } from "./riskIssuesApi";
import {
  CONTRIBUTOR,
  NOT_RATED_RAG,
  OWNER,
  PROJECT_ID,
  bodyOf,
  callsTo,
  json,
  stubApi,
} from "./testSupport";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const LIST = "GET /api/v1/projects?limit=200";
const CREATE_PROJECT = "POST /api/v1/projects";
const PROJECT_FIELDS = "GET /api/v1/fields?record_type=project&state=active";
const RISK_FIELDS = `GET /api/v1/fields?record_type=risk_issue&project_id=${PROJECT_ID}&state=active`;
const CREATE_RISK = `POST /api/v1/projects/${PROJECT_ID}/risks-issues`;
const OTHER_PROJECT = "0190a000-0000-7000-8000-000000000099";

const BUDGET = fieldOf({ label: "Budget code", record_type: "project", required_on_create: true, help_text: "The cost code." });
const SPONSOR = fieldOf({ label: "Sponsor note", record_type: "project" });
const OLD_PROJECT = fieldOf({ label: "Old project field", record_type: "project", state: "retired" });
const IMPACT = fieldOf({ label: "Impact", record_type: "risk_issue", required_on_create: true });
const AGREED = fieldOf({ label: "Agreed", record_type: "risk_issue", type: "checkbox", required_on_create: true });
const MITIGATION = projectFieldOf({ label: "Mitigation", record_type: "risk_issue" });
const FOREIGN = fieldOf({ label: "Foreign", record_type: "risk_issue", tier: "project", project_id: OTHER_PROJECT });
const OLD_RISK = projectFieldOf({ label: "Old risk field", record_type: "risk_issue", state: "retired" });
const CREATED = {
  id: PROJECT_ID,
  display_id: "P-9",
  name: "Launch",
  lifecycle_status: "planned",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
};

function list(items: FieldDefinition[]) {
  return () => json({ items, card_field_keys: null });
}

async function openProjectForm() {
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create project" }));
  return screen.getByRole("form", { name: "Create project" });
}

test("AC4, AT-56.31, AT-57.15: the project form shows the active project fields and marks the required one", async () => {
  stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list([BUDGET, SPONSOR, OLD_PROJECT]),
  });
  const form = await openProjectForm();
  const group = await within(form).findByRole("group", { name: "Fields" });
  expect(within(group).getByLabelText("Budget code (required)")).toBeTruthy();
  expect(within(group).getByLabelText("Sponsor note")).toBeTruthy();
  expect(within(group).getByText("The cost code.")).toBeTruthy();
  expect(within(group).queryByLabelText(/Old project field/)).toBeNull();
});

test("AC4, AT-56 bullet 2: a create without the required value stops locally and sends nothing", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list([BUDGET]),
  });
  const form = await openProjectForm();
  await within(form).findByLabelText("Budget code (required)");
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  const alert = await within(form).findByText("Enter a value for Budget code. It is required when a project is created.");
  expect(within(form).getByLabelText("Budget code (required)").getAttribute("aria-describedby")).toContain(alert.id);
  expect(callsTo(fetchMock, CREATE_PROJECT)).toHaveLength(0);
});

test("AC4: the create sends the filled values by key, and no empty value", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list([BUDGET, SPONSOR]),
    [CREATE_PROJECT]: () => json(CREATED, 201),
  });
  const form = await openProjectForm();
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.change(await within(form).findByLabelText("Budget code (required)"), { target: { value: "B-100" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await screen.findByText("Project P-9 created: Launch")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE_PROJECT)[0])).toEqual({
    name: "Launch",
    priority: "medium",
    visibility: "organisation",
    custom_values: { [BUDGET.key]: "B-100" },
  });
});

test("adversarial: a field that became required after the form opened reads the fields again", async () => {
  let reads = 0;
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: () => json({ items: ++reads === 1 ? [] : [BUDGET], card_field_keys: null }),
    [CREATE_PROJECT]: () => json({ type: "field_value_not_valid", status: 422, key: BUDGET.key, label: "Budget code" }, 422),
  });
  const form = await openProjectForm();
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_FIELDS)).toHaveLength(1));
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await within(form).findByText("The fields changed. Check the fields and try again.")).toBeTruthy();
  expect(await within(form).findByLabelText("Budget code (required)")).toBeTruthy();
  expect((within(form).getByLabelText("Name") as HTMLInputElement).value).toBe("Launch");
});

test("adversarial: a value refusal of a shown field shows next to that field", async () => {
  stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list([BUDGET, SPONSOR]),
    [CREATE_PROJECT]: () => json({ type: "field_value_not_valid", status: 422, key: SPONSOR.key, label: "Sponsor note" }, 422),
  });
  const form = await openProjectForm();
  fireEvent.change(within(form).getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.change(await within(form).findByLabelText("Budget code (required)"), { target: { value: "B-1" } });
  fireEvent.change(within(form).getByLabelText("Sponsor note"), { target: { value: "x".repeat(501) } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await within(form).findByText("The value is not valid for Sponsor note. Enter at most 500 characters.")).toBeTruthy();
});

test("a failed field read shows Try again, and the create still goes without values", async () => {
  let reads = 0;
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: () => (++reads === 1 ? json({ detail: "busy" }, 503) : json({ items: [SPONSOR], card_field_keys: null })),
  });
  const form = await openProjectForm();
  expect(await within(form).findByText("The fields could not be loaded. Create sends no field value.")).toBeTruthy();
  fireEvent.click(within(form).getByRole("button", { name: "Try again" }));
  expect(await within(form).findByLabelText("Sponsor note")).toBeTruthy();
  expect(callsTo(fetchMock, PROJECT_FIELDS)).toHaveLength(2);
});

test("AT-55.124, AT-55.133: the person search of a new record names the new project or the new risk/issue", async () => {
  const page = () => json({ items: [], next_cursor: null });
  const fetchMock = stubApi({
    [`GET /api/v1/people?field_id=${BUDGET.id}&record_type=project`]: page,
    [`GET /api/v1/people?field_id=${IMPACT.id}&record_type=risk_issue&project_id=${PROJECT_ID}`]: page,
  });
  await searchPeople(BUDGET.id, { newProject: true }, "", null, "user");
  await searchPeople(IMPACT.id, { newRiskIssueIn: PROJECT_ID }, "", null, "user");
  const paths = fetchMock.mock.calls.map(([input]) => String(input));
  expect(paths).toEqual([
    `/api/v1/people?field_id=${BUDGET.id}&record_type=project`,
    `/api/v1/people?field_id=${IMPACT.id}&record_type=risk_issue&project_id=${PROJECT_ID}`,
  ]);
});

function dialogProps(extra: Partial<RiskDialogProps> = {}): RiskDialogProps {
  return {
    action: "create",
    projectId: PROJECT_ID,
    record: null,
    gone: false,
    csrfToken: "csrf-abc",
    onStart: vi.fn(),
    onDone: vi.fn(),
    onRefused: vi.fn(),
    onDenied: vi.fn(),
    onClose: vi.fn(),
    onSignedOut: vi.fn(),
    finalFocus: () => null,
    ...extra,
  };
}

test("AC4, AT-57.19, AT-57.22: the risk/issue Dialog shows the active fields of this project only", async () => {
  stubApi({ [RISK_FIELDS]: list([MITIGATION, IMPACT, FOREIGN, OLD_RISK]) });
  render(<RiskIssueDialog {...dialogProps()} />);
  const group = await screen.findByRole("group", { name: "Fields" });
  const labels = [...group.querySelectorAll("label")].map((label) => label.textContent);
  // Organisation fields first, then the project custom fields of this project.
  expect(labels).toEqual(["Impact (required)", "Mitigation"]);
});

test("AC4, AT-56 bullet 2: the risk/issue Dialog refuses an empty required field, then sends the values", async () => {
  const saved = vi.fn();
  const fetchMock = stubApi({
    [RISK_FIELDS]: list([IMPACT, AGREED, MITIGATION]),
    [CREATE_RISK]: () => json({ id: "r1" }, 201),
  });
  render(<RiskIssueDialog {...dialogProps({ onDone: saved })} />);
  fireEvent.change(await screen.findByLabelText("Title"), { target: { value: "Supplier late" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  expect(
    await screen.findByText("Enter a value for Impact. It is required when a risk or issue is created."),
  ).toBeTruthy();
  // A required checkbox always holds a value.
  expect(screen.queryByText(/Enter a value for Agreed/)).toBeNull();
  expect(callsTo(fetchMock, CREATE_RISK)).toHaveLength(0);
  fireEvent.change(screen.getByLabelText("Impact (required)"), { target: { value: "High" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE_RISK)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, CREATE_RISK)[0])).toMatchObject({
    title: "Supplier late",
    custom_values: { [IMPACT.key]: "High", [AGREED.key]: false },
  });
});

test("an edit Dialog reads no field definition", async () => {
  const fetchMock = stubApi({});
  render(<RiskIssueDialog {...dialogProps({ action: "edit", record: riskRecord() })} />);
  await screen.findByRole("dialog");
  expect(fetchMock.mock.calls.filter(([input]) => String(input).includes("/fields"))).toHaveLength(0);
});

const IMPACT_VALUE: RecordFieldValue = {
  field_id: IMPACT.id,
  key: IMPACT.key,
  tier: "organisation",
  label: "Impact",
  help_text: null,
  type: "text",
  settings: {},
  display_order: 0,
  value: null,
  required_on_create: true,
};

function riskRecord(): RiskIssueView {
  return {
    id: "0190c000-0000-7000-8000-00000000c00a",
    project_id: PROJECT_ID,
    display_id: "RI-1",
    kind: "risk",
    title: "Supplier late",
    description: null,
    status: "open",
    responsible_person: null,
    action_notes: null,
    edited_at: null,
    created_at: "2027-01-01T10:00:00Z",
    created_by: OWNER,
    updated_at: "2027-01-01T10:00:00Z",
    revision: 2,
    withdrawn: false,
    withdrawal: null,
    custom_values: [IMPACT_VALUE],
  };
}

test("AC5, AT-56 bullet 4: a managed edit refused for an empty required field names the field", async () => {
  const record = riskRecord();
  stubApi({
    [`PATCH /api/v1/risks-issues/${record.id}`]: () =>
      json({ type: "field_value_not_valid", status: 422, key: IMPACT.key, label: "Impact" }, 422),
  });
  render(<RiskIssueDialog {...dialogProps({ action: "edit", record })} />);
  fireEvent.change(await screen.findByLabelText("Status"), { target: { value: "closed" } });
  fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
  expect(
    await screen.findByText("Impact needs a value first. Set it in the fields of this risk or issue, then save again."),
  ).toBeTruthy();
});

function projectDetail(): ProjectDetail {
  return {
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
    risk_count: 0,
    issue_count: 0,
    revision: 4,
    custom_values: [{ ...IMPACT_VALUE, field_id: BUDGET.id, key: BUDGET.key, label: "Budget code" }],
  } as ProjectDetail;
}

test("AC5, AT-56 bullet 4: a project edit refused for an empty required field names the field", async () => {
  stubApi({
    [`PATCH /api/v1/projects/${PROJECT_ID}`]: () =>
      json({ type: "field_value_not_valid", status: 422, key: BUDGET.key, label: "Budget code" }, 422),
  });
  render(
    <ProjectEditForm
      project={projectDetail()}
      csrfToken="csrf-abc"
      onSaved={vi.fn()}
      onStale={vi.fn()}
      onCancel={vi.fn()}
      onSignedOut={vi.fn()}
    />,
  );
  fireEvent.change(screen.getByLabelText(/Target date/), { target: { value: "2027-06-30" } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(
    await screen.findByText("Budget code needs a value first. Set it in the fields of this project, then save again."),
  ).toBeTruthy();
});

// Round 2: every type that `FieldEditor.tsx` offers. Each optional field sends its value only when
// the user sets it. The other eight fields stay empty and are not sent.
const OPTIONS = { options: [{ id: "opt_aaaaaa", label: "Alpha", colour: "teal" as const, order: 0 }] };
const PERSON_ID = "0190c000-0000-7000-8000-00000000c0aa";
const TYPED: Record<string, FieldDefinition> = {
  text: fieldOf({ label: "Typed text", record_type: "project", type: "text" }),
  long_text: fieldOf({ label: "Typed long text", record_type: "project", type: "long_text" }),
  number: fieldOf({ label: "Typed number", record_type: "project", type: "number", settings: { decimal_places: 2 } }),
  date: fieldOf({ label: "Typed date", record_type: "project", type: "date" }),
  url: fieldOf({ label: "Typed URL", record_type: "project", type: "url" }),
  single_select: fieldOf({ label: "Typed select", record_type: "project", type: "single_select", settings: OPTIONS }),
  multi_select: fieldOf({ label: "Typed multi", record_type: "project", type: "multi_select", settings: OPTIONS }),
  checkbox: fieldOf({ label: "Typed checkbox", record_type: "project", type: "checkbox" }),
  person: fieldOf({ label: "Typed person", record_type: "project", type: "person", settings: { cardinality: "single" } }),
};
const PEOPLE_SEARCH = (field: FieldDefinition, record: string) =>
  `GET /api/v1/people?field_id=${field.id}&${record}&q=Pat`;

type Setter = (form: HTMLElement) => Promise<void>;
const SETTERS: [string, Setter, unknown][] = [
  ["text", async (form) => change(form, "Typed text", "Plain"), "Plain"],
  ["long_text", async (form) => change(form, "Typed long text", "Many words"), "Many words"],
  ["number", async (form) => change(form, "Typed number", "12.5"), 12.5],
  ["date", async (form) => change(form, "Typed date", "2027-03-01"), "2027-03-01"],
  ["url", async (form) => change(form, "Typed URL", "https://example.org/a"), "https://example.org/a"],
  ["single_select", async (form) => change(form, "Typed select", "opt_aaaaaa"), "opt_aaaaaa"],
  ["multi_select", async (form) => {
    fireEvent.click(within(within(form).getByRole("group", { name: "Typed multi" })).getByLabelText("Alpha"));
  }, ["opt_aaaaaa"]],
  ["checkbox", async (form) => {
    fireEvent.click(within(form).getByLabelText("Typed checkbox"));
  }, true],
  ["person", async (form) => {
    change(form, "Search people for Typed person", "Pat");
    fireEvent.click(within(within(form).getByRole("group", { name: "Typed person" })).getByRole("button", { name: "Search" }));
    fireEvent.click(await within(form).findByRole("button", { name: "Choose Pat Person" }));
  }, [PERSON_ID]],
];

function change(form: HTMLElement, label: string, value: string) {
  fireEvent.change(within(form).getByLabelText(label), { target: { value } });
}

function stubTyped() {
  return stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list(Object.values(TYPED)),
    [PEOPLE_SEARCH(TYPED.person, "record_type=project")]: () =>
      json({ items: [{ id: PERSON_ID, name: "Pat Person", teams: [] }], next_cursor: null }),
    [CREATE_PROJECT]: () => json(CREATED, 201),
  });
}

test.each(SETTERS)("AC4 round 2: an optional %s value is sent when set, and the empty fields are not", async (type, set, expected) => {
  const fetchMock = stubTyped();
  const form = await openProjectForm();
  await within(form).findByRole("group", { name: "Fields" });
  change(form, "Name", "Launch");
  await set(form);
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE_PROJECT)).toHaveLength(1));
  expect((bodyOf(callsTo(fetchMock, CREATE_PROJECT)[0]) as { custom_values?: unknown }).custom_values).toEqual({
    [TYPED[type].key]: expected,
  });
});

test("AC4 round 2: a create with every optional field empty sends no custom_values", async () => {
  const fetchMock = stubTyped();
  const form = await openProjectForm();
  await within(form).findByRole("group", { name: "Fields" });
  change(form, "Name", "Launch");
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE_PROJECT)).toHaveLength(1));
  expect(bodyOf(callsTo(fetchMock, CREATE_PROJECT)[0])).not.toHaveProperty("custom_values");
});

const OPTIONAL_BOX = fieldOf({ label: "Optional box", record_type: "project", type: "checkbox" });
const REQUIRED_BOX = fieldOf({ label: "Required box", record_type: "project", type: "checkbox", required_on_create: true });

async function createWithBoxes(tick: boolean) {
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list([OPTIONAL_BOX, REQUIRED_BOX]),
    [CREATE_PROJECT]: () => json(CREATED, 201),
  });
  const form = await openProjectForm();
  change(form, "Name", "Launch");
  const box = await within(form).findByLabelText("Optional box");
  if (tick) {
    fireEvent.click(box);
  }
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  await waitFor(() => expect(callsTo(fetchMock, CREATE_PROJECT)).toHaveLength(1));
  return (bodyOf(callsTo(fetchMock, CREATE_PROJECT)[0]) as { custom_values?: Record<string, unknown> }).custom_values;
}

test("AC4 round 2: a ticked optional checkbox is sent as true", async () => {
  expect(await createWithBoxes(true)).toEqual({ [OPTIONAL_BOX.key]: true, [REQUIRED_BOX.key]: false });
});

test("AC4 round 2: an untouched optional checkbox is not sent, and an unticked required one is sent as false", async () => {
  expect(await createWithBoxes(false)).toEqual({ [REQUIRED_BOX.key]: false });
});

test("AT-55.124 round 2: the person field of the project form searches with the new project record", async () => {
  const fetchMock = stubTyped();
  const form = await openProjectForm();
  await within(form).findByRole("group", { name: "Fields" });
  await SETTERS[8][1](form);
  expect(callsTo(fetchMock, PEOPLE_SEARCH(TYPED.person, "record_type=project"))).toHaveLength(1);
});

test("AT-55.133 round 2: the person field of the risk/issue Dialog searches with the new risk/issue of the project", async () => {
  const owner = fieldOf({ label: "Risk owner", record_type: "risk_issue", type: "person", settings: { cardinality: "single" } });
  const search = PEOPLE_SEARCH(owner, `record_type=risk_issue&project_id=${PROJECT_ID}`);
  const fetchMock = stubApi({
    [RISK_FIELDS]: list([owner]),
    [search]: () => json({ items: [{ id: PERSON_ID, name: "Pat Person", teams: [] }], next_cursor: null }),
  });
  render(<RiskIssueDialog {...dialogProps()} />);
  fireEvent.change(await screen.findByLabelText("Search people for Risk owner"), { target: { value: "Pat" } });
  fireEvent.click(within(screen.getByRole("group", { name: "Risk owner" })).getByRole("button", { name: "Search" }));
  expect(await screen.findByRole("button", { name: "Choose Pat Person" })).toBeTruthy();
  expect(callsTo(fetchMock, search)).toHaveLength(1);
});

test("round 2: a people search that ends the session signs out", async () => {
  const onSignedOut = vi.fn();
  stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [PROJECT_FIELDS]: list([TYPED.person]),
    [PEOPLE_SEARCH(TYPED.person, "record_type=project")]: () => json({ type: "unauthenticated" }, 401),
  });
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={onSignedOut} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create project" }));
  const form = screen.getByRole("form", { name: "Create project" });
  fireEvent.change(await within(form).findByLabelText("Search people for Typed person"), { target: { value: "Pat" } });
  fireEvent.click(within(within(form).getByRole("group", { name: "Typed person" })).getByRole("button", { name: "Search" }));
  await waitFor(() => expect(onSignedOut).toHaveBeenCalledWith("unauthenticated"));
});
