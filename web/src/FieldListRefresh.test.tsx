// Packet 117 AC5 and AC6: the field list reads again while a row shows a CF-10 change, so
// "Applying the change" clears and the row actions come back without a reload. A 409
// `field_change_pending` answer to a field action shows the plain message.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminFields } from "./AdminFields";
import { FIELD_CHANGE_PENDING, fieldFailureMessage, promotionFailureMessage } from "./fieldMessages";
import { ORG_ACTIVE, ORG_RETIRED, fieldList, fieldOf, fieldPath, problem } from "./fieldTestSupport";
import type { FieldChange, FieldDefinition } from "./fieldsApi";
import { ADMIN, callsTo, stubApi } from "./testSupport";
import { POLL_DELAYS_MS } from "./useChangePoll";

afterEach(() => {
  vi.useRealTimers();
  cleanup();
  vi.unstubAllGlobals();
});

function change(state: FieldChange["state"]): FieldChange {
  return { id: "0190f000-0000-7000-8000-0000000117c1", kind: "convert", state, error: null };
}

function renderFields() {
  render(<AdminFields me={ADMIN} navigate={vi.fn()} onSignedOut={vi.fn()} onSessionChanged={vi.fn()} />);
}

async function pass(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

function row(label: string) {
  const table = screen.getByRole("table", { name: "Active organisation fields" });
  return within(within(table).getByRole("row", { name: new RegExp(label) }));
}

// AC5 (review of PR 175, finding 4): the list reads again after 3 s while a change runs. When the
// change ends, the note goes and Edit works again. Then the list sends no more reads
test("the field list reads again until the change ends, then stops", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const notes = fieldOf({ label: "Notes" });
  const current: { active: FieldDefinition[] } = { active: [{ ...notes, change: change("running") }] };
  const fetchMock = stubApi({ [ORG_ACTIVE]: () => fieldList(current.active)(), [ORG_RETIRED]: fieldList([]) });
  renderFields();
  await pass(1);
  expect(row("Notes").getByRole("status").textContent).toBe("Applying the change");
  expect((row("Notes").getByRole("button", { name: "Edit Notes" }) as HTMLButtonElement).disabled).toBe(true);
  await pass(POLL_DELAYS_MS[0] - 1);
  expect(callsTo(fetchMock, ORG_ACTIVE)).toHaveLength(1);
  current.active = [{ ...notes, change: null }];
  await pass(1);
  expect(callsTo(fetchMock, ORG_ACTIVE)).toHaveLength(2);
  expect(callsTo(fetchMock, ORG_RETIRED)).toHaveLength(2);
  expect(row("Notes").queryByRole("status")).toBeNull();
  expect((row("Notes").getByRole("button", { name: "Edit Notes" }) as HTMLButtonElement).disabled).toBe(false);
  await pass(60_000);
  expect(callsTo(fetchMock, ORG_ACTIVE)).toHaveLength(2);
});

// Adversarial: a failed change alone sends no timed read, because the server accepts a new
// request at once (packet 110)
test("adversarial: a failed change sends no timed read", async () => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  const failed = fieldOf({ label: "Count", change: { ...change("failed"), error: "job_missing" } });
  const fetchMock = stubApi({ [ORG_ACTIVE]: fieldList([failed]), [ORG_RETIRED]: fieldList([]) });
  renderFields();
  await pass(1);
  expect(row("Count").getByRole("status").textContent).toContain("The change failed.");
  await pass(60_000);
  expect(callsTo(fetchMock, ORG_ACTIVE)).toHaveLength(1);
});

// AC6: a 409 `field_change_pending` answer to a retire shows the plain message in the Dialog. The
// list can be stale: the change started after the last read
test("a retire refused with field_change_pending shows the plain message", async () => {
  const cost = fieldOf({ label: "Cost" });
  stubApi({
    [ORG_ACTIVE]: fieldList([cost]),
    [ORG_RETIRED]: fieldList([]),
    [`POST ${fieldPath(cost, "/retire")}`]: problem("field_change_pending", 409),
  });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Retire Cost" }));
  const dialog = await screen.findByRole("dialog", { name: "Retire field" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Retire field" }));
  await waitFor(() => expect(within(dialog).getByRole("alert").textContent).toBe(FIELD_CHANGE_PENDING));
});

// AC6: a field edit refused with field_change_pending shows the plain message in the form alert
test("an edit refused with field_change_pending shows the plain message in the form", async () => {
  const cost = fieldOf({ label: "Cost" });
  stubApi({
    [ORG_ACTIVE]: fieldList([cost]),
    [ORG_RETIRED]: fieldList([]),
    [`PATCH ${fieldPath(cost)}`]: problem("field_change_pending", 409),
  });
  renderFields();
  fireEvent.click(await screen.findByRole("button", { name: "Edit Cost" }));
  const form = screen.getByRole("form", { name: "Edit field Cost" });
  fireEvent.change(within(form).getByLabelText("Label"), { target: { value: "Total cost" } });
  fireEvent.click(within(form).getByRole("button", { name: "Save" }));
  expect((await within(form).findByRole("alert")).textContent).toBe(FIELD_CHANGE_PENDING);
});

// AC6: the edit form and the promotion use the same message. Other conflicts keep their text
test("the edit and promotion messages of field_change_pending", () => {
  const pending = { kind: "conflict", problem: "field_change_pending" } as const;
  expect(fieldFailureMessage(pending, "organisation")).toBe(FIELD_CHANGE_PENDING);
  expect(fieldFailureMessage(pending, "project")).toBe(FIELD_CHANGE_PENDING);
  expect(promotionFailureMessage(pending)).toBe(FIELD_CHANGE_PENDING);
  expect(FIELD_CHANGE_PENDING).toBe("This field is being changed. Try again when the change ends.");
  expect(fieldFailureMessage({ kind: "conflict", problem: "revision_conflict" }, "organisation")).not.toBe(
    FIELD_CHANGE_PENDING,
  );
});
