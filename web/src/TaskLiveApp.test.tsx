// Packet 030 AC10 (RT-03 exceptions, AC-29 rule 7, DEC-48): the task page in the app. A 4001 close
// and a 401 of a live reload take the session-end path of packet 051. The page with its open
// editor unmounts at once, and no request of the page goes out after it.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { FakeServer, FakeSocket } from "./liveTestSupport";
import { PLATFORM, PROJECT_ID, deferred, json, settle } from "./testSupport";

const TASK_ID = "0190c000-0000-7000-8000-000000000031";
const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const TOPIC = `task:${TASK_ID}`;
const SECRET = {
  id: TASK_ID,
  display_id: "T-31",
  title: "Secret plan",
  description: "Secret notes",
  status: "todo",
  archived: false,
  project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
  team: PLATFORM,
  assignees: [],
  detail_revision: 1,
  workflow_revision: 1,
  scope_revision: 1,
  change_revision: 1,
  updated_by: { id: ME.id, name: ME.name },
};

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
  window.history.replaceState(null, "", `/tasks/${TASK_ID}`);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
  window.sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

// Every request of the tab, by path. `/me` answers ME first, then `me`. The task route answers
// `taskAnswer` from the third read on (the first load and the load after `subscribed` are ok).
function stubTab(me: Promise<Response>, taskAnswer: () => Response) {
  const calls: string[] = [];
  let meReads = 0;
  let taskReads = 0;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      calls.push(url);
      if (url === "/api/v1/me") {
        meReads += 1;
        return meReads === 1 ? json(ME) : me;
      }
      if (url === `/api/v1/tasks/${TASK_ID}`) {
        taskReads += 1;
        return taskReads <= 2 ? json(SECRET) : taskAnswer();
      }
      if (url.startsWith(`/api/v1/tasks/${TASK_ID}/activity`)) {
        return json({ items: [], total: 0, next_cursor: null });
      }
      if (url.startsWith(`/api/v1/tasks/${TASK_ID}/assignee-candidates`)) {
        return json({ items: [], total: 0, next_cursor: null });
      }
      if (url === `/api/v1/tasks/${TASK_ID}/project-link-options`) {
        return json({ team: PLATFORM, detach: false, destinations: [], total: 0 });
      }
      if (url.startsWith("/api/v1/teams")) {
        return json({ items: [{ ...PLATFORM, retired: false }], total: 1, next_cursor: null });
      }
      if (url === "/api/v1/me/notifications/unread-count") {
        return json({ unread: 0 });
      }
      return new Response("{}", { status: 500 });
    }),
  );
  return calls;
}

// The task page is open with a draft in the editor, and the server confirmed the subscription
async function liveEditor() {
  render(<App />);
  await screen.findByRole("heading", { level: 2, name: "Secret plan (T-31)" });
  await waitFor(() => expect(server.sockets).toHaveLength(1));
  const socket = server.accept();
  // Under load, the page can subscribe after the open. `accept()` then confirms nothing
  const sent = () => socket.sent.some((m) => m.type === "subscribe" && m.topic === TOPIC);
  if (!sent()) {
    await waitFor(() => expect(sent()).toBe(true));
    socket.frame({ type: "subscribed", sub: socket.subOf(TOPIC) });
  }
  fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
  const form = screen.getByRole("form", { name: "Edit task" });
  fireEvent.change(within(form).getByLabelText("Title"), { target: { value: "Secret draft" } });
  return socket;
}

function leaks(): string[] {
  const text = document.body.textContent ?? "";
  const values = [...document.querySelectorAll("input, textarea")].map((el) => (el as HTMLInputElement).value);
  return ["Secret plan", "Secret notes", "Secret draft"].filter((s) => text.includes(s) || values.includes(s));
}

// AC10 (AT-108 live part, AC-29 rule 7): a 4001 close unmounts the task page with its editor
// right after the purge (packet 073), before /me answers. No request of the page goes out before
// /me answers
test("a 4001 close removes the task page and its draft after the purge, and only /me goes out", async () => {
  const me = deferred();
  const calls = stubTab(me.promise, () => json(SECRET));
  const socket = await liveEditor();
  const from = calls.length;
  socket.serverClose(4001);
  await act(async () => undefined);
  expect(leaks()).toEqual([]);
  expect(within(screen.getByRole("main")).getByText("Loading.")).toBeTruthy();
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await settle();
  expect(calls.slice(from).every((url) => url === "/api/v1/me")).toBe(true);
  me.resolve(new Response("{}", { status: 401 }));
  await screen.findByRole("link", { name: "Sign in" });
  expect(leaks()).toEqual([]);
});

// AC10 (DEC-48, packet 051): a live reload that answers 401 ends the session. The page and its
// draft go, and the tab reads /me
test("a live reload that answers 401 ends the session and removes the task page and its draft", async () => {
  const me = deferred();
  const calls = stubTab(me.promise, () => json({ type: "session_changed", status: 401 }, 401));
  const socket = await liveEditor();
  socket.frame({ type: "task.changed", sub: socket.subOf(TOPIC), task_id: TASK_ID, change: "detail" });
  await waitFor(() => expect(calls.filter((url) => url === "/api/v1/me")).toHaveLength(2));
  expect(leaks()).toEqual([]);
  me.resolve(new Response("{}", { status: 401 }));
  await screen.findByRole("link", { name: "Sign in" });
  expect(leaks()).toEqual([]);
});

// Packet 073 round 2 (AC1, AC8, e2e "the screen 401 before the /me 401"): a screen 401 starts
// the purge, and the Cache Storage step is held. After the purge, the task page gets its 401
// answer. The hide commits first, so the page never renders that answer: its back link never
// turns into "All projects" from the purged history state.
test("after a held purge of a screen 401, the task page never renders its signed-out answer", async () => {
  window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", `/tasks/${TASK_ID}`);
  const held = deferred();
  // The first purge waits for the test. A later purge answers in a later task, as a browser does.
  let keyReads = 0;
  vi.stubGlobal("caches", {
    keys: () =>
      ++keyReads === 1
        ? held.promise.then(() => ["seed"])
        : new Promise<string[]>((resolve) => setTimeout(() => resolve([]), 20)),
    delete: async () => true,
  });
  const me = deferred();
  stubTab(me.promise, () => json({ type: "unauthenticated" }, 401));
  const socket = await liveEditor();
  socket.frame({ type: "task.changed", sub: socket.subOf(TOPIC), task_id: TASK_ID, change: "detail" });
  // The 401 started the purge: the history state is gone, and the Cache Storage step waits.
  await waitFor(() => expect(window.history.state).toBeNull());
  const seen: string[] = [];
  const observer = new MutationObserver(() => seen.push(document.body.textContent ?? ""));
  observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true });
  await act(async () => undefined);
  expect(seen, "no render while the purge waits").toEqual([]);
  await act(async () => held.resolve(new Response(null)));
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  observer.disconnect();
  expect(seen.filter((text) => text.includes("All projects"))).toEqual([]);
  expect(leaks()).toEqual([]);
});
