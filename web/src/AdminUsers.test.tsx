// Packet 018 AC14, AC17: the user screen. Role change, suspension and reactivation.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { AdminUsers } from "./AdminUsers";
import {
  ADMIN,
  READ_TOKEN,
  adminUser,
  bodyOf,
  callsTo,
  deferred,
  headersOf,
  json,
  page,
  stubApi,
  testGate,
} from "./testSupport";

const LIST = "GET /api/v1/users?limit=200";
const GRACE = adminUser(1, "Grace Hopper", { role: "service_administrator" });
const LINUS = adminUser(2, "Linus", { suspended: true });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function renderUsers(onSignedOut = vi.fn<() => void>(), me = ADMIN) {
  const onSessionChanged = vi.fn<() => void>();
  render(
    <AdminUsers
      me={me}
      navigate={vi.fn()}
      onSignedOut={onSignedOut}
      onSessionChanged={onSessionChanged}
    />,
  );
  return { onSignedOut, onSessionChanged };
}

function row(name: string): HTMLElement {
  return screen.getByRole("cell", { name }).closest("tr") as HTMLElement;
}

test("lists every user with name, email, role and status. Opening is a user action", async () => {
  const fetchMock = stubApi({ [LIST]: () => json(page([GRACE, LINUS])) });
  renderUsers();
  await screen.findByText("Grace Hopper");
  const cells = within(row("Grace Hopper")).getAllByRole("cell").map((cell) => cell.textContent);
  expect(cells[0]).toBe("Grace Hopper");
  expect(cells[1]).toBe("gracehopper@example.invalid");
  expect(cells[3]).toBe("Active");
  const select = screen.getByRole("combobox", { name: "Role for Grace Hopper" }) as HTMLSelectElement;
  expect(select.value).toBe("service_administrator");
  expect(within(row("Linus")).getByRole("cell", { name: "Suspended" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Reactivate Linus" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Suspend Grace Hopper" })).toBeTruthy();
  expect(headersOf(callsTo(fetchMock, LIST)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

test("loads every page of the user list", async () => {
  const second = `GET /api/v1/users?limit=200&cursor=${encodeURIComponent("c+1/=")}`;
  stubApi({
    [LIST]: () => json(page([GRACE], "c+1/=", 2)),
    [second]: () => json(page([LINUS], null, 2)),
  });
  renderUsers();
  expect(await screen.findByText("Linus")).toBeTruthy();
  expect(screen.getByText("Grace Hopper")).toBeTruthy();
});

test("Save role sends the role with the CSRF token, then reloads without the marker", async () => {
  let saved = false;
  const fetchMock = stubApi({
    [LIST]: () => json(page([saved ? { ...GRACE, role: "contributor" } : GRACE, LINUS])),
    [`PATCH /api/v1/users/${GRACE.id}`]: () => {
      saved = true;
      return json({ ...GRACE, role: "contributor" });
    },
  });
  renderUsers();
  const select = await screen.findByRole("combobox", { name: "Role for Grace Hopper" });
  const save = screen.getByRole("button", { name: "Save role for Grace Hopper" });
  expect((save as HTMLButtonElement).disabled).toBe(true);
  fireEvent.change(select, { target: { value: "contributor" } });
  fireEvent.click(save);
  expect(await screen.findByText("Grace Hopper is now Contributor.")).toBeTruthy();
  const call = callsTo(fetchMock, `PATCH /api/v1/users/${GRACE.id}`)[0];
  expect(bodyOf(call)).toEqual({ role: "contributor" });
  expect(headersOf(call)).toEqual({
    "X-PM-Interaction": "user",
    "X-PM-CSRF-Token": "csrf-abc",
    "Content-Type": "application/json",
  });
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  expect(headersOf(callsTo(fetchMock, LIST)[1])).toEqual(READ_TOKEN);
});

test("Suspend and Reactivate send their routes with the CSRF token", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json(page([GRACE, LINUS])),
    [`POST /api/v1/users/${GRACE.id}/suspend`]: () => json({ ...GRACE, suspended: true }),
    [`POST /api/v1/users/${LINUS.id}/reactivate`]: () => json({ ...LINUS, suspended: false }),
  });
  renderUsers();
  fireEvent.click(await screen.findByRole("button", { name: "Suspend Grace Hopper" }));
  expect(await screen.findByText("Grace Hopper is suspended. Their sessions have ended.")).toBeTruthy();
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  fireEvent.click(screen.getByRole("button", { name: "Reactivate Linus" }));
  expect(await screen.findByText("Linus is active again. They must sign in again.")).toBeTruthy();
  for (const key of [`POST /api/v1/users/${GRACE.id}/suspend`, `POST /api/v1/users/${LINUS.id}/reactivate`]) {
    expect(headersOf(callsTo(fetchMock, key)[0])["X-PM-CSRF-Token"]).toBe("csrf-abc");
  }
});

// Adversarial: the server refuses a role change that a concurrent change made stale. The alert
// names the reason, and the reload puts the select back to the server's role.
test("409 last_administrator shows its message and reloads the server's role", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json(page([GRACE])),
    [`PATCH /api/v1/users/${GRACE.id}`]: () =>
      json({ type: "last_administrator", title: "x", status: 409 }, 409),
  });
  renderUsers();
  const select = (await screen.findByRole("combobox", { name: "Role for Grace Hopper" })) as HTMLSelectElement;
  fireEvent.change(select, { target: { value: "portfolio_viewer" } });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Grace Hopper" }));
  expect((await screen.findByRole("alert")).textContent).toBe(
    "At least one enabled service administrator must remain.",
  );
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  await waitFor(() =>
    expect(
      (screen.getByRole("combobox", { name: "Role for Grace Hopper" }) as HTMLSelectElement).value,
    ).toBe("service_administrator"),
  );
});

test.each([
  [403, { type: "forbidden" }, "Only a service administrator can do this."],
  [404, { type: "not_found" }, "The record was not found. Check the list and try again."],
  [503, { type: "write_conflict_retry" }, "The request failed. Try again."],
])("a %i answer shows its message in an alert", async (status, body, message) => {
  stubApi({
    [LIST]: () => json(page([GRACE])),
    [`POST /api/v1/users/${GRACE.id}/suspend`]: () => json(body, status),
  });
  renderUsers();
  fireEvent.click(await screen.findByRole("button", { name: "Suspend Grace Hopper" }));
  expect((await screen.findByRole("alert")).textContent).toBe(message);
});

test("nothing changes on screen before the server answers", async () => {
  const pending = deferred();
  stubApi({
    [LIST]: () => json(page([GRACE])),
    [`POST /api/v1/users/${GRACE.id}/suspend`]: () => pending.promise,
  });
  renderUsers();
  fireEvent.click(await screen.findByRole("button", { name: "Suspend Grace Hopper" }));
  expect(within(row("Grace Hopper")).getByRole("cell", { name: "Active" })).toBeTruthy();
  expect((screen.getByRole("button", { name: "Suspend Grace Hopper" }) as HTMLButtonElement).disabled).toBe(true);
  await act(async () => pending.resolve(json({ ...GRACE, suspended: true })));
  expect(await screen.findByRole("status")).toBeTruthy();
});

test("a 401 on a write ends the session on screen", async () => {
  stubApi({
    [LIST]: () => json(page([GRACE])),
    [`POST /api/v1/users/${GRACE.id}/suspend`]: () => json({}, 401),
  });
  const { onSignedOut } = renderUsers();
  fireEvent.click(await screen.findByRole("button", { name: "Suspend Grace Hopper" }));
  await waitFor(() => expect(onSignedOut).toHaveBeenCalled());
  expect(screen.queryByRole("alert")).toBeNull();
});

test("a failed load shows an alert", async () => {
  stubApi({ [LIST]: () => json({ type: "forbidden" }, 403) });
  renderUsers();
  expect((await screen.findByRole("alert")).textContent).toBe(
    "The users could not be loaded. Reload the page.",
  );
});

// Adversarial (CSP-01): a name with HTML is text
test("a user name with HTML shows as text", async () => {
  stubApi({ [LIST]: () => json(page([adminUser(3, "<img src=x onerror=alert(1)>")])) });
  renderUsers();
  expect(await screen.findByText("<img src=x onerror=alert(1)>")).toBeTruthy();
  expect(document.querySelector("img")).toBeNull();
});

// Round 2 (AC13): only a change of the user's own role or suspension refreshes the session
test("an own role change and an own suspension ask the App to re-read /me", async () => {
  const self = adminUser(7, "Ada Admin", { id: ADMIN.id, role: "service_administrator" });
  stubApi({
    [LIST]: () => json(page([self, GRACE])),
    [`PATCH /api/v1/users/${GRACE.id}`]: () => json({ ...GRACE, role: "contributor" }),
    [`PATCH /api/v1/users/${ADMIN.id}`]: () => json({ ...self, role: "contributor" }),
    [`POST /api/v1/users/${ADMIN.id}/suspend`]: () => json({ ...self, suspended: true }),
  });
  const { onSessionChanged } = renderUsers();
  fireEvent.change(await screen.findByRole("combobox", { name: "Role for Grace Hopper" }), {
    target: { value: "contributor" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Grace Hopper" }));
  await screen.findByText("Grace Hopper is now Contributor.");
  expect(onSessionChanged).not.toHaveBeenCalled();
  await waitFor(() =>
    expect((screen.getByRole("combobox", { name: "Role for Ada Admin" }) as HTMLSelectElement).disabled).toBe(false),
  );
  fireEvent.change(screen.getByRole("combobox", { name: "Role for Ada Admin" }), {
    target: { value: "contributor" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Ada Admin" }));
  await waitFor(() => expect(onSessionChanged).toHaveBeenCalledTimes(1));
  fireEvent.click(screen.getByRole("button", { name: "Suspend Ada Admin" }));
  await waitFor(() => expect(onSessionChanged).toHaveBeenCalledTimes(2));
});

// Round 5: the request gate reports a 403 on a write, and the write sends no reload after it
test("a 403 on a write is reported by the request gate, and no reload follows", async () => {
  const fetchMock = stubApi({
    [LIST]: () => json(page([GRACE])),
    [`POST /api/v1/users/${GRACE.id}/suspend`]: () => json({ type: "forbidden" }, 403),
  });
  renderUsers();
  fireEvent.click(await screen.findByRole("button", { name: "Suspend Grace Hopper" }));
  await waitFor(() => expect(testGate.lost).toHaveBeenCalledTimes(1));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 30)));
  expect(callsTo(fetchMock, LIST)).toHaveLength(1);
});

// Round 5: the request gate reports a 403 on the list load
test("a 403 on the list load is reported by the request gate", async () => {
  stubApi({ [LIST]: () => json({ type: "forbidden" }, 403) });
  renderUsers();
  await waitFor(() => expect(testGate.lost).toHaveBeenCalledTimes(1));
});

// Round 2: the role select of every row is disabled while a write is pending, so a late refusal
// cannot overwrite a newer choice
test("the role selects are disabled while a write is pending", async () => {
  const pending = deferred();
  stubApi({
    [LIST]: () => json(page([GRACE, LINUS])),
    [`PATCH /api/v1/users/${GRACE.id}`]: () => pending.promise,
  });
  renderUsers();
  fireEvent.change(await screen.findByRole("combobox", { name: "Role for Grace Hopper" }), {
    target: { value: "contributor" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Grace Hopper" }));
  for (const name of ["Role for Grace Hopper", "Role for Linus"]) {
    expect((screen.getByRole("combobox", { name }) as HTMLSelectElement).disabled).toBe(true);
  }
  await act(async () => pending.resolve(json({ type: "last_administrator" }, 409)));
  await waitFor(() =>
    expect((screen.getByRole("combobox", { name: "Role for Grace Hopper" }) as HTMLSelectElement).value).toBe(
      "service_administrator",
    ),
  );
});

// Packet 078, AT-22.5 (AC-16): a Portfolio viewer in the user list. The administrator saves the
// role Contributor. The screen confirms the new role, and the reloaded row shows it.
test("AT-22.5: saving Contributor for a Portfolio viewer confirms the new role", async () => {
  const viewer = adminUser(3, "Vera Viewer", { role: "portfolio_viewer" });
  let saved = false;
  const fetchMock = stubApi({
    [LIST]: () => json(page([GRACE, saved ? { ...viewer, role: "contributor" } : viewer])),
    [`PATCH /api/v1/users/${viewer.id}`]: () => {
      saved = true;
      return json({ ...viewer, role: "contributor" });
    },
  });
  renderUsers();
  const select = (await screen.findByRole("combobox", {
    name: "Role for Vera Viewer",
  })) as HTMLSelectElement;
  expect(select.value).toBe("portfolio_viewer");
  fireEvent.change(select, { target: { value: "contributor" } });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Vera Viewer" }));
  expect(await screen.findByText("Vera Viewer is now Contributor.")).toBeTruthy();
  expect(bodyOf(callsTo(fetchMock, `PATCH /api/v1/users/${viewer.id}`)[0])).toEqual({
    role: "contributor",
  });
  await waitFor(() => expect(callsTo(fetchMock, LIST)).toHaveLength(2));
  const reloaded = screen.getByRole("combobox", { name: "Role for Vera Viewer" }) as HTMLSelectElement;
  expect(reloaded.value).toBe("contributor");
  expect(screen.getByText("Vera Viewer is now Contributor.")).toBeTruthy();
});
