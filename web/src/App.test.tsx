// Packet 002 AC9: the page renders. Packet 007 AC19: sign-in link, signed-in user, sign-out.
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";

const fetchMock = vi.fn<typeof fetch>();
const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};

function markerOf(call: number): string | undefined {
  const headers = (fetchMock.mock.calls[call][1]?.headers ?? {}) as Record<string, string>;
  return headers["X-PM-Interaction"];
}

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

test("renders the page heading", async () => {
  fetchMock.mockResolvedValue(new Response("{}", { status: 401 }));
  render(<App />);
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("pm-app");
  await screen.findByRole("link", { name: "Sign in" });
});

test("without a session, shows the sign-in link", async () => {
  fetchMock.mockResolvedValue(new Response("{}", { status: 401 }));
  render(<App />);
  const link = await screen.findByRole("link", { name: "Sign in" });
  expect(link.getAttribute("href")).toBe("/auth/login");
});

test("with a session, shows the name and the role. The page load is a user action", async () => {
  fetchMock.mockResolvedValue(new Response(JSON.stringify(ME), { status: 200 }));
  render(<App />);
  await screen.findByText("Ada Lovelace");
  expect(screen.getByRole("main").textContent).toContain("(Contributor)");
  expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/me");
  expect(markerOf(0)).toBe("user");
});

test("a refresh on window focus is background traffic without the marker", async () => {
  fetchMock.mockImplementation(async () => new Response(JSON.stringify(ME), { status: 200 }));
  render(<App />);
  await screen.findByText("Ada Lovelace");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
  expect(markerOf(1)).toBeUndefined();
});

test("sign-out posts the CSRF token, removes the user and goes to the signed-out page", async () => {
  fetchMock.mockImplementation(async (input) =>
    input === "/auth/logout"
      ? new Response(null, { status: 204 })
      : new Response(JSON.stringify(ME), { status: 200 }),
  );
  window.sessionStorage.setItem("draft", "text");
  const navigate = vi.fn<(url: string) => void>();
  render(<App navigate={navigate} />);
  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/auth/signed-out"));
  const logout = fetchMock.mock.calls.find((call) => call[0] === "/auth/logout");
  expect(logout?.[1]?.headers).toEqual({ "X-PM-Interaction": "user", "X-PM-CSRF-Token": "csrf-abc" });
  expect(window.sessionStorage.length).toBe(0);
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

test.each([403, 500])(
  "a failed sign-out (status %i) keeps the user on screen and shows an error",
  async (status) => {
    fetchMock.mockImplementation(async (input) =>
      input === "/auth/logout"
        ? new Response(null, { status })
        : new Response(JSON.stringify(ME), { status: 200 }),
    );
    const navigate = vi.fn<(url: string) => void>();
    render(<App navigate={navigate} />);
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Sign-out failed. Try again.");
    expect(screen.getByText("Ada Lovelace")).toBeTruthy();
    expect(navigate).not.toHaveBeenCalled();
  },
);

test("a network error during sign-out shows the error", async () => {
  fetchMock.mockImplementation(async (input) => {
    if (input === "/auth/logout") {
      throw new TypeError("Failed to fetch");
    }
    return new Response(JSON.stringify(ME), { status: 200 });
  });
  const navigate = vi.fn<(url: string) => void>();
  render(<App navigate={navigate} />);
  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
  await screen.findByRole("alert");
  expect(screen.getByText("Ada Lovelace")).toBeTruthy();
  expect(navigate).not.toHaveBeenCalled();
});
