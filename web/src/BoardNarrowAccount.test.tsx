// Packet 047 round 2, finding 1 (AT-108, AC-29, DEC-29.5): the stored column choice of one account
// never reaches another account in the same tab, also after a full page load. A full navigation
// starts a new App with no previous account, so the account-switch purge does not run.
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { PROJECT_ID, board, card, json, stubApi, stubViewport } from "./testSupport";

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
