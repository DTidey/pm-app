// Packet 095 (spec 065 build plan row I3-22): AT-101 as written, the project-link case, in the
// browser. Task T of the restricted project Private budget is on the Platform team board. The
// owner reads T and watches the board in four tabs. Tab 1 loaded T. Tab 2 has a project filter
// that excludes T. Tab 3 did not load the page that holds T. Tab 4 loaded T and then reconnects.
// The contributor, a member of Platform without access to Private budget, is watcher 5. The admin
// moves T to Finance review, which neither the owner nor the contributor reads. Every live frame
// passes through the test, so the test checks what each watcher received.
// `api/tests/test_live_at101.py` holds the server cases and the N-005 reconnect case.
import { type Page, type WebSocketRoute, expect, test } from "@playwright/test";

import { USERS, card, column, openJson, signIn } from "./support";

const RUN = Date.now().toString(36);
const TITLE = `AT-101 task T ${RUN}`;
const AFTER = `AT-101 after ${RUN}`;
const OPEN = `AT-101 open ${RUN}`;
const LIVE = /\/api\/v1\/live$/;

interface Created {
  id: string;
}

interface Named {
  id: string;
  name: string;
}

// The live frames of one tab, one list for each connection, and the routes to close them.
interface Recorder {
  frames: string[][];
  close: () => Promise<void>;
}

// One API write in the page, with the CSRF token of the session and no user-action marker.
async function write(page: Page, path: string, body: unknown, ifMatch?: number): Promise<Created> {
  const answer = await page.evaluate(
    async ({ path: target, body: payload, ifMatch: revision }) => {
      const me = (await (await fetch("/api/v1/me")).json()) as { csrf_token: string };
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
        "X-PM-CSRF-Token": me.csrf_token,
      };
      if (revision !== undefined) {
        headers["If-Match"] = `"${revision}"`;
      }
      const response = await fetch(target, { method: "POST", headers, body: JSON.stringify(payload) });
      return { status: response.status, body: (await response.json()) as Created };
    },
    { path, body, ifMatch },
  );
  expect(answer.status, `POST ${path}`).toBeLessThan(300);
  return answer.body;
}

// Pass every frame of the tab through the test and record the frames of the server.
async function record(page: Page): Promise<Recorder> {
  const recorder: Recorder = { frames: [], close: async () => undefined };
  let open: { route: WebSocketRoute; server: WebSocketRoute } | null = null;
  await page.routeWebSocket(LIVE, (route) => {
    const frames: string[] = [];
    recorder.frames.push(frames);
    const server = route.connectToServer();
    server.onMessage((message) => {
      frames.push(String(message));
      route.send(message);
    });
    open = { route, server };
  });
  recorder.close = async () => {
    const current = open as { route: WebSocketRoute; server: WebSocketRoute } | null;
    expect(current, "an open live connection").not.toBeNull();
    await current?.server.close();
    await current?.route.close({ code: 1012, reason: "closed by the test" });
  };
  return recorder;
}

function departures(frames: string[], taskId: string): number {
  return frames.filter((text) => {
    const parsed = JSON.parse(text) as { type?: string; task_id?: string };
    return parsed.type === "task.left_board" && parsed.task_id === taskId;
  }).length;
}

async function total(page: Page, label: string): Promise<number> {
  const text = await column(page, label).getByRole("heading", { level: 3 }).innerText();
  return Number(/\((\d+)\)$/.exec(text)?.[1] ?? Number.NaN);
}

// Select Load more in To Do until the column holds the card or has no next page.
async function loadUntil(page: Page, title: string | null): Promise<void> {
  const more = page.getByRole("button", { name: "Load more in To Do" });
  for (let pages = 0; pages < 20; pages += 1) {
    if (title !== null && (await card(column(page, "To Do"), title).count()) > 0) {
      return;
    }
    if ((await more.count()) === 0) {
      return;
    }
    const before = await column(page, "To Do").getByRole("listitem").count();
    await more.click();
    await expect.poll(() => column(page, "To Do").getByRole("listitem").count()).toBeGreaterThan(before);
  }
}

// The status of a GET in the page, with the session of the page.
async function statusOf(page: Page, path: string): Promise<number> {
  return page.evaluate(async (target) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    return (await fetch(target, { cache: "no-store", headers: { "X-PM-CSRF-Token": me.csrf_token } })).status;
  }, path);
}

async function openBoard(page: Page, path: string): Promise<void> {
  await page.goto(path);
  await expect(page.getByText("Live", { exact: true })).toBeVisible();
}

test("AT-101: task T leaves the team board of four watchers, and watcher 5 sees nothing of it", async ({
  browser,
}) => {
  const contexts = [await browser.newContext(), await browser.newContext(), await browser.newContext()];
  const [adminContext, ownerContext, fifthContext] = contexts;
  try {
    const admin = await adminContext.newPage();
    const tabs = [await ownerContext.newPage(), await ownerContext.newPage(), await ownerContext.newPage(), await ownerContext.newPage()];
    const fifth = await fifthContext.newPage();
    const recorders = await Promise.all([...tabs, fifth].map((page) => record(page)));

    const setup = await test.step("the admin places T at the bottom of a To Do column of more than one page", async () => {
      await signIn(admin, USERS.admin);
      await signIn(tabs[0], USERS.owner);
      await signIn(fifth, USERS.contributor);
      const teams = await openJson<{ items: Named[] }>(admin, "/api/v1/teams?limit=200");
      const projects = await openJson<{ items: Named[] }>(admin, "/api/v1/projects?limit=200");
      const find = (items: Named[], name: string) => items.find((item) => item.name === name)?.id ?? "";
      const ids = {
        team: find(teams.items, "Platform"),
        restricted: find(projects.items, "Private budget"),
        destination: find(projects.items, "Finance review"),
        open: find(projects.items, "Intranet refresh"),
      };
      expect(Object.values(ids).every(Boolean), "the fixture team and projects").toBe(true);
      // The first To Do page of the owner, as the board screen reads it (the server page size).
      const firstPage = async () =>
        (
          await openJson<{ columns: { status: string; items: { id: string }[]; next_cursor: string | null }[] }>(
            tabs[0],
            `/api/v1/teams/${ids.team}/board`,
          )
        ).columns.find((item) => item.status === "todo");
      // Filler cards exist for watcher 3 only: AT-101 needs T on a To Do page that the board did
      // not load, so the To Do column of the owner must have a next page before T is added at the
      // bottom. The loop adds one readable Intranet refresh card at a time until the first page
      // has a next cursor: the server page size (50, DEFAULT_LIMIT) plus one, minus the To Do cards
      // that the owner already sees. So it adds at most 51, and none when the column already has a
      // next page. They stay in the throwaway database, and no later project counts them.
      for (let n = 0; (await firstPage())?.next_cursor === null; n += 1) {
        await write(admin, "/api/v1/tasks", { title: `AT-101 filler ${RUN} ${n}`, team_id: ids.team, project_id: ids.open });
      }
      await write(admin, "/api/v1/tasks", { title: OPEN, team_id: ids.team, project_id: ids.open });
      const task = await write(admin, "/api/v1/tasks", { title: TITLE, team_id: ids.team, project_id: ids.restricted });
      const page = await firstPage();
      expect(page?.next_cursor, "a next To Do page").not.toBeNull();
      expect(page?.items.map((item) => item.id), "the first To Do page of the owner").not.toContain(task.id);
      expect(await statusOf(fifth, `/api/v1/tasks/${task.id}`), "watcher 5 cannot read T").toBe(404);
      return { ...ids, task: task.id };
    });
    const boardPath = `/teams/${setup.team}`;

    await test.step("watchers 1-4 and watcher 5 open the Platform team board", async () => {
      await openBoard(tabs[0], boardPath);
      await loadUntil(tabs[0], TITLE);
      await expect(card(column(tabs[0], "To Do"), TITLE)).toBeVisible(); // watcher 1 loaded T
      // Watcher 2: the filter is active and excludes T. Tab 1 shows T without the filter, so this
      // tab loads every filtered page: without the filter, T is on one of them.
      await openBoard(tabs[1], `${boardPath}?project=${setup.open}`);
      await expect(tabs[1].getByText(/A project filter shows project work only\./)).toBeVisible();
      await expect.poll(() => total(tabs[1], "To Do")).toBeLessThan(await total(tabs[0], "To Do"));
      await loadUntil(tabs[1], null);
      await expect(tabs[1].getByRole("button", { name: "Load more in To Do" })).toHaveCount(0);
      await expect(card(column(tabs[1], "To Do"), OPEN)).toBeVisible(); // a card of the filter shows
      await expect(tabs[1].getByText(TITLE)).toHaveCount(0);
      await openBoard(tabs[2], boardPath);
      await expect(tabs[2].getByRole("button", { name: "Load more in To Do" })).toBeVisible();
      await expect(tabs[2].getByText(TITLE)).toHaveCount(0); // watcher 3: the page of T is not loaded
      await openBoard(tabs[3], boardPath);
      await loadUntil(tabs[3], TITLE);
      await expect(card(column(tabs[3], "To Do"), TITLE)).toBeVisible(); // watcher 4 loaded T
      await openBoard(fifth, boardPath);
    });

    const unloaded = await total(tabs[2], "To Do");
    // The board connection of watcher 5. An earlier page before the board has its own connection.
    const fifthConnections = recorders[4].frames.length;

    await test.step("the admin moves T to Finance review: watchers 1-4 each receive the departure", async () => {
      const options = await openJson<{
        detail_revision: number;
        destinations: { project: { id: string }; preview_token: string }[];
      }>(admin, `/api/v1/tasks/${setup.task}/project-link-options`);
      const token = options.destinations.find((item) => item.project.id === setup.destination)?.preview_token;
      expect(token, "the preview token of Finance review").toBeDefined();
      const path = `/api/v1/tasks/${setup.task}/project-link`;
      await write(admin, path, { project_id: setup.destination, preview_token: token }, options.detail_revision);
      for (const [index, recorder] of recorders.slice(0, 4).entries()) {
        await expect.poll(() => departures(recorder.frames.flat(), setup.task), { message: `watcher ${index + 1}` }).toBe(1);
      }
      await expect(card(column(tabs[0], "To Do"), TITLE)).toHaveCount(0);
      await expect(card(column(tabs[3], "To Do"), TITLE)).toHaveCount(0);
      await expect(tabs[1].getByText(TITLE)).toHaveCount(0);
      await expect.poll(() => total(tabs[2], "To Do"), { message: "the To Do count of watcher 3" }).toBe(unloaded - 1);
      // The owner read T before the move. Now T is in Finance review, which it cannot read.
      expect(await statusOf(tabs[0], `/api/v1/tasks/${setup.task}`), "the task read of the owner after the move").toBe(404);
    });

    await test.step("the refetch of watcher 3 omits T: the next pages never show it", async () => {
      await loadUntil(tabs[2], null);
      await expect(tabs[2].getByRole("button", { name: "Load more in To Do" })).toHaveCount(0);
      await expect(tabs[2].getByText(TITLE)).toHaveCount(0);
    });

    await test.step("watcher 4 reconnects: no replay, and its refetch omits T", async () => {
      const reads: string[] = [];
      tabs[3].on("request", (sent) => {
        if (sent.method() === "GET" && new URL(sent.url()).pathname.startsWith(`/api/v1/teams/${setup.team}/board`)) {
          reads.push(sent.url());
        }
      });
      await recorders[3].close();
      await expect.poll(() => recorders[3].frames.length, { message: "the reconnect of watcher 4", timeout: 40_000 }).toBe(2);
      await expect(tabs[3].getByText("Live", { exact: true })).toBeVisible();
      await expect.poll(() => reads.length, { message: "the refetch of watcher 4" }).toBeGreaterThan(0);
      // A readable change after the reconnect: when it shows, the new subscription is live.
      await write(admin, "/api/v1/tasks", { title: AFTER, team_id: setup.team, project_id: setup.open });
      await expect.poll(() => recorders[3].frames[1].some((text) => text.includes('"column.changed"'))).toBe(true);
      expect(departures(recorders[3].frames[1], setup.task), "a replay of the departure").toBe(0);
      expect(recorders[3].frames[1].join("\n")).not.toContain(setup.task);
      await expect(tabs[3].getByText(TITLE)).toHaveCount(0);
    });

    await test.step("watcher 5 receives no frame that names T, and no frame names the destination", async () => {
      // Watcher 5 reads the change after the move, so its connection was live during the move.
      await expect.poll(() => recorders[4].frames.flat().some((text) => text.includes('"column.changed"'))).toBe(true);
      expect(recorders[4].frames, "one board connection of watcher 5 for the whole move").toHaveLength(fifthConnections);
      expect(recorders[4].frames[fifthConnections - 1].some((text) => text.includes('"column.changed"'))).toBe(true);
      expect(recorders[4].frames.flat().join("\n")).not.toContain(setup.task);
      await expect(fifth.getByText(TITLE)).toHaveCount(0);
      const every = recorders.flatMap((recorder) => recorder.frames.flat()).join("\n");
      expect(every).not.toContain(setup.destination);
      expect(every).not.toContain("Finance review");
      expect(every).not.toContain(TITLE);
    });
  } finally {
    await Promise.all(contexts.map((context) => context.close()));
  }
});
