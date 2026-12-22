// Packet 079 (I3-03, I3-04): the team board order in a real browser, and the KX-07 usable position.
// AT-95 (team board): drag within a column, the drop position in another column and the keyboard
// reorder controls, each with `board: team`. AT-139 (team board): no reorder controls while
// sorted, a sorted drop sends no position, and clearing the sort shows the manual order.
// KX-07 usable position: Back to board brings back the loaded pages and the scroll position.
// Packet 081: the team board is live. Each own write comes back as a frame, and 300 ms later the
// board reloads in the background. The test settles after each write before the next drag.
import { type Locator, type Page, type Request, expect, test } from "@playwright/test";

import { type Settle, recordBoardReads, settleAfterWrite, watchBoardFrames } from "./manual-support";
import { TEAM_BOARDS, USERS, card, column, signIn } from "./support";

interface Created {
  id: string;
  display_id: string;
  title: string;
}

// Operational Platform tasks, created in this order through the API in the page, as the client
// does. Each one goes to the bottom of To Do on the team board (KX-04).
async function createTasks(page: Page, titles: string[]): Promise<Created[]> {
  return page.evaluate(async (names) => {
    const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
    const teams = (await (
      await fetch("/api/v1/team-boards", { headers: { "X-PM-CSRF-Token": me.csrf_token } })
    ).json()) as { items: { id: string; name: string }[] };
    const platform = teams.items.find((team) => team.name === "Platform")?.id ?? "";
    const created: Created[] = [];
    for (const title of names) {
      const response = await fetch("/api/v1/tasks", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token },
        body: JSON.stringify({ title, team_id: platform }),
      });
      if (response.status !== 201) {
        throw new Error(`create ${title}: ${response.status}`);
      }
      created.push((await response.json()) as Created);
    }
    return created;
  }, titles);
}

async function openPlatformBoard(page: Page, text: string): Promise<void> {
  await page.getByRole("link", { name: TEAM_BOARDS, exact: true }).click();
  await page.getByRole("link", { name: "Platform", exact: true }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Platform team board" })).toBeVisible();
  await filterText(page, text);
}

async function filterText(page: Page, text: string): Promise<void> {
  if ((await page.getByLabel("Title or ID").count()) === 0) {
    await page.getByRole("button", { name: "Show filters" }).click();
  }
  await page.getByLabel("Title or ID").fill(text);
  await page.getByRole("button", { name: "Apply" }).click();
  await expect(page.getByText(`Filters: title or ID contains "${text}".`)).toBeVisible();
}

function titlesIn(page: Page, label: string) {
  return column(page, label).getByRole("listitem").getByRole("link");
}

// No drag starts while a board request runs (boardDrag.ts), so each action waits for an idle board.
async function waitIdle(page: Page): Promise<void> {
  const refresh = page.getByRole("button", { name: "Refresh" });
  await expect(refresh).toBeEnabled();
  await expect(refresh).not.toHaveAttribute("aria-disabled", "true");
}

// An HTML drag with the mouse. The press lands on the card ID text, which has no control.
async function dragCard(page: Page, source: Locator, target: Locator): Promise<void> {
  await waitIdle(page);
  await source.getByText(/^T-\d+$/).hover();
  await page.mouse.down();
  await source.hover({ position: { x: 12, y: 12 } });
  await target.hover();
  await target.hover({ position: { x: 20, y: 20 } });
  await page.mouse.up();
}

function posted(page: Page, task: Created, action: "move" | "reorder"): Promise<Request> {
  return page.waitForRequest(
    (request) => request.method() === "POST" && request.url().endsWith(`/api/v1/tasks/${task.id}/${action}`),
  );
}

test("AT-95, AT-139: drag, drop position and the keyboard reorder controls on the team board", async ({ page }) => {
  const stamp = `Ord ${Date.now()}`;
  let tasks: Created[] = [];
  const lastFrame = await watchBoardFrames(page.context());
  const reads = recordBoardReads(page);
  const settle: Settle = (since) => settleAfterWrite(page, lastFrame, reads, since);

  await test.step("sign in as contributor and create three Platform tasks", async () => {
    await signIn(page, USERS.contributor);
    tasks = await createTasks(page, ["A", "B", "C"].map((name) => `${stamp} ${name}`));
    await openPlatformBoard(page, stamp);
    await expect(titlesIn(page, "To Do")).toHaveText(tasks.map((task) => task.title));
  });
  const [a, b, c] = tasks;

  await test.step("KX-10: Move to top by keyboard sends board team and the whole-column edge", async () => {
    await waitIdle(page);
    const since = Date.now();
    const request = posted(page, c, "reorder");
    const button = page.getByRole("button", { name: `Move ${c.display_id} to top` });
    await button.focus();
    await page.keyboard.press("Enter");
    expect((await request).postDataJSON()).toEqual({ board: "team", column: "todo", to: "top" });
    await expect(page.getByRole("status").filter({ hasText: `${c.display_id} moved to the top.` })).toBeVisible();
    await expect(titlesIn(page, "To Do")).toHaveText([c.title, a.title, b.title]);
    await settle(since);
  });

  await test.step("AT-95: a drag within To Do reorders the team board", async () => {
    const since = Date.now();
    const request = posted(page, c, "reorder");
    await dragCard(page, card(column(page, "To Do"), c.title), card(column(page, "To Do"), b.title));
    expect((await request).postDataJSON()).toEqual({ board: "team", column: "todo", before_id: b.id });
    await expect(titlesIn(page, "To Do")).toHaveText([a.title, b.title, c.title]);
    await settle(since);
  });

  await test.step("AT-95: a drag to a card of In Progress places the card at the drop position", async () => {
    const moved = Date.now();
    const first = posted(page, b, "move");
    await dragCard(page, card(column(page, "To Do"), b.title), column(page, "In Progress"));
    expect((await first).postDataJSON()).toMatchObject({ status: "in_progress" });
    await expect(titlesIn(page, "In Progress")).toHaveText([b.title]);
    await settle(moved);
    const second = posted(page, a, "move");
    await dragCard(page, card(column(page, "To Do"), a.title), card(column(page, "In Progress"), b.title));
    expect((await second).postDataJSON()).toMatchObject({
      status: "in_progress",
      drop: { board: "team", after_id: b.id },
    });
    await expect(titlesIn(page, "In Progress")).toHaveText([a.title, b.title]);
    // KX-04 bullet 7 (AT-95): the order stays after a reload.
    await page.reload();
    await filterText(page, stamp);
    await expect(titlesIn(page, "In Progress")).toHaveText([a.title, b.title]);
  });

  await test.step("AT-139: with Sort by the reorder controls are off and a drop goes to the bottom", async () => {
    await page.getByLabel("Sort by").selectOption({ label: "Title" });
    await page.getByLabel("Direction").selectOption({ label: "Descending" });
    await expect(page).toHaveURL(/\?sort=title&dir=desc$/);
    await expect(titlesIn(page, "In Progress")).toHaveText([b.title, a.title]);
    await expect(page.getByRole("group", { name: /^Reorder / })).toHaveCount(0);
    const request = posted(page, c, "move");
    await dragCard(page, card(column(page, "To Do"), c.title), card(column(page, "In Progress"), a.title));
    const body = (await request).postDataJSON() as Record<string, unknown>;
    expect(body).toMatchObject({ status: "in_progress" });
    expect(body).not.toHaveProperty("drop");
    await expect(titlesIn(page, "In Progress")).toHaveText([c.title, b.title, a.title]);
    await page.getByLabel("Sort by").selectOption({ label: "Manual order" });
    await expect(page).toHaveURL(/\/teams\/[0-9a-f-]{36}$/);
    await expect(titlesIn(page, "In Progress")).toHaveText([a.title, b.title, c.title]);
    await expect(page.getByRole("group", { name: `Reorder ${c.display_id}` })).toBeVisible();
  });
});

test("KX-07 usable position: Back to board restores the loaded pages and the scroll position", async ({ page }) => {
  const stamp = `Pos ${Date.now()}`;
  const titles = Array.from({ length: 60 }, (_, index) => `${stamp} ${String(index + 1).padStart(2, "0")}`);
  const target = `${stamp} 55`;

  await signIn(page, USERS.contributor);
  await createTasks(page, titles);
  await openPlatformBoard(page, stamp);
  await expect(column(page, "To Do")).toContainText("50 of 60 shown");
  await waitIdle(page);
  await page.getByRole("button", { name: "Load more in To Do" }).click();
  await expect(titlesIn(page, "To Do")).toHaveCount(60);

  const anchor = card(column(page, "To Do"), target);
  await anchor.scrollIntoViewIfNeeded();
  const before = await anchor.boundingBox();
  expect(before).not.toBeNull();
  const offset = await page.evaluate(() => window.scrollY);
  expect(offset).toBeGreaterThan(1000);

  const place = async () => Math.abs(((await anchor.boundingBox())?.y ?? -1e6) - (before?.y ?? 0));

  await test.step("Back to board link: 60 cards and the same place of card 55", async () => {
    await anchor.getByRole("link", { name: target }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    // DEC-29.5: the history state holds no count and no offset.
    const state = JSON.stringify(await page.evaluate(() => window.history.state as unknown));
    expect(state).not.toContain(String(offset));
    expect(state).not.toContain(stamp);
    await page.getByRole("link", { name: "Back to board" }).click();
    await expect(titlesIn(page, "To Do")).toHaveCount(60);
    await expect(column(page, "To Do")).not.toContainText("of 60 shown");
    await expect.poll(place).toBeLessThanOrEqual(2);
  });

  await test.step("browser Back: the same position again", async () => {
    await anchor.getByRole("link", { name: target }).click();
    await expect(page).toHaveURL(/\/tasks\/[0-9a-f-]{36}$/);
    await page.goBack();
    await expect(titlesIn(page, "To Do")).toHaveCount(60);
    await expect.poll(place).toBeLessThanOrEqual(2);
  });

  await test.step("a reload loses the position: the board opens at the top with one page", async () => {
    await page.reload();
    await filterText(page, stamp);
    await expect(column(page, "To Do")).toContainText("50 of 60 shown");
    expect(await page.evaluate(() => window.scrollY)).toBeLessThan(offset);
  });
});
