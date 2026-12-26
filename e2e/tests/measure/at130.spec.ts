// Packet 033 (AT-130, the live update delivery row, C, DEC-37.3, N-011): the two-browser
// measurement. `make measure-at130` (e2e/run_measure.py) runs it on a throwaway e2e stack with the
// FIX-02 data while the AT-32 workload runs. `make e2e-dev` never runs it: the project `at130`
// exists only when PM_E2E_MEASURE=at130.
//
// Browser A saves each change with fetch in its application page. The acknowledgement is the
// moment the successful answer reaches the page of A. Browser B views the largest board, or a task
// page of it. The paint is the first animation frame after the document of B shows the change.
// Both pages read performance.timeOrigin + performance.now(). Each result goes to standard output
// as one "PM-MEASURE" line. The runner computes the intervals with api/tests/measure/stats.py.
//
// Round 2 (finding 1): A changes only reserved cards (PM_E2E_RESERVED). The workload never writes
// them and never reorders the measured board. Each paint check (predicates.mjs) is true only for
// the change of its own step. Round 2 (finding 2): a reconnect change counts only when A saves
// after the socket closed and before the new `subscribed`. Round 2 (finding 3): the plan and every
// failed step go to standard output, so the runner can refuse an incomplete sample.
//
// Packet 126 (DEC-55.6, AT-130.11, AT-130.13): two more phases. B views the team board of a team
// that A and B both open, and A changes reserved cards of the largest board on it
// (PM_E2E_TEAM_RESERVED). Then B views the project board and a second page of B views the team
// board. A moves a card that both boards show. That sample entry paints when both pages show it.
import { type BrowserContext, type Page, type Route, type WebSocketRoute, expect, test } from "@playwright/test";

import { satisfied } from "./predicates.mjs";

declare const process: { env: Record<string, string | undefined> };

const TOKEN_A = process.env.PM_E2E_TOKEN_A ?? "";
const TOKEN_B = process.env.PM_E2E_TOKEN_B ?? "";
const BOARD = process.env.PM_E2E_BOARD ?? "";
const RESERVED = new Set((process.env.PM_E2E_RESERVED ?? "").split(",").filter(Boolean));
const SCALE = Number(process.env.PM_E2E_CHANGES ?? "100") / 100;
const TEAM_SUB = "pm-measure-team"; // packet 081: the added team board subscription of B
const TEAM = process.env.PM_E2E_TEAM ?? ""; // packet 126: the measured team board
const TEAM_RESERVED = new Set((process.env.PM_E2E_TEAM_RESERVED ?? "").split(",").filter(Boolean));
const SESSION_COOKIE = "__Host-session";
const MISS_MS = 10_000; // no paint within 10 seconds: a miss over one second (AT-130.4)
const DELAY_MS = 750; // the delayed request (AT-130.10) and the delayed response (AT-130.5)
const PAUSE_MS = 300; // between two changes: the refetch debounce of the web client (DEC-31.4)
const ATTEMPTS = 3; // a step that A cannot save three times fails the run

type Mode = "normal" | "reconnect" | "delayed-request" | "delayed-response";
type Kind = "move" | "reorder" | "edit" | "team-move" | "team-reorder" | "two-board-move";

interface Step {
  kind: Kind;
  mode: Mode;
}

interface Saved {
  status: number;
  start: number;
  ack: number;
  body: string;
}

// The plan of one phase: the counts of spec 033, "Assumptions", interleaved in a fixed order.
function plan(entries: [Kind, Mode, number][]): Step[] {
  const queues = entries.map(([kind, mode, count]) => ({ kind, mode, left: Math.max(1, Math.round(count * SCALE)) }));
  const steps: Step[] = [];
  while (queues.some((queue) => queue.left > 0)) {
    for (const queue of queues) {
      const share = Math.max(1, Math.round(queue.left / 10));
      for (let index = 0; index < share && queue.left > 0; index += 1) {
        steps.push({ kind: queue.kind, mode: queue.mode });
        queue.left -= 1;
      }
    }
  }
  return steps;
}

const BOARD_PLAN = plan([
  ["move", "normal", 60],
  ["reorder", "normal", 30],
  ["move", "reconnect", 5],
  ["move", "delayed-request", 3],
  ["move", "delayed-response", 2],
]);
const TASK_PLAN = plan([
  ["edit", "normal", 90],
  ["edit", "reconnect", 5],
  ["edit", "delayed-request", 3],
  ["edit", "delayed-response", 2],
]);
// Packet 126: both plans have the mix of the project board plan. So the reconnect changes stay
// 5 percent of the whole sample, as in packet 033.
const TEAM_PLAN = plan([
  ["team-move", "normal", 60],
  ["team-reorder", "normal", 30],
  ["team-move", "reconnect", 5],
  ["team-move", "delayed-request", 3],
  ["team-move", "delayed-response", 2],
]);
const TWO_BOARD_PLAN = plan([
  ["two-board-move", "normal", 90],
  ["two-board-move", "reconnect", 5],
  ["two-board-move", "delayed-request", 3],
  ["two-board-move", "delayed-response", 2],
]);

function pause(ms: number): Promise<void> {
  return new Promise((resolve) => AbortSignal.timeout(ms).addEventListener("abort", () => resolve()));
}

function emit(tag: string, value: unknown): void {
  console.log(`${tag} ${JSON.stringify(value)}`);
}

// The watcher of B. It runs in every document of B. Each watch is armed before A saves and
// resolves with the paint time, or null after the limit. It reads the document of B into a view
// and asks `pmSatisfied` (predicates.mjs, copied into the page) whether the change shows.
// Round 4 (finding 2): B keeps every WebSocket that its page opens, so the test can confirm in the
// page that the socket closed. Playwright puts its own WebSocket class in the page for the route.
// The property hook wraps whichever class the page holds, before or after that step.
function installSocketTracker(): void {
  const scope = window as unknown as Record<string, unknown>;
  const sockets: WebSocket[] = [];
  scope.pmSockets = sockets;
  type Constructor = typeof WebSocket & { pmTracked?: boolean };
  const track = (base: Constructor | undefined): Constructor | undefined => {
    if (!base || base.pmTracked) return base;
    const tracked = class extends base {
      constructor(...args: ConstructorParameters<typeof WebSocket>) {
        super(...args);
        sockets.push(this);
      }
    } as Constructor;
    tracked.pmTracked = true;
    return tracked;
  };
  let current = track(globalThis.WebSocket as Constructor);
  Object.defineProperty(globalThis, "WebSocket", {
    configurable: true,
    get: () => current,
    set: (value: Constructor) => {
      current = track(value);
    },
  });
}

function installWatcher(): void {
  type View = { todo: string[]; inProgress: string[]; heading: string | null };
  type Target = { id: string; title?: string };
  const scope = window as unknown as Record<string, unknown>;
  const pending: Record<string, Promise<number | null>> = {};
  const now = () => performance.timeOrigin + performance.now();
  const column = (status: string): string[] => {
    const section = document.getElementById(`column-${status}`)?.closest("section");
    if (!section) return [];
    return Array.from(section.getElementsByTagName("li")).map((item) => {
      const link = item.getElementsByTagName("a")[0];
      return link ? (link.getAttribute("href") ?? "").split("/").pop() ?? "" : "";
    });
  };
  const view = (): View => ({
    todo: column("todo"),
    inProgress: column("in_progress"),
    heading: document.getElementById("task-heading")?.textContent ?? null,
  });
  scope.pmTodo = () => column("todo");
  // Round 3 (finding 2): the watch has no timer of its own. The miss deadline starts at the saved
  // acknowledgement of A, in pmResult.
  const finishers: Record<string, (value: number | null) => void> = {};
  scope.pmArm = (key: string, check: string, target: Target) => {
    const decide = scope.pmSatisfied as (check: string, view: View, target: Target) => boolean;
    pending[key] = new Promise<number | null>((resolve) => {
      let done = false;
      const finish = (value: number | null) => {
        if (done) return;
        done = true;
        observer.disconnect();
        resolve(value);
      };
      finishers[key] = finish;
      const observer = new MutationObserver(() => {
        if (!done && decide(check, view(), target)) requestAnimationFrame(() => finish(now()));
      });
      observer.observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true });
    });
  };
  // The paint time, or null when no paint came within `limit` ms after the acknowledgement `ack`.
  scope.pmResult = (key: string, ack: number, limit: number) => {
    const left = Math.max(0, ack + limit - now());
    AbortSignal.timeout(left).addEventListener("abort", () => finishers[key]?.(null));
    return pending[key].then((value) => (value !== null && value - ack > limit ? null : value));
  };
  scope.pmDisarm = (key: string) => finishers[key]?.(null);
}

async function signedIn(context: BrowserContext, token: string, baseURL: string): Promise<void> {
  await context.addCookies([{ name: SESSION_COOKIE, value: token, url: baseURL, secure: true, httpOnly: true, sameSite: "Lax" }]);
}

// A saves with fetch in its page. The CSRF token comes from GET /api/v1/me once (DEC-48).
async function save(a: Page, method: string, path: string, body: unknown, extra: Record<string, string> = {}): Promise<Saved> {
  return a.evaluate(
    async ({ method: verb, path: target, body: payload, extra: headers }) => {
      const scope = window as unknown as { pmCsrf?: string };
      if (!scope.pmCsrf) {
        scope.pmCsrf = ((await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string }).csrf_token;
      }
      const start = performance.timeOrigin + performance.now();
      const response = await fetch(target, {
        method: verb,
        headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": scope.pmCsrf, "X-PM-Interaction": "user", ...headers },
        body: payload === undefined ? undefined : JSON.stringify(payload),
        cache: "no-store",
      });
      const ack = performance.timeOrigin + performance.now();
      return { status: response.status, start, ack, body: await response.text() };
    },
    { method, path, body, extra },
  );
}

async function read<T>(a: Page, path: string): Promise<T> {
  const answer = await save(a, "GET", path, undefined);
  expect(answer.status, path).toBe(200);
  return JSON.parse(answer.body) as T;
}

// Packet 126: the live socket state of one browser context of B. The test routes the socket of
// each page of the context through it. `subscribed` holds the topics that the server confirmed on
// the current connection.
interface Live {
  socket: WebSocketRoute | null;
  server: WebSocketRoute | null;
  subscribed: Set<string>;
  resubscribed: Map<string, number>;
}

// Packet 126: one paint check in one page of B, on the topic of that page.
interface Watch {
  page: Page;
  live: Live;
  topic: string;
  check: string;
  target: { id: string; title?: string };
}

test("AT-130: live delivery from the saved acknowledgement in A to the paint in B", async ({ browser, baseURL }) => {
  test.skip(!TOKEN_A || !TOKEN_B || !BOARD || RESERVED.size === 0 || !TEAM || TEAM_RESERVED.size === 0, "only `make measure-at130` runs this measurement");
  const base = baseURL ?? "";
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  await signedIn(contextA, TOKEN_A, base);
  const plan = [...BOARD_PLAN, ...TASK_PLAN, ...TEAM_PLAN, ...TWO_BOARD_PLAN].map((step) => `${step.kind} ${step.mode}`);
  emit("PM-MEASURE-PLAN", Object.fromEntries([...new Set(plan)].map((name) => [name, plan.filter((p) => p === name).length])));

  // Event frames of every socket of B, with their time (diagnostics only).
  const frames: number[] = [];
  // Packet 081 (I3-05): the test adds one subscription of B to a team board on each project board
  // connection, so the hub screens every board event for a team board watcher. Its frames never
  // reach the page. Packet 126: the measured team board, which B opens (AC-18). The team of the
  // first reserved card can be a team that B does not open, and that subscription gets an error.
  const teamTopic = `team-board:${TEAM}`;
  const teamFrames: number[] = [];

  // The live socket of B passes through the test: it timestamps event frames (diagnostics only)
  // and can drop the connection for the reconnect changes (AT-130.7). Round 4 (finding 2): the
  // time (Node clock, ms) of the first `subscribed` of each topic after the last drop. A reconnect
  // change reads the time of its own topics only. Packet 126: a new connection of the context
  // starts with no confirmed topic, so a page that B opens again waits for its new subscription.
  async function observer(context: BrowserContext): Promise<Live> {
    const state: Live = { socket: null, server: null, subscribed: new Set(), resubscribed: new Map() };
    await signedIn(context, TOKEN_B, base);
    await context.addInitScript({ content: `window.pmSatisfied = ${satisfied.toString()};` });
    await context.addInitScript(installSocketTracker);
    await context.addInitScript(installWatcher);
    await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
      const upstream = route.connectToServer();
      const topics = new Map<string, string>();
      state.subscribed.clear();
      route.onMessage((message) => {
        const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
        if (sent.type === "subscribe") topics.set(String(sent.sub), String(sent.topic));
        upstream.send(message);
      });
      upstream.onMessage((message) => {
        const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
        const type = frame.type ?? "";
        if (frame.sub === TEAM_SUB) {
          if (type === "subscribed" || type === "error") console.log(`pm-measure-team-board ${type}`);
          else teamFrames.push(Date.now());
          return;
        }
        if (type === "subscribed" && teamTopic && topics.get(String(frame.sub)) === `project-board:${BOARD}`) {
          upstream.send(JSON.stringify({ type: "subscribe", sub: TEAM_SUB, topic: teamTopic }));
        }
        if (["column.changed", "task.changed", "task.left_board", "view.refetch"].includes(type)) frames.push(Date.now());
        if (type === "subscribed") {
          const topic = topics.get(String(frame.sub)) ?? "";
          state.subscribed.add(topic);
          if (!state.resubscribed.has(topic)) state.resubscribed.set(topic, Date.now());
        }
        route.send(message);
      });
      state.socket = route;
      state.server = upstream;
    });
    return state;
  }

  const liveB = await observer(contextB);
  const a = await contextA.newPage();
  const b = await contextB.newPage();
  await a.goto("/");
  await expect(a.getByText(/^Signed in as /)).toBeVisible();
  let counter = 0;

  // Finding 2: close both ends of the routed socket. Round 4: then wait until the page of B shows
  // its socket as CLOSED. The page time after that is the close time, on the clock of A's save.
  // Null when the page never confirms the close: the runner then reports the row. Packet 126: a
  // two-board change drops the socket of both pages. The close time is the later close.
  async function dropOne(page: Page, state: Live): Promise<number | null> {
    state.subscribed.clear();
    state.resubscribed.clear();
    await Promise.all([
      // Round 3 (finding 1): 1000, a normal close that the browser allows on both ends. The live
      // client reconnects after it with its backoff (web/src/live.ts, lost()).
      state.socket?.close({ code: 1000, reason: "measure" }),
      state.server?.close({ code: 1000, reason: "measure" }),
    ]);
    state.socket = null;
    return page.evaluate(async (limit) => {
      const sockets = (window as unknown as { pmSockets: WebSocket[] }).pmSockets;
      const last = sockets[sockets.length - 1];
      const wait = (ms: number) => new Promise((resolve) => AbortSignal.timeout(ms).addEventListener("abort", resolve));
      for (let waited = 0; last && last.readyState !== WebSocket.CLOSED && waited < limit; waited += 10) await wait(10);
      return last && last.readyState === WebSocket.CLOSED ? performance.timeOrigin + performance.now() : null;
    }, 5_000);
  }

  async function drop(watches: Watch[]): Promise<number | null> {
    const closed = await Promise.all(watches.map((watch) => dropOne(watch.page, watch.live)));
    return closed.some((at) => at === null) ? null : Math.max(...(closed as number[]));
  }

  async function routed(mode: Mode, pattern: RegExp, run: () => Promise<Saved>): Promise<Saved> {
    if (mode !== "delayed-request" && mode !== "delayed-response") return run();
    const handler = async (route: Route) => {
      if (route.request().method() === "GET") return route.continue();
      if (mode === "delayed-request") {
        await pause(DELAY_MS);
        return route.continue();
      }
      const response = await route.fetch();
      await pause(DELAY_MS);
      return route.fulfill({ response });
    };
    await contextA.route(pattern, handler);
    try {
      return await run();
    } finally {
      await contextA.unroute(pattern, handler);
    }
  }

  // One change: arm B, let A save, wait for the paint or the miss, and emit the sample.
  // B is live for a view when the server confirmed its topic on the current connection.
  async function live(topic: string, state: Live = liveB): Promise<void> {
    await expect.poll(() => state.subscribed.has(topic), { message: `subscribed ${topic}`, timeout: 60_000 }).toBe(true);
  }

  // Round 3 (finding 2): after a reconnect change, wait for the new subscription, but never stop
  // the sample. A missing subscription shows in the row (resubscribed null) and the runner reports it.
  async function relive(topic: string, state: Live): Promise<void> {
    for (let waited = 0; waited < 60_000 && !state.subscribed.has(topic); waited += 250) await pause(250);
  }

  function watch(topic: string, check: string, target: { id: string; title?: string }, page: Page = b, state: Live = liveB): Watch {
    return { page, live: state, topic, check, target };
  }

  // Packet 126: the paint of a change is the paint in the last page of B that shows it. A miss in
  // one page is a miss of the change.
  async function painted(watches: Watch[], key: string, ack: number): Promise<number | null> {
    const paints = await Promise.all(
      watches.map((one) =>
        one.page.evaluate(
          ({ key: k, ack: at, limit }) =>
            (window as unknown as { pmResult: (k: string, a: number, l: number) => Promise<number | null> }).pmResult(k, at, limit),
          { key, ack, limit: MISS_MS },
        ),
      ),
    );
    return paints.some((paint) => paint === null) ? null : Math.max(...(paints as number[]));
  }

  // Round 4 (finding 2): the first new `subscribed` of the topics of the change. For two pages,
  // the earlier one, so the reconnect window ends when the first page is live again.
  function reopenedAt(watches: Watch[]): number | null {
    const times = watches.map(({ live: state, topic }) => state.resubscribed.get(topic) ?? null);
    return times.some((at) => at === null) ? null : Math.min(...(times as number[]));
  }

  async function change(step: Step, watches: Watch[], act: () => Promise<Saved>, pattern: RegExp): Promise<boolean> {
    counter += 1;
    const key = `c${counter}`;
    for (const one of watches) {
      await one.page.evaluate(({ key: k, check: c, target: t }) => {
        (window as unknown as { pmArm: (...args: unknown[]) => void }).pmArm(k, c, t);
      }, { key, check: one.check, target: one.target });
    }
    const closed = step.mode === "reconnect" ? await drop(watches) : null;
    const saved = await routed(step.mode, pattern, act);
    if (saved.status >= 300) {
      emit("PM-MEASURE-REFUSED", { key, kind: step.kind, mode: step.mode, status: saved.status });
      for (const one of watches) {
        await one.page.evaluate((k) => (window as unknown as { pmDisarm: (k: string) => void }).pmDisarm(k), key);
      }
      return false;
    }
    emit("PM-MEASURE-SAVED", { key });
    // A miss (null) is a sample entry like a paint: the run goes on (AT-130.4).
    const paint = await painted(watches, key, saved.ack);
    if (step.mode === "reconnect") {
      for (const one of watches) await relive(one.topic, one.live);
    }
    const frame = frames.find((at) => at >= saved.start) ?? null;
    const reopened = step.mode === "reconnect" ? reopenedAt(watches) : null;
    emit("PM-MEASURE", { key, kind: step.kind, mode: step.mode, start: saved.start, ack: saved.ack, paint, frame, closed, resubscribed: reopened });
    await pause(PAUSE_MS);
    return true;
  }

  // A step that A cannot save in ATTEMPTS tries fails the run (finding 3).
  async function attempt(step: Step, run: () => Promise<boolean>): Promise<void> {
    for (let tries = 0; tries < ATTEMPTS; tries += 1) {
      if (await run()) return;
    }
    emit("PM-MEASURE-FAILED-STEP", { kind: step.kind, mode: step.mode, attempts: ATTEMPTS });
    throw new Error(`A could not save a ${step.kind} ${step.mode} change in ${ATTEMPTS} attempts`);
  }

  const todoOf = (page: Page) => page.evaluate(() => (window as unknown as { pmTodo: () => string[] }).pmTodo());
  const todo = () => todoOf(b);

  await test.step("B views the largest board", async () => {
    await b.goto(`/projects/${BOARD}`);
    await live(`project-board:${BOARD}`);
    await expect.poll(async () => (await todo()).filter((id) => RESERVED.has(id)).length, { timeout: 60_000 }).toBeGreaterThan(10);
  });

  const board = `project-board:${BOARD}`;
  const teamBoard = `team-board:${TEAM}`;
  const cardPattern = /\/api\/v1\/tasks\/[^/]+\/(move|reorder)$/;

  // Round 4 (finding 1): the cards come from the server, as A reads them, not from the view of B.
  // After a missed move, B can still show the moved card. The server shows it in In Progress.
  const serverTodo = async () => {
    const page = await read<{ items: { id: string }[] }>(a, `/api/v1/projects/${BOARD}/board/columns/todo?limit=200`);
    return page.items.map((item) => item.id).filter((id) => RESERVED.has(id));
  };
  // Packet 126: the reserved team cards in the To Do column of the team board, in team board order.
  const teamTodo = async () => {
    const path = `/api/v1/teams/${TEAM}/board/columns/todo?project=${BOARD}&limit=200`;
    const page = await read<{ items: { id: string }[] }>(a, path);
    return page.items.map((item) => item.id).filter((id) => TEAM_RESERVED.has(id));
  };
  // Packet 126: a move to the top of In Progress on the team board. The project board puts the
  // card at the bottom of In Progress (packet 044, DEC-27).
  const teamMoveBody = async (id: string) => {
    const task = await read<{ workflow_revision: number; scope_revision: number }>(a, `/api/v1/tasks/${id}`);
    return {
      status: "in_progress",
      expected_workflow_revision: task.workflow_revision,
      expected_scope_revision: task.scope_revision,
      drop: { board: "team", to: "top" },
    };
  };

  await test.step("project board changes: moves and reorders", async () => {
    const pattern = /\/api\/v1\/tasks\/[^/]+\/(move|reorder)$/;
    for (const step of BOARD_PLAN) {
      await attempt(step, async () => {
        const ids = await serverTodo();
        expect(ids.length, "reserved cards in the To Do column").toBeGreaterThan(6);
        if (step.kind === "reorder") {
          // A reserved card near the end of the first page of B: an earlier move cannot make it
          // the first card, and B shows the first 50 cards.
          const id = ids[Math.min(ids.length - 1, 39)];
          const body = { board: "project", column: "todo", to: "top" };
          return change(step, [watch(board, "top", { id })], () => save(a, "POST", `/api/v1/tasks/${id}/reorder`, body), pattern);
        }
        const id = ids[0];
        const task = await read<{ workflow_revision: number; scope_revision: number }>(a, `/api/v1/tasks/${id}`);
        const body = {
          status: "in_progress",
          expected_workflow_revision: task.workflow_revision,
          expected_scope_revision: task.scope_revision,
          drop: { board: "project", to: "top" }, // packet 044: the top of In Progress, so B shows it
        };
        return change(step, [watch(board, "moved", { id })], () => save(a, "POST", `/api/v1/tasks/${id}/move`, body), pattern);
      });
    }
  });

  await test.step("task detail changes: title edits", async () => {
    const tasks = (await serverTodo()).slice(0, 4);
    expect(tasks.length, "reserved tasks for the edits").toBe(4);
    for (const [index, step] of TASK_PLAN.entries()) {
      const id = tasks[Math.floor((index * tasks.length) / TASK_PLAN.length)];
      if (!b.url().endsWith(`/tasks/${id}`)) {
        await b.goto(`/tasks/${id}`);
        await live(`task:${id}`);
        await expect(b.getByRole("heading", { level: 2 })).toBeVisible();
      }
      const pattern = new RegExp(`/api/v1/tasks/${id}$`);
      await attempt(step, async () => {
        const detail = await save(a, "GET", `/api/v1/tasks/${id}`, undefined);
        expect(detail.status).toBe(200);
        const revision = (JSON.parse(detail.body) as { detail_revision: number }).detail_revision;
        const title = `Measure 033 edit ${counter + 1}`;
        const act = () => save(a, "PATCH", `/api/v1/tasks/${id}`, { title }, { "If-Match": `"${revision}"` });
        return change(step, [watch(`task:${id}`, "title", { id, title })], act, pattern);
      });
    }
  });

  // Packet 126 (AT-130.11): B views the team board. A moves reserved team cards to the top of In
  // Progress on the team board, and reorders them to the top of To Do there. The workload never
  // writes them and never reorders a team board.
  await test.step("team board changes: moves and reorders", async () => {
    await b.goto(`/teams/${TEAM}`);
    await live(teamBoard);
    await expect.poll(async () => (await todo()).length, { message: "cards on the team board", timeout: 60_000 }).toBeGreaterThan(10);
    for (const step of TEAM_PLAN) {
      await attempt(step, async () => {
        const ids = await teamTodo();
        expect(ids.length, "reserved team cards in the To Do column").toBeGreaterThan(6);
        if (step.kind === "team-reorder") {
          const id = ids[Math.min(ids.length - 1, 39)];
          const body = { board: "team", column: "todo", to: "top" };
          return change(step, [watch(teamBoard, "top", { id })], () => save(a, "POST", `/api/v1/tasks/${id}/reorder`, body), cardPattern);
        }
        const id = ids[0];
        const body = await teamMoveBody(id);
        return change(step, [watch(teamBoard, "moved", { id })], () => save(a, "POST", `/api/v1/tasks/${id}/move`, body), cardPattern);
      });
    }
  });

  // Packet 126 (AT-130.13): page B views the project board and page C of B views the team board.
  // A moves a reserved team card to the top of In Progress on the team board. The project board
  // puts it at the bottom of In Progress (packet 044), so page B checks that it left To Do. A first
  // lifts the card to the top of To Do on the project board, so page B shows it before the move.
  await test.step("two-board changes: moves that the project board and the team board show", async () => {
    const contextC = await browser.newContext();
    const liveC = await observer(contextC);
    const c = await contextC.newPage();
    await b.goto(`/projects/${BOARD}`);
    await live(board);
    await c.goto(`/teams/${TEAM}`);
    await live(teamBoard, liveC);
    await expect.poll(async () => (await todoOf(c)).length, { message: "cards on the team board", timeout: 60_000 }).toBeGreaterThan(10);
    for (const step of TWO_BOARD_PLAN) {
      await attempt(step, async () => {
        const ids = await teamTodo();
        expect(ids.length, "reserved team cards in the To Do column").toBeGreaterThan(0);
        const id = ids[0];
        // The setup write is not a sample entry. A refused lift counts as a failed attempt.
        const lift = { board: "project", column: "todo", to: "top" };
        if ((await save(a, "POST", `/api/v1/tasks/${id}/reorder`, lift)).status >= 300) return false;
        await expect.poll(async () => (await todo())[0], { message: "the lifted card on the project board", timeout: 60_000 }).toBe(id);
        await pause(PAUSE_MS);
        const body = await teamMoveBody(id);
        const watches = [watch(board, "left", { id }), watch(teamBoard, "moved", { id }, c, liveC)];
        return change(step, watches, () => save(a, "POST", `/api/v1/tasks/${id}/move`, body), cardPattern);
      });
    }
    await contextC.close();
  });

  console.log(`pm-measure-team-board frames ${teamFrames.length}`); // packet 081
  await contextA.close();
  await contextB.close();
});
