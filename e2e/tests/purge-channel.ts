// Packet 070: the runner side of the purge channel of e2e/run_e2e.py (`PurgeChannel`). The
// runner has no database client and no Docker, so it asks the host. The host sets the
// notifications of one task title to 91 days old and runs the `notifications-purge` operator
// command, the same purge that the API runs at start-up and every hour (NT-03).
import { readFile, rename, writeFile } from "node:fs/promises";

import { expect } from "@playwright/test";

// The one Node global that this file reads. The package has no @types/node.
declare const process: { env: Record<string, string | undefined> };

export interface PurgeAnswer {
  // The number of notification rows that the host aged.
  aged: number;
  // The last output line of `notifications-purge`, for example
  // "notifications-purge: deleted 1 notifications, published 1 inbox events".
  purge: string;
}

// The purge of one aged row with the number of inbox events that it published.
export function purgeLine(events: number): string {
  return `notifications-purge: deleted 1 notifications, published ${events} inbox events`;
}

let sent = 0;

// Age the notifications of the tasks with this title, run the purge and return the answer.
export async function ageAndPurge(title: string): Promise<PurgeAnswer> {
  const folder = process.env.PM_E2E_CHANNEL ?? "";
  expect(folder, "PM_E2E_CHANNEL: run the browser smoke test with make e2e-dev").not.toBe("");
  sent += 1;
  const name = `purge-${Date.now().toString(36)}-${sent}`;
  // The host reads only complete `.request` files, so the file gets its name after the write.
  await writeFile(`${folder}/${name}.partial-request`, JSON.stringify({ title }), "utf-8");
  await rename(`${folder}/${name}.partial-request`, `${folder}/${name}.request`);
  let answer: Record<string, unknown> = {};
  await expect
    .poll(
      async () => {
        try {
          answer = JSON.parse(await readFile(`${folder}/${name}.response`, "utf-8")) as Record<string, unknown>;
          return true;
        } catch {
          return false;
        }
      },
      { message: "the answer of the purge channel", timeout: 120_000 },
    )
    .toBe(true);
  expect(answer.error, "the error of the purge channel").toBeUndefined();
  return { aged: Number(answer.aged), purge: String(answer.purge) };
}
