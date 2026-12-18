// Packet 064, round 3 (NT-03, KX-09): on a narrow screen the inbox link with its unread count
// stays in the top bar, outside the closed Menu, as on main. One inbox link exists, never two.
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { PROJECT_ID, UNREAD_COUNT, board, card, json, stubApi, stubViewport } from "./testSupport";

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

function signedIn() {
  return stubApi({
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
