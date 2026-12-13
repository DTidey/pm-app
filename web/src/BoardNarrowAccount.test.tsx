// Packet 047 round 2, finding 1 (AT-108, AC-29, DEC-29.5): the stored column choice of one account
// never reaches another account in the same tab, also after a full page load. A full navigation
// starts a new App with no previous account, so the account-switch purge does not run.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { PROJECT_ID, board, card, json, settle, stubApi, stubViewport } from "./testSupport";

const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const STORED = `pm.board-column.${PROJECT_ID}`;
const ACCOUNT_A = {
  id: "0190e000-0000-7000-8000-00000000000a",
  name: "Ada Account",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-a",
};
const ACCOUNT_B = { ...ACCOUNT_A, id: "0190e000-0000-7000-8000-00000000000b", name: "Bea Account" };

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  window.sessionStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

function selector(): HTMLSelectElement {
  return screen.getByRole("combobox", { name: "Column" });
}

// A full page load as `me`: a new App on the board address.
async function pageLoad(me: typeof ACCOUNT_A) {
  stubViewport(true);
  stubApi({
    "GET /api/v1/me": () => json(me),
    [BOARD]: () => json(board([card(1, "todo"), card(2, "blocked")])),
  });
  const view = render(<App />);
  await screen.findByRole("combobox", { name: "Column" });
  return view;
}

test("a cold start as account B does not get the stored choice of account A", async () => {
  const first = await pageLoad(ACCOUNT_A);
  fireEvent.change(selector(), { target: { value: "blocked" } });
  expect(await screen.findByText("T-2")).toBeTruthy();
  expect(window.sessionStorage.getItem(STORED)).not.toBeNull();
  first.unmount();
  vi.unstubAllGlobals();

  // Account B signs in at the identity provider and the browser loads the board again.
  await pageLoad(ACCOUNT_B);
  await waitFor(() => expect(selector().value).toBe("todo"));
  expect(screen.queryByText("T-2")).toBeNull();
  expect(window.sessionStorage.getItem(STORED)).toBeNull();
});

test("the same account keeps its choice after a full page load", async () => {
  const first = await pageLoad(ACCOUNT_A);
  fireEvent.change(selector(), { target: { value: "blocked" } });
  first.unmount();
  vi.unstubAllGlobals();
  await pageLoad(ACCOUNT_A);
  await waitFor(() => expect(selector().value).toBe("blocked"));
});

// Adversarial: a stored value of the round 1 format (a bare column key, no owner) is dropped.
test("a stored choice without an owner gives To Do and is removed", async () => {
  window.sessionStorage.setItem(STORED, "blocked");
  await pageLoad(ACCOUNT_B);
  expect(selector().value).toBe("todo");
  expect(window.sessionStorage.getItem(STORED)).toBeNull();
});

// Adversarial: the stored entry holds the account ID and the column key only.
test("the stored choice holds the account ID and the column key only", async () => {
  await pageLoad(ACCOUNT_A);
  fireEvent.change(selector(), { target: { value: "done" } });
  const stored: unknown = JSON.parse(window.sessionStorage.getItem(STORED) ?? "null");
  expect(stored).toEqual({ account: ACCOUNT_A.id, column: "done" });
  expect(Object.keys(window.sessionStorage)).toEqual([STORED]);
});

// ---- Review round 3, item 1 (AT-108, DEC-29.5) ----

const LIST = "GET /api/v1/projects?limit=200";
const PROJECT_2 = "0190a000-0000-7000-8000-000000000002";
const STORED_2 = `pm.board-column.${PROJECT_2}`;
const ownedBy = (account: string, column: string) => JSON.stringify({ account, column });

// A cold start on the project list, not on a board.
async function listLoad(me: typeof ACCOUNT_A | null) {
  window.history.replaceState(null, "", "/projects");
  stubApi({
    "GET /api/v1/me": () => (me === null ? json({ type: "unauthenticated" }, 401) : json(me)),
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
}

test("a cold start as account B on the project list removes every choice of account A", async () => {
  window.sessionStorage.setItem(STORED, ownedBy(ACCOUNT_A.id, "blocked"));
  window.sessionStorage.setItem(STORED_2, ownedBy(ACCOUNT_A.id, "done"));
  await listLoad(ACCOUNT_B);
  await screen.findByText(/Bea Account/);
  expect(window.sessionStorage.getItem(STORED)).toBeNull();
  expect(window.sessionStorage.getItem(STORED_2)).toBeNull();
});

test("a cold start as account B keeps the choices of B and drops the others", async () => {
  window.sessionStorage.setItem(STORED, ownedBy(ACCOUNT_B.id, "blocked"));
  window.sessionStorage.setItem(STORED_2, "done");
  window.sessionStorage.setItem("unrelated", "kept");
  await listLoad(ACCOUNT_B);
  await screen.findByText(/Bea Account/);
  await waitFor(() => expect(window.sessionStorage.getItem(STORED_2)).toBeNull());
  expect(window.sessionStorage.getItem(STORED)).toBe(ownedBy(ACCOUNT_B.id, "blocked"));
  expect(window.sessionStorage.getItem("unrelated")).toBe("kept");
});

test("a cold start with no session removes every column choice", async () => {
  window.sessionStorage.setItem(STORED, ownedBy(ACCOUNT_A.id, "blocked"));
  await listLoad(null);
  await screen.findByRole("link", { name: /sign in/i });
  expect(window.sessionStorage.getItem(STORED)).toBeNull();
});

// ---- Review round 4, B1 (AC3) ----

// A failed /me check proves no account change, so the saved choice stays.
test("a 503 on the page-load /me check keeps the saved column choice", async () => {
  window.sessionStorage.setItem(STORED, ownedBy(ACCOUNT_A.id, "blocked"));
  window.history.replaceState(null, "", "/projects");
  stubApi({ "GET /api/v1/me": () => json({ status: 503 }, 503) });
  render(<App />);
  await screen.findByRole("link", { name: /sign in/i });
  await settle();
  expect(window.sessionStorage.getItem(STORED)).toBe(ownedBy(ACCOUNT_A.id, "blocked"));
});

test("a confirmed account change in the session removes the saved column choice", async () => {
  window.sessionStorage.setItem(STORED, ownedBy(ACCOUNT_A.id, "blocked"));
  window.history.replaceState(null, "", "/projects");
  let reads = 0;
  stubApi({
    "GET /api/v1/me": () => json(++reads === 1 ? ACCOUNT_A : ACCOUNT_B),
    [LIST]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  await screen.findByText(/Ada Account/);
  expect(window.sessionStorage.getItem(STORED)).toBe(ownedBy(ACCOUNT_A.id, "blocked"));
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByText(/Bea Account/);
  expect(window.sessionStorage.getItem(STORED)).toBeNull();
});
