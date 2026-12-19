// Packet 063, manual session M7 (AT-136.9): user A changes the same board and the same task while
// user B does a journey of M1 or M2. Each change reaches B live. B keeps its focus.
import { type Page, expect } from "@playwright/test";

import { expectVisibleFocus, focusOf } from "./manual-input";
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

export type Input = "keyboard" | "pointer";

// Mark the focused element of B, so the check after the change can prove that it is the same
// element and not a new one with the same name.
function markFocus(b: Page): Promise<boolean> {
  return b.evaluate(() => {
    const state = window as unknown as { pmMarked?: Element | null };
    state.pmMarked = document.activeElement;
    return document.activeElement !== null && document.activeElement !== document.body;
  });
}

function sameFocus(b: Page): Promise<boolean> {
  return b.evaluate(() => {
    const marked = (window as unknown as { pmMarked?: Element | null }).pmMarked ?? null;
    return marked !== null && marked === document.activeElement && marked.isConnected;
  });
}

// The focus of B does not move when the change of A arrives. Before the change, B must have the
// focus on a control: with a visible indicator in a keyboard flow, or on any control in a pointer
// flow. After the change, the same element has the focus. Focus on the page never passes.
async function expectSameFocus(b: Page, input: Input, change: () => Promise<void>): Promise<void> {
  const before = input === "keyboard" ? await expectVisibleFocus(b, "the focus of B before the change of A") : await focusOf(b);
  expect(await markFocus(b), "B has the focus on a control before the change of A").toBe(true);
  await change();
  expect(await focusOf(b), "the focus of B after the live change of A").toEqual(before);
  expect(await sameFocus(b), "the same element of B keeps the focus").toBe(true);
}

export function liveChanges(a: Page, b: Page, input: Input = "keyboard"): Live {
  return {
    board: async (projectId) => {
      const title = `Live extra ${stamp()}`;
      await expectSameFocus(b, input, async () => {
        const created = await api(a, "POST", "/api/v1/tasks", { title, team_id: await platformId(a), project_id: projectId });
        await expect(card(column(b, "To Do"), title)).toBeVisible();
        await moveTask(a, String(created.id), "blocked");
        await expect(card(column(b, "Blocked"), title)).toBeVisible();
      });
    },
    task: async (taskId) => {
      const text = `Description of A ${stamp()}`;
      await expectSameFocus(b, input, async () => {
        const task = await openJson<Record<string, number>>(a, `/api/v1/tasks/${taskId}`);
        await api(a, "PATCH", `/api/v1/tasks/${taskId}`, { description: text }, task.detail_revision);
        await expect(b.getByText(text, { exact: true })).toBeVisible();
      });
    },
  };
}
