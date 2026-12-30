// Packet 153 AC6 (spec 147 section h, AT-62 project page, AT-83 project page, AT-85 counts part):
// the owner edits the project in one browser, and the open project page of a Portfolio viewer in
// another browser shows the new name with no reload. A new task and a move then update the counts of
// the viewer. The whole live path runs: the outbox, the hub, Nginx, the WebSocket and the reload of
// the web client. The test waits for the confirmed subscription and for the shown values only.
import { type BrowserContext, expect, test } from "@playwright/test";

import { api, moveTask, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS, escapeRegExp, openJson } from "./support";

const heading = (name: string) => new RegExp(`^${escapeRegExp(name)} \\(P-\\d+\\)$`);

// Pass the live socket through unchanged. Record when the server confirmed the project page
// subscription, so the owner writes only after the viewer listens.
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

test("AT-62, AT-83, AT-85: an edit and task changes in one browser update the open project page of a viewer", async ({
  browser,
}) => {
  const owner = await signedInPage(browser, USERS.owner);
  const name = `Live page ${stamp()}`;
  const project = await seedProject(owner.page, name, { todo: ["First task"] });

  let listening: () => boolean = () => false;
  const viewer = await signedInPage(browser, USERS.viewer, undefined, async (context) => {
    listening = await watchProjectSubscription(context);
  });
  const page = viewer.page;
  const counts = page.getByRole("table", { name: "Task counts" }).getByRole("cell");

  await test.step("AT-83: the viewer opens the project page, and its subscription is confirmed", async () => {
    await page.goto(`/projects/${project.id}/overview`);
    await expect(page.getByRole("heading", { level: 2, name: heading(name) })).toBeVisible();
    await expect(counts).toHaveText(["1", "0", "0", "0"]);
    await expect.poll(listening).toBe(true);
    // A marker in the window: a full reload of the page would remove it.
    await page.evaluate(() => {
      (window as unknown as { liveMarker: string }).liveMarker = "kept";
    });
  });

  const renamed = `${name} renamed`;
  await test.step("AT-62: the owner renames the project in the other browser", async () => {
    await owner.page.goto(`/projects/${project.id}/overview`);
    await owner.page.getByRole("button", { name: "Edit project" }).click();
    await owner.page.getByLabel("Name", { exact: true }).fill(renamed);
    await owner.page.getByRole("button", { name: "Save" }).click();
    await expect(owner.page.getByText("Saved.", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: heading(renamed) })).toBeVisible();
  });

  await test.step("AT-85: a new task and a move update the counts of the viewer", async () => {
    const teams = await openJson<{ items: { id: string; name: string }[] }>(owner.page, "/api/v1/teams?limit=200");
    const platform = teams.items.find((team) => team.name === "Platform")?.id;
    const created = await api(owner.page, "POST", "/api/v1/tasks", {
      title: "Second task",
      team_id: platform,
      project_id: project.id,
    });
    await expect(counts).toHaveText(["2", "0", "0", "0"]);
    await moveTask(owner.page, String(created.id), "blocked");
    await expect(counts).toHaveText(["1", "0", "1", "0"]);
  });

  await test.step("the page changed with no reload", async () => {
    const marker = await page.evaluate(() => (window as unknown as { liveMarker?: string }).liveMarker);
    expect(marker).toBe("kept");
  });
  await viewer.context.close();
  await owner.context.close();
});
