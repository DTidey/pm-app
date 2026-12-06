// Packet 013: the board and task routes of packet 012.
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { WorkflowState } from "./labels";

export type DoneScope = "recent" | "all";

export interface TaskCard {
  id: string;
  display_id: string;
  title: string;
  team: { id: string; name: string };
  status: WorkflowState;
  workflow_revision: number;
  scope_revision: number;
}

export interface BoardColumn {
  status: WorkflowState;
  items: TaskCard[];
  total: number;
}

export interface DoneWindow {
  scope: DoneScope;
  cutoff: string;
  recent_total: number;
  all_total: number;
}

export interface ProjectBoard {
  project: { id: string; display_id: string; name: string };
  columns: BoardColumn[];
  done_window: DoneWindow;
}

export interface TaskCreateBody {
  title: string;
  description?: string;
  team_id?: string;
  project_id: string;
}

export function getBoard(
  projectId: string,
  done: DoneScope,
  interaction: Interaction,
): Promise<ApiResult<ProjectBoard>> {
  const path = `/api/v1/projects/${encodeURIComponent(projectId)}/board?done=${done}`;
  return requestJson<ProjectBoard>(path, { interaction });
}

export function createTask(body: TaskCreateBody, csrfToken: string): Promise<ApiResult<unknown>> {
  return requestJson<unknown>("/api/v1/tasks", {
    interaction: "user",
    method: "POST",
    csrfToken,
    body,
  });
}

// KX-08: the destination and the revisions that the board showed, nothing else.
export function moveTask(
  card: TaskCard,
  status: WorkflowState,
  csrfToken: string,
): Promise<ApiResult<TaskCard>> {
  let path: string;
  try {
    path = `/api/v1/tasks/${encodeURIComponent(card.id)}/move`;
  } catch {
    // encodeURIComponent throws a URIError for an unpaired surrogate. The move fails cleanly.
    return Promise.resolve({ kind: "failed" });
  }
  return requestJson<TaskCard>(path, {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: {
      status,
      expected_workflow_revision: card.workflow_revision,
      expected_scope_revision: card.scope_revision,
    },
  });
}
