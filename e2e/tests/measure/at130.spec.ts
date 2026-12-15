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
import { type BrowserContext, type Page, type Route, type WebSocketRoute, expect, test } from "@playwright/test";

declare const process: { env: Record<string, string | undefined> };

const TOKEN_A = process.env.PM_E2E_TOKEN_A ?? "";
const TOKEN_B = process.env.PM_E2E_TOKEN_B ?? "";
const BOARD = process.env.PM_E2E_BOARD ?? "";
const SCALE = Number(process.env.PM_E2E_CHANGES ?? "100") / 100;
const SESSION_COOKIE = "__Host-session";
const MISS_MS = 10_000; // no paint within 10 seconds: a miss over one second (AT-130.4)
const DELAY_MS = 750; // the delayed request (AT-130.10) and the delayed response (AT-130.5)
const PAUSE_MS = 300; // between two changes: the refetch debounce of the web client (DEC-31.4)

type Mode = "normal" | "reconnect" | "delayed-request" | "delayed-response";
type Kind = "move" | "reorder" | "edit";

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

function pause(ms: number): Promise<void> {
  return new Promise((resolve) => AbortSignal.timeout(ms).addEventListener("abort", () => resolve()));
}

function emit(tag: string, value: unknown): void {
  console.log(`${tag} ${JSON.stringify(value)}`);
}

// The watcher of B. It runs in every document of B. Each watch is armed before A saves and
// resolves with the paint time, or null after MISS_MS.
function installWatcher(): void {
  type Check = () => boolean;
  const scope = window as unknown as Record<string, unknown>;
  const pending: Record<string, Promise<number | null>> = {};
  const now = () => performance.timeOrigin + performance.now();
  const todo = (): string[] => {
    const heading = document.getElementById("column-todo");
    const section = heading?.closest("section");
    if (!section) return [];
    return Array.from(section.getElementsByTagName("li")).map((item) => {
      const link = item.getElementsByTagName("a")[0];
      return link ? (link.getAttribute("href") ?? "").split("/").pop() ?? "" : "";
    });
  };
  const checks: Record<string, (id: string, extra: { before?: number; title?: string }) => Check> = {
    left: (id) => () => document.getElementById("column-todo") !== null && !todo().includes(id),
    up: (id, extra) => () => {
      const index = todo().indexOf(id);
      return index >= 0 && index < (extra.before ?? 0);
    },
    title: (_id, extra) => () => (document.getElementById("task-heading")?.textContent ?? "").startsWith(extra.title ?? "\u0000"),
  };
  scope.pmTodo = todo;
  scope.pmArm = (key: string, check: string, id: string, extra: { before?: number; title?: string }, limit: number) => {
    const ready = checks[check](id, extra);
    pending[key] = new Promise<number | null>((resolve) => {
      let done = false;
      const finish = (value: number | null) => {
        if (done) return;
        done = true;
        observer.disconnect();
        resolve(value);
      };
      const observer = new MutationObserver(() => {
        if (!done && ready()) requestAnimationFrame(() => finish(now()));
      });
      observer.observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true });
      AbortSignal.timeout(limit).addEventListener("abort", () => finish(null));
    });
  };
  scope.pmResult = (key: string) => pending[key];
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

test("AT-130: live delivery from the saved acknowledgement in A to the paint in B", async ({ browser, baseURL }) => {
  test.skip(!TOKEN_A || !TOKEN_B || !BOARD, "only `make measure-at130` runs this measurement");
  const base = baseURL ?? "";
  const contextA = await browser.newContext();
  const contextB = await browser.newContext();
  await signedIn(contextA, TOKEN_A, base);
  await signedIn(contextB, TOKEN_B, base);
  await contextB.addInitScript(installWatcher);

  // The live socket of B passes through the test: it timestamps event frames (diagnostics only)
  // and can drop the connection for the reconnect changes (AT-130.7).
  let socket: WebSocketRoute | null = null;
  let server: WebSocketRoute | null = null;
  const frames: number[] = [];
  // The topics of B that the server confirmed with `subscribed` on the current connection.
  const subscribed = new Set<string>();
  await contextB.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const upstream = route.connectToServer();
    const topics = new Map<string, string>();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe") topics.set(String(sent.sub), String(sent.topic));
      upstream.send(message);
    });
    upstream.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
      const type = frame.type ?? "";
      if (["column.changed", "task.changed", "task.left_board", "view.refetch"].includes(type)) frames.push(Date.now());
      if (type === "subscribed") subscribed.add(topics.get(String(frame.sub)) ?? "");
      route.send(message);
    });
    socket = route;
    server = upstream;
  });

  const a = await contextA.newPage();
  const b = await contextB.newPage();
  await a.goto("/");
  await expect(a.getByText(/^Signed in as /)).toBeVisible();
  let counter = 0;

  async function drop(): Promise<number> {
    const dropped = Date.now();
    (socket as WebSocketRoute | null)?.close({ code: 1001, reason: "measure" });
    (server as WebSocketRoute | null)?.close({ code: 1001, reason: "measure" });
    socket = null;
    subscribed.clear();
    return dropped;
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
  async function live(topic: string): Promise<void> {
    await expect.poll(() => subscribed.has(topic), { message: `subscribed ${topic}`, timeout: 60_000 }).toBe(true);
  }

  async function change(step: Step, topic: string, check: string, id: string, extra: Record<string, unknown>, act: () => Promise<Saved>, pattern: RegExp): Promise<boolean> {
    counter += 1;
    const key = `c${counter}`;
    await b.evaluate(({ key: k, check: c, id: target, extra: e, limit }) => {
      (window as unknown as { pmArm: (...args: unknown[]) => void }).pmArm(k, c, target, e, limit);
    }, { key, check, id, extra, limit: MISS_MS * 2 });
    const dropped = step.mode === "reconnect" ? await drop() : null;
    const saved = await routed(step.mode, pattern, act);
    if (saved.status >= 300) {
      emit("PM-MEASURE-REFUSED", { key, kind: step.kind, mode: step.mode, status: saved.status });
      return false;
    }
    emit("PM-MEASURE-SAVED", { key });
    const painted = await b.evaluate(async ({ key: k, ack, limit }) => {
      const value = await (window as unknown as { pmResult: (k: string) => Promise<number | null> }).pmResult(k);
      return value !== null && value - ack > limit ? null : value;
    }, { key, ack: saved.ack, limit: MISS_MS });
    const frame = frames.find((at) => at >= saved.start) ?? null;
    emit("PM-MEASURE", { key, kind: step.kind, mode: step.mode, start: saved.start, ack: saved.ack, paint: painted, frame, dropped });
    if (step.mode === "reconnect") await live(topic);
    await pause(PAUSE_MS);
    return true;
  }

  const todo = () => b.evaluate(() => (window as unknown as { pmTodo: () => string[] }).pmTodo());

  await test.step("B views the largest board", async () => {
    await b.goto(`/projects/${BOARD}`);
    await live(`project-board:${BOARD}`);
    await expect.poll(async () => (await todo()).length, { timeout: 60_000 }).toBeGreaterThan(10);
  });

  await test.step("project board changes: moves and reorders", async () => {
    for (const step of BOARD_PLAN) {
      for (let attempt = 0; attempt < 3; attempt += 1) {
        const ids = await todo();
        const pattern = /\/api\/v1\/tasks\/[^/]+\/(move|reorder)$/;
        let done: boolean;
        if (step.kind === "reorder") {
          const id = ids[5];
          done = await change(step, `project-board:${BOARD}`, "up", id, { before: 5 }, () => save(a, "POST", `/api/v1/tasks/${id}/reorder`, { board: "project", column: "todo", to: "top" }), pattern);
        } else {
          const id = ids[1];
          const task = await read<{ workflow_revision: number; scope_revision: number }>(a, `/api/v1/tasks/${id}`);
          const body = { status: "in_progress", expected_workflow_revision: task.workflow_revision, expected_scope_revision: task.scope_revision };
          done = await change(step, `project-board:${BOARD}`, "left", id, {}, () => save(a, "POST", `/api/v1/tasks/${id}/move`, body), pattern);
        }
        if (done) break;
      }
    }
  });

  await test.step("task detail changes: title edits", async () => {
    const tasks = (await todo()).slice(0, 4);
    for (const [index, step] of TASK_PLAN.entries()) {
      const id = tasks[Math.floor((index * tasks.length) / TASK_PLAN.length)];
      if (!b.url().endsWith(`/tasks/${id}`)) {
        await b.goto(`/tasks/${id}`);
        await live(`task:${id}`);
        await expect(b.getByRole("heading", { level: 2 })).toBeVisible();
      }
      const pattern = new RegExp(`/api/v1/tasks/${id}$`);
      for (let attempt = 0; attempt < 3; attempt += 1) {
        const detail = await save(a, "GET", `/api/v1/tasks/${id}`, undefined);
        expect(detail.status).toBe(200);
        const revision = (JSON.parse(detail.body) as { detail_revision: number }).detail_revision;
        const title = `Measure 033 edit ${counter + 1}`;
        const act = () => save(a, "PATCH", `/api/v1/tasks/${id}`, { title }, { "If-Match": `"${revision}"` });
        if (await change(step, `task:${id}`, "title", id, { title }, act, pattern)) break;
      }
    }
  });

  await contextA.close();
  await contextB.close();
});
