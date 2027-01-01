// Packet 168 (CF-12, AT-60): the custom value entries of the project and risk/issue histories. A
// valid entry shows the field label and the before and after values with their current labels. A
// missing or wrong-typed key inside `change` gives the fallback text of the list and never throws.
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";

import { type HistoryView, HistoryEntry } from "./ProjectHistory";
import type { ProjectHistoryEntry } from "./projectsApi";

const BASE = {
  id: "0190c000-0000-7000-8000-00000000a001",
  occurred_at: "2027-01-05T09:30:00Z",
  actor: { id: "0190c000-0000-7000-8000-00000000a002", name: "Olive Owner" },
};
const CHANGE = {
  field_id: "0190c000-0000-7000-8000-00000000a003",
  key: "f_tags01",
  label: "Tags",
  type: "multi_select",
  edited: false,
  before: ["opt_a"],
  after: ["opt_a", "opt_gone"],
  labels: { opt_a: "Alpha" },
};
const ACTIONS: [HistoryView, string, string][] = [
  ["project", "project.custom_values_changed", "changed the project."],
  ["risk-issue", "risk_issue.custom_values_changed", "made a change."],
];

afterEach(cleanup);

function shown(view: HistoryView, action: string, change: unknown): string {
  const entry = { ...BASE, action, change } as unknown as ProjectHistoryEntry;
  const { container } = render(<HistoryEntry view={view} entry={entry} />);
  return container.textContent ?? "";
}

describe.each(ACTIONS)("%s custom value entries", (view, action, fallback) => {
  test("a valid entry names the field and its values, a removed option shows as removed", () => {
    expect(shown(view, action, CHANGE)).toContain("changed Tags from Alpha to Alpha, (removed option).");
  });

  test("numbers, text and people show their values", () => {
    const number = { ...CHANGE, type: "number", before: null, after: 2.5, labels: {} };
    expect(shown(view, action, number)).toContain("changed Tags from Not set to 2.5.");
    const person = { ...CHANGE, type: "person", before: ["u1"], after: null, labels: { u1: "Pat" } };
    expect(shown(view, action, person)).toContain("changed Tags from Pat to Not set.");
  });

  test.each(Object.keys(CHANGE))("a missing %s falls back", (key) => {
    const copy: Record<string, unknown> = { ...CHANGE };
    delete copy[key];
    expect(shown(view, action, copy)).toContain(fallback);
  });

  test.each([
    ["field_id", "not-a-uuid"],
    ["key", 7],
    ["label", null],
    ["type", 1],
    ["edited", "yes"],
    ["before", { nested: true }],
    ["after", [1, 2]],
    ["labels", { opt_a: 3 }],
  ])("a wrong-typed %s falls back", (key, wrong) => {
    expect(shown(view, action, { ...CHANGE, [key]: wrong })).toContain(fallback);
  });

  test("a change that is no object falls back", () => {
    expect(shown(view, action, "changed")).toContain(fallback);
  });
});
