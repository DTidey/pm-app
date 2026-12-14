// Packet 015 AC7: the clean-checkout sign-in of docs/reviews/gate-i2-evidence.md, section 6.1,
// step 8, for each synthetic user. Each test has its own browser context.
import { expect, test } from "@playwright/test";

import {
  ADMINISTRATION,
  EXPECTED,
  type Named,
  USERS,
  signIn,
  signOut,
  signedInText,
  navigateToApi,
  openJson,
  sortedNames,
} from "./support";

for (const person of Object.values(USERS)) {
  test(`${person.username} signs in through Dex, sees the section 6.2 lists and signs out`, async ({
    page,
  }) => {
    const expected = EXPECTED[person.username];

    await test.step("sign in: Dex login form, then the name and the role on the page", async () => {
      await signIn(page, person);
    });

    await test.step("GET /api/v1/projects in the same browser", async () => {
      const projects = await openJson<{ items: Named[] }>(page, "/api/v1/projects");
      expect(sortedNames(projects.items)).toEqual([...expected.projects].sort());
    });

    // Packet 051 (DEC-48): a navigation sends no X-PM-CSRF-Token, so it reads nothing.
    await test.step("GET /api/v1/projects by navigation: 401 session_changed", async () => {
      const answer = await navigateToApi(page, "/api/v1/projects");
      expect(answer.status).toBe(401);
      expect(answer.body).toEqual({
        type: "session_changed",
        title: "The session changed. Read /api/v1/me again.",
        status: 401,
      });
    });

    await test.step("GET /api/v1/teams in the same browser", async () => {
      const teams = await openJson<{ items: Record<string, unknown>[] }>(page, "/api/v1/teams");
      expect(sortedNames(teams.items as unknown as Named[])).toEqual([...expected.teams].sort());
      if (person.username === "viewer") {
        // Packet 009: a Portfolio viewer sees only id, name and retired of each team.
        for (const team of teams.items) {
          expect(Object.keys(team).sort()).toEqual(["id", "name", "retired"]);
        }
      }
    });

    // Packet 018 AC13: only the administrator sees the Administration link and the user screen.
    // Every other user gets "Page not found." on the admin path.
    await test.step("Administration: link and user screen for the administrator only", async () => {
      await page.goto("/");
      await expect(page.getByText(signedInText(person))).toBeVisible();
      const link = page.getByRole("link", { name: ADMINISTRATION });
      if (person.username === "admin") {
        await link.click();
        await expect(page).toHaveURL(/\/admin\/users$/);
        await expect(page.getByRole("heading", { level: 2, name: "Users" })).toBeVisible();
        // dev-seed profiles get a name and an email at their first sign-in, so only the
        // administrator's own row is certain here. The four synthetic users are listed.
        await expect(page.getByRole("cell", { name: person.email, exact: true })).toBeVisible();
        await expect(page.getByRole("row")).toHaveCount(5);
      } else {
        await expect(link).toHaveCount(0);
        await page.goto("/admin/users");
        await expect(page.getByRole("heading", { name: "Page not found." })).toBeVisible();
      }
    });

    await test.step("sign out: the signed-out page", async () => {
      await page.goto("/");
      await expect(page.getByText(signedInText(person))).toBeVisible();
      await signOut(page);
    });
  });
}
