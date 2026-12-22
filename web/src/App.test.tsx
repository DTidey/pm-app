// Packet 002 AC9: the page renders. Packet 007 AC19: sign-in link, signed-in user, sign-out.
// Packet 013 AC1, AC13: the screen of the address, Back, and 401 from a screen.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { App } from "./App";
import { UNREAD_COUNT_PATH } from "./notificationsApi";
import {
  ADMIN,
  type FetchMock,
  type Handler,
  READ_TOKEN,
  UNREAD_COUNT,
  PLATFORM,
  PROJECT_ID,
  board,
  callsTo,
  card,
  deferred,
  headersOf,
  json,
  settle,
  stubApi,
  taskFormRoutes,
  watchBody,
} from "./testSupport";

const fetchMock = vi.fn<typeof fetch>();
const ME = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
const LIST = "GET /api/v1/projects?limit=200";
const BOARD = `GET /api/v1/projects/${PROJECT_ID}/board?done=recent`;
const PROJECTS = {
  items: [
    {
      id: PROJECT_ID,
      display_id: "P-7",
      name: "Website relaunch",
      lifecycle_status: "active",
      task_counts: { todo: 1, in_progress: 0, blocked: 0, done: 0 },
    },
  ],
  total: 1,
  next_cursor: null,
};

// Packet 031: the request paths, without the unread count that the user bar of a Contributor or
// administrator reads on every page.
function screenRequests(mock: FetchMock): string[] {
  return mock.mock.calls.map(([input]) => String(input)).filter((path) => path !== UNREAD_COUNT_PATH);
}

function markerOf(call: number): string | undefined {
  const headers = (fetchMock.mock.calls[call][1]?.headers ?? {}) as Record<string, string>;
  return headers["X-PM-Interaction"];
}

// Packet 042: hand a held JSON answer to the App. Wait for its body read, then one macrotask, so
// a check that nothing changed runs after the App handled the answer.
async function answerJson(held: ReturnType<typeof deferred>, response: Response) {
  const late = watchBody(response);
  await act(async () => {
    held.resolve(late.response);
    await late.read;
  });
  await settle();
}

// Packet 042: an answer that the App reads without a body (a 401, a 500, a network error or a
// Cache Storage step) needs no I/O after it, so one macrotask is enough.
async function answerWithoutBody(step: () => void) {
  await act(async () => step());
  await settle();
}

// The signed-in user with a project list and one board.
function signedIn(extra: Record<string, Handler> = {}) {
  return stubApi({
    "GET /api/v1/me": () => json(ME),
    [LIST]: () => json(PROJECTS),
    [BOARD]: () => json(board([card(1, "todo")])),
    ...extra,
  });
}

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  // Packet 024: "/" is My tasks for a Contributor. These tests start on the project list.
  window.history.replaceState(null, "", "/projects");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
  window.history.replaceState(null, "", "/");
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
  const mock = signedIn();
  render(<App />);
  await screen.findByText("Ada Lovelace");
  expect(screen.getByRole("main").textContent).toContain("(Contributor)");
  expect(mock.mock.calls[0][0]).toBe("/api/v1/me");
  expect(headersOf(mock.mock.calls[0])["X-PM-Interaction"]).toBe("user");
});

test("a refresh on window focus is background traffic without the marker", async () => {
  const mock = signedIn();
  render(<App />);
  await screen.findByText("Website relaunch");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(2));
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])).toEqual({});
  expect(headersOf(callsTo(mock, LIST)[1])).toEqual(READ_TOKEN);
});

test("sign-out posts the CSRF token, removes the user and goes to the signed-out page", async () => {
  fetchMock.mockImplementation(async (input) =>
    input === "/auth/logout"
      ? new Response(null, { status: 204 })
      : input === "/api/v1/me"
        ? new Response(JSON.stringify(ME), { status: 200 })
        : new Response(JSON.stringify(PROJECTS), { status: 200 }),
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
  expect(markerOf(0)).toBe("user");
});

test.each([403, 500])(
  "a failed sign-out (status %i) keeps the user on screen and shows an error",
  async (status) => {
    signedIn({ "POST /auth/logout": () => new Response(null, { status }) });
    const navigate = vi.fn<(url: string) => void>();
    render(<App navigate={navigate} />);
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Sign-out failed. Try again.");
    expect(screen.getByText("Ada Lovelace")).toBeTruthy();
    expect(navigate).not.toHaveBeenCalled();
  },
);

test("a network error during sign-out shows the error", async () => {
  signedIn({
    "POST /auth/logout": () => {
      throw new TypeError("Failed to fetch");
    },
  });
  const navigate = vi.fn<(url: string) => void>();
  render(<App navigate={navigate} />);
  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
  await screen.findByRole("alert");
  expect(screen.getByText("Ada Lovelace")).toBeTruthy();
  expect(navigate).not.toHaveBeenCalled();
});

test("a page load on /projects/<id> opens the board as a user action", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const mock = signedIn();
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Website relaunch (P-7)" })).toBeTruthy();
  expect(callsTo(mock, LIST)).toHaveLength(0);
  expect(headersOf(callsTo(mock, BOARD)[0])).toEqual({ "X-PM-Interaction": "user", ...READ_TOKEN });
});

test("a link opens the board with pushState, and Back returns to the list", async () => {
  signedIn();
  render(<App />);
  fireEvent.click(await screen.findByRole("link", { name: "Website relaunch" }));
  expect(window.location.pathname).toBe(`/projects/${PROJECT_ID}`);
  await screen.findByRole("heading", { name: "Website relaunch (P-7)" });
  act(() => {
    window.history.back();
  });
  await waitFor(() => expect(window.location.pathname).toBe("/projects"));
  expect(await screen.findByRole("heading", { name: "Projects" })).toBeTruthy();
});

test.each(["/projects/not-a-uuid", "/nothing-here"])(
  "%s shows Page not found and reads no board",
  async (path) => {
    window.history.replaceState(null, "", path);
    const mock = signedIn();
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
    expect(screenRequests(mock)).toEqual(["/api/v1/me"]);
  },
);

test("401 from a screen shows the sign-in link", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  signedIn({ [BOARD]: () => json({ type: "unauthenticated" }, 401) });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(window.localStorage.length + window.sessionStorage.length).toBe(0);
});

// Round 2: a late answer of an unmounted screen cannot change the newer screen.
test("a project create that answers after navigation changes nothing on the newer list", async () => {
  const pending = deferred();
  const mock = signedIn({ "POST /api/v1/projects": () => pending.promise });
  render(<App />);
  // Packet 042: the "Create project" button shows before the list loads. Wait for a row.
  await screen.findByRole("link", { name: "Website relaunch" });
  fireEvent.click(screen.getByRole("button", { name: "Create project" }));
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Launch" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  fireEvent.click(screen.getByRole("link", { name: "Website relaunch" }));
  await screen.findByRole("heading", { name: "Website relaunch (P-7)" });
  act(() => {
    window.history.back();
  });
  await screen.findByRole("heading", { name: "Projects" });
  // The newer list shows its row only after its own read answered: one read for each mount.
  await screen.findByRole("link", { name: "Website relaunch" });
  expect(callsTo(mock, LIST)).toHaveLength(2);
  fireEvent.click(screen.getByRole("button", { name: "Create project" }));
  fireEvent.change(screen.getByLabelText("Name"), { target: { value: "Second draft" } });
  await answerJson(pending, json({ ...PROJECTS.items[0], display_id: "P-9", name: "Launch" }, 201));
  expect((screen.getByLabelText("Name") as HTMLInputElement).value).toBe("Second draft");
  expect(screen.getByRole("status").textContent).toBe("");
  expect(callsTo(mock, LIST)).toHaveLength(2);
});

test("a move that answers after navigation changes nothing and reads no board", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const pending = deferred();
  const task = card(1, "todo");
  const mock = signedIn({ [`POST /api/v1/tasks/${task.id}/move`]: () => pending.promise });
  render(<App />);
  await screen.findByText("T-1");
  fireEvent.click(screen.getByRole("button", { name: "Blocked" }));
  fireEvent.click(screen.getByRole("link", { name: "All projects" }));
  await screen.findByRole("heading", { name: "Projects" });
  await screen.findByRole("link", { name: "Website relaunch" });
  await answerJson(pending, json({ ...task, status: "blocked", workflow_revision: 2 }));
  expect(screen.getByRole("status").textContent).toBe("");
  expect(screen.queryByRole("alert")).toBeNull();
  expect(callsTo(mock, BOARD)).toHaveLength(1);
});

// Round 3: once a 401 shows the sign-in link, no older /me answer may sign the user in again.
test("a focus /me that answers after a screen 401 does not undo the sign-out", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const lateMe = deferred();
  const meAnswers = [() => json(ME), () => lateMe.promise];
  const boardAnswers = [() => json(board([card(1, "todo")])), () => json({}, 401)];
  let me = 0;
  let boards = 0;
  const mock = signedIn({
    "GET /api/v1/me": () => meAnswers[Math.min(me++, 1)](),
    [BOARD]: () => boardAnswers[Math.min(boards++, 1)](),
  });
  render(<App />);
  await screen.findByText("T-1");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByRole("link", { name: "Sign in" });
  await answerJson(lateMe, json(ME));
  expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(callsTo(mock, BOARD)).toHaveLength(2);
});

test("the initial /me that answers after a screen 401 does not undo the sign-out", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const initialMe = deferred();
  const meAnswers = [() => initialMe.promise, () => json(ME)];
  let me = 0;
  const mock = signedIn({
    "GET /api/v1/me": () => meAnswers[Math.min(me++, 1)](),
    [BOARD]: () => json({}, 401),
  });
  render(<App />);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByRole("link", { name: "Sign in" });
  expect(callsTo(mock, BOARD)).toHaveLength(1);
  await answerJson(initialMe, json(ME));
  expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(callsTo(mock, BOARD)).toHaveLength(1);
});

// Generalising check: a /me that answers after a successful sign-out shows no user again.
test("a focus /me that answers after sign-out does not show the user again", async () => {
  const lateMe = deferred();
  const meAnswers = [() => json(ME), () => lateMe.promise];
  let me = 0;
  signedIn({
    "GET /api/v1/me": () => meAnswers[Math.min(me++, 1)](),
    "POST /auth/logout": () => new Response(null, { status: 204 }),
  });
  const navigate = vi.fn<(url: string) => void>();
  render(<App navigate={navigate} />);
  await screen.findByText("Website relaunch");
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
  await waitFor(() => expect(navigate).toHaveBeenCalledWith("/auth/signed-out"));
  await answerJson(lateMe, json(ME));
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// Generalising check: an older OK /me never replaces a newer 401 /me answer.
test("an older /me OK after a newer /me 401 keeps the user signed out", async () => {
  const initialMe = deferred();
  const meAnswers = [() => initialMe.promise, () => json({ type: "unauthenticated" }, 401)];
  let me = 0;
  signedIn({ "GET /api/v1/me": () => meAnswers[Math.min(me++, 1)]() });
  render(<App />);
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
  await screen.findByRole("link", { name: "Sign in" });
  await answerJson(initialMe, json(ME));
  expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// Round 4 (DEC-29.5, AC-29): an account switch in another tab. Nothing of user A remains.
const ME_B = { ...ME, id: "0190-user-b", name: "Bea Byte", csrf_token: "csrf-b" };
const TEAMS = "GET /api/v1/teams?limit=200";
const TEAM_PAGE = () =>
  json({ items: [{ id: "0190b000-0000-7000-8000-000000000001", name: "Platform", retired: false, description: null }], total: 1, next_cursor: null });
const A_BOARD = () => json(board([{ ...card(1, "todo"), title: "A secret" }]));

function sequence(...answers: Handler[]): Handler {
  let index = 0;
  return (init) => answers[Math.min(index++, answers.length - 1)](init);
}

async function openDraftOnBoard() {
  await screen.findByText("A secret");
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByRole("option", { name: "Platform" });
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "A draft" } });
}

function focus() {
  act(() => {
    window.dispatchEvent(new Event("focus"));
  });
}

test("a focus check that returns another user drops every draft and all data of the old user", async () => {
  window.history.replaceState({ taskId: "T-1" }, "", `/projects/${PROJECT_ID}`);
  const lateA = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(A_BOARD, () => lateA.promise, () => json(board([card(2, "todo")]))),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
    "POST /api/v1/tasks": () => json({ display_id: "T-3" }, 201),
  });
  render(<App />);
  await openDraftOnBoard();
  window.sessionStorage.setItem("draft", "A draft");
  focus();
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await screen.findByText("T-2");
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
  expect(window.sessionStorage.length).toBe(0);
  expect(window.history.state).toBeNull();
  expect(window.location.pathname).toBe(`/projects/${PROJECT_ID}`);
  // A late board answer from before the switch does not bring the data of A back.
  await answerJson(lateA, A_BOARD() as Response);
  expect(screen.queryByText("A secret")).toBeNull();
  // User B writes with the CSRF token of B.
  fireEvent.click(screen.getByRole("button", { name: "Create task" }));
  await screen.findByRole("option", { name: "Platform" });
  fireEvent.change(screen.getByLabelText("Title"), { target: { value: "B task" } });
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  await screen.findByText("Task T-3 created.");
  expect(headersOf(callsTo(mock, "POST /api/v1/tasks")[0])["X-PM-CSRF-Token"]).toBe("csrf-b");
});

// Packet 079 (KX-07 usable position, AC-29 rule 7): the position store is session-bound. Back to
// board restores the loaded pages of user A. After an account switch, a history entry with the
// key of A restores nothing for user B: the store of A is gone with the screen of A.
test("KX-07 usable position: Back restores the loaded pages, and an account switch drops them", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const todo = Array.from({ length: 120 }, (_, index) => card(index + 1, "todo"));
  const columns = `GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent`;
  const page = (from: number, to: number, next: string | null) =>
    json({ status: "todo", items: todo.slice(from, to), total: 120, next_cursor: next, done_window: null });
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: () => json(board(todo.slice(0, 50), { todo: 120 }, { todo: "c-50" })),
    [`${columns}&cursor=c-50`]: () => page(50, 100, "c-100"),
    [`${columns}&limit=100`]: () => page(0, 100, "c-100"),
    [`GET /api/v1/tasks/${todo[0].id}`]: () => json({ type: "not_found" }, 404),
    [`GET /api/v1/tasks/${todo[0].id}/activity?limit=50`]: () => json({ type: "not_found" }, 404),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Load more in To Do" }));
  await screen.findByText("T-100");
  fireEvent.click(screen.getByRole("link", { name: "Task 1" }));
  await screen.findByText("This task was not found.");
  const key = (window.history.state as { position: string }).position;
  act(() => {
    window.history.back();
  });
  await waitFor(() => expect(callsTo(mock, `${columns}&limit=100`)).toHaveLength(1));
  expect(await screen.findByText("T-100")).toBeTruthy();
  focus();
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  // B opens an entry that holds the key of A. The board of B opens with its first page.
  fireEvent.click(screen.getByRole("link", { name: "All projects" }));
  await screen.findByRole("heading", { name: "Projects" });
  act(() => {
    window.history.pushState({ projectId: PROJECT_ID, query: "", position: key }, "", `/projects/${PROJECT_ID}`);
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await screen.findByText("T-50");
  await settle();
  expect(callsTo(mock, `${columns}&limit=100`)).toHaveLength(1);
  expect(screen.queryByText("T-51")).toBeNull();
});

test("a focus check that returns the same user keeps the draft and the board", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  // Packet 017 review round 4: two cards, so a reorder and a Move to can follow the rotation.
  const [first, second] = [{ ...card(1, "todo"), title: "A secret" }, card(2, "todo")];
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json({ ...ME, csrf_token: "csrf-new" })),
    [BOARD]: () => json(board([first, second])),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
    [`POST /api/v1/tasks/${second.id}/reorder`]: () => json(second),
    [`GET /api/v1/projects/${PROJECT_ID}/board/columns/todo?done=recent&limit=50`]: () =>
      json({ status: "todo", items: [second, first], total: 2, next_cursor: null, done_window: null }),
    [`POST /api/v1/tasks/${first.id}/move`]: () => json({ ...first, status: "done" }),
  });
  render(<App />);
  await openDraftOnBoard();
  focus();
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  await waitFor(() => expect(callsTo(mock, BOARD)).toHaveLength(2));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
  expect(screen.getByText("A secret")).toBeTruthy();
  expect(screen.queryByText("Loading.")).toBeNull();
  // The form did not mount again. A new form reads the teams as a user action. The second read is
  // the focus refresh of the same form, without the marker.
  await waitFor(() => expect(callsTo(mock, TEAMS)).toHaveLength(2));
  expect(callsTo(mock, TEAMS).map((call) => headersOf(call)["X-PM-Interaction"])).toEqual([
    "user",
    undefined,
  ]);
  // Packet 017 review round 4: the board stays mounted. Its writes send the rotated token.
  const up = screen.getByRole("button", { name: "Move T-2 up" }) as HTMLButtonElement;
  await waitFor(() => expect(up.disabled).toBe(false));
  fireEvent.click(up);
  await screen.findByText("T-2 moved up.");
  const reorderCall = callsTo(mock, `POST /api/v1/tasks/${second.id}/reorder`)[0];
  expect(headersOf(reorderCall)["X-PM-CSRF-Token"]).toBe("csrf-new");
  const done = within(screen.getByRole("group", { name: "Move T-1 to" })).getByRole("button", {
    name: "Done",
  }) as HTMLButtonElement;
  await waitFor(() => expect(done.disabled).toBe(false));
  fireEvent.click(done);
  await screen.findByText("T-1 moved to Done.");
  const moveCall = callsTo(mock, `POST /api/v1/tasks/${first.id}/move`)[0];
  expect(headersOf(moveCall)["X-PM-CSRF-Token"]).toBe("csrf-new");
});

// Packet 017 review round 5: a Create waits in the board queue behind a Refresh. A focus check
// rotates the token meanwhile. The Create reads the token when it starts, so it sends csrf-new.
test("a create queued behind a Refresh sends the token rotated meanwhile", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const pendingRefresh = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json({ ...ME, csrf_token: "csrf-new" })),
    [BOARD]: sequence(A_BOARD, () => pendingRefresh.promise, A_BOARD),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
    "POST /api/v1/tasks": () => json({ display_id: "T-3" }, 201),
  });
  render(<App />);
  await openDraftOnBoard();
  fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
  fireEvent.click(screen.getByRole("button", { name: "Create" }));
  focus();
  await waitFor(() => expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2));
  expect(callsTo(mock, "POST /api/v1/tasks")).toHaveLength(0);
  await act(async () => {
    pendingRefresh.resolve(A_BOARD() as Response);
  });
  await screen.findByText("Task T-3 created.");
  const [create] = callsTo(mock, "POST /api/v1/tasks");
  expect(headersOf(create)["X-PM-CSRF-Token"]).toBe("csrf-new");
});

test("a focus check that returns signed out leaves nothing of the old user", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json({ type: "unauthenticated" }, 401)),
    [BOARD]: sequence(A_BOARD, () => json({}, 401)),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await openDraftOnBoard();
  window.localStorage.setItem("cached", "A data");
  focus();
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  await waitFor(() => expect(window.localStorage.length).toBe(0));
});

function pageshow(persisted: boolean) {
  const event = new Event("pageshow");
  Object.defineProperty(event, "persisted", { value: persisted });
  act(() => {
    window.dispatchEvent(event);
  });
}

// A tab restored from the back-forward cache shows nothing until the session is confirmed.
test("a restored page hides all content until /me answers, then shows the new user", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const restoredMe = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => restoredMe.promise),
    [BOARD]: sequence(A_BOARD, () => json(board([card(2, "todo")]))),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await openDraftOnBoard();
  pageshow(false);
  expect(screen.getByText("A secret")).toBeTruthy();
  pageshow(true);
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
  expect(headersOf(callsTo(mock, "GET /api/v1/me")[1])).toEqual({ "X-PM-Interaction": "user" });
  await act(async () => {
    restoredMe.resolve(json(ME_B));
  });
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
});

// Round 5. The tests control document.visibilityState, which jsdom keeps at "visible".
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

// Present in the page and not inside an element with the hidden attribute.
function shown(text: string): boolean {
  const element = screen.queryByText(text);
  return element !== null && element.closest("[hidden]") === null;
}

function markers(mock: ReturnType<typeof stubApi>, key: string) {
  return callsTo(mock, key).map((call) => headersOf(call)["X-PM-Interaction"]);
}

// Round 5, item 1: a 401 while the switch clears the browser state ends the switch.
// Packet 051 round 3 (DEC-48): changed. The 401 answers a request of the old session A, and the
// tab holds no current session during the switch. It says nothing about the session of B, which
// /me just confirmed. So the switch goes on: nothing of A shows, and B shows after the purge.
// Packet 057: each purge waits on its own Cache Storage step. The test proves that the 401 starts
// no second purge, and that the release of the switch purge alone shows B.
test("a 401 of the old session while the account switch clears the browser state changes nothing", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const purges: ((keys: string[]) => void)[] = [];
  const keys = () =>
    new Promise<string[]>((resolve) => {
      purges.push(resolve);
    });
  vi.stubGlobal("caches", { keys, delete: async () => true });
  const create = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(A_BOARD, () => json(board([card(2, "todo")]))),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
    "POST /api/v1/tasks": () => create.promise,
  });
  render(<App />);
  await openDraftOnBoard();
  // Packet 057 round 2: Create stays disabled until the project read ends. A click before that
  // sends no POST, so the test waits for it and proves that the create went out.
  const createButton = screen.getByRole("button", { name: "Create" }) as HTMLButtonElement;
  await waitFor(() => expect(createButton.disabled).toBe(false));
  fireEvent.click(createButton);
  expect(callsTo(mock, "POST /api/v1/tasks")).toHaveLength(1);
  focus();
  // The account-switch purge waits on its Cache Storage step. Packet 073 (AC-29 rule 7): the tab
  // renders nothing before the purge ends, so the view of A stays as it was and B does not show.
  await waitFor(() => expect(purges).toHaveLength(1));
  expect(shown("A secret")).toBe(true);
  expect(screen.queryByText("Bea Byte")).toBeNull();
  // Round 2: the App reads the body of every 401, so the checks run after that read.
  await answerJson(create, json({ type: "unauthenticated" }, 401));
  // The 401 of session A starts no purge and no /me read. Nothing shows in between.
  expect(purges).toHaveLength(1);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(screen.queryByText("Bea Byte")).toBeNull();
  await act(async () => {
    purges[0]([]);
  });
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  expect(await screen.findByText("T-2")).toBeTruthy();
  expect(purges).toHaveLength(1);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
});

// Round 5, item 2: a background switch mounts the new screen without the user marker.
test("after a background switch the first board read of the new user has no marker", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(A_BOARD, A_BOARD, () => json(board([card(2, "todo")]))),
  });
  render(<App />);
  await screen.findByText("A secret");
  focus();
  await screen.findByText("T-2");
  expect(markers(mock, BOARD)).toEqual(["user", undefined, undefined]);
  // A later navigation is a user action again.
  fireEvent.click(screen.getByRole("link", { name: "All projects" }));
  await screen.findByRole("heading", { name: "Projects" });
  expect(markers(mock, LIST)).toEqual(["user"]);
});

test("after a background switch the first project read of the new user has no marker", async () => {
  const mock = signedIn({ "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)) });
  render(<App />);
  await screen.findByText("Website relaunch");
  focus();
  await screen.findByText("Bea Byte");
  await waitFor(() => expect(callsTo(mock, LIST)).toHaveLength(3));
  expect(markers(mock, LIST)).toEqual(["user", undefined, undefined]);
  fireEvent.click(await screen.findByRole("link", { name: "Website relaunch" }));
  await screen.findByRole("heading", { name: "Website relaunch (P-7)" });
  expect(markers(mock, BOARD)).toEqual(["user"]);
});

test("a restored page mounts the screen of the new user as a user action", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(A_BOARD, () => json(board([card(2, "todo")]))),
  });
  render(<App />);
  await screen.findByText("A secret");
  pageshow(true);
  await screen.findByText("T-2");
  expect(markers(mock, BOARD)).toEqual(["user", "user"]);
});

// Packet 064, round 2: the links to the project list that are not hidden. The wordmark of the top
// bar is one of them once the session is confirmed.
function visibleProjectListLinks(): HTMLAnchorElement[] {
  return [...document.querySelectorAll<HTMLAnchorElement>('a[href="/projects"]')].filter(
    (link) => link.closest("[hidden]") === null,
  );
}

// Round 5, item 3: a resumed tab shows nothing until /me confirms the session.
async function resumeWith(meAnswer: Handler, extra: Record<string, Handler> = {}) {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const resumeMe = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => resumeMe.promise),
    [BOARD]: sequence(A_BOARD, () => json(board([card(2, "todo")]))),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
    ...extra,
  });
  render(<App />);
  // Packet 064, round 2: no wordmark link while the first /me read runs.
  expect(visibleProjectListLinks()).toEqual([]);
  await openDraftOnBoard();
  expect(screen.getByRole("link", { name: "pm-app" })).toBeTruthy();
  setVisibility("hidden");
  expect(shown("A secret")).toBe(true);
  setVisibility("visible");
  expect(shown("A secret")).toBe(false);
  expect(shown("Ada Lovelace")).toBe(false);
  expect(shown("Loading.")).toBe(true);
  expect(markers(mock, "GET /api/v1/me")).toEqual(["user", undefined]);
  // Packet 064, round 2 (DEC-29.5): no visible link to the project list, the wordmark included,
  // until /me confirms the session. A click cannot leave the page and its draft before that.
  expect(visibleProjectListLinks()).toEqual([]);
  expect(screen.queryByRole("link", { name: "pm-app" })).toBeNull();
  await act(async () => {
    resumeMe.resolve((await meAnswer(undefined)) as Response);
  });
  return mock;
}

test("a resumed tab hides the content until /me answers. The same user gets the draft back", async () => {
  const mock = await resumeWith(() => json(ME));
  await waitFor(() => expect(shown("A secret")).toBe(true));
  expect(shown("Ada Lovelace")).toBe(true);
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
  expect(shown("Loading.")).toBe(false);
  // Packet 064, round 2: the wordmark link to the project list comes back.
  expect(screen.getByRole("link", { name: "pm-app" }).getAttribute("href")).toBe("/projects");
  // No mount again: no new board or team read.
  expect(callsTo(mock, BOARD)).toHaveLength(1);
  expect(callsTo(mock, TEAMS)).toHaveLength(1);
});

test("a resumed tab that finds another user shows only the fresh screen of that user", async () => {
  const mock = await resumeWith(() => json(ME_B));
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(shown("Bea Byte")).toBe(true);
  expect(markers(mock, BOARD)).toEqual(["user", undefined]);
});

test("a resumed tab that finds no session shows the sign-in link and empty storage", async () => {
  window.localStorage.setItem("cached", "A data");
  await resumeWith(() => json({ type: "unauthenticated" }, 401));
  await screen.findByRole("link", { name: "Sign in" });
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
  await waitFor(() => expect(window.localStorage.length).toBe(0));
});

test("a focus that follows a hidden period also hides the content until /me answers", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const resumeMe = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => resumeMe.promise),
    [BOARD]: A_BOARD,
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  // Packet 064, round 2: no wordmark link while the first /me read runs.
  expect(visibleProjectListLinks()).toEqual([]);
  await openDraftOnBoard();
  expect(screen.getByRole("link", { name: "pm-app" })).toBeTruthy();
  setVisibility("hidden");
  visibility = "visible";
  focus();
  expect(shown("A secret")).toBe(false);
  await act(async () => {
    resumeMe.resolve(json(ME));
  });
  await waitFor(() => expect(shown("A secret")).toBe(true));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
});

test("a plain focus with no hidden period hides nothing while /me runs", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const focusMe = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => focusMe.promise),
    [BOARD]: A_BOARD,
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await openDraftOnBoard();
  focus();
  expect(shown("A secret")).toBe(true);
  expect(shown("Loading.")).toBe(false);
  await answerJson(focusMe, json(ME));
  expect(shown("A secret")).toBe(true);
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
});

// Generalising check: a screen 401 during a resume ends the session. The later /me answer of the
// resume cannot sign the old user in again.
test("a 401 during a resume wins over the later /me answer of that resume", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const resumeMe = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => resumeMe.promise),
    [BOARD]: sequence(A_BOARD, () => json({ type: "unauthenticated" }, 401)),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  // Packet 064, round 2: no wordmark link while the first /me read runs.
  expect(visibleProjectListLinks()).toEqual([]);
  await openDraftOnBoard();
  expect(screen.getByRole("link", { name: "pm-app" })).toBeTruthy();
  setVisibility("hidden");
  visibility = "visible";
  focus();
  await screen.findByRole("link", { name: "Sign in" });
  // Packet 057: exactly the first read and the resume refresh that got the 401, before and after
  // the stale /me answer. That answer mounts no board again.
  expect(callsTo(mock, BOARD)).toHaveLength(2);
  // Round 2: the resume /me is the held request that the next step answers.
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  await answerJson(resumeMe, json(ME));
  expect(callsTo(mock, BOARD)).toHaveLength(2);
  // Round 3: the stale answer sends no extra /me.
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(2);
  expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
});

// Generalising check: a page load whose /me fails with a network error shows only the sign-in link.
test("a page load whose /me fails shows the sign-in link", async () => {
  signedIn({
    "GET /api/v1/me": () => {
      throw new TypeError("Failed to fetch");
    },
  });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
});

// Generalising check: a resume whose /me fails confirms nothing, so the content stays hidden. The
// next check that confirms the same user shows it again.
test("a failed resume check keeps the content hidden until a later check confirms the user", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  signedIn({
    "GET /api/v1/me": sequence(
      () => json(ME),
      () => {
        throw new TypeError("Failed to fetch");
      },
      () => json(ME),
    ),
    [BOARD]: A_BOARD,
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  // Packet 064, round 2: no wordmark link while the first /me read runs.
  expect(visibleProjectListLinks()).toEqual([]);
  await openDraftOnBoard();
  expect(screen.getByRole("link", { name: "pm-app" })).toBeTruthy();
  setVisibility("hidden");
  setVisibility("visible");
  await settle();
  expect(shown("A secret")).toBe(false);
  focus();
  await waitFor(() => expect(shown("A secret")).toBe(true));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
});

// Round 6: a resume or a restore starts a new "nothing confirmed" state. A /me read sent before
// it can neither reveal the hidden content nor set the session.
function twoPendingReads(extra: Record<string, Handler> = {}) {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const older = deferred();
  const newer = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => older.promise, () => newer.promise),
    [BOARD]: sequence(A_BOARD, A_BOARD, () => json(board([card(2, "todo")]))),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
    ...extra,
  });
  return { older, newer, mock };
}

async function focusThenResume() {
  await openDraftOnBoard();
  focus();
  setVisibility("hidden");
  setVisibility("visible");
  expect(shown("A secret")).toBe(false);
}

test("an older /me answer of A after a resume keeps the content hidden. The new answer B wins", async () => {
  const { older, newer } = twoPendingReads();
  render(<App />);
  await focusThenResume();
  await answerJson(older, json(ME));
  expect(shown("A secret")).toBe(false);
  expect(shown("Ada Lovelace")).toBe(false);
  expect(shown("Loading.")).toBe(true);
  await act(async () => {
    newer.resolve(json(ME_B));
  });
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByDisplayValue("A draft")).toBeNull();
  expect(shown("Bea Byte")).toBe(true);
});

test("an older /me answer after a resume, then the new answer A, gives the draft back", async () => {
  const { older, newer, mock } = twoPendingReads();
  render(<App />);
  await focusThenResume();
  await answerJson(older, json(ME));
  expect(shown("A secret")).toBe(false);
  await act(async () => {
    newer.resolve(json(ME));
  });
  await waitFor(() => expect(shown("A secret")).toBe(true));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
  // No mount again: the only team reads are the first one and the focus refresh.
  expect(markers(mock, TEAMS)).toEqual(["user", undefined]);
});

test("an older /me answer of A after a restore does not show A. The new answer B wins", async () => {
  const { older, newer } = twoPendingReads();
  render(<App />);
  await openDraftOnBoard();
  focus();
  pageshow(true);
  await answerJson(older, json(ME));
  expect(screen.queryByText("A secret")).toBeNull();
  expect(screen.queryByText("Ada Lovelace")).toBeNull();
  expect(shown("Loading.")).toBe(true);
  await act(async () => {
    newer.resolve(json(ME_B));
  });
  await screen.findByText("T-2");
  expect(screen.queryByText("A secret")).toBeNull();
  expect(shown("Bea Byte")).toBe(true);
});

test("an older /me that fails after a boundary changes nothing", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const restoreRead = deferred();
  const resumeRead = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => restoreRead.promise, () => resumeRead.promise),
    [BOARD]: A_BOARD,
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await screen.findByText("A secret");
  // The restore read is a user action, so its failure would show the sign-in link if it applied.
  pageshow(true);
  setVisibility("hidden");
  setVisibility("visible");
  await answerWithoutBody(() => restoreRead.reject(new TypeError("Failed to fetch")));
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(shown("Loading.")).toBe(true);
  await act(async () => {
    resumeRead.resolve(json(ME));
  });
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(shown("Ada Lovelace")).toBe(true);
});

// Generalising check: a resume during a switch that waits on the clearing stops that switch.
// Packet 057: the setup is shared by both orders of the purge end and the newer /me answer.
async function resumeDuringPendingSwitch() {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  // Round 2: one held promise for each Cache Storage step, so a release reaches a started purge.
  const purges: ((keys: string[]) => void)[] = [];
  const keys = () =>
    new Promise<string[]>((resolve) => {
      purges.push(resolve);
    });
  vi.stubGlobal("caches", { keys, delete: async () => true });
  const resumeRead = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B), () => resumeRead.promise),
    [BOARD]: A_BOARD,
  });
  render(<App />);
  await screen.findByText("A secret");
  focus();
  // The switch to B started its purge, which waits on the Cache Storage step. Packet 073: the
  // tab renders nothing before the purge ends.
  await waitFor(() => expect(purges).toHaveLength(1));
  expect(screen.queryByText("Bea Byte")).toBeNull();
  setVisibility("hidden");
  setVisibility("visible");
  // The resume sent the newer /me, which the tests answer later.
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(3);
  expect(purges).toHaveLength(1);
  return { releaseKeys: (names: string[]) => purges[0](names), resumeRead, mock };
}

test("a resume during a pending switch stops it. The new answer decides the user", async () => {
  const { releaseKeys, resumeRead, mock } = await resumeDuringPendingSwitch();
  // Packet 057: the switch purge ends while the newer /me is still pending. The stopped switch
  // shows nothing: no B, no A and no sign-in link.
  await answerWithoutBody(() => releaseKeys([]));
  // Round 3: the stopped switch sends no extra /me.
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(3);
  expect(screen.queryByText("Bea Byte")).toBeNull();
  // Packet 073: the resume hides the view of A. It stays mounted, so the same user gets it back.
  expect(shown("A secret")).toBe(false);
  expect(shown("Ada Lovelace")).toBe(false);
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(shown("Loading.")).toBe(true);
  // Round 3: the App reads the body of the /me answer, so the checks run after that read.
  await answerJson(resumeRead, json(ME));
  expect(await screen.findByText("A secret")).toBeTruthy();
  expect(screen.queryByText("Bea Byte")).toBeNull();
  expect(shown("Ada Lovelace")).toBe(true);
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(3);
});

// The order before packet 057: the newer /me answers first, then the stopped purge ends.
test("a switch purge that ends after the newer /me answer of a resume changes nothing", async () => {
  const { releaseKeys, resumeRead, mock } = await resumeDuringPendingSwitch();
  // Round 3: the App reads the body of the /me answer, so the checks run after that read.
  await answerJson(resumeRead, json(ME));
  expect(await screen.findByText("A secret")).toBeTruthy();
  await answerWithoutBody(() => releaseKeys([]));
  expect(screen.queryByText("Bea Byte")).toBeNull();
  expect(shown("Ada Lovelace")).toBe(true);
  // Round 3: the stopped purge sends no extra /me, and the board of A stays.
  expect(callsTo(mock, "GET /api/v1/me")).toHaveLength(3);
  expect(shown("A secret")).toBe(true);
});

// Generalising check: a stale older answer that names another user starts no switch. Nothing is
// cleared, and the draft comes back when the new read confirms the same user.
test("an older /me answer of B after a resume starts no switch", async () => {
  const { older, newer, mock } = twoPendingReads();
  render(<App />);
  await focusThenResume();
  window.sessionStorage.setItem("probe", "kept");
  await answerJson(older, json(ME_B));
  expect(screen.queryByText("Bea Byte")).toBeNull();
  expect(window.sessionStorage.getItem("probe")).toBe("kept");
  await act(async () => {
    newer.resolve(json(ME));
  });
  await waitFor(() => expect(shown("A secret")).toBe(true));
  expect((screen.getByLabelText("Title") as HTMLInputElement).value).toBe("A draft");
  expect(markers(mock, TEAMS)).toEqual(["user", undefined]);
});

// Round 7 (DEC-29.5): a late answer of user A after the switch to user B changes nothing for B.
test("a 401 of a move by user A after the switch to user B keeps B signed in", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const pending = deferred();
  const task = { ...card(1, "todo"), title: "A secret" };
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [BOARD]: sequence(A_BOARD, () => json(board([card(2, "todo")]))),
    [`POST /api/v1/tasks/${task.id}/move`]: () => pending.promise,
  });
  render(<App />);
  await screen.findByText("A secret");
  fireEvent.click(screen.getByRole("button", { name: "Blocked" }));
  focus();
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await screen.findByText("T-2");
  await answerWithoutBody(() => pending.resolve(json({ type: "unauthenticated" }, 401)));
  expect(screen.getByText("Bea Byte")).toBeTruthy();
  expect(screen.getByText("T-2")).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  // A 401 of user B still ends the session of B.
  focus();
  await screen.findByText("T-2");
});

test("a failed sign-out of user A after the switch to user B shows no error to B", async () => {
  const logout = deferred();
  const navigate = vi.fn<(url: string) => void>();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    "POST /auth/logout": () => logout.promise,
  });
  render(<App navigate={navigate} />);
  fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
  focus();
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await answerWithoutBody(() => logout.resolve(new Response(null, { status: 500 })));
  expect(screen.queryByRole("alert")).toBeNull();
  expect(screen.getByText("Bea Byte")).toBeTruthy();
  expect(navigate).not.toHaveBeenCalled();
});

test("a 401 of user B after the switch from user A ends the session of B", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  // Board reads after the /me answer of B wait, so the 401 comes from the mounted screen of B.
  let switched = false;
  const pendingB: ReturnType<typeof deferred>[] = [];
  signedIn({
    "GET /api/v1/me": sequence(
      () => json(ME),
      () => {
        switched = true;
        return json(ME_B);
      },
    ),
    [BOARD]: () => {
      if (!switched) {
        return A_BOARD();
      }
      const pending = deferred();
      pendingB.push(pending);
      return pending.promise;
    },
  });
  render(<App />);
  await screen.findByText("A secret");
  focus();
  expect(await screen.findByText("Bea Byte")).toBeTruthy();
  await waitFor(() => expect(pendingB.length).toBeGreaterThan(0));
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  await act(async () => {
    for (const pending of pendingB) {
      pending.resolve(json({ type: "unauthenticated" }, 401));
    }
  });
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByText("Bea Byte")).toBeNull();
});

// ---- Packet 018 AC13: the Administration link and the admin paths ----

const USERS = "GET /api/v1/users?limit=200";

test("an administrator gets the Administration link, which opens the user screen", async () => {
  const fetchMock = signedIn({
    "GET /api/v1/me": () => json(ADMIN),
    [USERS]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  const link = await screen.findByRole("link", { name: "Administration" });
  expect(link.getAttribute("href")).toBe("/admin/users");
  fireEvent.click(link);
  expect(await screen.findByRole("heading", { name: "Users" })).toBeTruthy();
  expect(window.location.pathname).toBe("/admin/users");
  expect(callsTo(fetchMock, USERS)).toHaveLength(1);
  expect(screen.getByRole("navigation", { name: "Administration" })).toBeTruthy();
});

test("a page load on an admin team path opens the member screen for an administrator", async () => {
  window.history.replaceState(null, "", `/admin/teams/${PLATFORM.id}`);
  signedIn({
    "GET /api/v1/me": () => json(ADMIN),
    [`GET /api/v1/teams/${PLATFORM.id}`]: () =>
      json({ ...PLATFORM, description: null, retired: false }),
    [`GET /api/v1/teams/${PLATFORM.id}/memberships?limit=200`]: () =>
      json({ items: [], total: 0, next_cursor: null }),
    [USERS]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Team Platform" })).toBeTruthy();
});

// Adversarial: a Contributor or a Portfolio viewer gets no link, and an admin path shows the
// "not found" screen without any admin request. The stub fails the test on any other request.
test.each([
  ["contributor", "/admin"],
  ["contributor", "/admin/users"],
  ["portfolio_viewer", "/admin/teams"],
  ["portfolio_viewer", `/admin/teams/${PLATFORM.id}`],
])("a %s on %s sees Page not found and sends no admin request", async (role, path) => {
  window.history.replaceState(null, "", path);
  const fetchMock = signedIn({ "GET /api/v1/me": () => json({ ...ME, role }) });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Administration" })).toBeNull();
  const paths = screenRequests(fetchMock);
  expect(paths.every((requested) => requested === "/api/v1/me")).toBe(true);
});

// ---- Packet 018 round 2 (AC13): a change of the user's own access ends the admin screens ----

const SELF = { id: ADMIN.id, name: "Ada Admin", email: null, role: "service_administrator", suspended: false };
const OTHER_ADMIN = { ...SELF, id: "0190d000-0000-7000-8000-000000000002", name: "Grace" };

function adminRequests(fetchMock: ReturnType<typeof stubApi>): string[] {
  return fetchMock.mock.calls
    .map(([input, init]) => `${init?.method ?? "GET"} ${String(input)}`)
    .filter((key) => /\/api\/v1\/(users|teams)/.test(key));
}

async function expectAdminScreensGone(fetchMock: ReturnType<typeof stubApi>) {
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Administration" })).toBeNull();
  expect(screen.getByText(/\(Contributor\)/)).toBeTruthy();
  const before = adminRequests(fetchMock).length;
  // A focus refresh and an admin address send no admin request any more.
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
    window.history.pushState(null, "", "/admin/teams");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(adminRequests(fetchMock), JSON.stringify(adminRequests(fetchMock))).toHaveLength(before);
}

test("an administrator who makes themselves a Contributor loses the admin screens at once", async () => {
  window.history.replaceState(null, "", "/admin/users");
  let demoted = false;
  const fetchMock = signedIn({
    "GET /api/v1/me": () => json(demoted ? { ...ADMIN, role: "contributor" } : ADMIN),
    [USERS]: () => (demoted ? json({ type: "forbidden" }, 403) : json({ items: [SELF, OTHER_ADMIN], total: 2, next_cursor: null })),
    [`PATCH /api/v1/users/${SELF.id}`]: () => {
      demoted = true;
      return json({ ...SELF, role: "contributor" });
    },
  });
  render(<App />);
  const select = await screen.findByRole("combobox", { name: "Role for Ada Admin" });
  fireEvent.change(select, { target: { value: "contributor" } });
  fireEvent.click(screen.getByRole("button", { name: "Save role for Ada Admin" }));
  await expectAdminScreensGone(fetchMock);
});

test("a 403 on an admin list re-reads /me, so a demotion elsewhere ends the admin screens", async () => {
  window.history.replaceState(null, "", "/admin/users");
  let meReads = 0;
  const fetchMock = signedIn({
    // The first read says administrator. Another administrator demotes the user before the list.
    "GET /api/v1/me": () => json(++meReads === 1 ? ADMIN : { ...ADMIN, role: "contributor" }),
    [USERS]: () => json({ type: "forbidden" }, 403),
  });
  render(<App />);
  await expectAdminScreensGone(fetchMock);
  expect(callsTo(fetchMock, USERS)).toHaveLength(1);
});

test("an administrator who suspends themselves is signed out on screen", async () => {
  window.history.replaceState(null, "", "/admin/users");
  let suspended = false;
  const fetchMock = signedIn({
    "GET /api/v1/me": () => (suspended ? json({}, 401) : json(ADMIN)),
    [USERS]: () => (suspended ? json({}, 401) : json({ items: [SELF, OTHER_ADMIN], total: 2, next_cursor: null })),
    [`POST /api/v1/users/${SELF.id}/suspend`]: () => {
      suspended = true;
      return json({ ...SELF, suspended: true });
    },
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Suspend Ada Admin" }));
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.queryByRole("heading", { name: "Users" })).toBeNull();
  const before = adminRequests(fetchMock).length;
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect(adminRequests(fetchMock), JSON.stringify(adminRequests(fetchMock))).toHaveLength(before);
});

// ---- Packet 018 round 3 (AC13): a 403 on a team create or edit ends the admin screens ----

const ADMIN_TEAMS = "GET /api/v1/teams?limit=200";
const DATA_TEAM = { id: "0190b000-0000-7000-8000-000000000002", name: "Data", description: null, retired: false };

test.each([
  ["create", "POST /api/v1/teams"],
  ["edit", `PATCH /api/v1/teams/${DATA_TEAM.id}`],
])("a 403 on the team %s re-reads /me and ends the admin screens", async (action, request) => {
  window.history.replaceState(null, "", "/admin/teams");
  let demoted = false;
  const fetchMock = signedIn({
    "GET /api/v1/me": () => json(demoted ? { ...ADMIN, role: "contributor" } : ADMIN),
    // The list stays readable, so only the form's own 403 can end the screens.
    [ADMIN_TEAMS]: () => json({ items: [DATA_TEAM], total: 1, next_cursor: null }),
    [request]: () => {
      demoted = true;
      return json({ type: "forbidden", status: 403 }, 403);
    },
  });
  render(<App />);
  if (action === "create") {
    fireEvent.click(await screen.findByRole("button", { name: "Create team" }));
    fireEvent.change(screen.getByLabelText("Name"), { target: { value: "New" } });
    fireEvent.click(screen.getByRole("button", { name: "Create" }));
  } else {
    fireEvent.click(await screen.findByRole("button", { name: "Edit Data" }));
    fireEvent.click(screen.getByRole("button", { name: "Save" }));
  }
  await expectAdminScreensGone(fetchMock);
  expect(callsTo(fetchMock, request)).toHaveLength(1);
});

// ---- Packet 024 AC14 (MY-01): the landing page ----

const MY_TASKS = "GET /api/v1/my-tasks?limit=50";
const MY_OPTIONS = "GET /api/v1/my-tasks/filter-options";

test.each(["contributor", "service_administrator"])("/ is My tasks for a %s", async (role) => {
  window.history.replaceState(null, "", "/");
  const mock = stubApi({
    "GET /api/v1/me": () => json({ ...ME, role }),
    [MY_TASKS]: () => json({ items: [], total: 0, next_cursor: null }),
    [MY_OPTIONS]: () => json({ teams: [], projects: [] }),
    [LIST]: () => json(PROJECTS),
  });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "My tasks" })).toBeTruthy();
  expect(await screen.findByText("No tasks are assigned to you.")).toBeTruthy();
  expect(callsTo(mock, LIST)).toHaveLength(0);
  fireEvent.click(screen.getByRole("link", { name: "Projects" }));
  expect(await screen.findByRole("heading", { name: "Projects" })).toBeTruthy();
});

test("/ is the project list for a Portfolio viewer, with no My tasks link or request", async () => {
  window.history.replaceState(null, "", "/");
  const mock = stubApi({
    "GET /api/v1/me": () => json({ ...ME, role: "portfolio_viewer" }),
    [LIST]: () => json(PROJECTS),
  });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Projects" })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "My tasks" })).toBeNull();
  expect(callsTo(mock, MY_TASKS)).toHaveLength(0);
});

test("/my-tasks shows Page not found for a Portfolio viewer and sends no My tasks request", async () => {
  window.history.replaceState(null, "", "/my-tasks");
  const mock = stubApi({ "GET /api/v1/me": () => json({ ...ME, role: "portfolio_viewer" }) });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(mock.mock.calls.map(([input]) => String(input))).toEqual(["/api/v1/me"]);
});

// AC13 (KX-07, DEC-29.5): the board text term lives in page memory for the signed-in user. A
// return from the task page brings it back, and an account switch drops it.
test("a return from the task page restores the board text term", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const first = board([card(1, "todo"), card(2, "todo")]);
  const mock = signedIn({
    [`${BOARD}&q=Task+2`]: () => json(board([card(2, "todo")])),
    [`GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`]: () =>
      json({ items: [], total: 0, next_cursor: null }),
    "GET /api/v1/teams?limit=200": () => json({ items: [] }),
    [`GET /api/v1/tasks/${card(2, "todo").id}`]: () => json({ type: "not_found" }, 404),
    [`GET /api/v1/tasks/${card(2, "todo").id}/activity?limit=50`]: () => json({ type: "not_found" }, 404),
    [BOARD]: () => json(first),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("button", { name: "Show filters" }));
  fireEvent.change(screen.getByLabelText("Title or ID"), { target: { value: "Task 2" } });
  fireEvent.click(screen.getByRole("button", { name: "Apply" }));
  await waitFor(() => expect(screen.queryByText("T-1")).toBeNull());
  fireEvent.click(screen.getByRole("link", { name: "Task 2" }));
  await screen.findByText("This task was not found.");
  act(() => {
    window.history.back();
  });
  await waitFor(() => expect(window.location.pathname).toBe(`/projects/${PROJECT_ID}`));
  await waitFor(() => expect(callsTo(mock, `${BOARD}&q=Task+2`)).toHaveLength(2));
  expect(window.location.search).toBe("");
  expect(screen.queryByText("T-1")).toBeNull();
});

// Review round 2 (AC14): "My tasks" from a filtered My tasks address reads the address again, so
// the screen and a reload agree. Back restores the filtered address and the filtered results.
test("My tasks follows the address on navigation and on Back", async () => {
  window.history.replaceState(null, "", "/my-tasks");
  const done = "GET /api/v1/my-tasks?state=todo&state=in_progress&state=blocked&state=done&limit=50";
  const open = { id: "0190c000-0000-7000-8000-000000000001", display_id: "T-1", title: "Open task",
    status: "todo", team: { id: "0190b000-0000-7000-8000-000000000001", name: "Platform" }, project: null };
  const closed = { ...open, id: "0190c000-0000-7000-8000-000000000002", display_id: "T-2",
    title: "Closed task", status: "done" };
  const mock = signedIn({
    [MY_TASKS]: () => json({ items: [open], total: 1, next_cursor: null }),
    [done]: () => json({ items: [closed, open], total: 2, next_cursor: null }),
    [MY_OPTIONS]: () => json({ teams: [], projects: [] }),
  });
  render(<App />);
  await screen.findByRole("link", { name: "Open task" });
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  await screen.findByRole("link", { name: "Closed task" });
  expect(window.location.search).toBe("?state=todo&state=in_progress&state=blocked&state=done");
  fireEvent.click(screen.getByRole("link", { name: "My tasks" }));
  await waitFor(() => expect(screen.queryByRole("link", { name: "Closed task" })).toBeNull());
  expect(window.location.pathname + window.location.search).toBe("/my-tasks");
  expect((screen.getByRole("checkbox", { name: "Done" }) as HTMLInputElement).checked).toBe(false);
  act(() => {
    window.history.back();
  });
  await screen.findByRole("link", { name: "Closed task" });
  expect(window.location.search).toBe("?state=todo&state=in_progress&state=blocked&state=done");
  expect((screen.getByRole("checkbox", { name: "Done" }) as HTMLInputElement).checked).toBe(true);
  expect(callsTo(mock, done)).toHaveLength(2);
});

// Packet 034 round 3 (PM-29 A, AT-108): the restore and resume handlers hide the signed-in
// content in the same task as the event, before the browser paints a frame. No act() wraps the
// event, so a state update that React commits later leaves the content on the page.
function dispatchUnwrapped(target: EventTarget, event: Event) {
  target.dispatchEvent(event);
}

test("a page restored from the back-forward cache hides the content before the first paint", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const restoredMe = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => restoredMe.promise),
    [BOARD]: A_BOARD,
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await screen.findByText("A secret");
  const event = new Event("pageshow");
  Object.defineProperty(event, "persisted", { value: true });
  dispatchUnwrapped(window, event);
  expect(shown("A secret")).toBe(false);
  expect(shown("Ada Lovelace")).toBe(false);
  await act(async () => {
    restoredMe.resolve(json(ME));
  });
  await waitFor(() => expect(shown("A secret")).toBe(true));
});

test("a resumed tab hides the content in the visibilitychange task, before the first paint", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const resumeMe = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => resumeMe.promise),
    [BOARD]: A_BOARD,
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await screen.findByText("A secret");
  setVisibility("hidden");
  visibility = "visible";
  dispatchUnwrapped(document, new Event("visibilitychange"));
  expect(shown("A secret")).toBe(false);
  expect(shown("Ada Lovelace")).toBe(false);
  await act(async () => {
    resumeMe.resolve(json(ME));
  });
  await waitFor(() => expect(shown("A secret")).toBe(true));
});

test("a screen 401 that answers before /me purges the history state and the storage", async () => {
  window.history.replaceState({ projectId: PROJECT_ID, query: "" }, "", `/projects/${PROJECT_ID}`);
  const focusMe = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => focusMe.promise),
    [BOARD]: sequence(A_BOARD, () => json({}, 401)),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await screen.findByText("A secret");
  window.localStorage.setItem("seed", "A");
  window.sessionStorage.setItem("seed", "A");
  focus();
  await screen.findByRole("link", { name: "Sign in" });
  expect(window.history.state).toBeNull();
  expect(window.location.pathname).toBe(`/projects/${PROJECT_ID}`);
  expect(window.localStorage.length + window.sessionStorage.length).toBe(0);
  // The later /me 401 of the same focus changes nothing. Packet 042: new values after the first
  // purge, so a second purge fails the test.
  window.localStorage.setItem("after", "kept");
  window.sessionStorage.setItem("after", "kept");
  window.history.replaceState({ probe: "kept" }, "", `/projects/${PROJECT_ID}`);
  await answerWithoutBody(() => focusMe.resolve(json({ type: "unauthenticated" }, 401)));
  expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(window.localStorage.getItem("after")).toBe("kept");
  expect(window.sessionStorage.getItem("after")).toBe("kept");
  expect(window.history.state).toEqual({ probe: "kept" });
});

// Packet 034 round 4 (PM-33 A, F1): a screen 401 waits for the whole purge (the Cache Storage
// delete too), and only then shows the signed-out view. Packet 073 (AC-29 rule 7): the tab
// renders nothing before the purge ends, so the view of A stays until then.
test("a screen 401 shows the sign-in link only after the Cache Storage purge ends", async () => {
  window.history.replaceState(null, "", `/projects/${PROJECT_ID}`);
  const pendingDelete = deferred();
  const deletes: string[] = [];
  vi.stubGlobal("caches", {
    keys: async () => ["pm-cache"],
    delete: (name: string) => {
      deletes.push(name);
      return pendingDelete.promise.then(() => true);
    },
  });
  const focusMe = deferred();
  signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => focusMe.promise),
    [BOARD]: sequence(A_BOARD, () => json({}, 401)),
    ...taskFormRoutes(),
    [TEAMS]: TEAM_PAGE,
  });
  render(<App />);
  await screen.findByText("A secret");
  focus();
  await waitFor(() => expect(deletes).toEqual(["pm-cache"]));
  expect(shown("A secret")).toBe(true);
  expect(screen.queryByRole("link", { name: "Sign in" })).toBeNull();
  expect(window.history.state).toBeNull();
  await act(async () => {
    pendingDelete.resolve(json({}));
  });
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(shown("A secret")).toBe(false);
  expect(shown("Ada Lovelace")).toBe(false);
});

// Packet 034 round 4 (PM-33 A, F2): Back to an entry that user A made does not apply A's filter
// for user B. The address of A's entry keeps no filter query.
test("after an account switch, Back to a filtered My tasks entry of A shows no filter for B", async () => {
  window.history.replaceState(null, "", "/my-tasks");
  const done = "GET /api/v1/my-tasks?state=todo&state=in_progress&state=blocked&state=done&limit=50";
  const open = { id: "0190c000-0000-7000-8000-000000000001", display_id: "T-1", title: "Open task",
    status: "todo", team: { id: "0190b000-0000-7000-8000-000000000001", name: "Platform" }, project: null };
  const mock = signedIn({
    "GET /api/v1/me": sequence(() => json(ME), () => json(ME_B)),
    [MY_TASKS]: () => json({ items: [open], total: 1, next_cursor: null }),
    [done]: () => json({ items: [open], total: 1, next_cursor: null }),
    [MY_OPTIONS]: () => json({ teams: [], projects: [] }),
  });
  render(<App />);
  await screen.findByRole("link", { name: "Open task" });
  fireEvent.click(screen.getByRole("checkbox", { name: "Done" }));
  await waitFor(() => expect(window.location.search).toContain("state=done"));
  fireEvent.click(screen.getByRole("link", { name: "Projects" }));
  await screen.findByRole("link", { name: "Website relaunch" });
  focus();
  await screen.findByText("Bea Byte");
  act(() => {
    window.history.back();
  });
  await screen.findByRole("heading", { name: "My tasks" });
  await screen.findByRole("link", { name: "Open task" });
  expect(window.location.pathname + window.location.search).toBe("/my-tasks");
  expect((screen.getByRole("checkbox", { name: "Done" }) as HTMLInputElement).checked).toBe(false);
  expect(callsTo(mock, done)).toHaveLength(1);
});

// Packet 034 round 5 (PM-37 A, finding 1): a page that a Back loads fresh after the sign-out
// holds a filter that user A wrote. The confirmed 401 drops the query and the state, so the
// address and the history entry hold no filter while signed out.
test("a fresh signed-out page drops the filter query and state of a stamped entry", async () => {
  window.history.replaceState(
    { account: ME.id },
    "",
    "/my-tasks?state=todo&state=in_progress&state=blocked&state=done",
  );
  stubApi({ "GET /api/v1/me": () => json({ type: "unauthenticated" }, 401) });
  render(<App />);
  await screen.findByRole("link", { name: "Sign in" });
  expect(window.location.pathname + window.location.search).toBe("/my-tasks");
  expect(window.history.state).toBeNull();
});

// The same rule after a screen 401: Back in the same document to an entry of A, while signed out.
test("after a screen 401, Back to a stamped entry of A drops its filter while signed out", async () => {
  window.history.replaceState(
    { account: ME.id },
    "",
    "/my-tasks?state=todo&state=in_progress&state=blocked&state=done",
  );
  window.history.pushState(null, "", `/projects/${PROJECT_ID}`);
  signedIn({ [BOARD]: () => json({ type: "unauthenticated" }, 401), ...taskFormRoutes(), [TEAMS]: TEAM_PAGE });
  render(<App />);
  await screen.findByRole("link", { name: "Sign in" });
  act(() => {
    window.history.back();
  });
  await waitFor(() => expect(window.location.pathname).toBe("/my-tasks"));
  await waitFor(() => expect(window.location.search).toBe(""));
  expect(window.history.state).toBeNull();
});

// ---- Packet 031 (NT-01, NT-03, AC-21): the unread count indicator and the inbox ----

const INBOX_LIST = "GET /api/v1/me/notifications?state=all&limit=50";

test.each(["contributor", "service_administrator"])(
  "a %s sees the unread count, read without the marker",
  async (role) => {
    const mock = signedIn({
      "GET /api/v1/me": () => json({ ...ME, role }),
      [UNREAD_COUNT]: () => json({ unread: 3 }),
    });
    render(<App />);
    const link = await screen.findByRole("link", { name: "Inbox (3 unread)" });
    expect(link.getAttribute("href")).toBe("/inbox");
    expect(headersOf(callsTo(mock, UNREAD_COUNT)[0])).toEqual(READ_TOKEN);
  },
);

test("zero unread shows the plain Inbox link", async () => {
  signedIn({ [UNREAD_COUNT]: () => json({ unread: 0 }) });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Inbox" })).toBeTruthy();
});

// Round 2: a count read that fails after a nonzero count takes the link back to plain "Inbox".
// Opening the inbox triggers the second read.
test("a failed count read after a nonzero count shows the plain Inbox link", async () => {
  let reads = 0;
  const mock = signedIn({
    [UNREAD_COUNT]: () => (++reads === 1 ? json({ unread: 3 }) : json({}, 500)),
    [INBOX_LIST]: () => json({ items: [], total: 0, next_cursor: null }),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("link", { name: "Inbox (3 unread)" }));
  await waitFor(() => expect(callsTo(mock, UNREAD_COUNT).length).toBeGreaterThan(1));
  expect(await screen.findByRole("link", { name: "Inbox" })).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Inbox (3 unread)" })).toBeNull();
  expect(screen.queryByRole("alert")).toBeNull();
});

test("a Portfolio viewer has no inbox link and reads no count", async () => {
  const mock = signedIn({ "GET /api/v1/me": () => json({ ...ME, role: "portfolio_viewer" }) });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Projects" })).toBeTruthy();
  expect(screen.queryByRole("link", { name: /^Inbox/ })).toBeNull();
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(0);
});

test("/inbox shows Page not found for a Portfolio viewer and sends no inbox request", async () => {
  window.history.replaceState(null, "", "/inbox");
  const mock = stubApi({ "GET /api/v1/me": () => json({ ...ME, role: "portfolio_viewer" }) });
  render(<App />);
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(mock.mock.calls.map(([input]) => String(input))).toEqual(["/api/v1/me"]);
});

// NT-03: opening the inbox refreshes the count. Mark read refreshes it again.
test("opening the inbox and Mark read refresh the count", async () => {
  const item = {
    id: "0190e000-0000-7000-8000-000000000001",
    kind: "assignment",
    to_state: null,
    created_at: "2026-12-10T10:00:00Z",
    read: false,
    actor: { id: "0190d000-0000-7000-8000-000000000009", name: "Grace Hopper" },
    task: { id: "0190c000-0000-7000-8000-000000000001", display_id: "T-1", title: "Task 1" },
  };
  const counts = [2, 1, 0];
  const mock = signedIn({
    [UNREAD_COUNT]: () => json({ unread: counts.shift() ?? 0 }),
    [INBOX_LIST]: () => json({ items: [item], total: 1, next_cursor: null }),
    [`POST /api/v1/me/notifications/${item.id}/read`]: () => new Response(null, { status: 204 }),
  });
  render(<App />);
  fireEvent.click(await screen.findByRole("link", { name: "Inbox (2 unread)" }));
  expect(await screen.findByRole("heading", { name: "Inbox" })).toBeTruthy();
  expect(await screen.findByRole("link", { name: "Inbox (1 unread)" })).toBeTruthy();
  expect(window.location.pathname).toBe("/inbox");
  fireEvent.click(await screen.findByRole("button", { name: "Mark read: T-1 Task 1" }));
  expect(await screen.findByRole("link", { name: "Inbox" })).toBeTruthy();
  expect(callsTo(mock, UNREAD_COUNT)).toHaveLength(3);
  expect(callsTo(mock, UNREAD_COUNT).every((call) => headersOf(call)["X-PM-Interaction"] === undefined)).toBe(
    true,
  );
});

// Round 2 (NT-02, AC-29, DEC-29.5): a role change drops the open inbox at once. The row of a task
// that only administrators read is gone before the new list answers, and the count is read again.
test("a role change drops the rows of the open inbox before the new answer", async () => {
  window.history.replaceState(null, "", "/inbox");
  const adminRow = {
    id: "0190e000-0000-7000-8000-000000000002",
    kind: "assignment",
    to_state: null,
    created_at: "2026-12-10T10:00:00Z",
    read: false,
    actor: { id: "0190d000-0000-7000-8000-000000000009", name: "Grace Hopper" },
    task: { id: "0190c000-0000-7000-8000-000000000002", display_id: "T-2", title: "Private budget task" },
  };
  const pending = deferred();
  const mock = signedIn({
    "GET /api/v1/me": sequence(
      () => json({ ...ME, role: "service_administrator" }),
      () => json({ ...ME, role: "contributor" }),
    ),
    [INBOX_LIST]: sequence(
      () => json({ items: [adminRow], total: 1, next_cursor: null }),
      () => pending.promise,
    ),
  });
  render(<App />);
  expect(await screen.findByText("Private budget task")).toBeTruthy();
  const countReads = callsTo(mock, UNREAD_COUNT).length;
  focus();
  await waitFor(() => expect(screen.queryByText("Private budget task")).toBeNull());
  expect(screen.queryByText("Grace Hopper")).toBeNull();
  await waitFor(() => expect(callsTo(mock, INBOX_LIST)).toHaveLength(2));
  await waitFor(() => expect(callsTo(mock, UNREAD_COUNT).length).toBeGreaterThan(countReads + 1));
});

// Round 4 (SES-01, AC-29, PM-50 A): a 403 on Mark read starts the /me re-check. While /me is
// pending, the denial stays, the badge shows no count, and no inbox read and no request with the
// activity marker goes out. After /me answers, the screen follows the new role.
test("a 403 on Mark read keeps the denial and sends no inbox read until /me answers", async () => {
  window.history.replaceState(null, "", "/inbox");
  const row = {
    id: "0190e000-0000-7000-8000-000000000003",
    kind: "assignment",
    to_state: null,
    created_at: "2026-12-10T10:00:00Z",
    read: false,
    actor: { id: "0190d000-0000-7000-8000-000000000009", name: "Grace Hopper" },
    task: { id: "0190c000-0000-7000-8000-000000000003", display_id: "T-3", title: "Task 3" },
  };
  const recheck = deferred();
  let meReads = 0;
  const mock = signedIn({
    "GET /api/v1/me": () => (++meReads === 1 ? json(ME) : recheck.promise),
    [UNREAD_COUNT]: () => json({ unread: 4 }),
    [INBOX_LIST]: () => json({ items: [row], total: 1, next_cursor: null }),
    [`POST /api/v1/me/notifications/${row.id}/read`]: () => json({ type: "forbidden" }, 403),
  });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Inbox (4 unread)" })).toBeTruthy();
  fireEvent.click(await screen.findByRole("button", { name: "Mark read: T-3 Task 3" }));
  expect(await screen.findByText("The inbox is not available for your role.")).toBeTruthy();
  await waitFor(() => expect(meReads).toBe(2));
  const sentAtDenial = mock.mock.calls.length;
  // Let every effect run while /me stays pending.
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 50));
  });
  expect(screen.getByText("The inbox is not available for your role.")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
  expect(screen.queryByText("Task 3")).toBeNull();
  const later = mock.mock.calls.slice(sentAtDenial);
  expect(later.filter(([input]) => String(input).startsWith("/api/v1/me/notifications"))).toEqual([]);
  expect(later.filter((call) => headersOf(call)["X-PM-Interaction"] !== undefined)).toEqual([]);
  expect(callsTo(mock, INBOX_LIST)).toHaveLength(1);
  // /me answers: the user is a Portfolio viewer now, so the inbox and its link are gone.
  await act(async () => {
    recheck.resolve(json({ ...ME, role: "portfolio_viewer" }));
  });
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(screen.queryByRole("link", { name: /^Inbox/ })).toBeNull();
  expect(callsTo(mock, INBOX_LIST)).toHaveLength(1);
});

// Round 5 (SES-01, AC-29, PM-51 B): one rule for every inbox 403. A list 403 clears the rows AND
// the count, keeps the denial, and sends no inbox request until /me answers.
test("a list 403 clears the rows and the count until /me answers", async () => {
  window.history.replaceState(null, "", "/inbox");
  const recheck = deferred();
  let meReads = 0;
  let lists = 0;
  const mock = signedIn({
    "GET /api/v1/me": () => (++meReads === 1 ? json(ME) : recheck.promise),
    [UNREAD_COUNT]: () => json({ unread: 4 }),
    [INBOX_LIST]: () => (++lists === 1 ? json({ type: "forbidden" }, 403) : json({ items: [], total: 0, next_cursor: null })),
  });
  render(<App />);
  expect(await screen.findByText("The inbox is not available for your role.")).toBeTruthy();
  await waitFor(() => expect(meReads).toBe(2));
  const sentAtDenial = mock.mock.calls.length;
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 50));
  });
  expect(screen.getByText("The inbox is not available for your role.")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
  expect(screen.queryByRole("link", { name: /unread/ })).toBeNull();
  const later = mock.mock.calls.slice(sentAtDenial);
  expect(later.filter(([input]) => String(input).startsWith("/api/v1/me/notifications"))).toEqual([]);
  await act(async () => {
    recheck.resolve(json({ ...ME, role: "portfolio_viewer" }));
  });
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
  expect(callsTo(mock, INBOX_LIST)).toHaveLength(1);
});

// Round 5 (PM-51 B): a count 403 clears the count AND the open inbox rows and labels, keeps the
// denial, and sends no inbox request until /me answers.
test("a count 403 clears the count and the open inbox rows until /me answers", async () => {
  window.history.replaceState(null, "", "/inbox");
  const row = {
    id: "0190e000-0000-7000-8000-000000000004",
    kind: "assignment",
    to_state: null,
    created_at: "2026-12-10T10:00:00Z",
    read: false,
    actor: { id: "0190d000-0000-7000-8000-000000000009", name: "Grace Hopper" },
    task: { id: "0190c000-0000-7000-8000-000000000004", display_id: "T-4", title: "Task 4" },
  };
  const recheck = deferred();
  const countAnswer = deferred();
  let meReads = 0;
  let counts = 0;
  const mock = signedIn({
    "GET /api/v1/me": () => (++meReads === 1 ? json(ME) : recheck.promise),
    // The bar reads the count on mount, and opening the inbox reads it again. The second read is
    // the newest one, and it answers 403.
    [UNREAD_COUNT]: () => (++counts === 2 ? countAnswer.promise : json({ unread: 1 })),
    [INBOX_LIST]: () => json({ items: [row], total: 1, next_cursor: null }),
  });
  render(<App />);
  expect(await screen.findByText("Task 4")).toBeTruthy();
  await waitFor(() => expect(counts).toBe(2));
  await act(async () => {
    countAnswer.resolve(json({ type: "forbidden" }, 403));
  });
  await waitFor(() => expect(screen.queryByText("Task 4")).toBeNull());
  expect(screen.queryByText("Grace Hopper", { exact: false })).toBeNull();
  expect(await screen.findByText("The inbox is not available for your role.")).toBeTruthy();
  await waitFor(() => expect(meReads).toBe(2));
  const sentAtDenial = mock.mock.calls.length;
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 50));
  });
  expect(screen.getByRole("link", { name: "Inbox" })).toBeTruthy();
  const later = mock.mock.calls.slice(sentAtDenial);
  expect(later.filter(([input]) => String(input).startsWith("/api/v1/me/notifications"))).toEqual([]);
  await act(async () => {
    recheck.resolve(json({ ...ME, role: "portfolio_viewer" }));
  });
  expect(await screen.findByRole("heading", { name: "Page not found." })).toBeTruthy();
});

test("a 401 from the count read shows the sign-in link", async () => {
  signedIn({ [UNREAD_COUNT]: () => json({ type: "unauthenticated" }, 401) });
  render(<App />);
  expect(await screen.findByRole("link", { name: "Sign in" })).toBeTruthy();
});
