// Packet 109 AC10 (I3-17, spec 065 section f): the custom field filters and Sort by of both boards
// in a real browser, on the API of packet 097, by keyboard (AT-31.1: focus, then Space, Enter or
// type-ahead).
// - AT-61, AT-99 (screen cases): a single-select filter and a number range on the project board,
//   and a single-select filter on the team board. The address holds the option, never the range.
// - AT-97 (screen case): a number sort on both boards. Cards with no value come last in both
//   directions (CF-15). The team board offers no project field (KX-11, AC-24 rule 7).
// - KX-09: at 375 CSS px, the team board filter and sort controls fit the page.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { type Named, USERS, column, escapeRegExp, openJson, signIn, signOut } from "./support";

interface Field {
  id: string;
  key: string;
  settings: { options?: { id: string; label: string }[] };
}

// One API write of the signed-in user, with the CSRF token of /me.
async function post<T>(page: Page, path: string, body: unknown): Promise<T> {
  const answer = await page.evaluate(
    async ({ target, payload }) => {
      const me = (await (await fetch("/api/v1/me", { cache: "no-store" })).json()) as { csrf_token: string };
      const response = await fetch(target, {
        method: "POST",
        cache: "no-store",
        headers: { "Content-Type": "application/json", "X-PM-CSRF-Token": me.csrf_token },
        body: JSON.stringify(payload),
      });
      return { status: response.status, text: await response.text() };
    },
    { target: path, payload: body },
  );
  expect(answer.status, answer.text).toBe(201);
  return JSON.parse(answer.text) as T;
}

function optionId(field: Field, label: string): string {
  return field.settings.options?.find((option) => option.label === label)?.id ?? "";
}

function todoTitles(page: Page) {
  return column(page, "To Do").getByRole("listitem").getByRole("link");
}

// The board is live, and its load after "subscribed" holds the controls (packet 029).
async function openBoard(page: Page, path: string): Promise<void> {
  await page.goto(path);
  await expect(page.getByText("Live", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Refresh" })).toBeEnabled();
}

// AT-31.1: focus a control and press a key.
async function press(page: Page, name: string, key: string, role: "button" | "checkbox" = "button"): Promise<void> {
  await page.getByRole(role, { name, exact: true }).first().focus();
  await page.keyboard.press(key);
}

// Type-ahead on the focused native select (as manual-m1-keyboard.spec.ts).
async function chooseByTyping(page: Page, label: string, option: string): Promise<void> {
  // Not exact: the name of a select inside its label also holds the chosen option.
  const select = page.getByLabel(label);
  const choice = select.getByRole("option", { name: option, exact: true });
  await expect(choice).toHaveCount(1);
  const value = await choice.evaluate((element) => (element as HTMLOptionElement).value);
  await select.focus();
  await page.keyboard.type(option);
  await expect(select).toHaveValue(value);
}

async function filterText(page: Page, text: string): Promise<void> {
  const input = page.getByLabel("Title or ID");
  await input.focus();
  await page.keyboard.type(text);
  await page.keyboard.press("Enter");
}

test("AT-61, AT-97, AT-99: custom field filters and sorts on the project board and the team board", async ({ page }) => {
  const stamp = Date.now().toString(36);
  const level = `Level ${stamp}`;
  const points = `Points ${stamp}`;
  const area = `Area ${stamp}`;
  const [high, low, none] = [`High task ${stamp}`, `Low task ${stamp}`, `Empty task ${stamp}`];
  const [levelField, pointsField] = await test.step("an administrator adds a single-select field and a number field", async () => {
    await signIn(page, USERS.admin);
    const options = [{ label: "High", colour: "red" }, { label: "Low", colour: "green" }];
    const select = await post<Field>(page, "/api/v1/fields", { record_type: "task", label: level, type: "single_select", settings: { options } });
    const number = await post<Field>(page, "/api/v1/fields", { record_type: "task", label: points, type: "number", settings: {} });
    await signOut(page);
    return [select, number];
  });
  const levelKey = levelField.key;
  const pointsKey = pointsField.key;
  const [highId, lowId] = [optionId(levelField, "High"), optionId(levelField, "Low")];

  let projectId = "";
  let teamId = "";
  await test.step("a contributor adds a project, a project field and three tasks", async () => {
    await signIn(page, USERS.contributor);
    projectId = (await post<{ id: string }>(page, "/api/v1/projects", { name: `Filters ${stamp}`, priority: "medium", visibility: "organisation" })).id;
    const areaField = await post<Field>(page, "/api/v1/fields", { record_type: "task", project_id: projectId, label: area, type: "checkbox", settings: {} });
    const teams = await openJson<{ items: Named[] }>(page, "/api/v1/teams?limit=200");
    teamId = teams.items.find((team) => team.name === "Platform")?.id ?? "";
    expect(teamId).not.toBe("");
    const values: [string, Record<string, unknown>][] = [
      [high, { [levelKey]: highId, [pointsKey]: 5, [areaField.key]: true }],
      [low, { [levelKey]: lowId, [pointsKey]: 1 }],
      [none, {}],
    ];
    for (const [title, custom] of values) {
      // The API refuses an empty `custom_values`, so a task with no value leaves it out.
      const extra = Object.keys(custom).length === 0 ? {} : { custom_values: custom };
      await post(page, "/api/v1/tasks", { title, team_id: teamId, project_id: projectId, ...extra });
    }
  });

  await test.step("AT-61, AT-99: the project board filters by an option and by a number range", async () => {
    await openBoard(page, `/projects/${projectId}`);
    await press(page, "Show filters", "Enter");
    // A checkbox field filter is a labelled select (Any value, Yes, No)
    await expect(page.getByLabel(new RegExp(`^${escapeRegExp(area)} \\(project field\\)`))).toBeVisible();
    await page.getByRole("group", { name: level }).getByRole("checkbox", { name: "High" }).focus();
    await page.keyboard.press("Space");
    await expect(todoTitles(page)).toHaveText([high]);
    await expect(page).toHaveURL(new RegExp(`\\?cf\\.${levelKey}=${highId}$`));
    await expect(page.getByText(`Filters: ${level} is High.`)).toBeVisible();
    // Space again clears the option. A number range from 2 keeps the High task only.
    await page.getByRole("group", { name: level }).getByRole("checkbox", { name: "High" }).focus();
    await page.keyboard.press("Space");
    await expect(todoTitles(page)).toHaveText([high, low, none]);
    const range = page.getByRole("form", { name: `${points} range` });
    await range.getByLabel("From").focus();
    await page.keyboard.type("2");
    await page.keyboard.press("Enter");
    await expect(todoTitles(page)).toHaveText([high]);
    await expect(page.getByText(`Filters: ${points} from 2.`)).toBeVisible();
    // Round 2 (AT-31.1): the apply keeps the focus in the range form, so Tab reaches To with no
    // new focus call
    await expect(range.getByLabel("From")).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(range.getByLabel("To")).toBeFocused();
    await page.keyboard.type("9");
    await page.keyboard.press("Enter");
    await expect(page.getByText(`Filters: ${points} from 2 to 9.`)).toBeVisible();
    await expect(todoTitles(page)).toHaveText([high]);
    await expect(range.getByLabel("To")).toBeFocused();
    // DEC-29.5: the range stays in page memory, never in the address
    expect(new URL(page.url()).search).toBe("");
    await press(page, "Clear filters", "Enter");
    await expect(todoTitles(page)).toHaveText([high, low, none]);
  });

  await test.step("AT-97: the project board sorts by the number field, empty values last", async () => {
    await chooseByTyping(page, "Sort by", points);
    await expect(page).toHaveURL(new RegExp(`\\?sort=cf\\.${pointsKey}&dir=asc$`));
    await expect(todoTitles(page)).toHaveText([low, high, none]);
    await chooseByTyping(page, "Direction", "Descending");
    await expect(todoTitles(page)).toHaveText([high, low, none]);
    await expect(page.getByText(`Sorted by ${points} — drag to reorder is off. Cards with no value come last.`)).toBeVisible();
    // KX-07: Back to board keeps the sort
    await todoTitles(page).filter({ hasText: high }).click();
    await page.getByRole("link", { name: "Back to board" }).click();
    await expect(page).toHaveURL(new RegExp(`\\?sort=cf\\.${pointsKey}&dir=desc$`));
    await expect(todoTitles(page)).toHaveText([high, low, none]);
  });

  await test.step("KX-11, AC-24 rule 7: the team board offers organisation fields only, and filters and sorts", async () => {
    await openBoard(page, `/teams/${teamId}`);
    await press(page, "Show filters", "Enter");
    await filterText(page, stamp);
    await expect(todoTitles(page)).toHaveCount(3);
    await expect(page.getByRole("group", { name: level })).toBeVisible();
    await expect(page.getByLabel(new RegExp(escapeRegExp(area)))).toHaveCount(0);
    await expect(page.getByLabel("Sort by").getByRole("option", { name: new RegExp(escapeRegExp(area)) })).toHaveCount(0);
    await page.getByRole("group", { name: level }).getByRole("checkbox", { name: "Low" }).focus();
    await page.keyboard.press("Space");
    await expect(todoTitles(page)).toHaveText([low]);
    await page.getByRole("group", { name: level }).getByRole("checkbox", { name: "Low" }).focus();
    await page.keyboard.press("Space");
    await chooseByTyping(page, "Sort by", points);
    await expect(todoTitles(page)).toHaveText([low, high, none]);
    await expect(page).toHaveURL(new RegExp(`/teams/${teamId}\\?sort=cf\\.${pointsKey}&dir=asc$`));
  });

  await test.step("KX-09: at 375 CSS px the filter and sort controls fit the page", async () => {
    await page.setViewportSize({ width: 375, height: 800 });
    await expect(page.getByLabel("Sort by")).toBeVisible();
    await expect(page.getByRole("group", { name: level })).toBeVisible();
    const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
    await expect.poll(fits).toBe(true);
    await scan(page, "team board field filters 375 px");
  });
});
