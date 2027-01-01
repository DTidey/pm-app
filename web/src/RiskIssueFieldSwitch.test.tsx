// Packet 168 (review round 2): the field section of the risk/issue detail belongs to one record.
// When the selection switches from record A to record B, an open editor closes and its draft is
// gone, so no save of record B sends the draft that the user typed on record A.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createRef } from "react";
import { afterEach, expect, test, vi } from "vitest";

import type { RecordFieldValue } from "./RecordFields";
import { type DetailControls, RiskIssueDetail, type Selection } from "./RiskIssueDetail";
import type { RiskIssueView } from "./riskIssuesApi";
import { bodyOf, callsTo, json, stubApi } from "./testSupport";

const FIELD: RecordFieldValue = {
  field_id: "0190c000-0000-7000-8000-00000000c001",
  key: "f_code01",
  tier: "organisation",
  label: "Code",
  help_text: null,
  type: "text",
  settings: {},
  display_order: 0,
  value: null,
  required_on_create: false,
};

function record(id: string, display: string, value: string | null, revision: number): RiskIssueView {
  return {
    id,
    project_id: "0190a000-0000-7000-8000-000000000001",
    display_id: display,
    kind: "risk",
    title: `Risk ${display}`,
    description: null,
    status: "open",
    responsible_person: null,
    action_notes: null,
    edited_at: null,
    created_at: "2027-01-01T10:00:00Z",
    created_by: { id: "0190c000-0000-7000-8000-00000000c009", name: "Olive Owner" },
    updated_at: "2027-01-01T10:00:00Z",
    revision,
    withdrawn: false,
    withdrawal: null,
    custom_values: [{ ...FIELD, value }],
  };
}

const A = record("0190c000-0000-7000-8000-00000000c00a", "RI-1", "A-VALUE", 3);
const B = record("0190c000-0000-7000-8000-00000000c00b", "RI-2", "B-VALUE", 7);
const CONTROLS: DetailControls = { manage: true, editable: true, admin: false, open: () => undefined };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function selection(current: RiskIssueView): Selection {
  return { record: current, hidden: false, problem: "", select: vi.fn(), replace: vi.fn(), close: vi.fn() };
}

function detail(current: RiskIssueView) {
  const write = { csrfToken: "token", onSaved: vi.fn(), onStale: vi.fn(), onSignedOut: vi.fn() };
  return <RiskIssueDetail selection={selection(current)} controls={CONTROLS} heading={createRef()} fieldWrite={write} />;
}

test("switching the record closes an open editor, and the draft of A never reaches the save of B", async () => {
  const fetchMock = stubApi({
    [`PATCH /api/v1/risks-issues/${B.id}`]: () => json(B),
    [`PATCH /api/v1/risks-issues/${A.id}`]: () => json(A),
  });
  const { rerender } = render(detail(A));
  fireEvent.click(screen.getByRole("button", { name: "Set Code" }));
  const formA = within(screen.getByRole("form", { name: "Set Code" }));
  fireEvent.change(formA.getByLabelText("Code"), { target: { value: "DRAFT-OF-A" } });

  rerender(detail(B));
  expect(screen.queryByRole("form", { name: "Set Code" })).toBeNull();
  expect(screen.getByText("B-VALUE")).toBeTruthy();

  fireEvent.click(screen.getByRole("button", { name: "Set Code" }));
  const formB = within(screen.getByRole("form", { name: "Set Code" }));
  expect((formB.getByLabelText("Code") as HTMLInputElement).value).toBe("B-VALUE");
  fireEvent.click(formB.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(callsTo(fetchMock, `PATCH /api/v1/risks-issues/${B.id}`)).toHaveLength(1));
  const [call] = callsTo(fetchMock, `PATCH /api/v1/risks-issues/${B.id}`);
  expect(bodyOf(call)).toEqual({ custom_values: { f_code01: "B-VALUE" } });
  expect(JSON.stringify(fetchMock.mock.calls)).not.toContain("DRAFT-OF-A");
  expect(callsTo(fetchMock, `PATCH /api/v1/risks-issues/${A.id}`)).toHaveLength(0);
});
