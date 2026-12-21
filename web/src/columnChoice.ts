// Packet 047 (KX-09): the column that the narrow board shows, for each project. The session
// storage of the tab holds the project ID, the account ID and the column key only (DEC-29.5), so
// a reload and a return from the task page keep the choice. Sign-out and an account switch clear
// the storage (clearBrowserState in api.ts).
//
// Round 2 (AT-108, AC-29): a full page load as another account starts a new App with no previous
// account, so no purge runs. The entry therefore names the account that wrote it, as the history
// entries do (route.ts, PM-33 A). Only that account reads it. The board reads it only with the
// account of a confirmed /me answer.
import { WORKFLOW_STATES, type WorkflowState } from "./labels";
import { sessionFrozen } from "./sessionFreeze";

const PREFIX = "pm.board-column.";

interface StoredChoice {
  account: string;
  column: WorkflowState;
}

function isState(value: unknown): value is WorkflowState {
  return WORKFLOW_STATES.some((state) => state === value);
}

function parse(raw: string | null): StoredChoice | null {
  if (raw === null) {
    return null;
  }
  try {
    const value: unknown = JSON.parse(raw);
    if (typeof value !== "object" || value === null) {
      return null;
    }
    const { account, column } = value as Record<string, unknown>;
    return typeof account === "string" && isState(column) ? { account, column } : null;
  } catch {
    return null; // not JSON, for example the bare key of round 1
  }
}

// The column that this account stored, or To Do. An entry of another account, without an owner
// or with an unknown value gives To Do and is removed.
export function readColumn(projectId: string, account: string): WorkflowState {
  try {
    const key = PREFIX + projectId;
    const raw = window.sessionStorage.getItem(key);
    const stored = parse(raw);
    if (stored !== null && stored.account === account) {
      return stored.column;
    }
    if (raw !== null) {
      window.sessionStorage.removeItem(key);
    }
    return "todo";
  } catch {
    return "todo"; // storage blocked by the browser: the choice lasts for this page only
  }
}

export function saveColumn(projectId: string, account: string, column: WorkflowState): void {
  // Packet 073 round 2 (AT-108.1, DEC-29.5): a screen of an ended session writes nothing back.
  if (sessionFrozen()) {
    return;
  }
  const stored: StoredChoice = { account, column };
  try {
    window.sessionStorage.setItem(PREFIX + projectId, JSON.stringify(stored));
  } catch {
    // storage blocked or full: the board keeps the choice in page memory only
  }
}

// Round 3 (AT-108, DEC-29.5): at each confirmed /me answer, before any screen renders, remove
// every choice that the confirmed account did not write. With no account (signed out), remove
// every choice. So the choices of another account never stay, also for projects that the new
// account does not open.
export function dropForeignColumns(account: string | null): void {
  try {
    const storage = window.sessionStorage;
    const keys = Array.from({ length: storage.length }, (_, index) => storage.key(index));
    for (const key of keys) {
      if (key === null || !key.startsWith(PREFIX)) {
        continue;
      }
      const stored = parse(storage.getItem(key));
      if (account === null || stored === null || stored.account !== account) {
        storage.removeItem(key);
      }
    }
  } catch {
    // storage blocked by the browser: it holds no choice
  }
}
