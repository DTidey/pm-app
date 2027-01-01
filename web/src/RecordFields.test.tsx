// Packet 168 (AT-54, AT-56, AT-76, CF-05): the custom field section of the project page and of a
// risk/issue (`RecordFields.tsx`). A writer sets a value through `FieldEditor.tsx` and the save
// sends the key and the value. A refusal shows next to the editor and keeps the draft. A required
// field that the save leaves empty is named. A reader sees the values without controls.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import type { ApiResult } from "./api";
import { RecordFields, type RecordFieldValue, type RecordWrite } from "./RecordFields";

const CODE: RecordFieldValue = {
  field_id: "0190c000-0000-7000-8000-00000000b001",
  key: "f_code01",
  tier: "organisation",
  label: "Cost centre",
  help_text: "The finance code",
  type: "text",
  settings: {},
  display_order: 0,
  value: "CC-1",
  required_on_create: true,
};
const STAGE: RecordFieldValue = {
  ...CODE,
  field_id: "0190c000-0000-7000-8000-00000000b002",
  key: "f_stage1",
  label: "Stage",
  help_text: null,
  type: "single_select",
  settings: { options: [{ id: "opt_low", label: "Low", colour: "green", order: 0 }] },
  value: null,
  required_on_create: false,
};

afterEach(cleanup);

function setup(answer: ApiResult<unknown>, writer = true) {
  const save = vi.fn(async () => answer);
  const write: RecordWrite = { save, onSaved: vi.fn(), onStale: vi.fn(), onSignedOut: vi.fn() };
  render(<RecordFields idPrefix="project-field" fields={[CODE, STAGE]} writer={writer} record={{ projectRecordId: "p" }} write={write} level={3} />);
  return write;
}

test("the values show with their labels, the required mark and Not set for an empty field", () => {
  setup({ kind: "ok", data: {} });
  const section = screen.getByRole("region", { name: "Fields" });
  expect(within(section).getByText("CC-1")).toBeTruthy();
  expect(within(section).getByText("(Required)", { exact: false })).toBeTruthy();
  expect(within(section).getByText("Not set")).toBeTruthy();
});

test("a reader gets no Set control (AT-76)", () => {
  setup({ kind: "ok", data: {} }, false);
  expect(screen.queryByRole("button", { name: /^Set / })).toBeNull();
});

test("a save sends the key and the value, then closes the editor", async () => {
  const write = setup({ kind: "ok", data: { id: "p" } });
  fireEvent.click(screen.getByRole("button", { name: "Set Stage" }));
  const form = within(screen.getByRole("form", { name: "Set Stage" }));
  fireEvent.change(form.getByLabelText("Stage"), { target: { value: "opt_low" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(write.onSaved).toHaveBeenCalled());
  expect(write.save).toHaveBeenCalledWith({ f_stage1: "opt_low" });
  expect(await screen.findByText("Saved.")).toBeTruthy();
  expect(screen.queryByRole("form", { name: "Set Stage" })).toBeNull();
});

test("CF-05: a refusal that names a required field keeps the draft and names that field", async () => {
  const write = setup({ kind: "field-refused", problem: "field_value_not_valid", key: "f_code01" });
  fireEvent.click(screen.getByRole("button", { name: "Set Stage" }));
  const form = within(screen.getByRole("form", { name: "Set Stage" }));
  fireEvent.change(form.getByLabelText("Stage"), { target: { value: "opt_low" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).toBe("Cost centre needs a value first. Nothing was saved.");
  expect((form.getByLabelText("Stage") as HTMLSelectElement).value).toBe("opt_low");
  expect(write.onSaved).not.toHaveBeenCalled();
});

test("a conflict keeps the draft and asks the page to read the record again", async () => {
  const write = setup({ kind: "conflict", problem: "revision_conflict" });
  fireEvent.click(screen.getByRole("button", { name: "Set Cost centre" }));
  const form = within(screen.getByRole("form", { name: "Set Cost centre" }));
  fireEvent.change(form.getByLabelText("Cost centre"), { target: { value: "CC-2" } });
  fireEvent.click(form.getByRole("button", { name: "Save" }));
  expect((await screen.findByRole("alert")).textContent).toContain("This record changed");
  expect(write.onStale).toHaveBeenCalled();
  expect((form.getByLabelText("Cost centre") as HTMLInputElement).value).toBe("CC-2");
});

test("no field: no section", () => {
  const write: RecordWrite = { save: vi.fn(), onSaved: vi.fn(), onStale: vi.fn(), onSignedOut: vi.fn() };
  render(<RecordFields idPrefix="x" fields={[]} writer record={{ riskIssueId: "r" }} write={write} level={5} />);
  expect(screen.queryByRole("region", { name: "Fields" })).toBeNull();
});
