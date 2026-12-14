// Packet 051 (DEC-48) AC9 and AC10: every API read carries the token of the last applied /me
// answer, and a `401 session_changed` closes the screens and reads /me again. An account change
// then runs the existing purge (AT-108, DEC-29.5). No new cross-tab logic.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test } from "vitest";

import { setSessionToken } from "./api";
import { App } from "./App";
import {
  CONTRIBUTOR,
  type Handler,
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  settle,
  stubApi,
} from "./testSupport";

const ME = CONTRIBUTOR; // csrf_token "csrf-abc"
const ME_B = { ...ME, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const ME_PATH = "GET /api/v1/me";
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const PROJECT = `GET /api/v1/projects/${PROJECT_ID}`;
const A_BOARD = () => json(board([{ ...card(1, "todo"), title: "A secret" }]));
const B_BOARD = () => json(board([{ ...card(2, "todo"), title: "B card" }]));
const SESSION_CHANGED = () =>
  json({ type: "session_changed", title: "The session changed. Read /api/v1/me again.", status: 401 }, 401);
const UNAUTHENTICATED = () => json({ type: "unauthenticated", title: "Sign-in required.", status: 401 }, 401);

function sequence(...answers: Handler[]): Handler {
  let index = 0;
  return (init) => answers[Math.min(index++, answers.length - 1)](init);
}

function tokenOf(call: Parameters<typeof fetch>): string | undefined {
  return headersOf(call)["X-PM-CSRF-Token"];
}

function onBoard(me: Handler, boardAnswers: Handler) {
  return stubApi({
    [ME_PATH]: me,
    [BOARD]: boardAnswers,
    [PROJECT]: () => json({ id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" }),
  });
}

async function refreshBoard() {
  fireEvent.click(await screen.findByRole("button", { name: "Refresh" }));
}

beforeEach(() => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

// AC9: before the first /me answer the tab holds no token, so only /me goes out. The reads after
// it carry the token of that answer. /me itself carries none.
test("before the first /me answer only /me goes out, then reads carry its token", async () => {
  setSessionToken(null);
  const held = deferred();
  const mock = onBoard(() => held.promise, A_BOARD);
  render(<App />);
  await settle();
  expect(mock.mock.calls.map(([input]) => String(input))).toEqual(["/api/v1/me"]);
  await act(async () => held.resolve(json({ ...ME, csrf_token: "csrf-first" })));
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(tokenOf(callsTo(mock, BOARD)[0])).toBe("csrf-first");
  expect(tokenOf(callsTo(mock, ME_PATH)[0])).toBeUndefined();
});

// AC10: another user behind the cookie. The board of A closes, /me is read again as background
// traffic, the purge runs, and the board of B loads with the token of B.
test("session_changed on a board read reads /me again and opens the screens of the new user", async () => {
  window.sessionStorage.setItem("draft", "A draft");
  const mock = onBoard(sequence(() => json(ME), () => json(ME_B)), sequence(A_BOARD, SESSION_CHANGED, B_BOARD));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByText("B card")).toBeTruthy();
  expect(screen.getByText("Bea Byte")).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(window.sessionStorage.length).toBe(0);
  const reads = callsTo(mock, BOARD).map(tokenOf);
  expect(reads).toEqual(["csrf-abc", "csrf-abc", "csrf-b"]);
  const meReads = callsTo(mock, ME_PATH);
  expect(meReads).toHaveLength(2);
  expect(headersOf(meReads[1])).toEqual({});
});

// AC10: the same user with a new session. The screens open again with the new token.
test("session_changed with the same user opens the board again with the new token", async () => {
  const fresh = { ...ME, csrf_token: "csrf-new" };
  const mock = onBoard(sequence(() => json(ME), () => json(fresh)), sequence(A_BOARD, SESSION_CHANGED, A_BOARD));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(3));
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(screen.getByText("Ada Lovelace")).toBeTruthy();
  expect(callsTo(mock, BOARD).map(tokenOf)).toEqual(["csrf-abc", "csrf-abc", "csrf-new"]);
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
});

// AC10: no session behind the cookie any more. The second /me answers 401: the sign-in link.
test("session_changed followed by a 401 from /me shows the sign-in link", async () => {
  const mock = onBoard(sequence(() => json(ME), UNAUTHENTICATED), sequence(A_BOARD, SESSION_CHANGED));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(callsTo(mock, ME_PATH)).toHaveLength(2);
});

// AC10 adversarial: the second /me read fails on the network. The app fails closed: the sign-in
// link, never the old board or an endless loading state.
test("session_changed followed by a failed /me read shows the sign-in link", async () => {
  const failed: Handler = () => Promise.reject(new TypeError("network"));
  onBoard(sequence(() => json(ME), failed), sequence(A_BOARD, SESSION_CHANGED));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// AC10: a plain 401 keeps its packet 013 behaviour: the sign-in link, without a new /me read.
test("a plain 401 shows the sign-in link without a new /me read", async () => {
  const mock = onBoard(() => json(ME), sequence(A_BOARD, UNAUTHENTICATED));
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  await settle();
  expect(callsTo(mock, ME_PATH)).toHaveLength(1);
});

// AC10 adversarial: after session_changed, a later plain 401 does not start a second /me read.
// The App took the signal once.
test("the session_changed signal applies once", async () => {
  const mock = onBoard(
    sequence(() => json(ME), () => json(ME)),
    sequence(A_BOARD, SESSION_CHANGED, A_BOARD, UNAUTHENTICATED),
  );
  render(<App />);
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(3));
  expect(await screen.findByText("A secret")).toBeTruthy();
  await refreshBoard();
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  await settle();
  expect(callsTo(mock, ME_PATH)).toHaveLength(2);
});
