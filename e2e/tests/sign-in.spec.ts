// Packet 015 AC7: the clean-checkout sign-in of docs/reviews/gate-i2-evidence.md, section 6.1,
// step 8, for each synthetic user. Each test has its own browser context.
import { expect, test } from "@playwright/test";

import {
  EXPECTED,
  type Named,
  USERS,
  signIn,
  signOut,
  signedInText,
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

    await test.step("sign out: the signed-out page", async () => {
      await page.goto("/");
      await expect(page.getByText(signedInText(person))).toBeVisible();
      await signOut(page);
    });
  });
}
