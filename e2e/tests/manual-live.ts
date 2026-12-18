// Packet 063, manual session M7 (AT-136.9): user A changes the same board and the same task while
// user B does a journey of M1 or M2. Each change reaches B live. B keeps its focus.
import { type Page, expect } from "@playwright/test";

import { focusOf } from "./manual-input";
import { api, moveTask, stamp } from "./manual-support";
import { card, column, openJson } from "./support";

export interface Live {
  // A changes the board of the project. It returns when the board of B shows the change.
  board: (projectId: string) => Promise<void>;
  // A changes the task. It returns when the task page of B shows the change.
  task: (taskId: string) => Promise<void>;
}

async function platformId(page: Page): Promise<string> {
  const teams = await openJson<{ items: { id: string; name: string }[] }>(page, "/api/v1/teams?limit=200");
  const platform = teams.items.find((team) => team.name === "Platform");
  expect(platform, "the team Platform").toBeDefined();
  return platform?.id ?? "";
}

// The focus of B does not move when the change of A arrives.
async function expectSameFocus(b: Page, change: () => Promise<void>): Promise<void> {
  const before = await focusOf(b);
  await change();
  expect(await focusOf(b), "the focus of B after the live change of A").toEqual(before);
}

export function liveChanges(a: Page, b: Page): Live {
  return {
    board: async (projectId) => {
      const title = `Live extra ${stamp()}`;
      await expectSameFocus(b, async () => {
        const created = await api(a, "POST", "/api/v1/tasks", { title, team_id: await platformId(a), project_id: projectId });
        await expect(card(column(b, "To Do"), title)).toBeVisible();
        await moveTask(a, String(created.id), "blocked");
        await expect(card(column(b, "Blocked"), title)).toBeVisible();
      });
    },
    task: async (taskId) => {
      const text = `Description of A ${stamp()}`;
      await expectSameFocus(b, async () => {
        const task = await openJson<Record<string, number>>(a, `/api/v1/tasks/${taskId}`);
        await api(a, "PATCH", `/api/v1/tasks/${taskId}`, { description: text }, task.detail_revision);
        await expect(b.getByText(text, { exact: true })).toBeVisible();
      });
    },
  };
}
