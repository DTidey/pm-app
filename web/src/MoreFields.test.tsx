// Packet 100 AC4: the "More fields" section of the create form (DEC-52.11, CF-05, KX-06, AT-56).
// It is closed by default and reads no field until the user opens it. It offers the organisation
// task fields, and the project custom fields of the chosen project. A create with the KX-06 inputs
// alone still sends no custom field value (AT-56 named check).
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { fieldOf, projectFieldOf } from "./fieldTestSupport";
import { TaskForm } from "./TaskForm";
import {
  CONTRIBUTOR,
  type Handler,
  PLATFORM,
  PROJECT_ID,
  bodyOf,
  callsTo,
  deferred,
  json,
  projectSummary,
  stubApi,
  taskFormRoutes,
} from "./testSupport";

const CREATE = "POST /api/v1/tasks";
const TEAMS = "GET /api/v1/teams?limit=200";
const ORG_FIELDS = "GET /api/v1/fields?record_type=task";
const PROJECT_FIELDS = `GET /api/v1/fields?record_type=task&project_id=${PROJECT_ID}`;
const PROJECT_LIST = "GET /api/v1/projects?limit=200";
const TEAM_BOARDS = "GET /api/v1/team-boards";
const TEAM_PEOPLE = `GET /api/v1/teams/${PLATFORM.id}/board/people?limit=200`;

const ORG = fieldOf({ label: "Customer", help_text: "Who asked" });
const POINTS = fieldOf({ label: "Points", type: "number" });
const BUDGET = projectFieldOf({ label: "Budget code" });

function teamPage() {
  return json({ items: [{ retired: false, ...PLATFORM }], total: 1, next_cursor: null });
}

function list(...items: unknown[]) {
  return () => json({ items, card_field_keys: null });
}

function renderProjectForm(extra: Record<string, Handler> = {}) {
  const fetchMock = stubApi({
    ...taskFormRoutes(),
    [TEAMS]: teamPage,
    [PROJECT_FIELDS]: list(ORG, POINTS, BUDGET),
    [CREATE]: () => json({ display_id: "T-9" }, 201),
    ...extra,
  });
  const onCreated = vi.fn();
  render(
    <TaskForm
      projectId={PROJECT_ID}
      csrfToken={CONTRIBUTOR.csrf_token}
      onCreated={onCreated}
      onCancel={vi.fn()}
      onSignedOut={vi.fn()}
    />,
  );
  return { fetchMock, onCreated };
}

async function fillRequired() {
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "New task" } });
  await waitFor(() => expect(screen.getByRole("button", { name: "Create" })).toHaveProperty("disabled", false));
}

function openMore() {
  fireEvent.click(screen.getByRole("button", { name: "More fields" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// AC4 (DEC-52.11, AT-56 named check): the section is closed by default, and a create with the
// KX-06 inputs alone reads no field and sends no custom field value.
test("AT-56: More fields is closed by default and quick creation sends no value", async () => {
  const { fetchMock, onCreated } = renderProjectForm();
  const trigger = await screen.findByRole("button", { name: "More fields" });
  expect(trigger.getAttribute("aria-expanded")).toBe("false");
  expect(screen.queryByLabelText("Customer")).toBeNull();
  await fillRequired();
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(callsTo(fetchMock, PROJECT_FIELDS)).toHaveLength(0);
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("custom_values");
});

// AC4 (DEC-52.11, KX-07 order): the opened section lists the organisation fields, then the
// project fields of the project, with help text. Only the filled values go into the create.
test("AT-56: the opened section offers both tiers and sends only the filled values", async () => {
  const { fetchMock, onCreated } = renderProjectForm();
  await fillRequired();
  openMore();
  const budget = await screen.findByLabelText("Budget code");
  const labels = [...document.querySelectorAll(".more-fields label")].map((label) => label.textContent);
  expect(labels).toEqual(["Customer", "Points", "Budget code"]);
  expect(screen.getByText("Who asked")).toBeTruthy();
  fireEvent.change(budget, { target: { value: "B-17" } });
  fireEvent.change(screen.getByLabelText("Points"), { target: { value: "3" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({
    custom_values: { [BUDGET.key]: "B-17", [POINTS.key]: 3 },
  });
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty(`custom_values.${ORG.key}`);
});

// AC4 (AT-55, packet 086): a value refusal names the key. It shows next to that field, the
// section opens, and the entered text stays.
test("AT-55: a value refusal of the create shows next to its field", async () => {
  renderProjectForm({
    [CREATE]: () => json({ type: "field_value_not_valid", status: 422, key: POINTS.key, label: "Points" }, 422),
  });
  await fillRequired();
  openMore();
  fireEvent.change(await screen.findByLabelText("Points"), { target: { value: "1e99" } });
  fireEvent.click(screen.getByRole("button", { name: "More fields" })); // closed again
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  const alert = await screen.findByText(/The value is not valid for Points/);
  expect(screen.getByRole("button", { name: "More fields" }).getAttribute("aria-expanded")).toBe("true");
  expect(screen.getByLabelText("Points").getAttribute("aria-describedby")).toContain(alert.id);
  expect(screen.getByLabelText<HTMLInputElement>("Points").value).toBe("1e99");
  expect(screen.getByLabelText<HTMLInputElement>("Title").value).toBe("New task");
});

// AC4 (DEC-52.11): on a team board, the project custom fields appear only after the project
// choice. Operational work offers the organisation fields only (CF-07).
test("AT-56: on a team board the project fields follow the project choice", async () => {
  const fetchMock = stubApi({
    ...taskFormRoutes(),
    [TEAMS]: teamPage,
    [PROJECT_LIST]: () =>
      json({
        items: [{ id: PROJECT_ID, display_id: "P-1", name: "Intranet", lifecycle_status: "active", task_counts: {} }],
        total: 1,
        next_cursor: null,
      }),
    [TEAM_BOARDS]: () => json({ items: [PLATFORM] }),
    [TEAM_PEOPLE]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/projects/${PROJECT_ID}`]: () => json(projectSummary()),
    [ORG_FIELDS]: list(ORG),
    [PROJECT_FIELDS]: list(ORG, BUDGET),
  });
  render(
    <TaskForm teamId={PLATFORM.id} csrfToken={CONTRIBUTOR.csrf_token} onCreated={vi.fn()} onCancel={vi.fn()} onSignedOut={vi.fn()} />,
  );
  openMore();
  await screen.findByLabelText("Customer");
  expect(screen.queryByLabelText("Budget code")).toBeNull();
  const origin = await screen.findByLabelText("Project or Operational");
  await waitFor(() => expect(origin.querySelectorAll("option").length).toBeGreaterThan(2));
  fireEvent.change(origin, { target: { value: "operational" } });
  await waitFor(() => expect(callsTo(fetchMock, ORG_FIELDS).length).toBeGreaterThan(0));
  expect(screen.queryByLabelText("Budget code")).toBeNull();
  fireEvent.change(origin, { target: { value: PROJECT_ID } });
  await screen.findByLabelText("Budget code");
});

// AT-145.8 (DEC-52.11, open item 14): the creator reads five task fields and can write two. The
// server takes a value only for an active task field of the organisation or of the task's own
// project (`_available` in `api/src/pm/modules/fields/task_values.py`, AC-25 rules 16 and 17).
// So the creator cannot write a retired field or a field of another project. "More fields" shows
// only the two fields that the creator can write, and the create sends no other key.
test("AT-145.8: More fields shows only the task fields that the creator can write", async () => {
  const retiredOrg = fieldOf({ label: "Old customer", state: "retired" });
  const retiredProject = projectFieldOf({ label: "Old budget", state: "retired" });
  const otherProject = fieldOf({ tier: "project", project_id: "0190a000-0000-7000-8000-0000000000ff", label: "Other budget" });
  const { fetchMock, onCreated } = renderProjectForm({
    [PROJECT_FIELDS]: list(ORG, retiredOrg, BUDGET, retiredProject, otherProject),
  });
  await fillRequired();
  openMore();
  await screen.findByLabelText("Budget code");
  const labels = [...document.querySelectorAll(".more-fields label")].map((label) => label.textContent);
  expect(labels).toEqual(["Customer", "Budget code"]);
  for (const label of ["Old customer", "Old budget", "Other budget"]) {
    expect(screen.queryByLabelText(label)).toBeNull();
    expect(screen.queryByText(label)).toBeNull();
  }
  fireEvent.change(screen.getByLabelText("Customer"), { target: { value: "Finance" } });
  fireEvent.change(screen.getByLabelText("Budget code"), { target: { value: "B-9" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toHaveProperty("custom_values", { [ORG.key]: "Finance", [BUDGET.key]: "B-9" });
});

// AC4 adversarial: a failed field read shows a message, and Create still works without values.
test("a failed field read keeps quick creation", async () => {
  const { fetchMock, onCreated } = renderProjectForm({ [PROJECT_FIELDS]: () => json({}, 500) });
  await fillRequired();
  openMore();
  await screen.findByText(/The fields could not be loaded/);
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("custom_values");
});

// AC4 round 2 (01 section 12.1): a project change reads the fields again. While they load, a
// filled value cannot show, so Create waits and sends nothing. After the read, the value shows
// again and goes into the create.
test("AT-56: a project change holds Create until the fields load, so no value drops unseen", async () => {
  const gate = deferred();
  const fetchMock = stubApi({
    ...taskFormRoutes(),
    [TEAMS]: teamPage,
    [PROJECT_LIST]: () =>
      json({
        items: [{ id: PROJECT_ID, display_id: "P-1", name: "Intranet", lifecycle_status: "active", task_counts: {} }],
        total: 1,
        next_cursor: null,
      }),
    [TEAM_BOARDS]: () => json({ items: [PLATFORM] }),
    [TEAM_PEOPLE]: () => json({ items: [], total: 0, next_cursor: null }),
    [`GET /api/v1/projects/${PROJECT_ID}`]: () => json(projectSummary()),
    [ORG_FIELDS]: list(ORG),
    [PROJECT_FIELDS]: () => gate.promise,
    [CREATE]: () => json({ display_id: "T-9" }, 201),
  });
  const onCreated = vi.fn();
  render(
    <TaskForm teamId={PLATFORM.id} csrfToken={CONTRIBUTOR.csrf_token} onCreated={onCreated} onCancel={vi.fn()} onSignedOut={vi.fn()} />,
  );
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "New task" } });
  openMore();
  fireEvent.change(await screen.findByLabelText("Customer"), { target: { value: "Acme" } });
  const origin = await screen.findByLabelText("Project or Operational");
  await waitFor(() => expect(origin.querySelectorAll("option").length).toBeGreaterThan(2));
  fireEvent.change(origin, { target: { value: PROJECT_ID } });
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_FIELDS)).toHaveLength(1));
  expect(screen.queryByLabelText("Customer")).toBeNull();
  expect(screen.getByText("Loading the fields. Create waits for them.")).toBeTruthy();
  const create = screen.getByRole("button", { name: "Create" });
  expect(create).toHaveProperty("disabled", true);
  fireEvent.click(create);
  fireEvent.submit(create.closest("form") as HTMLFormElement);
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  gate.resolve(json({ items: [ORG, BUDGET], card_field_keys: null }));
  expect(await screen.findByDisplayValue("Acme")).toBeTruthy();
  await waitFor(() => expect(screen.getByRole("button", { name: "Create" })).toHaveProperty("disabled", false));
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toMatchObject({ custom_values: { [ORG.key]: "Acme" } });
});

// AC4 round 2: a failed read while a filled value cannot show also holds Create.
test("a failed field read with a filled value holds Create", async () => {
  let fail = false;
  const { fetchMock } = renderProjectForm({
    [PROJECT_FIELDS]: () => (fail ? json({}, 500) : list(ORG)()),
  });
  await fillRequired();
  openMore();
  fireEvent.change(await screen.findByLabelText("Customer"), { target: { value: "Acme" } });
  fail = true;
  fireEvent.click(screen.getByRole("button", { name: "More fields" })); // close
  fireEvent.click(screen.getByRole("button", { name: "More fields" })); // open: a new read fails
  // Round 3: the note next to Create names the failure, not a load, and offers a way out
  await screen.findByText(/your field values cannot show/);
  expect(screen.queryByText("Loading the fields. Create waits for them.")).toBeNull();
  expect(screen.getByRole("button", { name: "Create" })).toHaveProperty("disabled", true);
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  // Try again reads once more. A good answer shows the kept value, and Create returns
  fail = false;
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  expect(await screen.findByDisplayValue("Acme")).toBeTruthy();
  await waitFor(() => expect(screen.getByRole("button", { name: "Create" })).toHaveProperty("disabled", false));
});

// Round 3: when the read keeps failing, Discard field values clears the hidden values, and Create
// works without them.
test("a failed field read can discard the field values, and Create works", async () => {
  let fail = false;
  const { fetchMock, onCreated } = renderProjectForm({
    [PROJECT_FIELDS]: () => (fail ? json({}, 500) : list(ORG)()),
  });
  await fillRequired();
  openMore();
  fireEvent.change(await screen.findByLabelText("Customer"), { target: { value: "Acme" } });
  fail = true;
  fireEvent.click(screen.getByRole("button", { name: "More fields" }));
  fireEvent.click(screen.getByRole("button", { name: "More fields" }));
  await screen.findByText(/your field values cannot show/);
  fireEvent.click(screen.getByRole("button", { name: "Try again" }));
  await waitFor(() => expect(callsTo(fetchMock, PROJECT_FIELDS)).toHaveLength(3));
  await screen.findByText(/your field values cannot show/);
  fireEvent.click(screen.getByRole("button", { name: "Discard field values" }));
  expect(screen.queryByText(/your field values cannot show/)).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await waitFor(() => expect(onCreated).toHaveBeenCalled());
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).not.toHaveProperty("custom_values");
});
