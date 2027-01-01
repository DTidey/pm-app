// Packet 162 (AC6): each history entry shows the text of its action only when it meets the API
// contract of that action (`historyContract.ts`). For every action of each list, and every key of
// the entry, a missing key and a key of a wrong type give the fallback of the list and never throw.
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";

import { API_WHITESPACE } from "./historyContract";
import { type HistoryView, HistoryEntry } from "./ProjectHistory";
import type { ProjectHistoryEntry } from "./projectsApi";

const ID = "0190c000-0000-7000-8000-00000000f001";
const ACTOR = { id: "0190c000-0000-7000-8000-00000000f002", name: "Olive Owner" };
const TEAM = { id: "0190c000-0000-7000-8000-00000000f003", name: "Data" };
const PERSON = { id: "0190c000-0000-7000-8000-00000000f004", name: "Pat Planner", active: true };
const BASE = { id: ID, occurred_at: "2027-01-05T09:30:00Z", actor: ACTOR };
// Packet 168 (CF-12): one changed custom value, as `CustomValueChange` sends it.
const FIELD = "0190c000-0000-7000-8000-00000000f005";
const STAGE = {
  field_id: FIELD,
  key: "f_stage1",
  label: "Stage",
  type: "single_select",
  edited: false,
  before: "opt_low",
  after: "opt_high",
  labels: { opt_low: "Low", opt_high: "High" },
};
const NOTES = { ...STAGE, key: "f_notes1", label: "Notes", type: "long_text", edited: true, before: null, after: null, labels: {} };
const ESCALATED = { ...STAGE, key: "f_flag01", label: "Escalated", type: "checkbox", before: null, after: true, labels: {} };
const FALLBACK: Record<HistoryView, string> = { project: "changed the project.", "risk-issue": "made a change." };

type Fixture = Record<string, unknown>;

// One complete entry for each action, as the API sends it, with its text.
const VALID: Record<HistoryView, [Fixture, string][]> = {
  project: [
    [{ action: "project.edited", fields: ["name", "target_date"] }, "edited the name, target date."],
    [
      { action: "project.lifecycle_changed", fields: ["lifecycle_status"], from_status: "planned", to_status: "active" },
      "changed the status from Planned to Active (status).",
    ],
    [{ action: "project.rag_changed", rating: "red", reason: "Budget cut" }, "set the RAG rating to"],
    [{ action: "project.grant_added", grantee_type: "team", grantee: TEAM }, "granted access to the team Data."],
    [{ action: "project.grant_removed", grantee_type: "team", grantee: TEAM }, "removed access from the team Data."],
    [
      { action: "project.visibility_changed", from_visibility: "organisation", to_visibility: "restricted" },
      "changed the visibility to Restricted.",
    ],
    [
      { action: "project.owner_changed", from_owner: TEAM, to_owner: { id: PERSON.id, name: "" } },
      "transferred the ownership from Data to a user.",
    ],
    [{ action: "project.archived" }, "archived the project."],
    [{ action: "project.restored" }, "restored the project."],
    [{ action: "project.custom_values_changed", change: STAGE }, "changed Stage from Low to High."],
    [{ action: "project.custom_values_changed", change: NOTES }, "edited Notes."],
  ],
  "risk-issue": [
    [{ action: "risk_issue.created", kind: "risk", status: "open", responsible_person: null }, "created the risk with the status Open."],
    [
      {
        action: "risk_issue.edited",
        fields: ["status", "responsible_person_id"],
        kind: null,
        status: { from_value: "open", to_value: "closed" },
        responsible_person: { from_person: null, to_person: PERSON },
      },
      "changed the status from Open to Closed, the responsible person from Not set to Pat Planner.",
    ],
    [{ action: "risk_issue.corrected", fields: ["title"] }, "corrected the title."],
    [{ action: "risk_issue.withdrawn" }, "withdrew the risk or issue."],
    [{ action: "risk_issue.restored" }, "restored the risk or issue."],
    [{ action: "risk_issue.custom_values_changed", change: ESCALATED }, "changed Escalated from Not set to Yes."],
  ],
};

afterEach(cleanup);

function shown(view: HistoryView, entry: unknown): string {
  const { container } = render(<HistoryEntry view={view} entry={entry as ProjectHistoryEntry} />);
  return container.textContent ?? "";
}

// A value of another type than the one the contract asks for.
function wrongType(value: unknown): unknown {
  return typeof value === "string" ? 42 : "wrong";
}

function without(entry: Fixture, key: string): Fixture {
  const copy = { ...entry };
  delete copy[key];
  return copy;
}

function mutations(view: HistoryView): [string, string, Fixture][] {
  return VALID[view].flatMap(([fixture]) => {
    const entry: Fixture = { ...BASE, ...fixture };
    return Object.keys(entry).flatMap((key): [string, string, Fixture][] => [
      [String(fixture.action), `without ${key}`, without(entry, key)],
      [String(fixture.action), `with a wrong type of ${key}`, { ...entry, [key]: wrongType(entry[key]) }],
    ]);
  });
}

describe.each(["project", "risk-issue"] as const)("the %s view", (view) => {
  test.each(VALID[view])("a complete entry %j shows its text", (fixture, text) => {
    expect(shown(view, { ...BASE, ...fixture })).toContain(`Olive Owner ${text}`);
  });

  test.each(mutations(view))("%s %s shows the fallback text", (_action, _case, entry) => {
    expect(shown(view, entry)).toMatch(new RegExp(`${FALLBACK[view].replace(".", "\\.")}$`));
  });

  test.each([null, "entry", 7, []])("the entry %j shows the fallback text", (entry) => {
    expect(shown(view, entry)).toBe(`Unknown time Unknown user ${FALLBACK[view]}`);
  });
});

// The review cases of the project history: a wrong value inside a key of the right type
test.each<[string, Fixture]>([
  ["a visibility change with an unknown from_visibility", { action: "project.visibility_changed", from_visibility: "public", to_visibility: "restricted" }],
  ["a visibility change with an unknown to_visibility", { action: "project.visibility_changed", from_visibility: "organisation", to_visibility: "public" }],
  ["a grant without a grantee ID", { action: "project.grant_added", grantee_type: "team", grantee: { name: "Data" } }],
  ["a grant with a grantee ID that is no UUID", { action: "project.grant_removed", grantee_type: "team", grantee: { id: "team-7", name: "Data" } }],
  ["a grant with a grantee ID that is a number", { action: "project.grant_added", grantee_type: "user", grantee: { id: 7, name: "Robin" } }],
  ["a grant without a grantee name", { action: "project.grant_added", grantee_type: "team", grantee: { id: TEAM.id } }],
  ["a grant with an unknown grantee_type", { action: "project.grant_added", grantee_type: "group", grantee: TEAM }],
  ["an owner change without a former owner ID", { action: "project.owner_changed", from_owner: { name: "Robin" }, to_owner: TEAM }],
  ["an owner change with a new owner ID that is no UUID", { action: "project.owner_changed", from_owner: TEAM, to_owner: { id: "u-7", name: "Robin" } }],
  ["an owner change without a new owner name", { action: "project.owner_changed", from_owner: TEAM, to_owner: { id: PERSON.id } }],
  ["an owner change with a former owner name that is a number", { action: "project.owner_changed", from_owner: { id: TEAM.id, name: 7 }, to_owner: TEAM }],
  ["an actor ID that is no UUID", { action: "project.edited", fields: ["name"], actor: { id: "0190-owner", name: "Olive Owner" } }],
  ["an entry ID that is no UUID", { action: "project.edited", fields: ["name"], id: "h1" }],
  ["an occurred_at that is no time", { action: "project.edited", fields: ["name"], occurred_at: "yesterday" }],
  ["a RAG change with a blank reason", { action: "project.rag_changed", rating: "red", reason: "  " }],
  ["a RAG change with an unknown rating", { action: "project.rag_changed", rating: "purple", reason: "Budget" }],
  ["an edit with an unknown field name", { action: "project.edited", fields: ["owner"] }],
  ["an edit with a field name twice", { action: "project.edited", fields: ["name", "name"] }],
  ["an edit with no field name", { action: "project.edited", fields: [] }],
  ["an edit that names the status", { action: "project.edited", fields: ["lifecycle_status"] }],
  ["a status change that does not name the status", { action: "project.lifecycle_changed", fields: ["name"], from_status: "planned", to_status: "active" }],
  ["a status change with an unknown status", { action: "project.lifecycle_changed", fields: ["lifecycle_status"], from_status: "planned", to_status: "x" }],
])("project history: %s shows the fallback text", (_name, fixture) => {
  expect(shown("project", { ...BASE, ...fixture })).toMatch(/Olive Owner changed the project\.$|Unknown user changed the project\.$/);
});

const EDIT = {
  ...BASE,
  action: "risk_issue.edited",
  fields: ["status"],
  kind: null,
  status: { from_value: "open", to_value: "closed" },
  responsible_person: null,
};

// The review cases of the history Dialog: the field names match the changes exactly
test.each<[string, Fixture]>([
  ["a kind name with only a status change", { fields: ["kind"] }],
  ["a status change and a kind change with one name", { kind: { from_value: "risk", to_value: "issue" } }],
  ["a responsible person name without its change", { fields: ["status", "responsible_person_id"] }],
  ["a responsible person change without its name", { responsible_person: { from_person: null, to_person: PERSON } }],
  ["an unknown field name", { fields: ["status", "title"] }],
  ["a change that is no object", { status: "closed" }],
])("history Dialog: %s shows the fallback text", (_name, change) => {
  expect(shown("risk-issue", { ...EDIT, ...change })).toBe("2027-01-05 09:30 UTC Olive Owner made a change.");
});

const PERSON_EDIT = { ...EDIT, fields: ["responsible_person_id"], status: null };

// A person inside a valid change: "Not set" only for an explicit null. A missing or malformed person
// shows "unknown" and never throws
test.each<[string, Fixture, string]>([
  ["an explicit null", { from_person: null, to_person: PERSON }, "from Not set to Pat Planner"],
  ["a missing from_person", { to_person: PERSON }, "from unknown to Pat Planner"],
  ["a missing to_person", { from_person: PERSON }, "from Pat Planner to unknown"],
  ["a person without active", { from_person: { id: PERSON.id, name: "Pat" }, to_person: null }, "from unknown to Not set"],
  ["a person with an ID that is no UUID", { from_person: { ...PERSON, id: "0190-pat" }, to_person: null }, "from unknown to Not set"],
  ["a person that is a string", { from_person: "Pat", to_person: 7 }, "from unknown to unknown"],
  ["a person that is a list", { from_person: [PERSON], to_person: { name: {} } }, "from unknown to unknown"],
])("history Dialog: %s inside a valid change", (_name, change, text) => {
  expect(shown("risk-issue", { ...PERSON_EDIT, responsible_person: change })).toBe(
    `2027-01-05 09:30 UTC Olive Owner changed the responsible person ${text}.`,
  );
});

test("history Dialog: a missing value inside a valid change shows unknown", () => {
  expect(shown("risk-issue", { ...EDIT, status: { from_value: "open" } })).toBe(
    "2027-01-05 09:30 UTC Olive Owner changed the status from Open to unknown.",
  );
});

test("history Dialog: a create with a malformed responsible person shows the fallback text", () => {
  const entry = { ...BASE, action: "risk_issue.created", kind: "risk", status: "open", responsible_person: { name: "Pat" } };
  expect(shown("risk-issue", entry)).toBe("2027-01-05 09:30 UTC Olive Owner made a change.");
});

// The API blank rule of a RAG reason: Python `str.strip()` in `_nonblank`
// (`api/src/pm/modules/projects/schemas.py`). It keeps U+FEFF, which JS `trim()` removes, and it
// removes U+001C-U+001F and U+0085, which JS `trim()` keeps.
const PYTHON_WHITESPACE = [
  0x09, 0x0a, 0x0b, 0x0c, 0x0d, 0x1c, 0x1d, 0x1e, 0x1f, 0x20, 0x85, 0xa0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004,
  0x2005, 0x2006, 0x2007, 0x2008, 0x2009, 0x200a, 0x2028, 0x2029, 0x202f, 0x205f, 0x3000,
];
const RAG = { ...BASE, action: "project.rag_changed", rating: "red" };

test("the blank set is the 29 characters of Python str.isspace()", () => {
  expect([...API_WHITESPACE].map((char) => char.codePointAt(0))).toEqual(PYTHON_WHITESPACE);
});

test.each([
  ["U+FEFF", "\uFEFF"],
  ["U+FEFF twice", "\uFEFF\uFEFF"],
  ["U+FEFF between spaces", " \uFEFF "],
  ["U+200B", "\u200B"],
])("a RAG reason of %s, which the API accepts, shows the RAG change", (_name, reason) => {
  expect(shown("project", { ...RAG, reason })).toContain("Olive Owner set the RAG rating to");
});

test.each(PYTHON_WHITESPACE.map((code) => [code.toString(16).padStart(4, "0"), String.fromCodePoint(code)]))(
  "a RAG reason of only U+%s falls back",
  (_code, char) => {
    expect(shown("project", { ...RAG, reason: char.repeat(3) })).toMatch(/Olive Owner changed the project\.$/);
  },
);

test("a RAG reason of mixed API whitespace falls back", () => {
  expect(shown("project", { ...RAG, reason: " \t\u001c\u0085　\n" })).toMatch(/Olive Owner changed the project\.$/);
});
