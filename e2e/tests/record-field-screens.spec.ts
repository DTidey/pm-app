// Packet 172 (I4-16b, spec 147 section f): the project and risk/issue field screens in a real
// browser, with the axe scan of each screen.
// - AT-56 bullets 2 to 4 (AT-56.31, AT-56.32): "Required when created" on the Fields screen, the
//   create forms, a project from before the flag, and its next edit.
// - AT-54.14, AT-54.15, AT-54.22, AT-70.25: the record type choices of both field managers.
// - AT-76 (AT-76.10 to AT-76.13): a Portfolio viewer on the project list, the project page and a
//   risk/issue detail.
// A required organisation field refuses every create without a value, in every later spec too.
// So each test retires its organisation fields in `finally`. The stack runs one test at a time.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

interface Definition {
  id: string;
  label: string;
}

// The sticky app header covers the top links and buttons of a scrolled page, and axe then reports
// them as too small (target-size). A scan of a scrolled screen starts from the top of the page.
async function scanFromTop(page: Page, screen: string): Promise<void> {
  await page.evaluate(() => window.scrollTo(0, 0));
  await scan(page, screen);
}

// The ID of the active organisation field with this label.
async function fieldId(page: Page, recordType: string, label: string): Promise<string> {
  const list = await api(page, "GET", `/api/v1/fields?record_type=${recordType}&state=active`);
  const found = (list.items as Definition[]).find((field) => field.label === label);
  expect(found, `field ${label}`).toBeDefined();
  return found?.id ?? "";
}

// The administrator creates an organisation field on the Fields screen, marked required.
async function createRequired(page: Page, recordType: "project" | "risk_issue", label: string, list: string) {
  await page.getByLabel("Record type").selectOption(recordType);
  await expect(page.getByRole("table", { name: `Active ${list}` }).or(page.getByText(`No active ${list}.`))).toBeVisible();
  await page.getByRole("button", { name: "Create field" }).click();
  const form = page.getByRole("form", { name: "Create field" });
  await form.getByLabel("Label").fill(label);
  await expect(form.getByLabel("Show on cards")).toHaveCount(0);
  await form.getByLabel("Required when created").check();
  await scan(page, `${recordType} field form`);
  await form.getByRole("button", { name: "Create" }).click();
  const row = page.getByRole("table", { name: `Active ${list}` }).getByRole("row", { name: new RegExp(label) });
  await expect(row.getByText("Required when created")).toBeVisible();
}

test("AT-56: required when created on the Fields screen, the create forms and the next edit", async ({ browser }) => {
  const word = stamp();
  const budget = `Budget ${word}`;
  const impact = `Impact ${word}`;
  const owner = await signedInPage(browser, USERS.owner);
  // AT-56 bullet 3: a project from before the field became required.
  const older = await seedProject(owner.page, `Older ${word}`, {});
  const admin = await signedInPage(browser, USERS.admin);
  const required: string[] = [];
  try {
    await test.step("AT-54.14, AT-54.15, AT-56.32: the administrator marks a project and a risk/issue field required", async () => {
      await admin.page.goto("/admin/fields");
      await createRequired(admin.page, "project", budget, "organisation project fields");
      required.push(await fieldId(admin.page, "project", budget));
      await createRequired(admin.page, "risk_issue", impact, "organisation risk/issue fields");
      required.push(await fieldId(admin.page, "risk_issue", impact));
      await scan(admin.page, "Fields screen, risks and issues");
    });

    const page = owner.page;
    await test.step("AT-56 bullet 2, AT-56.31: the project form marks the field and refuses a create without it", async () => {
      await page.goto("/projects");
      await page.getByRole("button", { name: "Create project" }).click();
      const form = page.getByRole("form", { name: "Create project" });
      await form.getByLabel("Name", { exact: true }).fill(`New ${word}`);
      const field = form.getByLabel(`${budget} (required)`);
      await expect(field).toBeVisible();
      await form.getByRole("button", { name: "Create", exact: true }).click();
      await expect(form.getByText(`Enter a value for ${budget}. It is required when a project is created.`)).toBeVisible();
      await scan(page, "project form with a required field");
      await field.fill("CC-100");
      await form.getByRole("button", { name: "Create", exact: true }).click();
      await expect(page.getByText(new RegExp(`created: New ${word}$`))).toBeVisible();
    });

    await test.step("AT-56 bullets 3 and 4: the older project stays readable, and its next edit needs the value", async () => {
      await page.goto(`/projects/${older.id}/overview`);
      const fields = page.getByRole("region", { name: "Fields" }).first();
      await expect(fields.getByText(`${budget}`)).toBeVisible();
      await page.getByRole("button", { name: "Edit project" }).click();
      const edit = page.getByRole("form", { name: "Edit project" });
      await edit.getByLabel("Target date (optional)").fill("2027-12-31");
      await edit.getByRole("button", { name: "Save", exact: true }).click();
      await expect(
        edit.getByText(`${budget} needs a value first. Set it in the fields of this project, then save again.`),
      ).toBeVisible();
      await scanFromTop(page, "project edit refusal");
      await edit.getByRole("button", { name: "Cancel" }).click();
      await fields.getByRole("button", { name: `Set ${budget}` }).click();
      const set = page.getByRole("form", { name: `Set ${budget}` });
      await set.getByLabel(budget).fill("CC-200");
      await set.getByRole("button", { name: "Save" }).click();
      await expect(fields.getByText("CC-200")).toBeVisible();
      await page.getByRole("button", { name: "Edit project" }).click();
      await edit.getByLabel("Target date (optional)").fill("2027-12-31");
      await edit.getByRole("button", { name: "Save", exact: true }).click();
      await expect(page.getByText("Saved.").first()).toBeVisible();
    });

    await test.step("AT-56 bullet 2: the risk/issue Dialog marks the field and refuses a create without it", async () => {
      await page.getByRole("button", { name: "New risk or issue" }).click();
      const dialog = page.getByRole("dialog", { name: "New risk or issue" });
      await dialog.getByLabel("Title").fill(`Supplier ${word}`);
      const field = dialog.getByLabel(`${impact} (required)`);
      await expect(field).toBeVisible();
      await dialog.getByRole("button", { name: "Create" }).click();
      await expect(dialog.getByText(`Enter a value for ${impact}. It is required when a risk or issue is created.`)).toBeVisible();
      await scan(page, "risk/issue Dialog with a required field");
      await field.fill("High");
      await dialog.getByRole("button", { name: "Create" }).click();
      await expect(dialog).toHaveCount(0);
      await expect(page.getByRole("table", { name: "Risks and issues register" }).getByText(`Supplier ${word}`)).toBeVisible();
    });
  } finally {
    for (const id of required) {
      await api(admin.page, "POST", `/api/v1/fields/${id}/retire`);
    }
    await admin.context.close();
    await owner.context.close();
  }
});

test("AT-54.22, AT-70.25: the owner creates a project custom field on risks/issues, with no card control", async ({ browser }) => {
  const word = stamp();
  const { context, page } = await signedInPage(browser, USERS.owner);
  const project = await seedProject(page, `Fields ${word}`, {});
  await page.goto(`/projects/${project.id}`);
  await page.getByRole("button", { name: "Project fields" }).click();
  await page.getByLabel("Record type").selectOption("risk_issue");
  const panel = page.getByRole("region", { name: "Project fields on risks and issues" });
  await panel.getByRole("button", { name: "Create field" }).click();
  const form = panel.getByRole("form", { name: "Create field" });
  await form.getByLabel("Label").fill(`Escalation ${word}`);
  await expect(form.getByLabel("Show on cards")).toHaveCount(0);
  await expect(form.getByLabel("Required when created")).toHaveCount(0);
  await form.getByRole("button", { name: "Create" }).click();
  const table = panel.getByRole("table", { name: "Active project fields on risks/issues" });
  await expect(table.getByRole("row", { name: new RegExp(`Escalation ${word}`) })).toBeVisible();
  await expect(panel.getByRole("form", { name: "Fields on the board cards" })).toHaveCount(0);
  await scanFromTop(page, "project fields on risks and issues");
  await context.close();
});

test("AT-76: a Portfolio viewer reads readable values and no Contributors only field", async ({ browser }) => {
  const word = stamp();
  const sponsor = `Sponsor ${word}`;
  const secret = `Secret ${word}`;
  const area = `Area ${word}`;
  const hidden = `Hidden ${word}`;
  const admin = await signedInPage(browser, USERS.admin);
  // Each organisation field shows on every record of its type in every later spec, so the test
  // retires all four in `finally`.
  const created: string[] = [];
  const create = async (body: Record<string, unknown>) => {
    const field = await api(admin.page, "POST", "/api/v1/fields", { type: "text", settings: {}, ...body });
    created.push(String(field.id));
    return String(field.key);
  };
  try {
    const sponsorKey = await create({ record_type: "project", label: sponsor });
    const secretKey = await create({ record_type: "project", label: secret, contributors_only: true });
    const areaKey = await create({ record_type: "risk_issue", label: area });
    const hiddenKey = await create({ record_type: "risk_issue", label: hidden, contributors_only: true });

    const owner = await signedInPage(browser, USERS.owner);
    const name = `Viewer values ${word}`;
    const project = await seedProject(owner.page, name, {});
    const revision = Number((await api(owner.page, "GET", `/api/v1/projects/${project.id}`)).revision);
    await api(
      owner.page,
      "PATCH",
      `/api/v1/projects/${project.id}`,
      { custom_values: { [sponsorKey]: "Finance board", [secretKey]: "GBP 2m" } },
      revision,
    );
    const risk = await api(owner.page, "POST", `/api/v1/projects/${project.id}/risks-issues`, {
      kind: "risk",
      title: `Risk ${word}`,
      custom_values: { [areaKey]: "North site", [hiddenKey]: "Legal hold" },
    });
    await owner.context.close();

    const { context, page } = await signedInPage(browser, USERS.viewer);
    await test.step("AT-76 project list: the row holds the readable value only", async () => {
      await page.goto("/projects");
      const row = page.getByRole("row", { name: new RegExp(name) });
      await expect(row.getByText("Finance board")).toBeVisible();
      await expect(row.getByText(sponsor)).toBeVisible();
      await expect(row.getByText(secret)).toHaveCount(0);
      await expect(row.getByText("GBP 2m")).toHaveCount(0);
      await scan(page, "project list with field values");
    });

    await test.step("AT-76.10, AT-76.11: the project page shows the readable value and no Contributors only field", async () => {
      await page.getByRole("link", { name }).click();
      const fields = page.getByRole("region", { name: "Fields" }).first();
      await expect(fields.getByText("Finance board")).toBeVisible();
      await expect(page.getByText(secret)).toHaveCount(0);
      await expect(page.getByText("GBP 2m")).toHaveCount(0);
      // AT-74.11 for a reader without edit authority: no Set control.
      await expect(fields.getByRole("button", { name: /^Set / })).toHaveCount(0);
      await scan(page, "viewer project page fields");
    });

    await test.step("AT-76.12, AT-76.13: the risk/issue detail shows the readable value and no Contributors only field", async () => {
      const riskId = String(risk.display_id);
      await page.getByRole("button", { name: `Open ${riskId}`, exact: true }).click();
      const detail = page.getByRole("region", { name: new RegExp(`^${riskId}: `) });
      await expect(detail.getByText("North site")).toBeVisible();
      await expect(detail.getByText(area)).toBeVisible();
      await expect(detail.getByText(hidden)).toHaveCount(0);
      await expect(detail.getByText("Legal hold")).toHaveCount(0);
      await scan(page, "viewer risk/issue fields");
    });
    await context.close();
  } finally {
    for (const id of created) {
      await api(admin.page, "POST", `/api/v1/fields/${id}/retire`);
    }
    await admin.context.close();
  }
});
