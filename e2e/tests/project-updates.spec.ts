// Packet 160 (spec 147 sections a and c, I4-06): the written updates section of the project page.
// The owner publishes, corrects and withdraws an update. A Portfolio viewer reads it with no
// control, and a withdrawal by the owner leaves the viewer's open page with no reload (AT-87.9).
// The axe-core scan covers the section and the open correction Dialog. Each test builds its own
// project.
import { type BrowserContext, type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

async function openDialog(page: Page, item: string, button: string, title: string) {
  const article = page.getByRole("list", { name: "Published updates" }).getByRole("article").filter({ hasText: item });
  // Each item button names its update after the visible text (WCAG 2.5.3).
  await article.getByRole("button", { name: new RegExp(`^${button} the update published `) }).click();
  return page.getByRole("dialog", { name: title });
}

// Pass the live socket through unchanged. Record when the server confirmed the project page
// subscription, so the owner writes only after the viewer listens (as live-project-page.spec.ts).
async function watchProjectSubscription(context: BrowserContext): Promise<() => boolean> {
  let projectSub = "";
  let confirmed = false;
  await context.routeWebSocket(/\/api\/v1\/live$/, (route) => {
    const server = route.connectToServer();
    route.onMessage((message) => {
      const sent = JSON.parse(String(message)) as { type?: string; sub?: string; topic?: string };
      if (sent.type === "subscribe" && String(sent.topic).startsWith("project:")) {
        projectSub = String(sent.sub);
      }
      server.send(message);
    });
    server.onMessage((message) => {
      const frame = JSON.parse(String(message)) as { type?: string; sub?: string };
      if (frame.type === "subscribed" && frame.sub === projectSub) {
        confirmed = true;
      }
      route.send(message);
    });
  });
  return () => confirmed;
}

// AT-02.21, AT-12.14 (AC-10, PUB-01, PUB-02): the owner publishes two updates, corrects the newer
// one and withdraws it. The page then shows the older update as the latest.
test("AT-02.21, AT-12.14: the owner publishes, corrects and withdraws an update", async ({ browser }) => {
  const { context, page } = await signedInPage(browser, USERS.owner);
  const project = await seedProject(page, `Updates ${stamp()}`, {});
  await page.goto(`/projects/${project.id}/overview`);
  const section = page.getByRole("region", { name: "Written updates" });
  const latest = page.getByLabel("Latest written update");

  await test.step("a new project has no written update", async () => {
    await expect(section.getByText("No written update")).toBeVisible();
  });

  await test.step("AT-02.21: the owner publishes two updates, and the newer one is the latest", async () => {
    for (const text of ["Kick-off held", "Design signed off"]) {
      await page.getByLabel("New update").fill(text);
      await page.getByRole("button", { name: "Publish update" }).click();
      await expect(page.getByText("Update published.")).toBeVisible();
    }
    const items = page.getByRole("list", { name: "Published updates" }).getByRole("article");
    await expect(items).toHaveCount(2);
    await expect(items.first()).toContainText("Design signed off");
    await expect(latest).toContainText("owner");
    await expect(latest).toContainText("0 days");
  });

  await test.step("axe: the section and the open correction Dialog", async () => {
    await scan(page, "project page updates");
    const dialog = await openDialog(page, "Design signed off", "Correct", "Correct update");
    await expect(dialog.getByLabel("Update text")).toHaveValue("Design signed off");
    await scan(page, "correct update dialog");
    await dialog.getByRole("button", { name: "Cancel" }).click();
    await expect(dialog).toHaveCount(0);
  });

  await test.step("AT-12.14: the owner corrects the update, and it shows the Edited marker", async () => {
    const dialog = await openDialog(page, "Design signed off", "Correct", "Correct update");
    await dialog.getByLabel("Update text").fill("Design signed off by the board");
    await dialog.getByRole("button", { name: "Save correction" }).click();
    await expect(dialog.getByText("Enter a reason.")).toBeVisible();
    await dialog.getByLabel("Reason").fill("Named the approver");
    await dialog.getByRole("button", { name: "Save correction" }).click();
    await expect(dialog).toHaveCount(0);
    const item = page.getByRole("article").filter({ hasText: "Design signed off by the board" });
    await expect(item.getByText("Edited", { exact: true })).toBeVisible();
  });

  await test.step("PUB-01, PUB-02: the owner withdraws it, and the older update is the latest", async () => {
    const dialog = await openDialog(page, "Design signed off by the board", "Withdraw", "Withdraw update");
    await dialog.getByLabel("Reason").fill("Posted too early");
    await dialog.getByRole("button", { name: "Withdraw update" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByText("Update withdrawn.")).toBeVisible();
    const items = page.getByRole("list", { name: "Published updates" }).getByRole("article");
    await expect(items).toHaveCount(1);
    await expect(items.first()).toContainText("Kick-off held");
    await expect(page.getByText("Design signed off by the board")).toHaveCount(0);
  });
  await context.close();
});

// AT-38.47 (AC-02), AT-87.9, AT-87.10 (AC-29): a Portfolio viewer reads the update with no control.
// The owner withdraws it in another browser, and the viewer's open page removes it with no reload.
test("AT-38.47, AT-87.9: a viewer reads with no control and sees a withdrawal live", async ({ browser }) => {
  const owner = await signedInPage(browser, USERS.owner);
  const project = await seedProject(owner.page, `Viewer updates ${stamp()}`, {});
  const published = await api(owner.page, "POST", `/api/v1/projects/${project.id}/updates`, { body: "Weekly status" });

  let listening: () => boolean = () => false;
  const viewer = await signedInPage(browser, USERS.viewer, undefined, async (context) => {
    listening = await watchProjectSubscription(context);
  });
  const page = viewer.page;

  await test.step("AT-38.47: the viewer reads the update and gets no update control", async () => {
    await page.goto(`/projects/${project.id}/overview`);
    const item = page.getByRole("list", { name: "Published updates" }).getByRole("article");
    await expect(item).toContainText("Weekly status");
    await expect(item.getByRole("button")).toHaveCount(0);
    await expect(page.getByLabel("New update")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Show withdrawn updates" })).toHaveCount(0);
    await scan(page, "project page updates, viewer");
    await expect.poll(listening).toBe(true);
    // A marker in the window: a full reload of the page would remove it.
    await page.evaluate(() => {
      (window as unknown as { liveMarker: string }).liveMarker = "kept";
    });
  });

  await test.step("AT-12.20, AT-87.9, AT-87.10: the owner withdraws the only update, and the viewer's page drops it", async () => {
    await api(
      owner.page,
      "POST",
      `/api/v1/progress-updates/${String(published.id)}/withdraw`,
      { reason: "Wrong project" },
      Number(published.revision),
    );
    await expect(page.getByText("No written update")).toBeVisible();
    await expect(page.getByText("Weekly status")).toHaveCount(0);
    await expect(page.getByText(/withdrawn/i)).toHaveCount(0);
    expect(await page.evaluate(() => (window as unknown as { liveMarker?: string }).liveMarker)).toBe("kept");
  });
  await viewer.context.close();
  await owner.context.close();
});
