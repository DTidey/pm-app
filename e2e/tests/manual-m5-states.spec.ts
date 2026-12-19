// Packet 063, manual session M5 (AT-136.1), "Board and search states": the empty column, no
// match, a loading failure, the denied board and a search failure. The failures come from
// page.route, which aborts the request in the browser. No container stops.
import { expect, test } from "@playwright/test";

import { openBoard, request, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS, column } from "./support";

test.describe("M5 board and search states (AT-136.1)", () => {
  test("empty: an empty column says No tasks., and no match says No tasks match the filters.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const project = await seedProject(b.page, `States check ${word}`, { todo: [`Agree list ${word}`] });
    await openBoard(b.page, project);
    // Round 6: each message must show in its column, so a hidden element never passes.
    await expect(column(b.page, "Blocked").getByText("No tasks.", { exact: true })).toBeVisible();
    await expect(column(b.page, "Blocked").getByText("No tasks match the filters.", { exact: true })).toHaveCount(0);
    await b.page.getByRole("button", { name: "Show filters" }).click();
    await b.page.getByRole("group", { name: "Responsible team" }).getByRole("checkbox", { name: "Data" }).check();
    await expect(column(b.page, "To Do").getByText("No tasks match the filters.", { exact: true })).toBeVisible();
    await expect(column(b.page, "Blocked").getByText("No tasks match the filters.", { exact: true })).toBeVisible();
    // The two messages differ: the filtered empty column no longer says "No tasks.".
    await expect(column(b.page, "Blocked").getByText("No tasks.", { exact: true })).toHaveCount(0);
    await b.context.close();
  });

  test("loading failure: The board could not be loaded. Try Refresh.", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const project = await seedProject(b.page, `Failure check ${word}`, { todo: [`Agree list ${word}`] });
    const isBoard = request("GET", /\/board$/);
    await b.page.route("**/api/v1/**", (route) => (isBoard(route.request()) ? route.abort() : route.fallback()));
    await b.page.goto(`/projects/${project.id}`);
    await expect(b.page.getByRole("alert")).toHaveText("The board could not be loaded. Try Refresh.");
    await b.page.unrouteAll();
    await b.page.getByRole("button", { name: "Refresh" }).click();
    await expect(column(b.page, "To Do")).toContainText(`Agree list ${word}`);
    await b.context.close();
  });

  test("denied: a viewer at the board address gets You do not have access to this board.", async ({ browser }) => {
    const a = await signedInPage(browser, USERS.owner);
    const word = stamp();
    const project = await seedProject(a.page, `Viewer check ${word}`, { todo: [`Agree list ${word}`] });
    const v = await signedInPage(browser, USERS.viewer);
    await v.page.goto(`/projects/${project.id}`);
    await expect(v.page.getByRole("alert")).toHaveText("You do not have access to this board.");
    await expect(v.page.getByRole("group", { name: /^Move T-\d+ to$/ })).toHaveCount(0);
    await a.context.close();
    await v.context.close();
  });

  test("search failure: The search failed. with Try again", async ({ browser }) => {
    const b = await signedInPage(browser, USERS.contributor);
    const word = stamp();
    const project = await seedProject(b.page, `Search check ${word}`, { todo: [`Agree list ${word}`] });
    const isSearch = request("GET", /\/api\/v1\/search$/);
    await b.page.route("**/api/v1/**", (route) => (isSearch(route.request()) ? route.abort() : route.fallback()));
    await b.page.getByRole("searchbox", { name: "Search projects and tasks" }).fill(project.name);
    await b.page.getByRole("button", { name: "Search", exact: true }).click();
    await expect(b.page.getByRole("alert")).toHaveText("The search failed.");
    await b.page.unrouteAll();
    await b.page.getByRole("button", { name: "Try again" }).click();
    await expect(b.page.getByRole("link", { name: project.name, exact: true })).toBeVisible();
    await b.context.close();
  });
});
