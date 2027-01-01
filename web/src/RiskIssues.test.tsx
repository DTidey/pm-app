// Packet 162 AC1 to AC7 (spec 147 section b, I4-08): the risks and issues register of the project
// page. AT-02.23, AT-02.24, AT-02.25, AT-12.42, AT-12.43, AT-38.48, AT-98.20 and AT-98.21 of the
// Increment 4 catalogue are the web cases. The live cases are in RiskIssuesLive.test.tsx.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { Me } from "./api";
import { Board } from "./Board";
import { ProjectOverview } from "./ProjectOverview";
import { RISK_CONFLICT_MESSAGE, RISK_RETRY_MESSAGE } from "./RiskIssueDialogs";
import {
  ADMIN,
  CONTRIBUTOR,
  NOT_RATED_RAG,
  OWNER,
  PROJECT_ID,
  VIEWER,
  board,
  bodyOf,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const READ = `GET /api/v1/projects/${PROJECT_ID}`;
const REGISTER = `GET /api/v1/projects/${PROJECT_ID}/risks-issues`;
const ADMIN_LIST = `${REGISTER}?include_withdrawn=true`;
const CREATE = `POST /api/v1/projects/${PROJECT_ID}/risks-issues`;
const CANDIDATES = `GET /api/v1/projects/${PROJECT_ID}/responsible-candidates`;
const riskId = (n: number) => `0190e000-0000-7000-8000-${String(n).padStart(12, "0")}`;
const record = (n: number, action = "") => `/api/v1/risks-issues/${riskId(n)}${action === "" ? "" : `/${action}`}`;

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
  task_counts: { todo: 4, in_progress: 2, blocked: 1, done: 3 },
  rag: NOT_RATED_RAG,
  risk_count: 1,
  issue_count: 1,
};
const MANAGED = { ...VIEW, revision: 3, grants: [] };
const ARCHIVED = { ...MANAGED, archived: true };
const OWNER_ME: Me = { ...CONTRIBUTOR, id: OWNER.id, name: OWNER.name };
const PAT = { id: "0190-pat", name: "Pat Planner" };
// Packet 162: a history entry names people with UUIDs, as the API does (`historyContract.ts`).
const ACTOR = { id: "0190c000-0000-7000-8000-00000000a001", name: OWNER.name };
const PAT_REF = { ...PAT, id: "0190c000-0000-7000-8000-00000000a002" };
function hid(n: number) {
  return `0190c000-0000-7000-8000-0000000001${String(n).padStart(2, "0")}`;
}

function risk(n: number, title: string, extra: Record<string, unknown> = {}) {
  return {
    id: riskId(n),
    project_id: PROJECT_ID,
    display_id: `RI-${n}`,
    kind: "risk",
    title,
    description: null,
    status: "open",
    responsible_person: null,
    action_notes: null,
    edited_at: null,
    created_at: "2027-01-05T09:30:00Z",
    created_by: OWNER,
    updated_at: "2027-01-05T09:30:00Z",
    revision: 1,
    withdrawn: false,
    withdrawal: null,
    ...extra,
  };
}

const VENDOR = risk(2, "Vendor delay", {
  responsible_person: { ...PAT, active: true },
  description: "The vendor can ship late.",
  action_notes: "Weekly call.",
  status: "in_progress",
});
const OUTAGE = risk(1, "Server outage", {
  kind: "issue",
  responsible_person: { id: "0190-sam", name: "Sam Gone", active: false },
});

function page(items: object[], cursor: string | null = null) {
  return { items, total: items.length, next_cursor: cursor };
}

// Answers in order. The last answer repeats.
function answers(...bodies: (object | Response)[]) {
  let index = 0;
  return () => {
    const next = bodies[Math.min(index++, bodies.length - 1)];
    return next instanceof Response ? next : json(next);
  };
}

const problem = (status: number, type?: string, extra: object = {}) =>
  () => json(type === undefined ? { detail: [{ loc: ["body", "title"], msg: "too long" }] } : { type, ...extra }, status);

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderPage(me: Me = OWNER_ME) {
  render(<ProjectOverview projectId={PROJECT_ID} me={me} navigate={vi.fn()} onSignedOut={vi.fn()} />);
}

function section() {
  return screen.getByRole("region", { name: "Risks and issues" });
}

async function rows(): Promise<string[][]> {
  const table = await screen.findByRole("table", { name: "Risks and issues register" });
  return within(table)
    .getAllByRole("row")
    .slice(1)
    .map((row) => [...row.querySelectorAll("th, td")].map((cell) => cell.textContent ?? ""));
}

async function openDetail(id: string) {
  fireEvent.click(await screen.findByRole("button", { name: `Open ${id}` }));
  return screen.findByRole("region", { name: new RegExp(`^${id}: `) });
}

async function openDialog(scope: HTMLElement, button: string, title: string) {
  fireEvent.click(within(scope).getByRole("button", { name: button }));
  return screen.findByRole("dialog", { name: title });
}

function type(scope: HTMLElement, label: string, value: string) {
  fireEvent.change(within(scope).getByLabelText(label), { target: { value } });
}

function save(dialog: HTMLElement, name: string) {
  fireEvent.click(within(dialog).getByRole("button", { name }));
}

// AT-98.20 (DEC-27, KX-02), AT-38.48 (AC-02): a Portfolio viewer reads every row with its RI- ID,
// the kind, the title, the status, the responsible person and the update time, and the unresolved
// counts. The register offers no create, edit or withdraw control
test("AT-98.20, AT-38.48: a viewer reads the register and the counts with no write control", async () => {
  const fetchMock = stubApi({ [READ]: () => json(VIEW), [REGISTER]: () => json(page([VENDOR, OUTAGE])) });
  renderPage(VIEWER);
  expect(await rows()).toEqual([
    ["RI-2", "Risk", "Vendor delay", "In progress", "Pat Planner", "2027-01-05 09:30 UTC", "Open"],
    ["RI-1", "Issue", "Server outage", "Open", "Sam Gone (No longer active)", "2027-01-05 09:30 UTC", "Open"],
  ]);
  const counts = within(section()).getByLabelText("Unresolved risks and issues");
  expect(counts.textContent).toBe("Unresolved risks1Unresolved issues1");
  expect(within(section()).queryByRole("button", { name: "New risk or issue" })).toBeNull();
  const detail = await openDetail("RI-2");
  expect(within(detail).queryByRole("button", { name: /^(Edit|Correct text|Withdraw|History|Revisions) / })).toBeNull();
  expect(within(section()).queryByRole("button", { name: "Show withdrawn risks and issues" })).toBeNull();
  expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(0);
});

// AT-02.24, AT-02.25 (AC-11): a Contributor who is not the owner gets no create and no edit control.
// A responsible person is not thereby an editor
test("AT-02.24, AT-02.25: a non-owner Contributor gets no create and no edit control", async () => {
  stubApi({ [READ]: () => json(VIEW), [REGISTER]: () => json(page([VENDOR])) });
  renderPage({ ...CONTRIBUTOR, id: PAT.id, name: PAT.name });
  await rows();
  expect(within(section()).queryByRole("button", { name: "New risk or issue" })).toBeNull();
  const detail = await openDetail("RI-2");
  expect(within(detail).getAllByRole("button").map((button) => button.textContent)).toEqual(["Close details"]);
});

// AT-98.21 (DEC-27): the detail shows the RI- ID, every field, the dates and the Edited marker
test("AT-98.21: the detail of a risk/issue shows its RI- ID and every field", async () => {
  const edited = { ...VENDOR, edited_at: "2027-01-07T08:15:00Z", revision: 2 };
  stubApi({ [READ]: () => json(VIEW), [REGISTER]: () => json(page([edited])) });
  renderPage(VIEWER);
  const detail = await openDetail("RI-2");
  expect(within(detail).getByRole("heading", { name: "RI-2: Vendor delay" })).toBeTruthy();
  await waitFor(() => expect(document.activeElement?.textContent).toBe("RI-2: Vendor delay"));
  const facts = within(detail).getByLabelText("Details of RI-2");
  expect(facts.textContent).toContain("IDRI-2KindRiskStatusIn progressResponsible personPat Planner");
  expect(facts.textContent).toContain("Created2027-01-05 09:30 UTC by Olive Owner");
  expect(facts.textContent).toContain("TextEdited 2027-01-07 08:15 UTC");
  expect(within(detail).getByText("The vendor can ship late.")).toBeTruthy();
  expect(within(detail).getByText("Weekly call.")).toBeTruthy();
});

// AC1: the filters of the API. Kind and one status, then every status
test("AC1: the kind and status filters read the register with the API parameters", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [REGISTER]: () => json(page([VENDOR])),
    [`${REGISTER}?kind=issue`]: () => json(page([OUTAGE])),
    [`${REGISTER}?kind=issue&status=closed`]: () => json(page([])),
    [`${REGISTER}?kind=issue&status=open&status=in_progress&status=closed`]: () => json(page([OUTAGE])),
  });
  renderPage(VIEWER);
  await rows();
  type(section(), "Filter by kind", "issue");
  await waitFor(() => expect(screen.getByText("Server outage")).toBeTruthy());
  type(section(), "Filter by status", "closed");
  expect(await screen.findByText("No risk or issue matches the filters.")).toBeTruthy();
  type(section(), "Filter by status", "all");
  await waitFor(() => expect(screen.getByText("Server outage")).toBeTruthy());
  expect(callsTo(fetchMock, `${REGISTER}?kind=issue&status=closed`)).toHaveLength(1);
});

// AT-02.23 (AC-11, DEC-10): the owner creates a risk/issue with a responsible person from the
// candidates. A blank title is refused before the send. The register shows the new record
test("AT-02.23: the owner creates a risk/issue, and the register shows it", async () => {
  const created = risk(3, "Budget cut", { responsible_person: { ...PAT, active: true } });
  const fetchMock = stubApi({
    [READ]: answers(MANAGED, { ...MANAGED, risk_count: 2 }),
    [REGISTER]: answers(page([VENDOR]), page([created, VENDOR])),
    [`${CANDIDATES}?q=Pat`]: () => json(page([PAT])),
    [CREATE]: () => json(created, 201),
  });
  renderPage();
  await rows();
  const dialog = await openDialog(section(), "New risk or issue", "New risk or issue");
  save(dialog, "Create");
  expect(within(dialog).getByText("Enter a title.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(0);
  type(dialog, "Title", "Budget cut");
  expect(within(dialog).getByText("10 of 250 characters")).toBeTruthy();
  type(dialog, "Find a person", "Pat");
  fireEvent.click(within(dialog).getByRole("button", { name: "Search people" }));
  fireEvent.click(await within(dialog).findByRole("button", { name: "Choose Pat Planner" }));
  save(dialog, "Create");
  expect(await screen.findByText("RI-3 created.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    kind: "risk",
    title: "Budget cut",
    status: "open",
    responsible_person_id: PAT.id,
  });
  await waitFor(() => expect(screen.getByText("Budget cut")).toBeTruthy());
  await waitFor(() => expect(within(section()).getByLabelText("Unresolved risks and issues").textContent).toContain("risks2"));
});

// AC3: the create refusals keep the input. 403 reads the project again
test.each([
  ["403", problem(403, "forbidden"), "You cannot add a risk or issue to this project."],
  ["404", problem(404, "not_found"), "This project is no longer available."],
  ["422 invalid_reference", problem(422, "invalid_reference"), "This person cannot be the responsible person. Choose another person."],
  ["422 validation", problem(422), "Check the fields."],
  ["503 retry", problem(503, "write_conflict_retry"), RISK_RETRY_MESSAGE],
])("AC3: a create refused with %s keeps the input and shows its message", async (_name, answer, message) => {
  stubApi({ [READ]: () => json(MANAGED), [REGISTER]: () => json(page([])), [CREATE]: answer });
  renderPage();
  await screen.findByText("No risk or issue matches the filters.");
  const dialog = await openDialog(section(), "New risk or issue", "New risk or issue");
  type(dialog, "Title", "Budget cut");
  save(dialog, "Create");
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect((within(dialog).getByLabelText("Title") as HTMLInputElement).value).toBe("Budget cut");
});

// Adversarial: a second press during a pending create sends nothing
test("AC3: a double press of Create sends one request", async () => {
  const held = deferred();
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [REGISTER]: () => json(page([])), [CREATE]: () => held.promise });
  renderPage();
  await screen.findByText("No risk or issue matches the filters.");
  const dialog = await openDialog(section(), "New risk or issue", "New risk or issue");
  type(dialog, "Title", "Budget cut");
  save(dialog, "Create");
  save(dialog, "Create");
  expect(await within(dialog).findByText("Saving.")).toBeTruthy();
  expect(callsTo(fetchMock, CREATE)).toHaveLength(1);
  held.resolve(json(risk(3, "Budget cut"), 201));
  expect(await screen.findByText("RI-3 created.")).toBeTruthy();
});

// AT-12.42 (DEC-10, PR-03): the owner closes a risk/issue with a managed edit. The PATCH names the
// status only, with If-Match. The screen sends no task or board request, and the task counts come
// from the project read again. The server side of the rule is in packet 159. The end-to-end check
// of unchanged counts is the e2e test `risks-issues.spec.ts`, step AT-12.42
test("AT-12.42: a status change sends a managed edit and no task or board request", async () => {
  const closed = { ...VENDOR, status: "closed", revision: 2 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: answers(page([VENDOR]), page([])),
    [`PATCH ${record(2)}`]: () => json(closed),
  });
  renderPage();
  await screen.findByRole("table", { name: "Task counts" });
  const detail = await openDetail("RI-2");
  const dialog = await openDialog(detail, "Edit RI-2", "Edit risk or issue");
  save(dialog, "Save changes");
  expect(within(dialog).getByText("Change the kind, the status or the responsible person first.")).toBeTruthy();
  type(dialog, "Status", "closed");
  save(dialog, "Save changes");
  expect(await screen.findByText("RI-2 saved.")).toBeTruthy();
  const call = callsTo(fetchMock, `PATCH ${record(2)}`)[0];
  expect(bodyOf(call)).toEqual({ status: "closed" });
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  // The detail shows the saved record, also when the filter no longer lists it.
  expect(within(screen.getByRole("region", { name: /^RI-2: / })).getByText("Closed")).toBeTruthy();
  // The page reads the project again for the unresolved counts.
  await waitFor(() => expect(callsTo(fetchMock, READ)).toHaveLength(2));
  const paths = fetchMock.mock.calls.map(([input]) => String(input));
  expect(paths.filter((path) => /\/tasks|\/board/.test(path))).toEqual([]);
});

// AC3 (DEC-10): a managed edit clears the responsible person with null
test("AC3: clearing the responsible person sends null", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: () => json({ ...VENDOR, responsible_person: null, revision: 2 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Edit RI-2", "Edit risk or issue");
  fireEvent.click(within(dialog).getByRole("button", { name: "Clear responsible person" }));
  save(dialog, "Save changes");
  expect(await screen.findByText("RI-2 saved.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, `PATCH ${record(2)}`)[0])).toEqual({ responsible_person_id: null });
});

// AC4 (CON-01): a stale managed edit keeps the input. The current record of the answer becomes the
// base, so the second save sends its revision
test("AC4: a revision conflict keeps the input and the next save uses the current revision", async () => {
  const current = { ...VENDOR, title: "Vendor delay (new)", revision: 5 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: answers(json({ type: "revision_conflict", current }, 409), { ...current, status: "closed", revision: 6 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Edit RI-2", "Edit risk or issue");
  type(dialog, "Status", "closed");
  save(dialog, "Save changes");
  expect(await within(dialog).findByText(RISK_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Status") as HTMLSelectElement).value).toBe("closed");
  save(dialog, "Save changes");
  expect(await screen.findByText("RI-2 saved.")).toBeTruthy();
  const calls = callsTo(fetchMock, `PATCH ${record(2)}`);
  expect(calls.map((call) => headersOf(call)["If-Match"])).toEqual(['"1"', '"5"']);
});

// AC4 (PUB-01, Decision 2): a correction names the changed text and a reason. No change and no
// reason are refused before the send
test("AC4: the owner corrects the title with a reason", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: () => json({ ...VENDOR, title: "Vendor delay in March", edited_at: "2027-01-08T10:00:00Z", revision: 2 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Correct text RI-2", "Correct risk or issue");
  expect((within(dialog).getByLabelText("Description") as HTMLTextAreaElement).value).toBe("The vendor can ship late.");
  type(dialog, "Reason", "Typo");
  save(dialog, "Save correction");
  expect(within(dialog).getByText("Change the title, the description or the action notes first.")).toBeTruthy();
  type(dialog, "Title", "Vendor delay in March");
  type(dialog, "Reason", " ");
  save(dialog, "Save correction");
  expect(within(dialog).getByText("Enter a reason.")).toBeTruthy();
  type(dialog, "Reason", "Named the month");
  save(dialog, "Save correction");
  expect(await screen.findByText("RI-2 corrected.")).toBeTruthy();
  const call = callsTo(fetchMock, `PATCH ${record(2)}`)[0];
  expect(bodyOf(call)).toEqual({ title: "Vendor delay in March", reason: "Named the month" });
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  expect(within(screen.getByRole("region", { name: /^RI-2: / })).getByText("Edited")).toBeTruthy();
});

// AC4: the correction refusals of packet 159 each show their message and keep the input
// 409 risk_issue_withdrawn: the reader can no longer see the record, so the Dialog drops the text.
test.each([
  ["422 correction_with_managed_edit", problem(422, "correction_with_managed_edit"), "Correct the text and change the other fields in separate saves.", true],
  ["409 risk_issue_withdrawn", problem(409, "risk_issue_withdrawn"), "This risk or issue is withdrawn.", false],
  ["403", problem(403, "forbidden"), "You cannot change this risk or issue.", true],
  ["503", problem(503, "service_unavailable"), "The change was not saved. Try again.", true],
])("AC4: a correction refused with %s shows its message", async (_name, answer, message, keeps) => {
  stubApi({ [READ]: () => json(MANAGED), [REGISTER]: () => json(page([VENDOR])), [`PATCH ${record(2)}`]: answer });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Correct text RI-2", "Correct risk or issue");
  type(dialog, "Action notes", "Daily call.");
  type(dialog, "Reason", "More often");
  save(dialog, "Save correction");
  expect(await within(dialog).findByText(message)).toBeTruthy();
  if (keeps) {
    expect((within(dialog).getByLabelText("Action notes") as HTMLTextAreaElement).value).toBe("Daily call.");
  } else {
    await waitFor(() => expect(within(dialog).queryByLabelText("Action notes")).toBeNull());
  }
});

// AC4 (DEC-62.11): a text over its limit is refused before the send and never cut
test("AC4: a title over 250 characters is refused before the send", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [REGISTER]: () => json(page([VENDOR])) });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Correct text RI-2", "Correct risk or issue");
  type(dialog, "Title", "x".repeat(252));
  type(dialog, "Reason", "Longer");
  save(dialog, "Save correction");
  expect(within(dialog).getByText("The title is too long. Remove 2 characters.")).toBeTruthy();
  expect((within(dialog).getByLabelText("Title") as HTMLInputElement).value).toHaveLength(252);
  expect(callsTo(fetchMock, `PATCH ${record(2)}`)).toHaveLength(0);
});

// AT-12.43 (PUB-01, PUB-03): the owner withdraws with a reason. The register no longer shows the
// record, the detail closes and the focus goes to the section heading
test("AT-12.43: the owner withdraws a risk/issue, and the register no longer shows it", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: answers(page([VENDOR, OUTAGE]), page([OUTAGE])),
    [`POST ${record(2, "withdraw")}`]: () => new Response(null, { status: 204 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Withdraw RI-2", "Withdraw risk or issue");
  save(dialog, "Withdraw");
  expect(within(dialog).getByText("Enter a reason.")).toBeTruthy();
  type(dialog, "Reason", "Raised twice");
  save(dialog, "Withdraw");
  expect(await screen.findByText("RI-2 withdrawn.")).toBeTruthy();
  const call = callsTo(fetchMock, `POST ${record(2, "withdraw")}`)[0];
  expect(bodyOf(call)).toEqual({ reason: "Raised twice" });
  expect(headersOf(call)["If-Match"]).toBe('"1"');
  await waitFor(() => expect(screen.queryByText("Vendor delay")).toBeNull());
  expect(screen.queryByRole("region", { name: /^RI-2: / })).toBeNull();
  await waitFor(() => expect(document.activeElement?.id).toBe("project-risks-heading"));
});

// Adversarial (AC-20, AC-29): the record was withdrawn in another tab. The withdrawal answers 404,
// and the record leaves the register at once
test("AC5: a withdrawal answered with 404 drops the record", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: answers(page([VENDOR]), page([])),
    [`POST ${record(2, "withdraw")}`]: problem(404, "not_found"),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Withdraw RI-2", "Withdraw risk or issue");
  type(dialog, "Reason", "Raised twice");
  save(dialog, "Withdraw");
  await waitFor(() => expect(within(dialog).getAllByText("This risk or issue is no longer available.")).toHaveLength(2));
  expect(within(dialog).getByRole("button", { name: "Withdraw" }).hasAttribute("disabled")).toBe(true);
  await waitFor(() => expect(screen.queryByRole("table", { name: "Risks and issues register" })).toBeNull());
});

// AC2, AC5 (LIF-03): on an archived project the owner gets no create and no managed edit, but
// corrects and withdraws
test("AC2: an archived project offers correction and withdrawal only", async () => {
  stubApi({ [READ]: () => json(ARCHIVED), [REGISTER]: () => json(page([VENDOR])) });
  renderPage();
  const detail = await openDetail("RI-2");
  expect(within(section()).queryByRole("button", { name: "New risk or issue" })).toBeNull();
  const names = within(detail).getAllByRole("button").map((button) => button.textContent);
  expect(names).toEqual(["Correct text", "Withdraw", "History", "Close details"]);
});

// AC6 (AC-20): the owner reads the history but gets no revisions and no withdrawn list
test("AC6: the owner reads the history of a record with neutral text", async () => {
  const entries = [
    { id: hid(3), occurred_at: "2027-01-08T10:00:00Z", actor: ACTOR, action: "risk_issue.corrected", fields: ["title", "action_notes"] },
    {
      id: hid(2),
      occurred_at: "2027-01-07T10:00:00Z",
      actor: ACTOR,
      action: "risk_issue.edited",
      fields: ["status", "responsible_person_id"],
      kind: null,
      status: { from_value: "open", to_value: "in_progress" },
      responsible_person: { from_person: null, to_person: { ...PAT_REF, active: false } },
    },
    { id: hid(1), occurred_at: "2027-01-05T09:30:00Z", actor: ACTOR, action: "risk_issue.created", kind: "risk", status: "open", responsible_person: null },
  ];
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`GET ${record(2, "history")}`]: () => json(page(entries)),
  });
  renderPage();
  const detail = await openDetail("RI-2");
  expect(within(detail).queryByRole("button", { name: "Revisions RI-2" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Show withdrawn risks and issues" })).toBeNull();
  const dialog = await openDialog(detail, "History RI-2", "History of RI-2");
  const list = await within(dialog).findByRole("list", { name: "History entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-08 10:00 UTC Olive Owner corrected the title, action notes.",
    "2027-01-07 10:00 UTC Olive Owner changed the status from Open to In progress, the responsible person from Not set to Pat Planner (No longer active).",
    "2027-01-05 09:30 UTC Olive Owner created the risk with the status Open.",
  ]);
  expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(0);
});

// Packet 162 (AC6): the history Dialog chooses its texts by the list, not by the action. An unknown
// action with or without the `project.` prefix and a grant entry without its grantee each show
// "made a change.", and the Dialog does not fail
test("AC6: unknown and project entries in the history Dialog show the risk fallback text", async () => {
  const entries = [
    { id: hid(3), occurred_at: "2027-01-09T10:00:00Z", actor: ACTOR, action: "custom.something_new" },
    { id: hid(2), occurred_at: "2027-01-08T10:00:00Z", actor: ACTOR, action: "project.something_new" },
    { id: hid(1), occurred_at: "2027-01-07T10:00:00Z", actor: ACTOR, action: "project.grant_added", grantee_type: "user" },
  ];
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`GET ${record(2, "history")}`]: () => json(page(entries)),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "History RI-2", "History of RI-2");
  const list = await within(dialog).findByRole("list", { name: "History entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-09 10:00 UTC Olive Owner made a change.",
    "2027-01-08 10:00 UTC Olive Owner made a change.",
    "2027-01-07 10:00 UTC Olive Owner made a change.",
  ]);
});

// Packet 162 (AC6): a managed edit shows its changes only with a valid `fields` list. Without it,
// or with a list that is not a list of field names, the entry shows "made a change.". A missing
// value inside a valid change shows "unknown". The valid entries of the same list still show
test("AC6: a managed edit without a valid fields list shows the fallback, the others still show", async () => {
  const at = (n: number) => `2027-01-${String(10 - n).padStart(2, "0")}T10:00:00Z`;
  const status = { from_value: "open", to_value: "closed" };
  const edit = { actor: ACTOR, action: "risk_issue.edited", kind: null, status, responsible_person: null };
  const entries = [
    { ...edit, id: hid(6), occurred_at: at(0) },
    { ...edit, id: hid(5), occurred_at: at(1), fields: "status" },
    { ...edit, id: hid(4), occurred_at: at(2), fields: [] },
    { ...edit, id: hid(3), occurred_at: at(3), fields: [7] },
    { ...edit, id: hid(2), occurred_at: at(4), fields: ["status"], status: { from_value: "open" } },
    { id: hid(1), occurred_at: at(5), actor: ACTOR, action: "risk_issue.corrected", fields: ["title"] },
  ];
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`GET ${record(2, "history")}`]: () => json(page(entries)),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "History RI-2", "History of RI-2");
  const list = await within(dialog).findByRole("list", { name: "History entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-10 10:00 UTC Olive Owner made a change.",
    "2027-01-09 10:00 UTC Olive Owner made a change.",
    "2027-01-08 10:00 UTC Olive Owner made a change.",
    "2027-01-07 10:00 UTC Olive Owner made a change.",
    "2027-01-06 10:00 UTC Olive Owner changed the status from Open to unknown.",
    "2027-01-05 10:00 UTC Olive Owner corrected the title.",
  ]);
});

// Packet 162 (AC6): a managed edit that changes only the kind names `kind` and holds only the kind
// change. The Dialog shows the kind change
test("AC6: a managed edit of the kind alone shows the kind change", async () => {
  const entries = [
    {
      id: hid(70),
      occurred_at: "2027-01-08T10:00:00Z",
      actor: ACTOR,
      action: "risk_issue.edited",
      fields: ["kind"],
      kind: { from_value: "risk", to_value: "issue" },
      status: null,
      responsible_person: null,
    },
  ];
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`GET ${record(2, "history")}`]: () => json(page(entries)),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "History RI-2", "History of RI-2");
  const list = await within(dialog).findByRole("list", { name: "History entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-08 10:00 UTC Olive Owner changed the kind from Risk to Issue.",
  ]);
});

// Adversarial: an unknown action and an entry without its fields never fail the history
test("AC6: an unknown history action shows neutral text and never fails", async () => {
  const entries = [
    { id: hid(2), occurred_at: "2027-01-08T10:00:00Z", actor: ACTOR, action: "risk_issue.custom_values_changed" },
    { id: hid(1), occurred_at: "2027-01-07T10:00:00Z", actor: ACTOR, action: "risk_issue.corrected" },
  ];
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`GET ${record(2, "history")}`]: () => json(page(entries)),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "History RI-2", "History of RI-2");
  const list = await within(dialog).findByRole("list", { name: "History entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-08 10:00 UTC Olive Owner made a change.",
    "2027-01-07 10:00 UTC Olive Owner made a change.",
  ]);
});

// AC6 (AC-20, PUB-01): an administrator shows the withdrawn records with their reasons, restores one
// with a reason and reads the revisions
test("AC6: an administrator restores a withdrawn record and reads its revisions", async () => {
  const gone = {
    ...OUTAGE,
    withdrawn: true,
    revision: 2,
    withdrawal: { withdrawn_at: "2027-01-06T12:00:00Z", withdrawn_by: OWNER, reason: "Duplicate" },
  };
  const revisions = [
    { id: "v1", kind: "created", title: "Server outage", description: null, action_notes: null, reason: null, actor: ACTOR, occurred_at: "2027-01-05T09:30:00Z" },
    { id: "v2", kind: "withdrawn", title: "Server outage", description: null, action_notes: "Old notes", reason: "Duplicate", actor: ACTOR, occurred_at: "2027-01-06T12:00:00Z" },
  ];
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: answers(page([VENDOR]), page([VENDOR, OUTAGE])),
    [ADMIN_LIST]: answers(page([VENDOR, gone]), page([VENDOR, OUTAGE])),
    [`GET ${record(1, "revisions")}`]: () => json(page(revisions)),
    [`POST ${record(1, "restore")}`]: () => json({ ...OUTAGE, revision: 3 }),
  });
  renderPage(ADMIN);
  await rows();
  fireEvent.click(screen.getByRole("button", { name: "Show withdrawn risks and issues" }));
  const table = await screen.findByRole("table", { name: "Withdrawn risks and issues" });
  expect(within(table).getAllByRole("row")).toHaveLength(2);
  expect(table.textContent).toContain("RI-1IssueServer outage2027-01-06 12:00 UTC by Olive OwnerDuplicate");
  const history = await openDialog(table, "Revisions RI-1", "Revisions of RI-1");
  const list = await within(history).findByRole("list", { name: "Revisions" });
  expect(within(list).getAllByRole("listitem")[1].textContent).toBe(
    "Withdrawn 2027-01-06 12:00 UTC by Olive OwnerReason: DuplicateTitle: Server outageAction notes: Old notes",
  );
  fireEvent.click(within(history).getByRole("button", { name: "Close" }));
  const dialog = await openDialog(table, "Restore RI-1", "Restore risk or issue");
  type(dialog, "Reason", "Not a duplicate");
  save(dialog, "Restore");
  expect(await screen.findByText("RI-1 restored.")).toBeTruthy();
  const call = callsTo(fetchMock, `POST ${record(1, "restore")}`)[0];
  expect(bodyOf(call)).toEqual({ reason: "Not a duplicate" });
  expect(headersOf(call)["If-Match"]).toBeUndefined();
  expect(await screen.findByText("No withdrawn risk or issue.")).toBeTruthy();
  await waitFor(() => expect(screen.getByText("Server outage")).toBeTruthy());
});

// Adversarial (CF-08 principle): HTML in a title shows as text
test("AC1: a title with HTML tags shows as text", async () => {
  stubApi({ [READ]: () => json(VIEW), [REGISTER]: () => json(page([risk(4, "<b>bold</b><img src=x>")])) });
  renderPage(VIEWER);
  expect(await screen.findByText("<b>bold</b><img src=x>")).toBeTruthy();
  expect(section().querySelector("img")).toBeNull();
});

// Adversarial (DEC-10): the candidates route refuses the reader. The picker offers nobody
test("AC3: a refused candidates search offers nobody", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([])),
    [`${CANDIDATES}?q=Pat`]: problem(404, "not_found"),
  });
  renderPage();
  await screen.findByText("No risk or issue matches the filters.");
  const dialog = await openDialog(section(), "New risk or issue", "New risk or issue");
  type(dialog, "Find a person", "Pat");
  fireEvent.click(within(dialog).getByRole("button", { name: "Search people" }));
  expect(await within(dialog).findByText("You cannot choose a responsible person for this project.")).toBeTruthy();
  expect(within(dialog).queryByRole("list", { name: "People found" })).toBeNull();
});

// AC1: Load more reads the next page of the register
test("AC1: Load more reads the next page", async () => {
  stubApi({
    [READ]: () => json(VIEW),
    [REGISTER]: () => json(page([VENDOR], "next-1")),
    [`${REGISTER}?cursor=next-1`]: () => json(page([OUTAGE])),
  });
  renderPage(VIEWER);
  await rows();
  fireEvent.click(screen.getByRole("button", { name: "Load more risks and issues" }));
  await waitFor(async () => expect(await rows()).toHaveLength(2));
  expect(screen.queryByRole("button", { name: "Load more risks and issues" })).toBeNull();
});

// Adversarial (spec 147 section g): the project history route returns `project.*` entries only.
// An unknown action there, or an entry without its fields, shows the packet 158 neutral text
// "changed the project." and never fails
test("AC6: an unknown project history action shows neutral text and never fails", async () => {
  const entries = [
    { id: hid(52), occurred_at: "2027-01-08T10:00:00Z", actor: ACTOR, action: "project.later_action" },
    { id: hid(51), occurred_at: "2027-01-07T10:00:00Z", actor: ACTOR, action: "project.edited" },
  ];
  stubApi({
    [READ]: () => json(MANAGED),
    [`GET /api/v1/projects/${PROJECT_ID}/history`]: () => json(page(entries)),
  });
  renderPage();
  const list = await screen.findByRole("list", { name: "Project history entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-08 10:00 UTC Olive Owner changed the project.",
    "2027-01-07 10:00 UTC Olive Owner changed the project.",
  ]);
});

// AT-12 (DEC-10): a risk/issue is never a card. The board never reads the register
test("AT-12: the board never reads the risks and issues register", async () => {
  const fetchMock = stubApi({ [`GET /api/v1/projects/${PROJECT_ID}/board?done=recent`]: () => json(board([card(1, "todo")])) });
  render(<Board projectId={PROJECT_ID} me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  await screen.findByRole("region", { name: "To Do (1)" });
  const risks = fetchMock.mock.calls.filter(([input]) => String(input).includes("risks-issues"));
  expect(risks).toHaveLength(0);
});

type Role = "owner" | "administrator" | "contributor" | "viewer";
type State = "active" | "closed" | "archived";

const READERS: Record<Role, Me> = {
  owner: OWNER_ME,
  administrator: ADMIN,
  contributor: CONTRIBUTOR,
  viewer: VIEWER,
};

const STATES: Record<State, object> = {
  active: {},
  closed: { lifecycle_status: "closed" },
  archived: { lifecycle_status: "closed", archived: true },
};

// The expected controls of each cell: New risk or issue, the detail buttons, the withdrawn list.
function expected(role: Role, state: State) {
  const manage = role === "owner" || role === "administrator";
  const admin = role === "administrator";
  const editable = manage && state !== "archived";
  const detail = [
    ...(editable ? ["Edit"] : []),
    ...(manage ? ["Correct text", "Withdraw", "History"] : []),
    ...(admin ? ["Revisions"] : []),
    "Close details",
  ];
  return { create: editable, detail, admin };
}

const CELLS = (["owner", "administrator", "contributor", "viewer"] as const).flatMap((role) =>
  (["active", "closed", "archived"] as const).map((state) => [role, state] as const),
);

// AC2, AC6 (AC-02, AC-11, AC-20, LIF-03): every role in every project state. The owner and
// administrators get the manager view. LIF-03 allows a create and a managed edit in the Open and
// Closed lifecycle states, so only the archive flag hides them. Only administrators get Revisions,
// the withdrawn list and Restore
test.each(CELLS)("AC2: the %s on a %s project gets its controls", async (role, state) => {
  const manager = role === "owner" || role === "administrator";
  const view = { ...(manager ? MANAGED : VIEW), ...STATES[state] };
  const gone = { ...OUTAGE, withdrawn: true, revision: 2, withdrawal: { withdrawn_at: "2027-01-06T12:00:00Z", withdrawn_by: OWNER, reason: "Duplicate" } };
  const fetchMock = stubApi({
    [READ]: () => json(view),
    [REGISTER]: () => json(page([VENDOR])),
    [ADMIN_LIST]: () => json(page([VENDOR, gone])),
  });
  renderPage(READERS[role]);
  const want = expected(role, state);
  const detail = await openDetail("RI-2");
  expect(within(detail).getAllByRole("button").map((button) => button.textContent)).toEqual(want.detail);
  expect(within(section()).queryAllByRole("button", { name: "New risk or issue" })).toHaveLength(want.create ? 1 : 0);
  const toggle = within(section()).queryByRole("button", { name: "Show withdrawn risks and issues" });
  expect(toggle !== null).toBe(want.admin);
  if (toggle !== null) {
    fireEvent.click(toggle);
    const table = await screen.findByRole("table", { name: "Withdrawn risks and issues" });
    expect(within(table).getByRole("button", { name: "Restore RI-1" })).toBeTruthy();
  } else {
    expect(callsTo(fetchMock, ADMIN_LIST)).toHaveLength(0);
  }
});

// AC4: the managed edit refusals keep the input and show their messages
test.each([
  ["403", problem(403, "forbidden"), "You cannot change this risk or issue."],
  ["422 invalid_reference", problem(422, "invalid_reference"), "This person cannot be the responsible person. Choose another person."],
])("AC4: a managed edit refused with %s keeps the input", async (_name, answer, message) => {
  stubApi({ [READ]: () => json(MANAGED), [REGISTER]: () => json(page([VENDOR])), [`PATCH ${record(2)}`]: answer });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Edit RI-2", "Edit risk or issue");
  type(dialog, "Status", "closed");
  save(dialog, "Save changes");
  expect(await within(dialog).findByText(message)).toBeTruthy();
  expect((within(dialog).getByLabelText("Status") as HTMLSelectElement).value).toBe("closed");
});

// AC5 (CON-01): a stale withdrawal keeps the reason, and the next save uses the current revision
test("AC5: a withdrawal refused with 409 revision_conflict keeps the reason", async () => {
  const current = { ...VENDOR, revision: 4 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`POST ${record(2, "withdraw")}`]: answers(json({ type: "revision_conflict", current }, 409), new Response(null, { status: 204 })),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Withdraw RI-2", "Withdraw risk or issue");
  type(dialog, "Reason", "Raised twice");
  save(dialog, "Withdraw");
  expect(await within(dialog).findByText(RISK_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toBe("Raised twice");
  save(dialog, "Withdraw");
  expect(await screen.findByText("RI-2 withdrawn.")).toBeTruthy();
  const calls = callsTo(fetchMock, `POST ${record(2, "withdraw")}`);
  expect(calls.map((call) => headersOf(call)["If-Match"])).toEqual(['"1"', '"4"']);
});

// AC5 (DEC-62.11): a reason over 500 characters is refused before the send and never cut
test("AC5: a withdrawal reason over 500 characters is refused before the send", async () => {
  const fetchMock = stubApi({ [READ]: () => json(MANAGED), [REGISTER]: () => json(page([VENDOR])) });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Withdraw RI-2", "Withdraw risk or issue");
  type(dialog, "Reason", "r".repeat(501));
  save(dialog, "Withdraw");
  expect(within(dialog).getByText("The reason is too long. Remove 1 character.")).toBeTruthy();
  expect((within(dialog).getByLabelText("Reason") as HTMLTextAreaElement).value).toHaveLength(501);
  expect(callsTo(fetchMock, `POST ${record(2, "withdraw")}`)).toHaveLength(0);
});

// AC6 (PUB-01): a restoration of a record that is no longer withdrawn shows its message
test("AC6: a restore refused with 409 risk_issue_not_withdrawn shows its message", async () => {
  const gone = { ...OUTAGE, withdrawn: true, revision: 2, withdrawal: { withdrawn_at: "2027-01-06T12:00:00Z", withdrawn_by: OWNER, reason: "Duplicate" } };
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [ADMIN_LIST]: () => json(page([gone])),
    [`POST ${record(1, "restore")}`]: problem(409, "risk_issue_not_withdrawn"),
  });
  renderPage(ADMIN);
  fireEvent.click(await screen.findByRole("button", { name: "Show withdrawn risks and issues" }));
  const table = await screen.findByRole("table", { name: "Withdrawn risks and issues" });
  const dialog = await openDialog(table, "Restore RI-1", "Restore risk or issue");
  type(dialog, "Reason", "Back again");
  save(dialog, "Restore");
  expect(await within(dialog).findByText("This risk or issue is not withdrawn.")).toBeTruthy();
});

// AC6 (AC-20): an administrator page with no withdrawn record but a further page says so
test("AC6: a withdrawn list page with no withdrawn record names it above Load more", async () => {
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [ADMIN_LIST]: () => json(page([VENDOR], "next-1")),
  });
  renderPage(ADMIN);
  fireEvent.click(await screen.findByRole("button", { name: "Show withdrawn risks and issues" }));
  expect(await screen.findByText("No withdrawn risk or issue on this page.")).toBeTruthy();
  expect(screen.getByRole("button", { name: "Load more withdrawn risks and issues" })).toBeTruthy();
  expect(screen.queryByText("No withdrawn risk or issue.")).toBeNull();
});

// Adversarial (AC1): a filter change drops the rows and the cursor of the old filter at once. Load
// more cannot send the old cursor, and a failed read shows no row of the old filter
test("AC1: a filter change drops the old rows, and a failed read shows none of them", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [REGISTER]: () => json(page([VENDOR], "old-cursor")),
    [`${REGISTER}?kind=issue`]: () => json({ type: "service_unavailable" }, 503),
  });
  renderPage(VIEWER);
  await rows();
  type(section(), "Filter by kind", "issue");
  expect(screen.queryByText("Vendor delay")).toBeNull();
  expect(screen.queryByRole("button", { name: "Load more risks and issues" })).toBeNull();
  expect(await screen.findByText("The risks and issues did not load. Try Refresh.")).toBeTruthy();
  expect(screen.queryByText("Vendor delay")).toBeNull();
  const old = fetchMock.mock.calls.filter(([input]) => String(input).includes("old-cursor"));
  expect(old).toHaveLength(0);
});

// Round 3 (CON-01): after a conflict, a field that the user did not touch takes the value of the
// new base. So the second save names only the edit of the user and never reverts the other change
test("AC4: after a conflict a managed edit sends only the field that the user changed", async () => {
  const current = { ...VENDOR, status: "closed", revision: 5 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: answers(json({ type: "revision_conflict", current }, 409), { ...current, kind: "issue", revision: 6 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Edit RI-2", "Edit risk or issue");
  type(dialog, "Kind", "issue");
  save(dialog, "Save changes");
  expect(await within(dialog).findByText(RISK_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Status") as HTMLSelectElement).value).toBe("closed");
  expect((within(dialog).getByLabelText("Kind") as HTMLSelectElement).value).toBe("issue");
  save(dialog, "Save changes");
  expect(await screen.findByText("RI-2 saved.")).toBeTruthy();
  const calls = callsTo(fetchMock, `PATCH ${record(2)}`);
  expect(calls.map(bodyOf)).toEqual([{ kind: "issue" }, { kind: "issue" }]);
  expect(headersOf(calls[1])["If-Match"]).toBe('"5"');
});

test("AC4: after a conflict a correction sends only the text that the user changed", async () => {
  const current = { ...VENDOR, action_notes: "Daily call.", revision: 5 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: answers(json({ type: "revision_conflict", current }, 409), { ...current, title: "Vendor delay in March", revision: 6 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Correct text RI-2", "Correct risk or issue");
  type(dialog, "Title", "Vendor delay in March");
  type(dialog, "Reason", "Named the month");
  save(dialog, "Save correction");
  expect(await within(dialog).findByText(RISK_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Action notes") as HTMLTextAreaElement).value).toBe("Daily call.");
  save(dialog, "Save correction");
  expect(await screen.findByText("RI-2 corrected.")).toBeTruthy();
  const calls = callsTo(fetchMock, `PATCH ${record(2)}`);
  expect(bodyOf(calls[1])).toEqual({ title: "Vendor delay in March", reason: "Named the month" });
  expect(headersOf(calls[1])["If-Match"]).toBe('"5"');
});

// Round 3 (spec, history rule): an entry without an action or without its fields never fails
test("AC6: a history entry without an action or its fields shows neutral text", async () => {
  const entries = [
    { id: hid(3), occurred_at: "2027-01-08T10:00:00Z", actor: ACTOR },
    { id: hid(2), occurred_at: "2027-01-07T10:00:00Z", actor: ACTOR, action: "risk_issue.created" },
    { id: hid(1), occurred_at: "2027-01-06T10:00:00Z", action: "risk_issue.edited", fields: ["kind"], kind: { to_value: "issue" } },
  ];
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`GET ${record(2, "history")}`]: () => json(page(entries)),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "History RI-2", "History of RI-2");
  const list = await within(dialog).findByRole("list", { name: "History entries" });
  expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
    "2027-01-08 10:00 UTC Olive Owner made a change.",
    "2027-01-07 10:00 UTC Olive Owner made a change.",
    "2027-01-06 10:00 UTC Unknown user made a change.",
  ]);
});

// Round 3 (SES-01 implementation item 3): a filter change is an explicit user action, so its read
// sends the user marker. A later live reread of the same filter does not
test("AC1: the read after a filter change sends the user marker", async () => {
  const fetchMock = stubApi({
    [READ]: () => json(VIEW),
    [REGISTER]: () => json(page([VENDOR])),
    [`${REGISTER}?kind=issue`]: () => json(page([OUTAGE])),
  });
  renderPage(VIEWER);
  await rows();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  await waitFor(() => expect(callsTo(fetchMock, REGISTER)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, REGISTER)[1])["X-PM-Interaction"]).toBeUndefined();
  type(section(), "Filter by kind", "issue");
  await waitFor(() => expect(screen.getByText("Server outage")).toBeTruthy());
  expect(headersOf(callsTo(fetchMock, `${REGISTER}?kind=issue`)[0])["X-PM-Interaction"]).toBe("user");
});

// Round 4 (CON-01): a field that the user changed and then set back is no edit of the user. After a
// conflict it takes the value of the new base, so the next save never reverts the other change
test("AC4: after a conflict a managed edit sends no field that the user set back", async () => {
  const current = { ...VENDOR, status: "open", revision: 5 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: answers(json({ type: "revision_conflict", current }, 409), { ...current, kind: "issue", revision: 6 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Edit RI-2", "Edit risk or issue");
  type(dialog, "Status", "closed");
  type(dialog, "Status", "in_progress");
  type(dialog, "Kind", "issue");
  save(dialog, "Save changes");
  expect(await within(dialog).findByText(RISK_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Status") as HTMLSelectElement).value).toBe("open");
  save(dialog, "Save changes");
  expect(await screen.findByText("RI-2 saved.")).toBeTruthy();
  const calls = callsTo(fetchMock, `PATCH ${record(2)}`);
  expect(calls.map(bodyOf)).toEqual([{ kind: "issue" }, { kind: "issue" }]);
});

test("AC4: after a conflict a correction sends no text that the user set back", async () => {
  const current = { ...VENDOR, action_notes: "Daily call.", revision: 5 };
  const fetchMock = stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([VENDOR])),
    [`PATCH ${record(2)}`]: answers(json({ type: "revision_conflict", current }, 409), { ...current, title: "Vendor delay in March", revision: 6 }),
  });
  renderPage();
  const dialog = await openDialog(await openDetail("RI-2"), "Correct text RI-2", "Correct risk or issue");
  type(dialog, "Action notes", "Monthly call.");
  type(dialog, "Action notes", "Weekly call.");
  type(dialog, "Title", "Vendor delay in March");
  type(dialog, "Reason", "Named the month");
  save(dialog, "Save correction");
  expect(await within(dialog).findByText(RISK_CONFLICT_MESSAGE)).toBeTruthy();
  expect((within(dialog).getByLabelText("Action notes") as HTMLTextAreaElement).value).toBe("Daily call.");
  save(dialog, "Save correction");
  expect(await screen.findByText("RI-2 corrected.")).toBeTruthy();
  const calls = callsTo(fetchMock, `PATCH ${record(2)}`);
  expect(calls.map(bodyOf)).toEqual([
    { title: "Vendor delay in March", reason: "Named the month" },
    { title: "Vendor delay in March", reason: "Named the month" },
  ]);
});

// Round 4 (KX-09): during a pending save the picker controls keep the focus and do nothing
test("AC3: the picker keeps the focus and is inert during a pending save", async () => {
  const held = deferred();
  stubApi({
    [READ]: () => json(MANAGED),
    [REGISTER]: () => json(page([])),
    [`${CANDIDATES}?q=Pat`]: () => json(page([PAT, { id: "0190-quinn", name: "Quinn Query" }])),
    [CREATE]: () => held.promise,
  });
  renderPage();
  await screen.findByText("No risk or issue matches the filters.");
  const dialog = await openDialog(section(), "New risk or issue", "New risk or issue");
  type(dialog, "Title", "Budget cut");
  type(dialog, "Find a person", "Pat");
  fireEvent.click(within(dialog).getByRole("button", { name: "Search people" }));
  const choose = await within(dialog).findByRole("button", { name: "Choose Pat Planner" });
  fireEvent.click(choose);
  choose.focus();
  fireEvent.submit(dialog.querySelector("form") as HTMLFormElement);
  expect(await within(dialog).findByText("Saving.")).toBeTruthy();
  expect(document.activeElement).toBe(choose);
  expect(choose.getAttribute("aria-disabled")).toBe("true");
  expect((within(dialog).getByLabelText("Find a person") as HTMLInputElement).readOnly).toBe(true);
  expect(within(dialog).getByLabelText("Status").getAttribute("aria-disabled")).toBe("true");
  fireEvent.click(within(dialog).getByRole("button", { name: "Choose Quinn Query" }));
  expect(within(dialog).getByText("Pat Planner")).toBeTruthy();
  expect(document.activeElement).toBe(choose);
  held.resolve(json(risk(3, "Budget cut", { responsible_person: { ...PAT, active: true } }), 201));
  expect(await screen.findByText("RI-3 created.")).toBeTruthy();
});
