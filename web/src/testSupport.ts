// Packet 013: a fetch stub that answers by "METHOD path", and the API data of the tests.
import { act } from "@testing-library/react";
import { vi } from "vitest";

import type { Me } from "./api";
import { DiscussionPurges } from "./discussionPurge";
import type { ProjectBoard, TaskCard } from "./boardApi";
import type { WorkflowState } from "./labels";

export type Handler = (init: RequestInit | undefined) => Response | Promise<Response>;

export const PROJECT_ID = "0190a000-0000-7000-8000-000000000001";
export const PLATFORM = { id: "0190b000-0000-7000-8000-000000000001", name: "Platform" };
export const DATA = { id: "0190b000-0000-7000-8000-000000000002", name: "Data" };

export const CONTRIBUTOR: Me = {
  id: "0190-user",
  name: "Ada Lovelace",
  email: "ada@example.invalid",
  role: "contributor",
  csrf_token: "csrf-abc",
};
export const VIEWER: Me = { ...CONTRIBUTOR, name: "Vera Viewer", role: "portfolio_viewer" };
// Packet 051 (DEC-48): the header of every API read after an applied /me answer of CONTRIBUTOR.
export const READ_TOKEN = { "X-PM-CSRF-Token": CONTRIBUTOR.csrf_token };

export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

export function card(n: number, status: WorkflowState, revision = 1): TaskCard {
  return {
    id: `0190c000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    display_id: `T-${n}`,
    title: `Task ${n}`,
    team: PLATFORM,
    status,
    workflow_revision: revision,
    scope_revision: 1,
    assignees: [],
    // Packet 096: off by default, so the cards of the older tests do not show the flag.
    needs_active_assignee: false,
  };
}

// Packet 017: `cursors` gives a column a next_cursor (Load more).
export function board(
  cards: TaskCard[],
  totals: Partial<Record<WorkflowState, number>> = {},
  cursors: Partial<Record<WorkflowState, string>> = {},
) {
  const states: WorkflowState[] = ["todo", "in_progress", "blocked", "done"];
  const result: ProjectBoard = {
    project: { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch" },
    columns: states.map((status) => {
      const items = cards.filter((c) => c.status === status);
      return { status, items, total: totals[status] ?? items.length, next_cursor: cursors[status] ?? null };
    }),
    done_window: {
      scope: "recent",
      cutoff: "2026-11-06T09:30:00.123456Z",
      recent_total: cards.filter((c) => c.status === "done").length,
      all_total: cards.filter((c) => c.status === "done").length + 1,
    },
  };
  return result;
}

// Packet 045: the two reads of the Create task form, the project (for the notes) and the eligible
// people (for the assignee picker). A test that opens the form spreads `taskFormRoutes()` into its
// handlers. An organisation project and no eligible person by default.
export const PROJECT_READ = `GET /api/v1/projects/${PROJECT_ID}`;
export const PEOPLE_READ = `GET /api/v1/projects/${PROJECT_ID}/board/people?limit=200`;
export const OWNER = { id: "0190-owner", name: "Olive Owner" };

export function projectSummary(visibility: "organisation" | "restricted" = "organisation") {
  return { id: PROJECT_ID, display_id: "P-7", name: "Website relaunch", owner: OWNER, visibility };
}

export function peoplePage(items: { id: string; name: string }[], next_cursor: string | null = null) {
  return json({ items, total: items.length, next_cursor });
}

export function taskFormRoutes(): Record<string, Handler> {
  return { [PROJECT_READ]: () => json(projectSummary()), [PEOPLE_READ]: () => peoplePage([]) };
}

// Requests that no handler answers. The production code catches a rejected fetch, so a throw
// alone does not fail a test. `testSetup.ts` checks this list after every test.
const unexpected: string[] = [];

export function takeUnexpectedRequests(): string[] {
  return unexpected.splice(0, unexpected.length);
}

// Answers each request with the handler for "METHOD path". An unknown request fails the test.
// Packet 031: the user bar of a Contributor or administrator reads the unread count. A test that
// does not name the count route gets zero unread.
export const UNREAD_COUNT = "GET /api/v1/me/notifications/unread-count";

// Packet 082: the task page reads the first comment page after each confirmed subscription. A
// test that does not name the comment route gets an empty discussion.
const COMMENT_LIST = /^GET \/api\/v1\/tasks\/[^/?]+\/comments\?limit=\d+$/;
const PROJECT_HISTORY = /^GET \/api\/v1\/projects\/[^/?]+\/history(\?.*)?$/;

// Packet 099 round 2: a Contributor's project board reads the project owner once, for the
// "Project fields" control. A test that does not name the project route gets OWNER as the owner.
const PROJECT_OWNER_READ = /^GET \/api\/v1\/projects\/([^/?]+)$/;

// Packet 109: every readable board reads the fields of its filters and Sort by once. A test that
// does not name the route gets no field.
const BOARD_FIELD_READ = /^GET \/api\/v1\/fields\?record_type=task(&project_id=[^&]+)?&state=active$/;
// Packet 160: the project page reads the written updates. A test that does not name the route gets
// no update.
const PROJECT_UPDATES = /^GET \/api\/v1\/projects\/[^/?]+\/updates(\?.*)?$/;
// Packet 162: the project page reads the risks and issues register. A test that does not name the
// route gets no risk/issue.
const PROJECT_RISKS = /^GET \/api\/v1\/projects\/[^/?]+\/risks-issues(\?.*)?$/;

// Packet 172: the create forms of projects and risks/issues read their active fields. A test that
// does not name the route gets no field.
const RECORD_CREATE_FIELDS = /^GET \/api\/v1\/fields\?record_type=(project|risk_issue)(&project_id=[^&]+)?&state=active$/;

function defaultHandler(key: string): Handler | undefined {
  if (RECORD_CREATE_FIELDS.test(key)) {
    return () => json({ items: [], card_field_keys: null });
  }
  if (key === UNREAD_COUNT) {
    return () => json({ unread: 0 });
  }
  if (BOARD_FIELD_READ.test(key)) {
    return () => json({ items: [], card_field_keys: null });
  }
  const project = PROJECT_OWNER_READ.exec(key);
  if (project !== null) {
    return () => json({ ...projectSummary(), id: project[1] });
  }
  // Packet 154: the project history of the project page is empty unless a test answers it.
  if (PROJECT_HISTORY.test(key)) {
    return () => json({ items: [], total: 0, next_cursor: null });
  }
  if (COMMENT_LIST.test(key)) {
    return () => json({ items: [], total: 0, next_cursor: null });
  }
  // Packet 160: the update lists of the project page are empty unless a test answers them.
  // Packet 162: so are the register lists.
  return PROJECT_UPDATES.test(key) || PROJECT_RISKS.test(key)
    ? () => json({ items: [], total: 0, next_cursor: null })
    : undefined;
}

// Packet 154: the RAG entry of a project that was never rated (`ProjectView.rag`).
export const NOT_RATED_RAG = { rating: "not_rated", reason: null, set_at: null, set_by: null };

export function stubApi(handlers: Record<string, Handler>) {
  const fetchMock = vi.fn<typeof fetch>(async (input, init) => {
    const key = `${init?.method ?? "GET"} ${String(input)}`;
    const handler = handlers[key] ?? defaultHandler(key);
    if (handler === undefined) {
      unexpected.push(key);
      throw new Error(`unexpected request: ${key}`);
    }
    return handler(init);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

export type FetchMock = ReturnType<typeof stubApi>;

export function callsTo(fetchMock: FetchMock, key: string) {
  return fetchMock.mock.calls.filter(([input, init]) => `${init?.method ?? "GET"} ${String(input)}` === key);
}

export function headersOf(call: Parameters<typeof fetch>): Record<string, string> {
  return (call[1]?.headers ?? {}) as Record<string, string>;
}

export function bodyOf(call: Parameters<typeof fetch>): unknown {
  return JSON.parse(String(call[1]?.body));
}

// A response that the test releases later, to hold a request open.
export function deferred() {
  let resolve: (response: Response) => void = () => undefined;
  let reject: (error: Error) => void = () => undefined;
  const promise = new Promise<Response>((r, j) => {
    resolve = r;
    reject = j;
  });
  return { promise, resolve, reject };
}

// Packet 042 (from packet 040): one macrotask inside act(). The app has no timer, so it runs every
// pending promise chain that needs no I/O.
export function settle() {
  return act(async () => new Promise((resolve) => setTimeout(resolve, 0)));
}

// Packet 042 (from packet 040): a body read goes through the Fetch body stream, which can take
// several macrotasks under load. `read` settles when the App has the body.
export function watchBody(response: Response) {
  const original = response.json.bind(response);
  let done = () => undefined as void;
  const read = new Promise<void>((resolve) => (done = resolve));
  response.json = () => original().finally(done);
  return { response, read };
}

// Packet 018: an administrator, and the users and teams of the administration screens.
export const ADMIN: Me = { ...CONTRIBUTOR, name: "Ada Admin", role: "service_administrator" };

export function adminUser(n: number, name: string, extra: Record<string, unknown> = {}) {
  return {
    id: `0190d000-0000-7000-8000-${String(n).padStart(12, "0")}`,
    name,
    email: `${name.toLowerCase().replace(/[^a-z]/g, "")}@example.invalid`,
    role: "contributor",
    suspended: false,
    ...extra,
  };
}

export function page<T>(items: T[], next_cursor: string | null = null, total = items.length) {
  return { items, total, next_cursor };
}

// Packet 018 round 5: the request gate for tests that render a screen without the App. It is
// open, and it records each reported loss and 401. The App registers its own gate over it.
export const testGate = {
  lost: vi.fn<() => void>(),
  signedOut: vi.fn<() => void>(),
  open: true,
};

// Packet 047 round 2: a matchMedia stub for the board breakpoint. It accepts only the literal
// query of spec 047, so a changed breakpoint fails the tests. `resize` changes the answer and
// tells the listeners.
export const SPEC_NARROW_QUERY = "(max-width: 60rem)";

export function stubViewport(narrow: boolean) {
  let matches = narrow;
  const listeners = new Set<() => void>();
  const list = {
    get matches() {
      return matches;
    },
    media: SPEC_NARROW_QUERY,
    addEventListener: (_: string, listener: () => void) => listeners.add(listener),
    removeEventListener: (_: string, listener: () => void) => listeners.delete(listener),
  };
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => {
      if (query !== SPEC_NARROW_QUERY) {
        throw new Error(`unexpected media query ${query}`);
      }
      return list;
    }),
  );
  return {
    resize(next: boolean) {
      matches = next;
      act(() => listeners.forEach((listener) => listener()));
    },
  };
}

// Packet 047 round 2 (AT-31): Enter on the focused control, as a browser handles it. jsdom has no
// key activation, so the helper sends the activation click that a browser sends for Enter on a
// button or a link, unless a key handler cancelled the key. A manual session proves the real key.
export function pressEnter(control: HTMLElement): void {
  control.focus();
  if (document.activeElement !== control) {
    throw new Error(`the control does not take focus: ${control.outerHTML}`);
  }
  const down = new KeyboardEvent("keydown", { key: "Enter", bubbles: true, cancelable: true });
  act(() => {
    control.dispatchEvent(down);
  });
  if (!down.defaultPrevented) {
    act(() => {
      control.click();
    });
  }
  act(() => {
    control.dispatchEvent(new KeyboardEvent("keyup", { key: "Enter", bubbles: true }));
  });
}

// Packet 077 round 4: the purges of a tab whose task subscription is confirmed, for the tests of
// a page without a live client. A page shows discussion data only after a confirmation.
export function confirmedDiscussion(taskId: string): DiscussionPurges {
  const purges = new DiscussionPurges();
  purges.confirm(taskId);
  return purges;
}
