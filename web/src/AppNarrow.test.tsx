// Packet 064, round 3 (NT-03, KX-09): on a narrow screen the inbox link with its unread count
// stays in the top bar, outside the closed Menu, as on main. One inbox link exists, never two.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import {
  PROJECT_ID,
  UNREAD_COUNT,
  board,
  callsTo,
  card,
  deferred,
  json,
  pressEnter,
  stubApi,
  stubViewport,
} from "./testSupport";

const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const LIST = "GET /api/v1/projects?limit=200";
const PROJECTS = { items: [], total: 0, next_cursor: null };

beforeEach(() => {
  window.history.replaceState(null, "", "/projects");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// Round 7: the main links sit in a neutral wrapper, with no landmark role and no name, as on main.
function mainLinks(): HTMLElement {
  return document.querySelector(".main-links") as HTMLElement;
}

function signedIn(extra: Record<string, () => Response> = {}) {
  return stubApi({
    ...extra,
    "GET /api/v1/me": () => json(ME),
    [LIST]: () => json(PROJECTS),
    [`GET /api/v1/projects/${PROJECT_ID}/board?done=recent`]: () => json(board([card(1, "todo")])),
    [UNREAD_COUNT]: () => json({ unread: 3 }),
  });
}

test("on a narrow screen the inbox link with its count shows while the Menu is closed", async () => {
  stubViewport(true);
  signedIn();
  render(<App />);
  const link = await screen.findByRole("link", { name: "Inbox (3 unread)" });
  const menu = screen.getByRole("button", { name: "Menu" });
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  // Visible: not inside the closed Menu panel or any other hidden element.
  expect(link.closest("[hidden]")).toBeNull();
  expect(link.closest("#app-menu")).toBeNull();
  // Reachable by Tab: a link with an href and no negative tabindex, and it takes the focus.
  expect(link.getAttribute("href")).toBe("/inbox");
  expect(link.getAttribute("tabindex")).toBeNull();
  link.focus();
  expect(document.activeElement).toBe(link);
  // One inbox link in the whole document.
  expect(document.querySelectorAll('a[href="/inbox"]')).toHaveLength(1);
  // The main navigation stays in the closed Menu.
  expect(mainLinks().closest("[hidden]")).not.toBeNull();
});

test("on a wide screen the inbox link stays in the main navigation", async () => {
  stubViewport(false);
  signedIn();
  render(<App />);
  await screen.findByRole("link", { name: "Projects" });
  const nav = mainLinks();
  expect(await within(nav).findByRole("link", { name: "Inbox (3 unread)" })).toBeTruthy();
  expect(document.querySelectorAll('a[href="/inbox"]')).toHaveLength(1);
});

test("a resize from wide to narrow keeps one inbox link, outside the Menu", async () => {
  const viewport = stubViewport(false);
  signedIn();
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  viewport.resize(true);
  const link = await screen.findByRole("link", { name: "Inbox (3 unread)" });
  expect(link.closest("#app-menu")).toBeNull();
  expect(document.querySelectorAll('a[href="/inbox"]')).toHaveLength(1);
});

// AC16, round 4: a resize across the breakpoint (for example 200% zoom) mounts the inbox link
// again. When the old link had the focus, the new link gets it, both ways.
test("a resize across the breakpoint keeps the focus on the inbox link", async () => {
  const viewport = stubViewport(false);
  signedIn();
  render(<App />);
  (await screen.findByRole("link", { name: "Inbox (3 unread)" })).focus();
  viewport.resize(true);
  const narrowLink = await screen.findByRole("link", { name: /^Inbox/ });
  expect(narrowLink.closest("#app-menu")).toBeNull();
  expect(document.activeElement).toBe(narrowLink);
  viewport.resize(false);
  const wideLink = await screen.findByRole("link", { name: /^Inbox/ });
  expect(wideLink.closest("#app-menu")).not.toBeNull();
  expect(document.activeElement).toBe(wideLink);
});

// AC16, round 4 adversarial: focus elsewhere stays where it is after a resize.
test("a resize does not move a focus that is not on the inbox link", async () => {
  const viewport = stubViewport(false);
  signedIn();
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  const projects = screen.getByRole("link", { name: "Projects" });
  projects.focus();
  viewport.resize(true);
  await screen.findByRole("link", { name: /^Inbox/ });
  expect(document.activeElement).not.toBe(screen.getByRole("link", { name: /^Inbox/ }));
});


// AC6, round 4 (packet 037): a search submitted from the open narrow Menu closes the Menu. The
// Search results heading takes the focus once, as on main. The Menu button never gets it.
test("a search from the open narrow Menu focuses the results heading, not the Menu button", async () => {
  stubViewport(true);
  signedIn({
    "GET /api/v1/search?q=relaunch&limit=50": () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  const menu = await screen.findByRole("button", { name: "Menu" });
  let menuFocus = 0;
  menu.addEventListener("focus", () => {
    menuFocus += 1;
  });
  fireEvent.click(menu);
  const box = screen.getByRole("searchbox", { name: "Search projects and tasks" });
  fireEvent.change(box, { target: { value: "relaunch" } });
  pressEnter(screen.getByRole("button", { name: "Search" }));
  const heading = await screen.findByRole("heading", { name: "Search results" });
  await waitFor(() => expect(document.activeElement).toBe(heading));
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(menuFocus).toBe(0);
});

// ---- Round 5: the focus invariant of the narrow Menu (spec 064, AC6) ----
// No change of route, layout or Menu state hides the element that has the focus. If the Menu
// closes while it holds the focus, the focus goes to the Menu button, except for a search
// submission, where the Search results heading takes it.

async function openNarrowMenu() {
  const menu = await screen.findByRole("button", { name: "Menu" });
  fireEvent.click(menu);
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  return menu;
}

function searchBox(): HTMLInputElement {
  return screen.getByRole("searchbox", { name: "Search projects and tasks" }) as HTMLInputElement;
}

// (a) Back or Forward (popstate) with the focus in the search box of the open Menu.
test("Back with the focus in the Menu search box closes the Menu and focuses the Menu button", async () => {
  stubViewport(true);
  signedIn();
  render(<App />);
  const menu = await openNarrowMenu();
  searchBox().focus();
  act(() => {
    window.history.pushState(null, "", "/search");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await screen.findByRole("heading", { name: "Search results" });
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(menu);
});

// (c) A second search while the search screen shows: the route does not change, so no new visit
// starts. The Menu still closes, and the results heading takes the focus.
test("a second search from the open Menu on the search screen closes it and focuses the heading", async () => {
  stubViewport(true);
  signedIn({
    "GET /api/v1/search?q=relaunch&limit=50": () => json({ items: [], total: 0, next_cursor: null }),
    "GET /api/v1/search?q=intranet&limit=50": () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  let menu = await openNarrowMenu();
  fireEvent.change(searchBox(), { target: { value: "relaunch" } });
  pressEnter(screen.getByRole("button", { name: "Search" }));
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Search results" })));
  const path = window.location.pathname;
  menu = await openNarrowMenu();
  let menuFocus = 0;
  menu.addEventListener("focus", () => {
    menuFocus += 1;
  });
  fireEvent.change(searchBox(), { target: { value: "intranet" } });
  pressEnter(screen.getByRole("button", { name: "Search" }));
  await screen.findByText("Results for: intranet");
  expect(window.location.pathname).toBe(path);
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  await waitFor(() => expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Search results" })));
  expect(menuFocus).toBe(0);
});

// Round 5 adversarial: an empty search from the Menu is no search submission for the focus rule.
// The search screen shows its prompt and focuses nothing, so the Menu button takes the focus.
test("an empty search from the open Menu focuses the Menu button", async () => {
  stubViewport(true);
  signedIn();
  render(<App />);
  const menu = await openNarrowMenu();
  pressEnter(screen.getByRole("button", { name: "Search" }));
  await screen.findByRole("heading", { name: "Search results" });
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(menu);
});

// Finding 3: a resize into the narrow layout with the focus in the user bar opens the Menu, so
// the focused control stays visible and focused. A resize back keeps it.
test.each([
  ["the Projects link", () => screen.getByRole("link", { name: "Projects" })],
  ["the search box", () => searchBox()],
])("a resize to narrow with the focus on %s opens the Menu and keeps the focus", async (_, control) => {
  const viewport = stubViewport(false);
  signedIn();
  render(<App />);
  await screen.findByRole("link", { name: "Projects" });
  const focused = control();
  focused.focus();
  viewport.resize(true);
  const menu = screen.getByRole("button", { name: "Menu" });
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  expect(focused.closest("[hidden]")).toBeNull();
  expect(document.activeElement).toBe(focused);
  viewport.resize(false);
  expect(focused.closest("[hidden]")).toBeNull();
  expect(document.activeElement).toBe(focused);
});

// Round 5 adversarial: a resize to narrow with the focus on the page leaves the Menu closed.
test("a resize to narrow with the focus on the page keeps the Menu closed", async () => {
  const viewport = stubViewport(false);
  signedIn();
  render(<App />);
  await screen.findByRole("link", { name: "Projects" });
  const refresh = await screen.findByRole("button", { name: "Refresh" });
  refresh.focus();
  viewport.resize(true);
  expect(screen.getByRole("button", { name: "Menu" }).getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(refresh);
});

// Finding 4: Escape outside the Menu panel and the Menu button does nothing to the focus.
test("Escape on the narrow inbox link keeps the focus there", async () => {
  stubViewport(true);
  signedIn();
  render(<App />);
  const menu = await openNarrowMenu();
  const inbox = await screen.findByRole("link", { name: "Inbox (3 unread)" });
  inbox.focus();
  fireEvent.keyDown(inbox, { key: "Escape" });
  expect(document.activeElement).toBe(inbox);
  expect(menu.getAttribute("aria-expanded")).toBe("true");
});

// Focus table: the Menu button opens and closes the Menu and keeps the focus.
test("the Menu button keeps the focus when it opens and closes the Menu", async () => {
  stubViewport(true);
  signedIn();
  render(<App />);
  const menu = await screen.findByRole("button", { name: "Menu" });
  menu.focus();
  pressEnter(menu);
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  expect(document.activeElement).toBe(menu);
  pressEnter(menu);
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(menu);
});

// Focus table: a failed sign-out keeps the Menu open and the focus on Sign out.
test("a failed sign-out from the open Menu keeps the Menu open and the focus on Sign out", async () => {
  stubViewport(true);
  signedIn({ "POST /auth/logout": () => json({}, 500) });
  render(<App />);
  const menu = await openNarrowMenu();
  const signOut = screen.getByRole("button", { name: "Sign out" });
  signOut.focus();
  pressEnter(signOut);
  await screen.findByText("Sign-out failed. Try again.");
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  expect(document.activeElement).toBe(signOut);
});

// ---- Round 6, finding 1 (AC16): a resize starts no count request and keeps the count ----

test("a resize across the breakpoint sends no count request and keeps the count", async () => {
  const viewport = stubViewport(false);
  const mock = signedIn();
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  const before = callsTo(mock, UNREAD_COUNT).length;
  viewport.resize(true);
  expect(screen.getByRole("link", { name: "Inbox (3 unread)" }).closest("#app-menu")).toBeNull();
  viewport.resize(false);
  expect(screen.getByRole("link", { name: "Inbox (3 unread)" }).closest("#app-menu")).not.toBeNull();
  await act(async () => undefined);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before);
});

// The tests control document.visibilityState, which jsdom keeps at "visible".
let visibility: DocumentVisibilityState = "visible";
Object.defineProperty(document, "visibilityState", { configurable: true, get: () => visibility });
afterEach(() => {
  visibility = "visible";
});

function setVisibility(state: DocumentVisibilityState) {
  visibility = state;
  act(() => {
    document.dispatchEvent(new Event("visibilitychange"));
  });
}

test("a resize while a resumed tab waits for /me sends no count request", async () => {
  const viewport = stubViewport(false);
  const resumeMe = deferred();
  let meCalls = 0;
  const mock = stubApi({
    "GET /api/v1/me": () => (++meCalls === 1 ? json(ME) : (resumeMe.promise as Promise<Response>)),
    [LIST]: () => json(PROJECTS),
    [UNREAD_COUNT]: () => json({ unread: 3 }),
  });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  setVisibility("hidden");
  setVisibility("visible");
  await waitFor(() => expect(meCalls).toBe(2));
  const before = callsTo(mock, UNREAD_COUNT).length;
  viewport.resize(true);
  viewport.resize(false);
  await act(async () => undefined);
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(before);
  await act(async () => {
    resumeMe.resolve(json(ME));
  });
  expect(await screen.findByRole("link", { name: "Inbox (3 unread)" })).toBeTruthy();
});

// ---- Round 6, finding 2: the Menu button has the focus while the layout widens ----
test.each([["open"], ["closed"]])(
  "a resize to wide with the focus on the Menu button (Menu %s) focuses the first navigation link",
  async (state) => {
    const viewport = stubViewport(true);
    signedIn();
    render(<App />);
    const menu = state === "open" ? await openNarrowMenu() : await screen.findByRole("button", { name: "Menu" });
    menu.focus();
    viewport.resize(false);
    expect(screen.queryByRole("button", { name: "Menu" })).toBeNull();
    const first = mainLinks().querySelector("a") as HTMLElement;
    expect(first.closest("[hidden]")).toBeNull();
    expect(document.activeElement).toBe(first);
  },
);

// ---- Round 6, finding 3: a blank search from the open Menu on the search screen ----
test("a blank search from the open Menu on the search screen focuses the Menu button", async () => {
  window.history.replaceState(null, "", "/search");
  stubViewport(true);
  signedIn();
  render(<App />);
  await screen.findByRole("heading", { name: "Search results" });
  const menu = await openNarrowMenu();
  searchBox().focus();
  pressEnter(screen.getByRole("button", { name: "Search" }));
  expect(window.location.pathname).toBe("/search");
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  await waitFor(() => expect(document.activeElement).toBe(menu));
});

// ---- Round 6, finding 5: Back to the search screen with a remembered term ----
// The Search screen focuses its heading on arrival, as on main. The focus stays visible.
test("Back to the search screen with a remembered term focuses the results heading", async () => {
  stubViewport(true);
  signedIn({
    "GET /api/v1/search?q=relaunch&limit=50": () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  await openNarrowMenu();
  fireEvent.change(searchBox(), { target: { value: "relaunch" } });
  pressEnter(screen.getByRole("button", { name: "Search" }));
  await screen.findByText("Results for: relaunch");
  await openNarrowMenu();
  pressEnter(screen.getByRole("link", { name: "Projects" }));
  await screen.findByRole("heading", { name: "Projects" });
  const menu = await openNarrowMenu();
  screen.getByRole("link", { name: "Projects" }).focus();
  act(() => {
    window.history.pushState(null, "", "/search");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  const heading = await screen.findByRole("heading", { name: "Search results" });
  await screen.findByText("Results for: relaunch");
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  await waitFor(() => expect(document.activeElement).toBe(heading));
});

// ---- Round 7, finding 4: the landmarks of the signed-in shell are the landmarks of main ----
test("the signed-in shell has the landmarks of main and no navigation landmark", async () => {
  stubViewport(false);
  signedIn();
  render(<App />);
  await screen.findByRole("heading", { name: "Projects" });
  expect(screen.queryAllByRole("navigation")).toEqual([]);
  expect(screen.queryAllByRole("banner")).toEqual([]);
  expect(screen.queryAllByRole("complementary")).toEqual([]);
  expect(screen.queryAllByRole("contentinfo")).toEqual([]);
  expect(screen.getAllByRole("main")).toHaveLength(1);
  expect(screen.getAllByRole("search")).toHaveLength(1);
  expect(screen.getAllByRole("region").map((region) => region.getAttribute("aria-labelledby"))).toEqual([
    "projects-heading",
  ]);
  const links = mainLinks();
  expect(links.getAttribute("role")).toBeNull();
  expect(links.getAttribute("aria-label")).toBeNull();
  expect(links.tagName).toBe("DIV");
});

// ---- Round 7, finding 3: a click on Menu that does not focus the button (Safari) ----
// Safari does not focus a native button on click. jsdom does not either, so this test starts with
// the focus in the Menu search box and clicks Menu. The panel closes and the button takes the
// focus. A real Safari run is not part of this check.
test("a click on Menu with the focus in the Menu search box focuses the Menu button", async () => {
  stubViewport(true);
  signedIn();
  render(<App />);
  const menu = await openNarrowMenu();
  searchBox().focus();
  fireEvent.click(menu);
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(menu);
});

// ---- Round 7, finding 1 (AC16, AC-29): the count belongs to one session and role ----
test("after an account switch the old unread count never renders for the next user", async () => {
  stubViewport(false);
  const resumeMe = deferred();
  const neverAnswers = deferred();
  let meCalls = 0;
  let countCalls = 0;
  stubApi({
    "GET /api/v1/me": () => (++meCalls === 1 ? json(ME) : (resumeMe.promise as Promise<Response>)),
    [LIST]: () => json(PROJECTS),
    [UNREAD_COUNT]: () => (++countCalls === 1 ? json({ unread: 3 }) : (neverAnswers.promise as Promise<Response>)),
  });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  setVisibility("hidden");
  setVisibility("visible");
  await waitFor(() => expect(meCalls).toBe(2));
  await act(async () => {
    resumeMe.resolve(json({ ...ME, id: "0190-other", name: "Bea Byte", email: "bea@example.invalid" }));
  });
  await screen.findByText("Bea Byte");
  expect(countCalls).toBe(2);
  expect(screen.queryByText(/3 unread/)).toBeNull();
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
});

test("a sign-out drops the unread count", async () => {
  stubViewport(false);
  signedIn({ "POST /auth/logout": () => new Response(null, { status: 204 }) });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  pressEnter(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(screen.queryByRole("link", { name: /Inbox/ })).toBeNull());
  expect(screen.queryByText(/3 unread/)).toBeNull();
});

// ---- Round 8, finding 1 (AC16): a role round trip never brings back the old count ----
test("a role change and back shows no stale count while the fresh count requests wait", async () => {
  stubViewport(false);
  const roleChange = deferred();
  const roleBack = deferred();
  let meCalls = 0;
  let countCalls = 0;
  stubApi({
    "GET /api/v1/me": () => {
      meCalls += 1;
      if (meCalls === 1) {
        return json(ME);
      }
      return (meCalls === 2 ? roleChange.promise : roleBack.promise) as Promise<Response>;
    },
    [LIST]: () => json(PROJECTS),
    [UNREAD_COUNT]: () => (++countCalls === 1 ? json({ unread: 3 }) : (deferred().promise as Promise<Response>)),
  });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  setVisibility("hidden");
  setVisibility("visible");
  await waitFor(() => expect(meCalls).toBe(2));
  await act(async () => {
    roleChange.resolve(json({ ...ME, role: "service_administrator" }));
  });
  await waitFor(() => expect(countCalls).toBe(2));
  expect(screen.queryByText(/3 unread/)).toBeNull();
  setVisibility("hidden");
  setVisibility("visible");
  await waitFor(() => expect(meCalls).toBe(3));
  await act(async () => {
    roleBack.resolve(json(ME));
  });
  await waitFor(() => expect(countCalls).toBe(3));
  expect(screen.queryByText(/3 unread/)).toBeNull();
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
});

// ---- Round 9 (AC16): a count generation. Each role or session change that /me confirms starts a
// new generation, a fresh count request, and no count of an earlier generation shows ----

function countStub(answers: (() => Promise<Response> | Response)[]) {
  let calls = 0;
  return {
    handler: () => answers[Math.min(calls++, answers.length - 1)](),
    calls: () => calls,
  };
}

test("two role changes in one update that end on the first role start a fresh count", async () => {
  stubViewport(false);
  const toAdmin = deferred();
  const backToContributor = deferred();
  const meAnswers = [() => json(ME), () => toAdmin.promise, () => backToContributor.promise];
  let meCalls = 0;
  const count = countStub([() => json({ unread: 3 }), () => deferred().promise as Promise<Response>]);
  stubApi({
    "GET /api/v1/me": () => meAnswers[Math.min(meCalls++, 2)]() as Promise<Response>,
    [LIST]: () => json(PROJECTS),
    [UNREAD_COUNT]: count.handler,
  });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  act(() => {
    window.dispatchEvent(new Event("focus"));
    window.dispatchEvent(new Event("focus"));
  });
  expect(meCalls).toBe(3);
  await act(async () => {
    toAdmin.resolve(json({ ...ME, role: "service_administrator" }));
    backToContributor.resolve(json(ME));
  });
  await waitFor(() => expect(count.calls()).toBe(2));
  expect(screen.queryByText(/3 unread/)).toBeNull();
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
});

test("a new session of the same user and role starts a fresh count", async () => {
  stubViewport(false);
  const newSession = deferred();
  let meCalls = 0;
  const count = countStub([() => json({ unread: 3 }), () => deferred().promise as Promise<Response>]);
  stubApi({
    "GET /api/v1/me": () => (++meCalls === 1 ? json(ME) : (newSession.promise as Promise<Response>)),
    [LIST]: () => json(PROJECTS),
    [UNREAD_COUNT]: count.handler,
  });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox (3 unread)" });
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await act(async () => {
    newSession.resolve(json({ ...ME, csrf_token: "csrf-new-session" }));
  });
  await waitFor(() => expect(count.calls()).toBe(2));
  expect(screen.queryByText(/3 unread/)).toBeNull();
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
});

test("a count answer of an earlier generation is ignored", async () => {
  stubViewport(false);
  const roleChange = deferred();
  const firstAnswer = deferred();
  const secondAnswer = deferred();
  let meCalls = 0;
  const count = countStub([
    () => firstAnswer.promise as Promise<Response>,
    () => secondAnswer.promise as Promise<Response>,
  ]);
  stubApi({
    "GET /api/v1/me": () => (++meCalls === 1 ? json(ME) : (roleChange.promise as Promise<Response>)),
    [LIST]: () => json(PROJECTS),
    [UNREAD_COUNT]: count.handler,
  });
  render(<App />);
  await screen.findByRole("link", { name: "Inbox" });
  await waitFor(() => expect(count.calls()).toBe(1));
  // The count request of the first generation is still open when /me confirms a role change.
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await act(async () => {
    roleChange.resolve(json({ ...ME, role: "service_administrator" }));
  });
  await waitFor(() => expect(count.calls()).toBe(2));
  await act(async () => {
    firstAnswer.resolve(json({ unread: 7 }));
  });
  expect(screen.queryByText(/7 unread/)).toBeNull();
  await act(async () => {
    secondAnswer.resolve(json({ unread: 2 }));
  });
  expect(await screen.findByRole("link", { name: "Inbox (2 unread)" })).toBeTruthy();
});
