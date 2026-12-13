// Packet 029 AC9 and AC13 (AT-108 live parts, AC-29 rule 7, DEC-29.5): the live channel of the
// app. One connection for each signed-in tab. A 4001 close hides the content before the next
// paint, drops the queued reloads and reads /me. The /me path purges or switches the account.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import {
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

const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const ME_B = { ...ME, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const TOPIC = `project-board:${PROJECT_ID}`;
const MARKER = "X-PM-Interaction";

let server: FakeServer;

beforeEach(() => {
  server = new FakeServer();
  const sockets = server;
  class BrowserSocket extends FakeSocket {
    constructor(url: string, protocol: string) {
      super(url, protocol);
      sockets.sockets.push(this);
    }
  }
  vi.stubGlobal("WebSocket", BrowserSocket);
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

// Answers in order. The last answer repeats.
function sequence(...answers: (() => Response | Promise<Response>)[]) {
  let index = 0;
  return () => answers[Math.min(index++, answers.length - 1)]();
}

async function liveBoardOf(name: string) {
  await screen.findByText(name);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.accept();
  await screen.findByText("Live");
}

test("a signed-in tab opens one live connection with the CSRF token of its session", async () => {
  stubApi({ "GET /api/v1/me": () => json(ME), [BOARD]: () => json(board([card(1, "todo")])) });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  expect(server.sockets).toHaveLength(1);
  expect(server.last.url).toBe(`ws://${window.location.host}/api/v1/live`);
  expect(server.last.sent[0]).toEqual({ type: "hello", csrf_token: "csrf-abc" });
  expect(server.last.sent[1]).toMatchObject({ type: "subscribe", topic: TOPIC });
});

test("no session, no live connection", async () => {
  stubApi({ "GET /api/v1/me": () => new Response("{}", { status: 401 }) });
  render(<App />);
  await screen.findByRole("link", { name: "Sign in" });
  await settle();
  expect(server.sockets).toHaveLength(0);
});

// AT-108 (live part): a sign-out in another tab ends the session. The tab hides at once, with no
// focus, and the /me 401 purges it
test("a 4001 close hides the content at once, reads /me without the marker and purges on a 401", async () => {
  const me = deferred();
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => me.promise),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await liveBoardOf("Ada Lovelace");
  window.localStorage.setItem("seed", "A");
  window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", window.location.pathname);
  server.last.serverClose(4001);
  // Round 2 (finding 1): in the same task as the close event, every signed-in screen is gone
  const main = screen.getByRole("main");
  expect(within(main).getByText("Loading.")).toBeTruthy();
  expect(within(main).queryByText("Ada Lovelace")).toBeNull();
  expect(within(main).queryByText("T-1")).toBeNull();
  expect(main.querySelector(".user-bar")).toBeNull();
  const reads = callsTo(mock, "GET /api/v1/me");
  expect(reads).toHaveLength(2);
  expect(headersOf(reads[1])[MARKER]).toBeUndefined();
  me.resolve(new Response("{}", { status: 401 }));
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByText("T-1")).toBeNull();
  expect(window.localStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
  // No reconnect after the session end, and no board read after it
  await settle();
  expect(server.sockets).toHaveLength(1);
  expect(callsTo(mock, BOARD)).toHaveLength(2);
});

// AT-108 (live part): a sign-in of B in another tab ends the session of A. The tab shows only B,
// with no focus, and B gets a new connection with the CSRF token of B
test("a 4001 close after a sign-in of B shows only B and opens a new connection for B", async () => {
  const mock = stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(
      () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
      () => json(board([{ ...card(1, "todo"), title: "A secret" }])),
      () => json(board([card(2, "todo")])),
    ),
  });
  render(<App />);
  await screen.findByText("Ada Lovelace");
  await screen.findByText("A secret");
  server.accept();
  await screen.findByText("Live");
  server.last.serverClose(4001);
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  await waitFor(() => expect(server.sockets).toHaveLength(2));
  server.last.open();
  expect(server.last.sent[0]).toEqual({ type: "hello", csrf_token: "csrf-b" });
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
});

// A refused handshake has one form: the client asks for a /me check. A valid session stays
test("a close before the open checks the session with /me, and a valid session stays signed in", async () => {
  const mock = stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.last.serverClose(1006);
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])[MARKER]).toBeUndefined();
  await settle();
  expect(screen.getByText("T-1")).toBeTruthy();
  expect(screen.getByText("Reconnecting.", { exact: false })).toBeTruthy();
});

test("a refused handshake of an ended session purges the tab through the /me 401", async () => {
  stubApi({
    "GET /api/v1/me": sequence(() => json(ME), () => new Response("{}", { status: 401 })),
    [BOARD]: () => json(board([card(1, "todo")])),
  });
  render(<App />);
  await screen.findByText("T-1");
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  server.last.serverClose(1006);
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("T-1")).toBeNull();
});

test("a sign-out in this tab closes the live connection", async () => {
  const navigate = vi.fn();
  stubApi({
    "GET /api/v1/me": () => json(ME),
    [BOARD]: () => json(board([card(1, "todo")])),
    "POST /auth/logout": () => new Response(null, { status: 204 }),
  });
  render(<App navigate={navigate} />);
  await liveBoardOf("Ada Lovelace");
  const socket = server.last;
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/auth/signed-out"));
  expect(socket.closedBy).toBe(1000);
  // A 4001 that arrives after the sign-out changes nothing
  act(() => socket.onclose?.(new CloseEvent("close", { code: 4001 })));
  await settle();
  expect(server.sockets).toHaveLength(1);
});
