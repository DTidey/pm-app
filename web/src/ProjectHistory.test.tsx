// Packet 158 (DEC-62.12): the project history shows the grant and visibility entries with a short
// neutral text, and an action that the page does not know without reading its fields. The RAG and
// status entries keep their text.
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ProjectHistory } from "./ProjectHistory";
import { serverTime } from "./TaskActivity";
import { OWNER, PROJECT_ID, json, stubApi } from "./testSupport";

const HISTORY = `GET /api/v1/projects/${PROJECT_ID}/history`;
const BASE = { occurred_at: "2027-01-05T09:30:00Z", actor: { id: OWNER.id, name: OWNER.name } };
const TEAM_ID = "0190c000-0000-7000-8000-00000000d001";
const USER_ID = "0190c000-0000-7000-8000-00000000d002";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function shown(items: object[]): Promise<string[]> {
  stubApi({ [HISTORY]: () => json({ items, total: items.length, next_cursor: null }) });
  render(<ProjectHistory projectId={PROJECT_ID} revision={1} refreshes={0} onSignedOut={vi.fn()} />);
  const list = await screen.findByRole("list", { name: "Project history entries" });
  return within(list)
    .getAllByRole("listitem")
    .map((item) => item.textContent ?? "");
}

test("the grant and visibility entries show a neutral text with the name, never the ID", async () => {
  const texts = await shown([
    { ...BASE, id: "h3", action: "project.visibility_changed", from_visibility: "organisation", to_visibility: "restricted" },
    { ...BASE, id: "h2", action: "project.grant_removed", grantee_type: "user", grantee: { id: USER_ID, name: "Robin" } },
    { ...BASE, id: "h1", action: "project.grant_added", grantee_type: "team", grantee: { id: TEAM_ID, name: "Data" } },
  ]);
  expect(texts[0]).toContain(`${OWNER.name} changed the visibility to Restricted.`);
  expect(texts[1]).toContain(`${OWNER.name} removed access from the user Robin.`);
  expect(texts[2]).toContain(`${OWNER.name} granted access to the team Data.`);
  expect(texts.join(" ")).not.toContain(TEAM_ID);
  expect(texts.join(" ")).not.toContain(USER_ID);
});

test("a grant entry with an empty name shows a neutral grantee and no ID", async () => {
  const texts = await shown([
    { ...BASE, id: "h1", action: "project.grant_added", grantee_type: "team", grantee: { id: TEAM_ID, name: "" } },
  ]);
  expect(texts[0]).toContain("granted access to a team.");
  expect(texts[0]).not.toContain(TEAM_ID);
});

test("an unknown action without fields shows a neutral text and does not fail", async () => {
  const texts = await shown([
    { ...BASE, id: "h2", action: "project.owner_changed" },
    { ...BASE, id: "h1", action: "project.something_new" },
  ]);
  expect(texts).toHaveLength(2);
  expect(texts.every((text) => text.endsWith("changed the project."))).toBe(true);
});

test("the RAG, status and edit entries keep their text", async () => {
  const texts = await shown([
    { ...BASE, id: "h3", action: "project.rag_changed", rating: "red", reason: "Budget cut" },
    {
      ...BASE,
      id: "h2",
      action: "project.lifecycle_changed",
      fields: ["lifecycle_status"],
      from_status: "planned",
      to_status: "active",
    },
    { ...BASE, id: "h1", action: "project.edited", fields: ["name", "target_date"] },
  ]);
  expect(texts[0]).toContain("set the RAG rating to");
  expect(texts[0]).toContain("Reason: Budget cut");
  expect(texts[1]).toContain("changed the status from Planned to Active (status).");
  expect(texts[2]).toContain("edited the name, target date.");
});

// Packet 162 merge with packet 158: a known action without its fields falls to the neutral text.
test("a known entry without its fields shows the neutral text and does not fail", async () => {
  const texts = await shown([
    { ...BASE, id: "h2", action: "project.edited" },
    { ...BASE, id: "h1", action: "project.lifecycle_changed", from_status: "planned", to_status: "active" },
  ]);
  expect(texts).toHaveLength(2);
  expect(texts.every((text) => text.endsWith("changed the project."))).toBe(true);
});

// Packet 162 (AC6): the project history chooses its texts by the list, not by the action. An
// unknown action with or without the `project.` prefix, a risk/issue action and a grant entry
// without its grantee each show the one fallback text, and the list does not fail.
test("unknown and incomplete entries show the project fallback text", async () => {
  const texts = await shown([
    { ...BASE, id: "h5", action: "custom.something_new" },
    { ...BASE, id: "h4", action: "project.something_new" },
    { ...BASE, id: "h3", action: "risk_issue.created", kind: "risk", status: "open" },
    { ...BASE, id: "h2", action: "project.grant_added", grantee_type: "user" },
    { ...BASE, id: "h1", action: "project.grant_removed", grantee_type: "team", grantee: null },
  ]);
  expect(texts).toHaveLength(5);
  expect(texts.every((text) => text.endsWith(`${OWNER.name} changed the project.`))).toBe(true);
});

// Packet 162 (AC6): each project action checks its fields first. A wrong type, a missing field or
// a value outside the known values shows "changed the project.", never an empty label.
const INVALID: [string, object][] = [
  ["a RAG change with no reason", { action: "project.rag_changed", rating: "red" }],
  ["a RAG change with a non-string reason", { action: "project.rag_changed", rating: "red", reason: 7 }],
  ["a RAG change with a blank reason", { action: "project.rag_changed", rating: "red", reason: "  " }],
  ["a RAG change with an unknown rating", { action: "project.rag_changed", rating: "purple", reason: "Budget" }],
  ["a visibility change with no to_visibility", { action: "project.visibility_changed", from_visibility: "organisation" }],
  ["a visibility change with an unknown to_visibility", { action: "project.visibility_changed", to_visibility: "public" }],
  ["a status change with an unknown status", { action: "project.lifecycle_changed", fields: ["lifecycle_status"], from_status: "planned", to_status: "x" }],
  ["an edit with a non-string field", { action: "project.edited", fields: [3] }],
  ...["project.grant_added", "project.grant_removed"].flatMap((action): [string, object][] => [
    [`${action} with no grantee_type`, { action, grantee: { id: USER_ID, name: "Robin" } }],
    [`${action} with an unknown grantee_type`, { action, grantee_type: "group", grantee: { id: USER_ID, name: "Robin" } }],
    [`${action} with no grantee`, { action, grantee_type: "user" }],
    [`${action} with a grantee without a name`, { action, grantee_type: "team", grantee: { id: TEAM_ID } }],
  ]),
];

test.each(INVALID)("%s shows the project fallback text", async (_name, entry) => {
  const texts = await shown([{ ...BASE, id: "h1", ...entry }]);
  expect(texts).toEqual([`${serverTime(BASE.occurred_at)} ${OWNER.name} changed the project.`]);
  expect(texts[0]).not.toContain(USER_ID);
});

// Packet 162 (AC6): a whole list with invalid entries. The valid entries still show their texts
test("a list with invalid entries still shows the valid entries", async () => {
  const texts = await shown([
    { ...BASE, id: "h5", action: "project.visibility_changed", to_visibility: "restricted" },
    { ...BASE, id: "h4", action: "project.rag_changed", rating: "red", reason: null },
    { ...BASE, id: "h3", action: "project.grant_added", grantee_type: "team", grantee: { id: TEAM_ID, name: "Data" } },
    { ...BASE, id: "h2", action: "project.grant_removed", grantee_type: "robot", grantee: { id: USER_ID, name: "R" } },
    { ...BASE, id: "h1", action: "project.edited", fields: ["name"] },
  ]);
  expect(texts.map((text) => text.slice(text.indexOf(OWNER.name)))).toEqual([
    `${OWNER.name} changed the visibility to Restricted.`,
    `${OWNER.name} changed the project.`,
    `${OWNER.name} granted access to the team Data.`,
    `${OWNER.name} changed the project.`,
    `${OWNER.name} edited the name.`,
  ]);
});
