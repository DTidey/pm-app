// Packet 047 (KX-09): the column that the narrow board shows, for each project. The session
// storage of the tab holds the project ID and the column key only (DEC-29.5), so a reload and a
// return from the task page keep the choice. Sign-out and an account switch clear the storage
// (clearBrowserState in api.ts).
import { WORKFLOW_STATES, type WorkflowState } from "./labels";

const PREFIX = "pm.board-column.";

function isState(value: string | null): value is WorkflowState {
  return WORKFLOW_STATES.some((state) => state === value);
}

// The stored column, or To Do. An unknown value gives To Do.
export function readColumn(projectId: string): WorkflowState {
  try {
    const value = window.sessionStorage.getItem(PREFIX + projectId);
    return isState(value) ? value : "todo";
  } catch {
    return "todo"; // storage blocked by the browser: the choice lasts for this page only
  }
}

export function saveColumn(projectId: string, status: WorkflowState): void {
  try {
    window.sessionStorage.setItem(PREFIX + projectId, status);
  } catch {
    // storage blocked or full: the board keeps the choice in page memory only
  }
}
