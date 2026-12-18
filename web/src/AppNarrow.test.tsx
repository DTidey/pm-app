// Packet 064, round 3 (NT-03, KX-09): on a narrow screen the inbox link with its unread count
// stays in the top bar, outside the closed Menu, as on main. One inbox link exists, never two.
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { PROJECT_ID, UNREAD_COUNT, board, card, json, pressEnter, stubApi, stubViewport } from "./testSupport";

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
  expect(screen.queryByRole("navigation", { name: "Main" })).toBeNull();
});

test("on a wide screen the inbox link stays in the main navigation", async () => {
  stubViewport(false);
  signedIn();
  render(<App />);
  const nav = await screen.findByRole("navigation", { name: "Main" });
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
