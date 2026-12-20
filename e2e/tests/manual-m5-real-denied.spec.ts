// Packet 072, manual session M5 (AT-136.1), "Denied writes (403)" with real denials (DEC-50.20).
// A: the demo project Kiosk rollout is Completed (dev-seed, packet 072). Its board opens, and the
// server answers each task write with 403 (LIF-01). No route is stubbed: each test waits for the
// real answer of the server, checks the 403 body and the message on the screen, and checks that
// the page sent exactly one write and that the stored state did not change. The body must be the
// policy denial `forbidden`, so a CSRF rejection (`csrf_rejected`, also 403) fails the test.
// D: "Create project" is the controlled browser check of docs/reviews/increment-2-acceptance.md,
// section 8, item 15, option D. It checks the API answer only, not the message of the form.
import { type Browser, type BrowserContext, type Page, type Request, type Response, expect, test } from "@playwright/test";

import { type Project, WIDE, moveButton, openBoard, reorderButton, signedInPage, stamp, storedProjectNames, storedTitles, titlesOf, waitIdle } from "./manual-support";
import { USERS, card, column, openJson } from "./support";

const KIOSK = "Kiosk rollout";
const TODO = ["Order the floor stands", "Write the visitor guide"];
const DOING = "Train the front desk";
const FORBIDDEN = { type: "forbidden", title: "The action is not allowed.", status: 403 };

interface Card {
  id: string;
  title: string;
}

interface Kiosk {
  project: Project;
  cards: Record<string, Card>;
}

// The Kiosk rollout project of dev-seed, found by name over every page of the project list.
async function kiosk(page: Page): Promise<Kiosk> {
  let cursor: string | null = null;
  let found: { id: string; name: string; lifecycle_status: string } | undefined;
  do {
    const query: string = cursor === null ? "" : `&cursor=${encodeURIComponent(cursor)}`;
    const answer: { items: { id: string; name: string; lifecycle_status: string }[]; next_cursor: string | null } = await openJson(
      page,
      `/api/v1/projects?limit=100${query}`,
    );
    found = answer.items.find((item) => item.name === KIOSK);
    cursor = found === undefined ? answer.next_cursor : null;
  } while (cursor !== null);
  expect(found, "dev-seed wrote Kiosk rollout").toBeDefined();
  expect(found?.lifecycle_status, "Kiosk rollout is Completed").toBe("completed");
  const id = String(found?.id);
  const board = await openJson<{ columns: { items: Card[] }[] }>(page, `/api/v1/projects/${id}/board`);
  const cards = Object.fromEntries(board.columns.flatMap((each) => each.items).map((item) => [item.title, item]));
  return { project: { id, name: KIOSK, tasks: {} }, cards };
}

// Every write of the page that matches, so a test can check that the page sent exactly one.
function recordWrites(page: Page, method: string, path: RegExp): () => number {
  let seen = 0;
  page.on("request", (sent: Request) => {
    if (sent.method() === method && path.test(new URL(sent.url()).pathname)) {
      seen += 1;
    }
  });
  return () => seen;
}

function answerOf(page: Page, method: string, path: RegExp): Promise<Response> {
  return page.waitForResponse((answer) => answer.request().method() === method && path.test(new URL(answer.url()).pathname));
}

interface WriteAnswer {
  method: string;
  path: string;
  status: number;
  body: unknown;
}

// Test-only fetch observer, as an init script: each write of the page (not GET or HEAD) records
// its method, path, status and parsed body on window.pmWriteAnswers. It reads a clone, so the
// client gets the response unchanged. The web client does not read the body of a 403, so
// Chromium never completes it for Playwright, and response.json() would wait until the timeout.
function observeWrites(): void {
  const target = window as unknown as { pmWriteAnswers: WriteAnswer[] };
  target.pmWriteAnswers = [];
  const original = window.fetch.bind(window);
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<globalThis.Response> => {
    const response = await original(input, init);
    const method = (init?.method ?? (input instanceof globalThis.Request ? input.method : "GET")).toUpperCase();
    if (method !== "GET" && method !== "HEAD") {
      const url = new URL(input instanceof globalThis.Request ? input.url : String(input), window.location.href);
      const entry: WriteAnswer = { method, path: url.pathname, status: response.status, body: null };
      target.pmWriteAnswers.push(entry);
      void response
        .clone()
        .text()
        .then((text) => {
          entry.body = text === "" ? "" : (JSON.parse(text) as unknown);
        });
    }
    return response;
  };
}

// A Contributor page with the fetch observer, installed before any page script runs.
function deniedPage(browser: Browser): Promise<{ context: BrowserContext; page: Page }> {
  return signedInPage(browser, USERS.contributor, WIDE, async (context) => {
    await context.addInitScript(observeWrites);
  });
}

async function observedAnswers(page: Page, method: string, path: string): Promise<WriteAnswer[]> {
  return (await page.evaluate(() => (window as unknown as { pmWriteAnswers: WriteAnswer[] }).pmWriteAnswers)).filter(
    (each) => each.method === method && each.path === path,
  );
}

// The real answer of the server: 403 as a problem document, with the body of the policy denial.
// test_kiosk_task_writes_are_denied checks the same body on the server side.
async function expectRealDenial(page: Page, answer: Promise<Response>): Promise<void> {
  const response = await answer;
  expect(response.status(), "the real status of the server").toBe(403);
  expect(response.headers()["content-type"], "the real content type of the server").toContain("application/problem+json");
  const method = response.request().method();
  const path = new URL(response.url()).pathname;
  await expect
    .poll(async () => (await observedAnswers(page, method, path)).map((each) => each.body), {
      message: "the real body of the server, seen by the page",
    })
    .toEqual([FORBIDDEN]);
  expect((await observedAnswers(page, method, path)).map((each) => each.status), "the status seen by the page").toEqual([403]);
}

async function boardOf(page: Page): Promise<Kiosk> {
  const found = await kiosk(page);
  await openBoard(page, found.project);
  await waitIdle(page);
  return found;
}

async function statusOf(page: Page, taskId: string): Promise<string> {
  return (await openJson<{ status: string }>(page, `/api/v1/tasks/${taskId}`)).status;
}

async function expectStoredBoard(page: Page, found: Kiosk): Promise<void> {
  expect(await storedTitles(page, found.project.id, "todo"), "the stored order of To Do").toEqual(TODO);
  expect(await storedTitles(page, found.project.id, "in_progress"), "the stored In Progress column").toEqual([DOING]);
}

test.describe("M5 denied writes with the real 403 of the server (AT-136.1)", () => {
  test("task page Save: You cannot edit this task.", async ({ browser }) => {
    const b = await deniedPage(browser);
    const found = await kiosk(b.page);
    const task = found.cards[DOING];
    const before = await openJson<{ title: string; detail_revision: number }>(b.page, `/api/v1/tasks/${task.id}`);
    await b.page.goto(`/tasks/${task.id}`);
    await b.page.getByRole("button", { name: "Edit" }).click();
    const form = b.page.getByRole("form", { name: "Edit task" });
    const title = `Denied save ${stamp()}`;
    await form.getByLabel("Title").fill(title);
    const path = new RegExp(`^/api/v1/tasks/${task.id}$`);
    const writes = recordWrites(b.page, "PATCH", path);
    const answer = answerOf(b.page, "PATCH", path);
    await form.getByRole("button", { name: "Save" }).click();
    await expectRealDenial(b.page, answer);
    await expect(form.getByRole("alert")).toHaveText("You cannot edit this task.");
    await expect(form.getByLabel("Title")).toHaveValue(title);
    const after = await openJson<{ title: string; detail_revision: number }>(b.page, `/api/v1/tasks/${task.id}`);
    expect(after, "the stored task").toEqual(expect.objectContaining({ title: before.title, detail_revision: before.detail_revision }));
    expect(writes(), "the page sent exactly one write").toBe(1);
    await b.context.close();
  });

  test("Move to: You cannot move this task. The board is reloaded.", async ({ browser }) => {
    const b = await deniedPage(browser);
    const found = await boardOf(b.page);
    const writes = recordWrites(b.page, "POST", /\/move$/);
    const answer = answerOf(b.page, "POST", /\/move$/);
    await moveButton(b.page, "To Do", TODO[1], "Blocked").click();
    await expectRealDenial(b.page, answer);
    await expect(b.page.getByRole("alert")).toHaveText("You cannot move this task. The board is reloaded.");
    await expect(card(column(b.page, "To Do"), TODO[1])).toBeVisible();
    expect(await statusOf(b.page, found.cards[TODO[1]].id), "the stored status").toBe("todo");
    await expectStoredBoard(b.page, found);
    expect(writes(), "the page sent exactly one write").toBe(1);
    await b.context.close();
  });

  test("drag to another column: You cannot move this task. The board is reloaded.", async ({ browser }) => {
    const b = await deniedPage(browser);
    const found = await boardOf(b.page);
    const writes = recordWrites(b.page, "POST", /\/move$/);
    const answer = answerOf(b.page, "POST", /\/move$/);
    await card(column(b.page, "To Do"), TODO[1]).dragTo(column(b.page, "In Progress"));
    await expectRealDenial(b.page, answer);
    await expect(b.page.getByRole("alert")).toHaveText("You cannot move this task. The board is reloaded.");
    await expect(card(column(b.page, "To Do"), TODO[1])).toBeVisible();
    expect(await statusOf(b.page, found.cards[TODO[1]].id), "the stored status").toBe("todo");
    await expectStoredBoard(b.page, found);
    expect(writes(), "the page sent exactly one write").toBe(1);
    await b.context.close();
  });

  test("reorder (Top): You cannot reorder this task. The column is reloaded.", async ({ browser }) => {
    const b = await deniedPage(browser);
    const found = await boardOf(b.page);
    const writes = recordWrites(b.page, "POST", /\/reorder$/);
    const answer = answerOf(b.page, "POST", /\/reorder$/);
    await reorderButton(b.page, "To Do", TODO[1], "to top").click();
    await expectRealDenial(b.page, answer);
    await expect(b.page.getByRole("alert")).toHaveText("You cannot reorder this task. The column is reloaded.");
    await expect.poll(() => titlesOf(b.page, "To Do")).toEqual(TODO);
    await expectStoredBoard(b.page, found);
    expect(writes(), "the page sent exactly one write").toBe(1);
    await b.context.close();
  });

  test("Create task: You cannot create a task in this project.", async ({ browser }) => {
    const b = await deniedPage(browser);
    const found = await boardOf(b.page);
    await b.page.getByRole("button", { name: "Create task" }).click();
    const form = b.page.getByRole("form", { name: "Create task" });
    const title = `Denied create ${stamp()}`;
    await form.getByLabel("Title").fill(title);
    await form.getByLabel("Responsible team").selectOption({ label: "Platform" });
    const writes = recordWrites(b.page, "POST", /^\/api\/v1\/tasks$/);
    const answer = answerOf(b.page, "POST", /^\/api\/v1\/tasks$/);
    await form.getByRole("button", { name: "Create", exact: true }).click();
    await expectRealDenial(b.page, answer);
    await expect(form.getByText("You cannot create a task in this project.")).toBeVisible();
    await expect(form.getByLabel("Title")).toHaveValue(title);
    await expect(b.page.getByRole("link", { name: title })).toHaveCount(0);
    // A new task goes to To Do, so the stored To Do column shows whether one was created.
    await expectStoredBoard(b.page, found);
    expect(writes(), "the page sent exactly one write").toBe(1);
    await b.context.close();
  });
});

// The same steps as manual-m5-access.spec.ts: the administrator sets the role of `contributor`.
async function setRole(admin: Page, role: string): Promise<void> {
  await admin.goto("/admin/users");
  const select = admin.getByLabel("Role for contributor", { exact: true });
  await expect(select).toBeVisible();
  if ((await select.evaluate((element) => (element as HTMLSelectElement).selectedOptions[0]?.text)) === role) {
    return;
  }
  await select.selectOption({ label: role });
  await admin.getByRole("button", { name: "Save role for contributor", exact: true }).click();
  await expect(admin.getByRole("status").filter({ hasText: `contributor is now ${role}.` })).toBeVisible();
}

test("M5 Create project, option D: the real 403 of POST /api/v1/projects after a role change (AT-136.1)", async ({ browser }) => {
  const b = await signedInPage(browser, USERS.contributor);
  const c = await signedInPage(browser, USERS.admin);
  const name = `Denied check ${stamp()}`;
  // Step 1: browser B reads the CSRF token from GET /api/v1/me in the page.
  const token = await b.page.evaluate(async () => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    return me.csrf_token;
  });
  expect(token, "the CSRF token of B").not.toBe("");
  try {
    // Step 2: the administrator sets the role of B to Portfolio viewer.
    await setRole(c.page, "Portfolio viewer");
    // Step 3: B sends the create from the same page, with the token in X-PM-CSRF-Token.
    const answer = await b.page.evaluate(
      async ({ csrf, project }) => {
        const response = await fetch("/api/v1/projects", {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": csrf },
          body: JSON.stringify({ name: project }),
        });
        return { status: response.status, body: (await response.json()) as unknown };
      },
      { csrf: token, project: name },
    );
    expect(answer.status, "the real status of the server").toBe(403);
    expect(answer.body, "the real problem body of the server").toEqual(FORBIDDEN);
  } finally {
    await setRole(c.page, "Contributor");
  }
  expect(await storedProjectNames(c.page), "the stored projects").not.toContain(name);
  await b.context.close();
  await c.context.close();
});
