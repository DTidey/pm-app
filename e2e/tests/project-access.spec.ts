// Packet 165 (spec 147 section d, I4-11): the access section of the project page. The owner adds
// and removes a team grant and restricts the project. The owner transfers a restricted project to
// the contributor and then loses it (DEC-62.3, Decision 3 A). A Portfolio viewer reads the page with
// no access control. The axe-core scan covers the section and each open Dialog. Each test builds
// its own project.
import { type Page, expect, test } from "@playwright/test";

import { scan } from "./axe";
import { api, seedProject, signedInPage, stamp } from "./manual-support";
import { USERS } from "./support";

async function chooseCandidate(page: Page, label: string, text: string, pick: string) {
  await page.getByLabel(label).fill(text);
  await page.getByLabel(label).press("Enter");
  await page.getByRole("list", { name: `${label} results` }).getByRole("button", { name: pick }).click();
}

// AT-14 (AC-12, AC-03): the owner grants the Data team, restricts the project after the
// confirmation that names the grant, and removes the grant after its confirmation.
test("AT-14.18, AT-14.19: the owner manages the grants and the visibility", async ({ browser }) => {
  const { page } = await signedInPage(browser, USERS.owner);
  const project = await seedProject(page, `Access ${stamp()}`, {});
  await page.goto(`/projects/${project.id}/overview`);
  const section = page.getByRole("region", { name: "Access", exact: true });
  const grants = section.getByRole("list", { name: "Grants" });

  await test.step("AT-14: the owner grants the Data team on an organisation project", async () => {
    await expect(section.getByText("Grants take effect when the project is restricted.")).toBeVisible();
    await section.getByLabel("Grant access to").selectOption("team");
    await chooseCandidate(page, "Find a team", "Data", "Add Data");
    await expect(section.getByText("Access granted to the team Data.")).toBeVisible();
    await expect(grants.getByRole("listitem")).toHaveCount(1);
    await expect(grants).toContainText("Data");
  });

  await test.step("axe: the access section", async () => {
    await scan(page, "project access section");
  });

  await test.step("AC-03: the owner restricts the project, and the confirmation names the grant", async () => {
    await section.getByRole("button", { name: "Restrict the project" }).click();
    const dialog = page.getByRole("dialog", { name: "Change the visibility to Restricted" });
    await expect(dialog).toContainText("these grants: the team Data");
    await expect(dialog).toContainText("Every other user loses access");
    await scan(page, "visibility dialog");
    await dialog.getByRole("button", { name: "Change to Restricted" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByLabel("Project information")).toContainText("Restricted");
  });

  await test.step("AT-14: the owner removes the grant after the confirmation", async () => {
    await grants.getByRole("button", { name: "Remove access of Data" }).click();
    const dialog = page.getByRole("dialog", { name: "Remove access" });
    await expect(dialog).toContainText("the team Data");
    await scan(page, "remove access dialog");
    await dialog.getByRole("button", { name: "Remove access" }).click();
    await expect(dialog).toHaveCount(0);
    await expect(section.getByText("No grants.")).toBeVisible();
  });
});

// AT-19, AT-143 (owner transfer screen), DEC-62.3: the owner transfers a restricted project to the
// contributor. The confirmation says that the owner loses access with no other route, and adds no
// grant. The former owner's page then shows the project as not found. The new owner manages it.
test("AT-19.20, AT-19.21, AT-143: the owner transfers a restricted project", async ({ browser }) => {
  const contributor = await signedInPage(browser, USERS.contributor);
  const { page } = await signedInPage(browser, USERS.owner);
  const project = await seedProject(page, `Transfer ${stamp()}`, {});
  await api(page, "PUT", `/api/v1/projects/${project.id}/visibility`, { visibility: "restricted" }, 1);
  await page.goto(`/projects/${project.id}/overview`);
  const section = page.getByRole("region", { name: "Access", exact: true });

  await test.step("AT-19: the owner chooses the contributor and reads the confirmation", async () => {
    await section.getByRole("button", { name: "Transfer owner" }).click();
    const dialog = page.getByRole("dialog", { name: "Transfer owner" });
    await chooseCandidate(page, "Find a Contributor or administrator", "contributor", "Choose contributor");
    await expect(dialog).toContainText("contributor becomes the owner.");
    await expect(dialog).toContainText("loses access to this restricted project unless another grant or route applies.");
    await expect(dialog).toContainText("The transfer adds no grant");
    await scan(page, "owner transfer dialog");
    await dialog.getByRole("button", { name: "Transfer to contributor" }).click();
    await expect(dialog).toHaveCount(0);
  });

  await test.step("DEC-62.3: the former owner loses the restricted project", async () => {
    await expect(page.getByText("This project was not found.")).toBeVisible();
    await expect(page.getByRole("region", { name: "Access", exact: true })).toHaveCount(0);
  });

  await test.step("AT-19: the new owner manages the project", async () => {
    await contributor.page.goto(`/projects/${project.id}/overview`);
    const access = contributor.page.getByRole("region", { name: "Access", exact: true });
    await expect(access.getByRole("button", { name: "Transfer owner" })).toBeVisible();
    await expect(contributor.page.getByLabel("Project information")).toContainText("contributor");
  });
});

// AT-14 negative access (AC-12, AC-02): a Portfolio viewer reads the project page with no access
// section and no access control.
test("AT-14.20: a Portfolio viewer sees no access control", async ({ browser }) => {
  const owner = await signedInPage(browser, USERS.owner);
  const project = await seedProject(owner.page, `Viewer access ${stamp()}`, {});
  const { page } = await signedInPage(browser, USERS.viewer);
  await page.goto(`/projects/${project.id}/overview`);
  await expect(page.getByRole("heading", { level: 2, name: new RegExp(project.name) })).toBeVisible();
  await expect(page.getByRole("region", { name: "Access", exact: true })).toHaveCount(0);
  await expect(page.getByRole("button", { name: /Transfer owner|Restrict the project|Remove access/ })).toHaveCount(0);
  await scan(page, "project page of a viewer");
});
