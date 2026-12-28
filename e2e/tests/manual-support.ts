// Packet 063: shared steps of the automated manual sessions (docs/reviews/increment-2-manual-
// sessions.md, M1 to M5 and M7). Each test builds its own project with unique names, so no test
// reads the demo data or the data of another test.
import { type Browser, type BrowserContext, type Locator, type Page, type Request, type Route, expect } from "@playwright/test";

import { type SyntheticUser, card, column, escapeRegExp, openJson, signIn } from "./support";

export type Status = "todo" | "in_progress" | "blocked" | "done";

export interface Task {
  id: string;
  display_id: string;
  title: string;
}

export interface Project {
  id: string;
  name: string;
  tasks: Record<string, Task>;
}

export interface Layout {
  todo?: string[];
  in_progress?: string[];
  blocked?: string[];
  // Round 4: the Done column, as in the set-up of the manual script.
  done?: string[];
  // A title in this list gets the team Data. Every other task gets the team Platform.
  data?: string[];
}

let counter = 0;

// A short unique word for the names of one test. A task title never holds a project name, and a
// project name never holds a task title (the leak checks of AT-108 read both).
export function stamp(): string {
  counter += 1;
  return `${Date.now().toString(36)}${counter}`;
}

// One API call in the page, with the CSRF token of the session, as live-board.spec.ts does.
export async function api(
  page: Page,
  method: string,
  path: string,
  body?: unknown,
  ifMatch?: number,
): Promise<Record<string, unknown>> {
  const answer = await page.evaluate(
    async ({ method: verb, path: target, body: payload, ifMatch: revision }) => {
      const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
      const headers: Record<string, string> = { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token };
      if (revision !== undefined) {
        headers["If-Match"] = `"${revision}"`;
      }
      const init: RequestInit = { method: verb, headers };
      if (payload !== undefined) {
        init.body = JSON.stringify(payload);
      }
      const response = await fetch(target, init);
      const text = await response.text();
      return { status: response.status, body: text === "" ? {} : (JSON.parse(text) as Record<string, unknown>) };
    },
    { method, path, body, ifMatch },
  );
  expect(answer.status, `${method} ${path}`).toBeLessThan(300);
  return answer.body;
}

async function teamIds(page: Page): Promise<Record<string, string>> {
  const teams = await openJson<{ items: { id: string; name: string }[] }>(page, "/api/v1/teams?limit=200");
  return Object.fromEntries(teams.items.map((team) => [team.name, team.id]));
}

// A new organisation project with tasks in To Do, in the order given, then moved to their columns.
export async function seedProject(page: Page, name: string, layout: Layout): Promise<Project> {
  const project = await api(page, "POST", "/api/v1/projects", {
    name,
    priority: "medium",
    visibility: "organisation",
  });
  const teams = await teamIds(page);
  const projectId = String(project.id);
  const tasks: Record<string, Task> = {};
  const moves: [string, Status][] = [];
  for (const status of ["todo", "in_progress", "blocked", "done"] as const) {
    for (const title of layout[status] ?? []) {
      const team = layout.data?.includes(title) ? "Data" : "Platform";
      const created = await api(page, "POST", "/api/v1/tasks", { title, team_id: teams[team], project_id: projectId });
      tasks[title] = { id: String(created.id), display_id: String(created.display_id), title };
      if (status !== "todo") {
        moves.push([title, status]);
      }
    }
  }
  for (const [title, status] of moves) {
    await moveTask(page, tasks[title].id, status);
  }
  return { id: projectId, name, tasks };
}

// A move through the API with the current revisions of the task.
export async function moveTask(page: Page, taskId: string, status: Status): Promise<void> {
  const task = await openJson<Record<string, number>>(page, `/api/v1/tasks/${taskId}`);
  await api(page, "POST", `/api/v1/tasks/${taskId}/move`, {
    status,
    expected_workflow_revision: task.workflow_revision,
    expected_scope_revision: task.scope_revision,
  });
}

// A title change through the API with the current detail revision of the task.
export async function renameTask(page: Page, taskId: string, title: string): Promise<void> {
  const task = await openJson<Record<string, number>>(page, `/api/v1/tasks/${taskId}`);
  await api(page, "PATCH", `/api/v1/tasks/${taskId}`, { title }, task.detail_revision);
}

export const WIDE = { width: 1280, height: 900 };
export const PHONE = { width: 375, height: 812 };

// A new browser context with one signed-in page. `viewport` gives the CSS pixel size. `setup`
// runs on the context before its page opens, for example to route the live socket.
export async function signedInPage(
  browser: Browser,
  person: SyntheticUser,
  viewport = WIDE,
  setup?: (context: BrowserContext) => Promise<void>,
): Promise<{ context: BrowserContext; page: Page }> {
  const context = await browser.newContext({ viewport });
  await setup?.(context);
  const page = await context.newPage();
  await signIn(page, person);
  return { context, page };
}

// Open a board by its address and wait until its cards show.
export async function openBoard(page: Page, project: Project): Promise<void> {
  await page.goto(`/projects/${project.id}`);
  const heading = new RegExp(`^${escapeRegExp(project.name)} \\(P-\\d+\\)$`);
  await expect(page.getByRole("heading", { level: 2, name: heading })).toBeVisible();
}

// The board is idle: no board request runs or waits. While background work runs, the controls
// keep the focus but ignore an action (packet 029), so a test acts only on an idle board.
export async function waitIdle(page: Page): Promise<void> {
  const refresh = page.getByRole("button", { name: "Refresh" });
  await expect(refresh).toBeEnabled();
  // Board.tsx renders aria-disabled only during background work, so idle means no attribute.
  await expect(refresh).not.toHaveAttribute("aria-disabled");
}

// The titles of a column in board order. The title of each card is its only link.
export function titlesOf(page: Page, label: string): Promise<string[]> {
  return column(page, label).getByRole("link").allInnerTexts();
}

export function moveButton(page: Page, from: string, title: string, to: string): Locator {
  return card(column(page, from), title)
    .getByRole("group", { name: /^Move T-\d+ to$/ })
    .getByRole("button", { name: to, exact: true });
}

export type Reorder = "up" | "down" | "to top" | "to bottom";

export function reorderButton(page: Page, from: string, title: string, action: Reorder): Locator {
  return card(column(page, from), title).getByRole("button", { name: new RegExp(`^Move T-\\d+ ${action}$`) });
}

export interface Controls {
  count: number;
  // True only when the card has at least one button and every button is visible.
  visible: boolean;
  disabled: boolean;
}

// The buttons of a card: their number, and whether all are visible and all are off. An empty list
// gives false for both, so a card that lost its controls never counts as pending. Packet 105: a
// running write makes the card buttons inactive (aria-disabled) and not disabled, so the focused
// button keeps the focus (spec 063, item 1). Both count as off.
export function controlsOf(locator: Locator): Promise<Controls> {
  return locator.getByRole("button").evaluateAll((buttons) => ({
    count: buttons.length,
    visible: buttons.length > 0 && buttons.every((button) => (button as HTMLElement).checkVisibility()),
    disabled:
      buttons.length > 0 &&
      buttons.every((button) => (button as HTMLButtonElement).disabled || button.getAttribute("aria-disabled") === "true"),
  }));
}

// The controls of a card before an action: at least one, all visible and none disabled. The
// result is the count that every sample of the pending state must keep.
export async function readyControls(locator: Locator): Promise<number> {
  // A board load disables every card button by design, so the count waits for an idle board.
  await waitIdle(locator.page());
  const controls = await controlsOf(locator);
  expect(controls.count, "the card has controls before the action").toBeGreaterThan(0);
  expect(controls.visible, "every control of the card is visible").toBe(true);
  expect(
    await locator.getByRole("button").evaluateAll((buttons) => buttons.some((button) => (button as HTMLButtonElement).disabled)),
    "no control of the card is disabled before the action",
  ).toBe(false);
  return controls.count;
}

// The stored order of the cards of one column, read from the API (the server state).
export async function storedTitles(page: Page, projectId: string, status: Status): Promise<string[]> {
  const board = await openJson<{ columns: { status: string; items: { title: string }[] }[] }>(
    page,
    `/api/v1/projects/${projectId}/board?done=recent`,
  );
  const found = board.columns.find((each) => each.status === status);
  expect(found, `the column ${status} of the stored board`).toBeDefined();
  return found?.items.map((item) => item.title) ?? [];
}

// The names of every stored project that the user reads, over every page of the list.
export async function storedProjectNames(page: Page): Promise<string[]> {
  const names: string[] = [];
  let cursor: string | null = null;
  do {
    const query: string = cursor === null ? "" : `&cursor=${encodeURIComponent(cursor)}`;
    const answer: { items: { name: string }[]; next_cursor: string | null } = await openJson(page, `/api/v1/projects?limit=100${query}`);
    names.push(...answer.items.map((item) => item.name));
    cursor = answer.next_cursor;
  } while (cursor !== null);
  return names;
}

// Round 5: the card titles of all four columns, in board order. "The board stays still" compares
// the whole board, not one column.
export function boardColumns(page: Page): Promise<string[][]> {
  return Promise.all(["To Do", "In Progress", "Blocked", "Done"].map((label) => titlesOf(page, label)));
}

// Round 5: the messages that confirm a write, as they show on the screen. Each pattern needs a
// display ID or a fixed phrase, so a task title or a project name of the test data cannot match.
export const CONFIRMATIONS = [/\bSaved\./, /The move is saved\./, /\bT-\d+ moved\b/, /\bTask T-\d+ created\./, /\bProject P-\d+ created:/];
// The conflict messages of M5, for the conflict rows.
export const CONFLICT_MESSAGES = [/This task changed\./, /This card moved\./, /This task changed while you edited it\./];

// Round 5: the patterns that match the visible text of the page (innerText leaves out hidden text).
export async function visibleMatches(page: Page, patterns: RegExp[]): Promise<string[]> {
  const text = await page.evaluate(() => document.body.innerText);
  return patterns.filter((pattern) => pattern.test(text)).map(String);
}

// Every text of the role=status regions of the page, joined. A confirmation shows here.
export async function statusText(page: Page): Promise<string> {
  return (await page.getByRole("status").allInnerTexts()).join(" | ");
}

// The board notice (the first status region after the filter bar holds it). It names a task.
export function notice(page: Page, text: string | RegExp): Locator {
  return page.getByRole("status").filter({ hasText: text });
}

// Packet 063: the observation window of a negative check, for example "the board does not
// change during the drag". It samples the state every 200 ms for `ms` milliseconds and returns
// every sample. The window is the check itself, not a wait for the application.
export async function observeFor(ms: number, sample: () => Promise<string>): Promise<string[]> {
  const seen: string[] = [];
  const start = Date.now();
  await expect
    .poll(
      async () => {
        seen.push(await sample());
        return Date.now() - start;
      },
      { timeout: ms + 15_000, intervals: [200] },
    )
    .toBeGreaterThanOrEqual(ms);
  return seen;
}

export interface Held {
  // Resolves when the browser sent the request that the test holds.
  reached: Promise<Request>;
  release: () => void;
  count: () => number;
  stop: () => Promise<void>;
}

// Hold every API request that `matches` until the test releases it. `answer` replaces the
// default, which sends the request on to the server. Every matching request gets the same answer,
// so a second write never passes the stub. `count()` gives the number of matching requests, and
// a test that expects one write checks that it is 1.
export async function holdRequest(
  page: Page,
  matches: (request: Request) => boolean,
  answer: (route: Route) => Promise<void> = (route) => route.continue(),
): Promise<Held> {
  let release: () => void = () => undefined;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  let arrived: (request: Request) => void = () => undefined;
  const reached = new Promise<Request>((resolve) => {
    arrived = resolve;
  });
  let seen = 0;
  const handler = async (route: Route) => {
    if (!matches(route.request())) {
      await route.fallback();
      return;
    }
    seen += 1;
    arrived(route.request());
    await gate;
    await answer(route);
  };
  await page.route("**/api/v1/**", handler);
  return { reached, release: () => release(), count: () => seen, stop: () => page.unroute("**/api/v1/**", handler) };
}

// A request matcher: the HTTP method and a pattern of the path.
export function request(method: string, path: RegExp): (request: Request) => boolean {
  return (sent) => sent.method() === method && path.test(new URL(sent.url()).pathname);
}

// A stubbed 403 answer in the problem format of the API. The server never sees the write.
export function forbidden(route: Route): Promise<void> {
  return route.fulfill({
    status: 403,
    contentType: "application/problem+json",
    body: JSON.stringify({ type: "forbidden", title: "Forbidden", status: 403 }),
  });
}

export interface BoardReads {
  count: () => number;
  // The time (Date.now() of the test) of the last board read, or 0.
  last: () => number;
}

// Record every board read of a page: the full board and the column reads. Packet 081: the team
// board reads too, because the team board is live.
export function recordBoardReads(page: Page): BoardReads {
  let reads = 0;
  let last = 0;
  page.on("request", (sent) => {
    const path = new URL(sent.url()).pathname;
    if (sent.method() === "GET" && /\/api\/v1\/(projects|teams)\/[^/]+\/board(\/columns\/[a-z_]+)?$/.test(path)) {
      reads += 1;
      last = Date.now();
    }
  });
  return { count: () => reads, last: () => last };
}

// The live socket of the context passes through the test unchanged. The result gives the time
// (Date.now() of the test) of the last board frame that reached the page, or 0.
export async function watchBoardFrames(context: BrowserContext): Promise<() => number> {
  let last = 0;
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const server = route.connectToServer();
    route.onMessage((message) => server.send(message));
    server.onMessage((message) => {
      const type = (JSON.parse(String(message)) as { type?: string }).type;
      if (type === "column.changed" || type === "task.left_board") {
        last = Date.now();
      }
      route.send(message);
    });
  });
  return () => last;
}

export type Settle = (since: number) => Promise<void>;

// A signed-in page whose board frames and board reads the test watches. `settle(since)` waits
// until the board reloaded after a frame that came after `since`, and is idle. `quiet()` waits
// for a quiet board (packet 143).
export async function settledPage(
  browser: Browser,
  person: SyntheticUser,
  viewport = WIDE,
  setup?: (context: BrowserContext) => Promise<void>,
): Promise<{ context: BrowserContext; page: Page; settle: Settle; quiet: () => Promise<void> }> {
  let lastFrame: () => number = () => 0;
  const signed = await signedInPage(browser, person, viewport, async (context) => {
    lastFrame = await watchBoardFrames(context);
    await setup?.(context);
  });
  const reads = recordBoardReads(signed.page);
  return {
    ...signed,
    settle: (since) => settleAfterWrite(signed.page, () => lastFrame(), reads, since),
    quiet: () => waitQuiet(signed.page, () => lastFrame(), reads),
  };
}

// Packet 143: `waitIdle` sees only a reload that runs. A board frame starts its reload 300 ms
// later (useLiveBoard.ts), so an idle board can still have a reload due. A quiet board had no
// board frame and no board read for one second, and is idle.
export async function waitQuiet(page: Page, lastFrame: () => number, reads: BoardReads): Promise<void> {
  const quiet = () => Date.now() - Math.max(lastFrame(), reads.last());
  await expect.poll(quiet, { message: "a quiet board" }).toBeGreaterThanOrEqual(1_000);
  await waitIdle(page);
}

// Packet 143: click a control that sends one write, and return the request. A click during a
// background reload does nothing (packet 029). Then no request goes, and the test clicks again
// on a quiet board, at most `tries` times. A sent request is never clicked again.
export async function clickUntilSent(
  page: Page,
  control: Locator,
  matches: (request: Request) => boolean,
  quiet: () => Promise<void>,
  tries = 3,
): Promise<Request> {
  for (let attempt = 1; ; attempt += 1) {
    const sent = page.waitForRequest(matches, { timeout: 3_000 }).catch(() => null);
    await control.click();
    const found = await sent;
    if (found !== null) {
      return found;
    }
    expect(attempt, "clicks that sent no request").toBeLessThan(tries);
    await quiet();
  }
}

// After a write of the page itself: its own board frame comes back, and 300 ms later the board
// reloads in the background. During that reload the controls ignore an action. So the test waits
// for a frame after `since`, then for a board read after that frame, then for an idle board.
export async function settleAfterWrite(page: Page, lastFrame: () => number, reads: BoardReads, since: number): Promise<void> {
  await expect.poll(() => lastFrame(), { message: "the board frame of the own write" }).toBeGreaterThan(since);
  await expect.poll(() => reads.last() > lastFrame(), { message: "the board read after the frame" }).toBe(true);
  await waitIdle(page);
}
