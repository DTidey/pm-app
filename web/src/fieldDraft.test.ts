// Packet 172 AC2 (CF-05, CF-06): the flags that `createBody()` and `editBody()` send for each tier
// and record type. "Required when created" goes only with an organisation project or risk/issue
// field. "Show on cards" goes only with an organisation task field.
import { expect, test } from "vitest";

import { createBody, draftOf, editBody } from "./fieldDraft";
import { fieldOf } from "./fieldTestSupport";
import type { FieldTier, RecordType } from "./fieldsApi";

const CASES: [FieldTier, RecordType, boolean, boolean][] = [
  // tier, record type, sends required_on_create, sends show_on_cards
  ["organisation", "task", false, true],
  ["organisation", "project", true, false],
  ["organisation", "risk_issue", true, false],
  ["project", "task", false, false],
  ["project", "risk_issue", false, false],
];

test.each(CASES)("createBody: a %s field on %s sends required %s and cards %s", (tier, recordType, required, cards) => {
  const draft = { ...draftOf(undefined), label: "Code", requiredOnCreate: true, showOnCards: true };
  const projectId = tier === "project" ? "0190a000-0000-7000-8000-000000000001" : null;
  const body = createBody(draft, tier, recordType, projectId);
  expect(body.record_type).toBe(recordType);
  expect("required_on_create" in body).toBe(required);
  expect("show_on_cards" in body).toBe(cards);
  if (required) {
    expect(body.required_on_create).toBe(true);
  }
  if (cards) {
    expect(body.show_on_cards).toBe(true);
  }
});

test.each(CASES)("editBody: a %s field on %s sends a changed required %s and cards %s", (tier, recordType, required, cards) => {
  const field = fieldOf({ tier, record_type: recordType });
  const draft = { ...draftOf(field), requiredOnCreate: true, showOnCards: true };
  const body = editBody(field, draft);
  expect(body).toEqual({
    ...(required ? { required_on_create: true } : {}),
    ...(cards ? { show_on_cards: true } : {}),
  });
});

test("editBody: an unchanged required flag is not sent", () => {
  const field = fieldOf({ record_type: "project", required_on_create: true });
  expect(editBody(field, draftOf(field))).toEqual({});
});

test("editBody: an edit uses the record type of its field", () => {
  // A stray showOnCards in the draft of a project field never reaches the body (CF-06).
  const field = fieldOf({ record_type: "project" });
  expect(editBody(field, { ...draftOf(field), showOnCards: true })).toEqual({});
});
