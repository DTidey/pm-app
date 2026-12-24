// Packet 013 AC4, AC5: Create project sends the right body and shows the server's 422 errors.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { ProjectList } from "./ProjectList";
import {
  CONTRIBUTOR,
  PROJECT_ID,
  READ_TOKEN,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  stubApi,
} from "./testSupport";

const LIST = "GET /api/v1/projects?limit=200";
const CREATE = "POST /api/v1/projects";
const CREATED = {
  id: PROJECT_ID,
  display_id: "P-9",
  name: "Launch",
  lifecycle_status: "planned",
  task_counts: { todo: 0, in_progress: 0, blocked: 0, done: 0 },
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

async function openForm() {
  render(<ProjectList me={CONTRIBUTOR} navigate={vi.fn()} onSignedOut={vi.fn()} />);
  fireEvent.click(await screen.findByRole("button", { name: "Create project" }));
}

function type(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}

const submit = () => fireEvent.click(screen.getByRole("button", { name: "Create" }));

test("every field has a label, and priority and visibility show their defaults", async () => {
  stubApi({ [LIST]: () => json({ items: [], total: 0, next_cursor: null }) });
  await openForm();
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("");
  expect(screen.getByLabelText("Description (optional)")).toBeTruthy();
  expect(screen.getByLabelText("Start date (optional)")).toBeTruthy();
  expect(screen.getByLabelText("Target date (optional)")).toBeTruthy();
  expect((screen.getByLabelText("Priority") as HTMLSelectElement).value).toBe("medium");
  expect((screen.getByLabelText("Visibility") as HTMLSelectElement).value).toBe("organisation");
});

test("a name only sends name, priority and visibility, with the CSRF token and the marker", async () => {
  let listed = [] as unknown[];
  const fetchMock = stubApi({
    [LIST]: () => json({ items: listed, total: listed.length, next_cursor: null }),
    [CREATE]: () => {
      listed = [CREATED];
      return json(CREATED, 201);
    },
  });
  await openForm();
  type("Name", "Launch");
  submit();
  expect((await screen.findByRole("status")).textContent).toBe("Project P-9 created: Launch");
  const [call] = callsTo(fetchMock, CREATE);
  expect(bodyOf(call)).toEqual({ name: "Launch", priority: "medium", visibility: "organisation" });
  expect(headersOf(call)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
    "Content-Type": "application/json",
  });
  // The list reloads from the server without the marker. The form closes.
  await screen.findByRole("link", { name: "Launch" });
  expect(headersOf(callsTo(fetchMock, LIST)[1])).toEqual(READ_TOKEN);
  expect(screen.queryByLabelText("Name")).toBeNull();
});

test("filled optional fields go into the body", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [CREATE]: () => json(CREATED, 201),
  });
  await openForm();
  type("Name", "Launch");
  type("Description (optional)", "First release");
  type("Start date (optional)", "2026-12-07");
  type("Target date (optional)", "2027-01-31");
  type("Priority", "high");
  type("Visibility", "restricted");
  submit();
  await screen.findByText("Project P-9 created: Launch");
  expect(bodyOf(callsTo(fetchMock, CREATE)[0])).toEqual({
    name: "Launch",
    description: "First release",
    start_date: "2026-12-07",
    target_date: "2027-01-31",
    priority: "high",
    visibility: "restricted",
  });
});

test("422 messages show at their field and at the top. The entered text stays", async () => {
  stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [CREATE]: () =>
      json(
        {
          detail: [
            { type: "value_error", loc: ["body", "name"], msg: "Value error, must not be blank" },
            {
              type: "value_error",
              loc: ["body"],
              msg: "Value error, target_date must not be before start_date",
            },
          ],
        },
        422,
      ),
  });
  await openForm();
  type("Name", "   ");
  type("Start date (optional)", "2027-01-31");
  type("Target date (optional)", "2026-12-07");
  submit();
  const nameError = await screen.findByText("must not be blank");
  expect(nameError.getAttribute("role")).toBe("alert");
  const name = screen.getByLabelText("Name");
  expect(name.getAttribute("aria-describedby")).toBe(nameError.id);
  expect(name.getAttribute("aria-invalid")).toBe("true");
  expect(screen.getByText("target_date must not be before start_date").getAttribute("role")).toBe(
    "alert",
  );
  expect((name as HTMLInputElement).value).toBe("   ");
  expect((screen.getByLabelText("Target date (optional)") as HTMLInputElement).value).toBe(
    "2026-12-07",
  );
});

test("a viewer role change on the server gives 403 in the form", async () => {
  stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [CREATE]: () => json({ type: "forbidden" }, 403),
  });
  await openForm();
  type("Name", "Launch");
  submit();
  expect((await screen.findByRole("alert")).textContent).toBe("You cannot create a project.");
});

// Adversarial: a double click sends one request (KX-06 duplicate submissions).
test("a second submit while one is pending sends nothing", async () => {
  const pending = deferred();
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [CREATE]: () => pending.promise,
  });
  await openForm();
  type("Name", "Launch");
  submit();
  fireEvent.submit(screen.getByRole("form", { name: "Create project" }));
  // Packet 105: inactive (aria-disabled), not disabled, so the focused button keeps the focus
  expect(screen.getByRole("button", { name: "Create" }).getAttribute("aria-disabled")).toBe("true");
  pending.resolve(json(CREATED, 201));
  await screen.findByText("Project P-9 created: Launch");
  await waitFor(() => expect(callsTo(fetchMock, CREATE)).toHaveLength(1));
});

// Round 2: Cancel waits for a pending create, so a late answer cannot close a newer form.
test("Cancel is disabled while the create is pending, and the answer closes the form", async () => {
  const pending = deferred();
  stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [CREATE]: () => pending.promise,
  });
  await openForm();
  type("Name", "Launch");
  submit();
  const cancel = screen.getByRole("button", { name: "Cancel" }) as HTMLButtonElement;
  expect(cancel.disabled).toBe(true);
  pending.resolve(json(CREATED, 201));
  expect((await screen.findByRole("status")).textContent).toBe("Project P-9 created: Launch");
  expect(screen.queryByLabelText("Name")).toBeNull();
});

// Round 2 adversarial: a Cancel click during the pending create does nothing. The text stays,
// no second create starts, and a 422 answer still lands in the same form.
test("a Cancel click during a pending create keeps the form and its text", async () => {
  const pending = deferred();
  const fetchMock = stubApi({
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
    [CREATE]: () => pending.promise,
  });
  await openForm();
  type("Name", "Launch");
  submit();
  fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("Launch");
  expect(screen.queryByRole("button", { name: "Create project" })).toBeNull();
  submit();
  await act(async () => {
    pending.resolve(
      json({ detail: [{ type: "string_too_long", loc: ["body", "name"], msg: "Too long" }] }, 422),
    );
  });
  expect(await screen.findByText("Too long")).toBeTruthy();
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("Launch");
  expect((screen.getByRole("button", { name: "Cancel" }) as HTMLButtonElement).disabled).toBe(false);
  expect(callsTo(fetchMock, CREATE)).toHaveLength(1);
});
