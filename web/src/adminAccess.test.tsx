// Packet 018 round 4 (AC13): the admin screens fail closed. After an admin 403, or after an own
// role change or suspension, the Administration link, the admin routes, the forms and the
// panels are unavailable until a /me read sent after the loss answers "administrator".
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { getTeam, listUsers, retireTeam } from "./adminApi";
import { App } from "./App";
import {
  ADMIN,
  DATA,
  type FetchMock,
  type Handler,
  adminUser,
  callsTo,
  deferred,
  json,
  page,
  stubApi,
} from "./testSupport";

const USERS = "GET /api/v1/users?limit=200";
const TEAMS = "GET /api/v1/teams?limit=200";
const SELF = adminUser(1, "Ada Admin", { id: ADMIN.id, role: "service_administrator" });
const GRACE = adminUser(2, "Grace Hopper", { role: "service_administrator" });
const TEAM = { ...DATA, description: null, retired: false };
const CONTRIBUTOR = { ...ADMIN, role: "contributor" };

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// /me answers in order: each call takes the next answer. The last answer repeats.
function meAnswers(...answers: Handler[]): Handler {
  let call = 0;
  return (init) => answers[Math.min(call++, answers.length - 1)](init);
}

function adminRequests(fetchMock: FetchMock): string[] {
  return fetchMock.mock.calls
    .map(([input, init]) => `${init?.method ?? "GET"} ${String(input)}`)
    .filter((key) => /\/api\/v1\/(users|teams)/.test(key));
}

// Nothing of the admin screens is usable: no link, no admin heading, no form, no button.
function expectAdminClosed() {
  expect(screen.queryByRole("link", { name: "Administration" })).toBeNull();
  for (const name of ["Users", "Teams", /^Team /]) {
    expect(screen.queryByRole("heading", { name })).toBeNull();
  }
  expect(screen.queryByRole("form")).toBeNull();
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(screen.queryByRole("button", { name: /Save|Suspend|Retire|Edit|Create team|Remove/ })).toBeNull();
}

async function openUsersWithForbiddenList(me: Handler) {
  window.history.replaceState(null, "", "/admin/users");
  let forbidden = true;
  const fetchMock = stubApi({
    "GET /api/v1/me": me,
    [USERS]: () => (forbidden ? json({ type: "forbidden" }, 403) : json(page([SELF, GRACE]))),
  });
  render(<App />);
  return { fetchMock, allow: () => (forbidden = false) };
}

test("a 403 with a slow /me keeps the admin screens closed until /me says administrator", async () => {
  const slow = deferred();
  const { fetchMock, allow } = await openUsersWithForbiddenList(
    meAnswers(() => json(ADMIN), () => slow.promise),
  );
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  expectAdminClosed();
  const before = adminRequests(fetchMock).length;
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(adminRequests(fetchMock)).toHaveLength(before);
  allow();
  await act(async () => slow.resolve(json(ADMIN)));
  expect(await screen.findByRole("heading", { name: "Users" })).toBeTruthy();
  expect(screen.getByRole("link", { name: "Administration" })).toBeTruthy();
  expect(screen.queryByText("Checking your access.")).toBeNull();
});

test("a 403 with a failed /me keeps the screens closed, shows a retry, and reopens on success", async () => {
  const { fetchMock, allow } = await openUsersWithForbiddenList(
    meAnswers(() => json(ADMIN), () => json({}, 500), () => json(ADMIN)),
  );
  expect(await screen.findByText("Your access could not be checked.")).toBeTruthy();
  expect(screen.getAllByRole("alert").map((alert) => alert.textContent)).toEqual([
    "Your access could not be checked.",
  ]);
  expectAdminClosed();
  const before = adminRequests(fetchMock).length;
  allow();
  fireEvent.click(screen.getByRole("button", { name: "Check again" }));
  expect(await screen.findByRole("heading", { name: "Users" })).toBeTruthy();
  expect(screen.getByRole("link", { name: "Administration" })).toBeTruthy();
  expect(screen.queryByRole("alert")).toBeNull();
  expect(adminRequests(fetchMock)).toHaveLength(before + 1);
});

test("a 403 with a /me network error also fails closed", async () => {
  await openUsersWithForbiddenList(
    meAnswers(() => json(ADMIN), () => Promise.reject(new TypeError("Failed to fetch"))),
  );
  expect(await screen.findByText("Your access could not be checked.")).toBeTruthy();
  expect(screen.getAllByRole("alert").map((alert) => alert.textContent)).toEqual([
    "Your access could not be checked.",
  ]);
  expectAdminClosed();
});

test("a 403 with a /me 401 takes the normal signed-out path", async () => {
  await openUsersWithForbiddenList(meAnswers(() => json(ADMIN), () => json({}, 401)));
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expectAdminClosed();
});

async function demoteSelf(me: Handler) {
  window.history.replaceState(null, "", "/admin/users");
  const fetchMock = stubApi({
    "GET /api/v1/me": me,
    [USERS]: () => json(page([SELF, GRACE])),
    [`PATCH /api/v1/users/${SELF.id}`]: () => json({ ...SELF, role: "contributor" }),
  });
  render(<App />);
  fireEvent.change(await screen.findByRole("combobox", { name: "Role for Ada Admin" }), {
    target: { value: "contributor" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Ada Admin" }));
  return fetchMock;
}

test("self-demotion with a slow /me closes the screens at once, then shows Page not found", async () => {
  const slow = deferred();
  const fetchMock = await demoteSelf(meAnswers(() => json(ADMIN), () => slow.promise));
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  expectAdminClosed();
  const before = adminRequests(fetchMock).length;
  await act(async () => slow.resolve(json(CONTRIBUTOR)));
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expectAdminClosed();
  expect(adminRequests(fetchMock)).toHaveLength(before);
});

test("self-demotion with a failed /me keeps the screens closed until a retry answers", async () => {
  const fetchMock = await demoteSelf(
    meAnswers(() => json(ADMIN), () => json({}, 503), () => json(CONTRIBUTOR)),
  );
  expect(await screen.findByText("Your access could not be checked.")).toBeTruthy();
  expect(screen.getAllByRole("alert").map((alert) => alert.textContent)).toEqual([
    "Your access could not be checked.",
  ]);
  expectAdminClosed();
  const before = adminRequests(fetchMock).length;
  fireEvent.click(screen.getByRole("button", { name: "Check again" }));
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expectAdminClosed();
  expect(adminRequests(fetchMock)).toHaveLength(before);
});

// Adversarial: a /me read sent before the loss answers "administrator" after the loss. It is
// stale, so it does not open the screens. Only the re-check opens them.
test("a /me answer sent before the loss does not reopen the screens", async () => {
  window.history.replaceState(null, "", "/admin/teams");
  const early = deferred();
  const recheck = deferred();
  let teamsForbidden = false;
  stubApi({
    "GET /api/v1/me": meAnswers(() => json(ADMIN), () => early.promise, () => recheck.promise),
    [TEAMS]: () => (teamsForbidden ? json({ type: "forbidden" }, 403) : json(page([TEAM]))),
  });
  render(<App />);
  await screen.findByRole("heading", { name: "Teams" });
  teamsForbidden = true;
  // The focus sends /me (early) and reloads the team list, which answers 403.
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  teamsForbidden = false;
  await act(async () => early.resolve(json(ADMIN)));
  expect(screen.getByText("Checking your access.")).toBeTruthy();
  expectAdminClosed();
  await act(async () => recheck.resolve(json(ADMIN)));
  expect(await screen.findByRole("heading", { name: "Teams" })).toBeTruthy();
});

// A write that was pending when access was lost does not come back: the screen reopens without
// its form, and the late answer of the old write changes nothing.
test("a pending team save is not re-enabled after the screens reopen", async () => {
  window.history.replaceState(null, "", "/admin/teams");
  const save = deferred();
  let teamsForbidden = false;
  const fetchMock = stubApi({
    "GET /api/v1/me": () => json(ADMIN),
    // One 403, then the list again: /me and the list come from the same role on the server.
    [TEAMS]: () => {
      const answer = teamsForbidden ? json({ type: "forbidden" }, 403) : json(page([TEAM]));
      teamsForbidden = false;
      return answer;
    },
    [`PATCH /api/v1/teams/${DATA.id}`]: () => save.promise,
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Edit Data" }));
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Data draft" } });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  teamsForbidden = true;
  await act(async () => window.dispatchEvent(new Event("focus")));
  // The re-check answers "administrator" at once, so the screen reopens from scratch.
  expect(await screen.findByRole("heading", { name: "Teams" })).toBeTruthy();
  await screen.findByRole("button", { name: "Edit Data" });
  expect(screen.queryByRole("form")).toBeNull();
  expect((screen.getByRole("button", { name: "Edit Data" }) as HTMLButtonElement).disabled).toBe(false);
  const listReads = callsTo(fetchMock, TEAMS).length;
  await act(async () => save.resolve(json({ ...TEAM, name: "Data draft" })));
  await act(async () => new Promise((resolve) => setTimeout(resolve, 50)));
  expect(screen.queryByText("Team Data draft saved.")).toBeNull();
  expect(screen.queryByRole("form")).toBeNull();
  expect(callsTo(fetchMock, TEAMS)).toHaveLength(listReads);
});

// ---- Round 5: a 401 or 403 reaches the rule the moment it arrives ----

// One of the three member screen requests stalls. The 403 of another closes the screens at once.
test("a stalled member screen request does not delay the 403 of another", async () => {
  window.history.replaceState(null, "", `/admin/teams/${DATA.id}`);
  const stalled = deferred();
  const recheck = deferred();
  stubApi({
    "GET /api/v1/me": meAnswers(() => json(ADMIN), () => recheck.promise),
    [`GET /api/v1/teams/${DATA.id}`]: () => stalled.promise,
    [`GET /api/v1/teams/${DATA.id}/memberships?limit=200`]: () => json(page([GRACE])),
    [USERS]: () => json({ type: "forbidden" }, 403),
  });
  render(<App />);
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  expectAdminClosed();
});

// An outdated list answer (a newer reload already answered) still reports its 403.
test("an outdated list answer with 403 still closes the screens", async () => {
  window.history.replaceState(null, "", "/admin/users");
  const outdated = deferred();
  let holdMe = false;
  const held = deferred();
  let listCall = 0;
  stubApi({
    "GET /api/v1/me": () => (holdMe ? held.promise : json(ADMIN)),
    [USERS]: () => {
      listCall += 1;
      return listCall === 2 ? outdated.promise : json(page([SELF, GRACE]));
    },
  });
  render(<App />);
  await screen.findByRole("heading", { name: "Users" });
  // Reload 2 stays open. Reload 3 answers, so reload 2 is outdated for the data.
  await act(async () => window.dispatchEvent(new Event("focus")));
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(listCall).toBe(3));
  expect(screen.getByRole("heading", { name: "Users" })).toBeTruthy();
  holdMe = true;
  await act(async () => outdated.resolve(json({ type: "forbidden" }, 403)));
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  expectAdminClosed();
});

// While the screens are closed, the request gate sends no admin request, from any caller.
test("the request gate refuses every admin request while the screens are closed", async () => {
  const { fetchMock } = await openUsersWithForbiddenList(
    meAnswers(() => json(ADMIN), () => deferred().promise),
  );
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  const before = adminRequests(fetchMock).length;
  expect(await listUsers("user")).toEqual({ kind: "forbidden" });
  expect(await getTeam(DATA.id, "user")).toEqual({ kind: "forbidden" });
  expect(await retireTeam(DATA.id, "csrf-abc")).toEqual({ kind: "forbidden" });
  expect(adminRequests(fetchMock)).toHaveLength(before);
});
