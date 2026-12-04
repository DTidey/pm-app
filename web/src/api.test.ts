// Packet 007-identity-sessions, AC19: the interaction marker rule and sign-out.
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { apiFetch, clearBrowserState, fetchMe, signOut } from "./api";

const fetchMock = vi.fn<typeof fetch>();

function headersOf(call: number): Record<string, string> {
  const init = fetchMock.mock.calls[call][1];
  return (init?.headers ?? {}) as Record<string, string>;
}

beforeEach(() => {
  fetchMock.mockResolvedValue(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
  fetchMock.mockReset();
  window.localStorage.clear();
  window.sessionStorage.clear();
});

test("a user action sends X-PM-Interaction: user", async () => {
  await apiFetch("/api/v1/me", { interaction: "user" });
  expect(headersOf(0)).toEqual({ "X-PM-Interaction": "user" });
  expect(fetchMock.mock.calls[0][1]?.credentials).toBe("same-origin");
});

test("a background request never sends the marker", async () => {
  await apiFetch("/api/v1/me", { interaction: "background" });
  expect(headersOf(0)).toEqual({});
  fetchMock.mockResolvedValueOnce(new Response("{}", { status: 401 }));
  await fetchMe("background");
  expect(headersOf(1)).toEqual({});
});

test("fetchMe returns null on 401 and the user on 200", async () => {
  fetchMock.mockResolvedValueOnce(new Response("{}", { status: 401 }));
  expect(await fetchMe("user")).toBeNull();
  const me = { id: "1", name: "Ada", email: null, role: "contributor", csrf_token: "c" };
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(me), { status: 200 }));
  expect(await fetchMe("user")).toEqual(me);
});

test("clearBrowserState empties storage and the history state", async () => {
  window.localStorage.setItem("cached", "board data");
  window.sessionStorage.setItem("draft", "text");
  window.history.replaceState({ taskId: "T-1" }, "", "/tasks/1");
  await clearBrowserState();
  expect(window.localStorage.length).toBe(0);
  expect(window.sessionStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
  expect(window.location.pathname).toBe("/");
});

test("sign-out posts the CSRF token, clears state, then shows the signed-out page", async () => {
  const order: string[] = [];
  fetchMock.mockImplementation(async () => {
    order.push("logout");
    return new Response(null, { status: 204 });
  });
  window.localStorage.setItem("cached", "board data");
  await signOut("csrf-123", {
    clearMemory: () => order.push("memory"),
    navigate: (url) => {
      order.push(`navigate ${url}`);
      expect(window.localStorage.length).toBe(0);
    },
  });
  expect(fetchMock.mock.calls[0][0]).toBe("/auth/logout");
  expect(fetchMock.mock.calls[0][1]?.method).toBe("POST");
  expect(headersOf(0)).toEqual({ "X-PM-Interaction": "user", "X-PM-CSRF-Token": "csrf-123" });
  expect(order).toEqual(["logout", "memory", "navigate /auth/signed-out"]);
});
