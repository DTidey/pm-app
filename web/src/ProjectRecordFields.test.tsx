// Packet 172 AC3 (spec 147 section f, I4-16b): the "Project fields" section with the record type
// risks and issues. AT-54.22, AT-70.25 and the card control rule of CF-06 (task fields only).
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import {
  CREATE,
  PROJECT_ACTIVE,
  PROJECT_RETIRED,
  fieldList,
  fieldOf,
  fieldPath,
  problem,
  projectFieldOf,
} from "./fieldTestSupport";
import { ProjectFields } from "./ProjectFields";
import {
  ADMIN,
  CONTRIBUTOR,
  OWNER,
  PROJECT_ID,
  PROJECT_READ,
  type Handler,
  bodyOf,
  callsTo,
  json,
  projectSummary,
  stubApi,
} from "./testSupport";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
const RISK_ACTIVE = `GET /api/v1/fields?record_type=risk_issue&project_id=${PROJECT_ID}&state=active`;
const RISK_RETIRED = `GET /api/v1/fields?record_type=risk_issue&project_id=${PROJECT_ID}&state=retired`;

const TASK_PHASE = projectFieldOf({ label: "Phase" });
const ORG_IMPACT = fieldOf({ label: "Impact", record_type: "risk_issue" });
const MITIGATION = projectFieldOf({ label: "Mitigation owner", record_type: "risk_issue", type: "person" });

function stubProject(extra: Record<string, Handler> = {}) {
  return stubApi({
    [PROJECT_READ]: () => json(projectSummary()),
    [PROJECT_ACTIVE]: fieldList([TASK_PHASE], []),
    [PROJECT_RETIRED]: fieldList([]),
    // The API sends the organisation fields first, and no card keys for risks/issues.
    [RISK_ACTIVE]: fieldList([ORG_IMPACT, MITIGATION]),
    [RISK_RETIRED]: fieldList([]),
    ...extra,
  });
}

async function openRiskPanel(me: Me = OWNER_ME) {
  render(<ProjectFields projectId={PROJECT_ID} me={me} onSignedOut={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "Project fields" }));
  await screen.findByRole("region", { name: "Project fields on tasks" });
  fireEvent.change(await screen.findByLabelText("Record type"), { target: { value: "risk_issue" } });
  return screen.findByRole("region", { name: "Project fields on risks and issues" });
}

test("AC3: the choice offers tasks and risks and issues. A project custom field never targets the project", async () => {
  stubProject();
  render(<ProjectFields projectId={PROJECT_ID} me={OWNER_ME} onSignedOut={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "Project fields" }));
  const choice = await screen.findByLabelText<HTMLSelectElement>("Record type");
  expect([...choice.options].map((option) => option.value)).toEqual(["task", "risk_issue"]);
});

test("AC3, AT-70.25, CF-06: the risk/issue list shows the project fields only and no card control", async () => {
  stubProject();
  const panel = await openRiskPanel();
  const active = await within(panel).findByRole("table", { name: "Active project fields on risks/issues" });
  expect(within(active).getByRole("row", { name: /Mitigation owner/ })).toBeTruthy();
  expect(within(active).queryByRole("row", { name: /Impact/ })).toBeNull();
  expect(within(within(active).getByRole("row", { name: /Mitigation owner/ })).getByText("None")).toBeTruthy();
  expect(within(panel).queryByRole("form", { name: "Fields on the board cards" })).toBeNull();
  expect(within(panel).queryByLabelText("Show on cards")).toBeNull();
});

test("AC3, CF-06: the task list keeps the card choice", async () => {
  stubProject();
  render(<ProjectFields projectId={PROJECT_ID} me={OWNER_ME} onSignedOut={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "Project fields" }));
  const panel = await screen.findByRole("region", { name: "Project fields on tasks" });
  expect(await within(panel).findByRole("form", { name: "Fields on the board cards" })).toBeTruthy();
});

test("AC3, AT-54.22: the owner creates a project custom field on risks/issues, without card or required flags", async () => {
  const created = projectFieldOf({ label: "Escalation", record_type: "risk_issue" });
  const fetchMock = stubProject({ [CREATE]: () => json(created, 201) });
  const panel = await openRiskPanel();
  fireEvent.click(await within(panel).findByRole("button", { name: "Create field" }));
  const form = within(panel).getByRole("form", { name: "Create field" });
  expect(within(form).queryByLabelText("Show on cards")).toBeNull();
  expect(within(form).queryByLabelText("Required when created")).toBeNull();
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Escalation" } });
  fireEvent.click(within(form).getByRole("button", { name: "Create" }));
  expect(await within(panel).findByText("Field Escalation saved.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    record_type: "risk_issue",
    project_id: PROJECT_ID,
    label: "Escalation",
    type: "text",
    settings: {},
    contributors_only: false,
    show_in_summary: false,
  });
});

test("AC3, CF-14: the promotion Dialog of a risk/issue field names the organisation risk/issue set", async () => {
  stubProject({
    [`GET ${fieldPath(MITIGATION, "/promotion")}`]: () =>
      json({ field: MITIGATION, statement: "The label becomes visible.", active_organisation_fields: 7, limit_reached: false }),
  });
  const panel = await openRiskPanel(ADMIN);
  fireEvent.click(await within(panel).findByRole("button", { name: "Promote Mitigation owner" }));
  const dialog = await screen.findByRole("dialog", { name: "Promote to an organisation field" });
  expect(within(dialog).getByText(/becomes an organisation risk\/issue field/)).toBeTruthy();
  expect(await within(dialog).findByText("Active organisation risk/issue fields: 7 of 50.")).toBeTruthy();
});

test("adversarial: a risk/issue field row ignores a stray show_on_cards flag of the answer", async () => {
  stubProject({ [RISK_ACTIVE]: fieldList([{ ...MITIGATION, show_on_cards: true }]) });
  const panel = await openRiskPanel();
  const active = await within(panel).findByRole("table", { name: "Active project fields on risks/issues" });
  // The flag column repeats the answer. The card control stays absent.
  expect(within(panel).queryByRole("form", { name: "Fields on the board cards" })).toBeNull();
  expect(within(active).getByRole("row", { name: /Mitigation owner/ })).toBeTruthy();
});

test("adversarial: a failed risk/issue list read shows the failure and no create form", async () => {
  stubProject({ [RISK_ACTIVE]: problem("forbidden", 403) });
  const panel = await openRiskPanel();
  expect((await within(panel).findByRole("alert")).textContent).toContain("The fields could not be loaded.");
  expect(within(panel).queryByRole("table")).toBeNull();
});
