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

const ME = "GET /api/v1/me";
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

// Packet 040: the app code has no timers, so one macrotask runs every pending promise chain that
// needs no I/O. React work queued meanwhile renders before act() returns.
function settle() {
  return act(async () => new Promise((resolve) => setTimeout(resolve, 0)));
}

// Packet 040: a body read goes through the Fetch body stream, which can take several macrotasks
// under load. `read` settles when the App has the body.
function watchBody(response: Response) {
  const original = response.json.bind(response);
  let done = () => undefined as void;
  const read = new Promise<void>((resolve) => (done = resolve));
  response.json = () => original().finally(done);
  return { response, read };
}

function adminRequests(fetchMock: FetchMock): string[] {
  return fetchMock.mock.calls
    .map(([input, init]) => `${init?.method ?? "GET"} ${String(input)}`)
    .filter((key) => /\/api\/v1\/(users|teams)/.test(key));
}

// Nothing of the admin screens is usable: no link, no admin heading, no form, no button.
// Packet 040, round 3: "Team" is the member screen while it loads or after a refused read,
// "Team <name>" its loaded title. The admin nav, Reactivate and the retire panel count too.
function expectAdminClosed() {
  expect(screen.queryByRole("link", { name: "Administration" })).toBeNull();
  expect(screen.queryByRole("navigation", { name: "Administration" })).toBeNull();
  for (const name of ["Users", "Teams", "Team", /^Team /, /^Retire team /, "Add member"]) {
    expect(screen.queryByRole("heading", { name })).toBeNull();
    expect(screen.queryByRole("region", { name })).toBeNull();
  }
  expect(screen.queryByRole("form")).toBeNull();
  expect(screen.queryByRole("combobox")).toBeNull();
  expect(
    screen.queryByRole("button", { name: /Save|Suspend|Reactivate|Retire|Edit|Create team|Remove|Add member/ }),
  ).toBeNull();
}

// Hand fix, David, PM-46 A: the helpers catch a single leftover admin control.
test("expectAdminClosed() fails on a single leftover Add member control", () => {
  const { unmount } = render(<button type="button">Add member</button>);
  expect(() => expectAdminClosed()).toThrow();
  unmount();
  const heading = render(<h3>Add member</h3>);
  expect(() => expectAdminClosed()).toThrow();
  heading.unmount();
});

// PM-47 A: a region with no heading inside, so only the region check can catch it.
test("expectAdminClosed() fails on a single leftover admin region", () => {
  const { unmount } = render(<section aria-label="Teams" />);
  expect(() => expectAdminClosed()).toThrow();
  unmount();
});

test("an explicitly hidden Sign out button is still found in the DOM", () => {
  const { unmount } = render(
    <button type="button" hidden>
      Sign out
    </button>,
  );
  expect(signOutInDom()).not.toBeNull();
  unmount();
});

// The Sign out button in the DOM, also when it is hidden. A hidden button has no accessible
// name, so a role query with `hidden: true` does not find it by name.
function signOutInDom(): HTMLElement | null {
  return screen.queryByText("Sign out", { selector: "button" });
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
  // Packet 040: the heading renders before the screen's first-load effect sends the list read.
  expect(await screen.findByText("Grace Hopper")).toBeTruthy();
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
  const fetchMock = stubApi({
    [ME]: meAnswers(() => json(ADMIN), () => early.promise, () => recheck.promise),
    [TEAMS]: () => (teamsForbidden ? json({ type: "forbidden" }, 403) : json(page([TEAM]))),
  });
  render(<App />);
  // Packet 040: wait for the first list load, so the focus reload is the only list read left.
  await screen.findByRole("button", { name: "Edit Data" });
  teamsForbidden = true;
  // The focus sends /me (early) and reloads the team list, which answers 403.
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  // Packet 040: the loss has sent the re-check, so the early /me is now outdated.
  await waitFor(() => expect(callsTo(fetchMock, ME)).toHaveLength(3));
  teamsForbidden = false;
  // Packet 040: the App must have the body of the early answer before the checks below.
  const stale = watchBody(json(ADMIN));
  await act(async () => {
    early.resolve(stale.response);
    await stale.read;
  });
  await settle();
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
  // Packet 040: wait for the body read of the late save answer, then for its promise chains.
  const late = watchBody(json({ ...TEAM, name: "Data draft" }));
  await act(async () => {
    save.resolve(late.response);
    await late.read;
  });
  await settle();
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
  // Packet 040: reload 3 has its own row, so the test can see that reload 3 answered.
  const HEDY = adminUser(3, "Hedy Lamarr");
  stubApi({
    "GET /api/v1/me": () => (holdMe ? held.promise : json(ADMIN)),
    [USERS]: () => {
      listCall += 1;
      if (listCall === 2) {
        return outdated.promise;
      }
      return json(page(listCall === 3 ? [SELF, GRACE, HEDY] : [SELF, GRACE]));
    },
  });
  render(<App />);
  // Packet 040: wait for load 1 to answer, so the two focus events send reloads 2 and 3.
  await screen.findByText("Grace Hopper");
  // Reload 2 stays open. Reload 3 answers, so reload 2 is outdated for the data.
  await act(async () => window.dispatchEvent(new Event("focus")));
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect(await screen.findByText("Hedy Lamarr")).toBeTruthy();
  expect(listCall).toBe(3);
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

// ---- Round 6: only the /me started after the latest loss can reopen the screens ----

// Two losses in a row. The /me of the first loss answers "administrator" late, after the second
// loss. It is outdated, so the screens stay closed until the /me of the second loss answers.
test("a second loss cancels the pending /me of the first loss", async () => {
  window.history.replaceState(null, "", `/admin/teams/${DATA.id}`);
  const firstCheck = deferred();
  const secondCheck = deferred();
  const stalledUsers = deferred();
  let teamCalls = 0;
  let userCalls = 0;
  const fetchMock = stubApi({
    "GET /api/v1/me": meAnswers(
      () => json(ADMIN),
      () => firstCheck.promise,
      () => secondCheck.promise,
    ),
    // Loss 1: the team answers 403 at once. Loss 2: the user list answers 403 later. After the
    // reopen the server answers normally.
    [`GET /api/v1/teams/${DATA.id}`]: () =>
      ++teamCalls === 1 ? json({ type: "forbidden" }, 403) : json({ ...DATA, description: null, retired: false }),
    [`GET /api/v1/teams/${DATA.id}/memberships?limit=200`]: () => json(page([GRACE])),
    [USERS]: () => (++userCalls === 1 ? stalledUsers.promise : json(page([GRACE]))),
  });
  render(<App />);
  await waitFor(() => expect(screen.getByText("Checking your access.")).toBeTruthy());
  await act(async () => stalledUsers.resolve(json({ type: "forbidden" }, 403)));
  // Packet 040: loss 2 has started its own /me before the /me of loss 1 answers.
  await waitFor(() => expect(callsTo(fetchMock, ME)).toHaveLength(3));
  const late = watchBody(json(ADMIN));
  await act(async () => {
    firstCheck.resolve(late.response);
    await late.read;
  });
  await settle();
  expect(screen.getByText("Checking your access.")).toBeTruthy();
  expectAdminClosed();
  await act(async () => secondCheck.resolve(json(ADMIN)));
  expect(await screen.findByRole("link", { name: "Administration" })).toBeTruthy();
  expect(screen.queryByText("Checking your access.")).toBeNull();
});

// An account switch waits on clearBrowserState(). A loss happens meanwhile. The switch must not
// open the admin screens when the clearing ends: only the /me of the loss decides.
test("an account switch held behind clearBrowserState() does not reopen after a loss", async () => {
  window.history.replaceState(null, "", "/admin/users");
  const OTHER = { ...ADMIN, id: "0190-other", name: "Bea Admin" };
  const clearing = deferred();
  let firstClear = true;
  vi.stubGlobal("caches", {
    keys: () => {
      const answer = firstClear ? clearing.promise.then(() => []) : Promise.resolve([]);
      firstClear = false;
      return answer;
    },
    delete: () => Promise.resolve(true),
  });
  const recheck = deferred();
  const reload = deferred();
  let listCall = 0;
  const fetchMock = stubApi({
    // Page load: user A. Focus: user B (an account switch). After the loss: the re-check.
    [ME]: meAnswers(() => json(ADMIN), () => json(OTHER), () => recheck.promise),
    [USERS]: () => {
      listCall += 1;
      return listCall === 2 ? reload.promise : json(page([SELF, GRACE]));
    },
  });
  render(<App />);
  // Packet 040: wait for the first list load of user A. The Users heading renders before the
  // first-load effect runs. A switch before that effect closes the gate, so the effect sends no
  // read and the 403 below reaches the screen of user B instead.
  await screen.findByText("Grace Hopper");
  // The focus sends /me (user B) and reloads the list. The switch now waits on the clearing.
  await act(async () => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(listCall).toBe(2));
  // Packet 040: the switch has reached the clearing and its hide has rendered. The screen of
  // user A is gone, so the "Loading." is the one of the App. One waitFor, because the clearing
  // starts before React commits the hide.
  // Round 3: the user bar and the data of user A are gone from the DOM too, not only hidden.
  await waitFor(() => {
    expect(firstClear).toBe(false);
    expect(screen.queryByRole("heading", { name: "Users" })).toBeNull();
    expect(screen.queryByText(/Signed in as/)).toBeNull();
    expect(screen.queryByText("Ada Admin")).toBeNull();
    expect(signOutInDom()).toBeNull();
    expect(screen.queryByText("Grace Hopper")).toBeNull();
    expect(screen.getByText("Loading.")).toBeTruthy();
  });
  // The list reload of user A answers 403 during the clearing: a loss. It sends the re-check.
  await act(async () => reload.resolve(json({ type: "forbidden" }, 403)));
  await waitFor(() => expect(callsTo(fetchMock, ME)).toHaveLength(3));
  await act(async () => clearing.resolve(new Response()));
  // Packet 040: the rest of the clearing and the held switch need no I/O.
  await settle();
  expectAdminClosed();
  expect(screen.queryByText(/Bea Admin/)).toBeNull();
  // The re-check of the loss decides: user B, an administrator.
  await act(async () => recheck.resolve(json(OTHER)));
  expect(await screen.findByText(/Bea Admin/)).toBeTruthy();
  expect(await screen.findByRole("link", { name: "Administration" })).toBeTruthy();
});
