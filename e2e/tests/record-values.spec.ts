// Packet 168 (I4-15b, spec 147 section f): the owner sets a custom value on the project page and on
// a risk/issue, in a real browser with the axe scan of each screen. AT-54 (values), AT-74.7 and
// AT-74.9. Each test builds its own project and its own project custom field on risks/issues. The
// organisation project field has a unique label and is not required, so other tests still create
// projects.
import { expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

const OPTIONS = [
  { label: "Low", colour: "green" },
  { label: "High", colour: "red" },
];

test("AT-54, AT-74: the owner sets values on the project page and on a risk/issue", async ({ browser }) => {
  const word = stamp();
  const sponsor = `Sponsor ${word}`;
  const admin = await signedInPage(browser, USERS.admin);
  await api(admin.page, "POST", "/api/v1/fields", { record_type: "project", label: sponsor, type: "text", settings: {} });
  await admin.context.close();

  const { context, page } = await signedInPage(browser, USERS.owner);
  const project = await seedProject(page, `Values ${word}`, {});
  const area = `Area ${word}`;
  await api(page, "POST", "/api/v1/fields", {
    record_type: "risk_issue",
    project_id: project.id,
    label: area,
    type: "single_select",
    settings: { options: OPTIONS },
  });
  const risk = await api(page, "POST", `/api/v1/projects/${project.id}/risks-issues`, { kind: "risk", title: `Risk ${word}` });
  const riskId = String(risk.display_id);

  await test.step("AT-54, AT-74.7: the owner sets the organisation project field", async () => {
    await page.goto(`/projects/${project.id}/overview`);
    const fields = page.getByRole("region", { name: "Fields" }).first();
    await fields.getByRole("button", { name: `Set ${sponsor}` }).click();
    const form = page.getByRole("form", { name: `Set ${sponsor}` });
    await form.getByLabel(sponsor).fill("Finance office");
    await scan(page, "project field editor");
    await form.getByRole("button", { name: "Save" }).click();
    await expect(fields.getByText("Saved.")).toBeVisible();
    await expect(fields.getByText("Finance office")).toBeVisible();
    await scan(page, "project fields");
  });

  await test.step("AT-54, AT-74.9: the owner sets the project custom field of the risk/issue", async () => {
    await page.getByRole("button", { name: `Open ${riskId}`, exact: true }).click();
    const detail = page.getByRole("region", { name: new RegExp(`^${riskId}: `) });
    await expect(detail).toBeVisible();
    await detail.getByRole("button", { name: `Set ${area}` }).click();
    const form = detail.getByRole("form", { name: `Set ${area}` });
    await form.getByLabel(area).selectOption({ label: "High" });
    await form.getByRole("button", { name: "Save" }).click();
    await expect(detail.getByText("High", { exact: true })).toBeVisible();
    await scan(page, "risk/issue fields");
  });
  await context.close();
});
