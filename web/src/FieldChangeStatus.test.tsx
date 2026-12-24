// Packet 110 AC8: the field list shows a CF-10 change. "Waiting for the worker" before the worker
// claims it, "Applying the change" while it runs, and the failure with its safe reason. While a
// change is active, the row actions are disabled, because the server refuses them (409).
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { changeActive, changeStatus } from "./fieldLabels";
import { fieldOf } from "./fieldTestSupport";
import type { FieldChange, FieldDefinition } from "./fieldsApi";
import { FieldTable } from "./FieldTable";

afterEach(cleanup);

function change(extra: Partial<FieldChange>): FieldChange {
  return { id: "0190f000-0000-7000-8000-0000000000c1", kind: "convert", state: "running", error: null, ...extra };
}

function renderTable(fields: FieldDefinition[]) {
  render(
    <FieldTable
      label="Active organisation fields"
      fields={fields}
      cardKeys={null}
      busy={false}
      canPromote={false}
      onEdit={vi.fn()}
      onAction={vi.fn()}
    />,
  );
  return screen.getByRole("table", { name: "Active organisation fields" });
}

test("a waiting change shows Waiting for the worker and disables the row actions", () => {
  const field = fieldOf({ label: "Notes", change: change({ state: "dispatched" }) });
  const row = within(renderTable([field])).getByRole("row", { name: /Notes/ });
  expect(within(row).getByRole("status").textContent).toBe("Waiting for the worker");
  expect((within(row).getByRole("button", { name: "Edit Notes" }) as HTMLButtonElement).disabled).toBe(true);
  expect((within(row).getByRole("button", { name: "Retire Notes" }) as HTMLButtonElement).disabled).toBe(true);
});

test("a running change shows Applying the change", () => {
  const field = fieldOf({ label: "Level", change: change({ state: "running", kind: "remove_option" }) });
  const row = within(renderTable([field])).getByRole("row", { name: /Level/ });
  expect(within(row).getByRole("status").textContent).toBe("Applying the change");
});

test("a failed change shows its safe reason, and the actions work again", () => {
  const field = fieldOf({ label: "Count", change: change({ state: "failed", error: "attempts_exhausted" }) });
  const row = within(renderTable([field])).getByRole("row", { name: /Count/ });
  expect(within(row).getByRole("status").textContent).toBe(
    "The change failed. The worker stopped 3 times. No value changed.",
  );
  expect((within(row).getByRole("button", { name: "Edit Count" }) as HTMLButtonElement).disabled).toBe(false);
});

test("a field without a change shows no status", () => {
  const row = within(renderTable([fieldOf({ label: "Plain" })])).getByRole("row", { name: /Plain/ });
  expect(within(row).queryByRole("status")).toBeNull();
});

// Adversarial: a done change, a missing change and an unknown future state show nothing and
// leave the actions enabled. A failed change without a code still says that nothing changed
test("adversarial: done, missing and unknown states show nothing", () => {
  expect(changeStatus(change({ state: "done" }))).toBeNull();
  expect(changeStatus(null)).toBeNull();
  expect(changeStatus(undefined)).toBeNull();
  expect(changeStatus(change({ state: "later" as FieldChange["state"] }))).toBeNull();
  expect(changeActive(fieldOf({ change: change({ state: "done" }) }))).toBe(false);
  expect(changeStatus(change({ state: "failed", error: null }))).toBe(
    "The change failed. No reason was recorded. No value changed.",
  );
});

// Adversarial: every safe reason has its own text, and no text holds the raw code
test("adversarial: every failure reason has a sentence", () => {
  const codes = ["denied", "not_applicable", "attempts_exhausted", "job_cancelled", "job_missing"] as const;
  const texts = codes.map((error) => changeStatus(change({ state: "failed", error })) ?? "");
  expect(new Set(texts).size).toBe(codes.length);
  for (const [index, text] of texts.entries()) {
    expect(text).not.toContain(codes[index]);
  }
});
