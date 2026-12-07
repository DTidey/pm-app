// Packet 013: the board and task routes of packet 012. Packet 017: Sort by, Load more and the
// reorder.
import { type ApiResult, type Interaction, requestJson } from "./api";
import { type BoardOrder, orderQuery } from "./boardSort";
import type { WorkflowState } from "./labels";

export type DoneScope = "recent" | "all";

// Packet 019: a person on a task. `name` is empty for a profile without a name.
export interface Person {
  id: string;
  name: string;
}

export interface TaskCard {
  id: string;
  display_id: string;
  title: string;
  team: { id: string; name: string };
  status: WorkflowState;
  workflow_revision: number;
  scope_revision: number;
  // Packet 019 (KX-02): every assignee, in name order.
  assignees: Person[];
}

export interface BoardColumn {
  status: WorkflowState;
  items: TaskCard[];
  total: number;
  // Packet 017: asks for the next page. Null on the last page. The client never reads it.
  next_cursor: string | null;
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

export interface ColumnPage extends BoardColumn {
  done_window: DoneWindow | null;
}

// KX-10: the new neighbours in the order the user saw, or an edge of the whole column.
export type Placement = { before_id?: string; after_id?: string } | { to: "top" | "bottom" };

export interface TaskCreateBody {
  title: string;
  description?: string;
  team_id?: string;
  project_id: string;
}

function boardQuery(done: DoneScope, order: BoardOrder): string {
  const sort = orderQuery(order);
  return sort === "" ? `done=${done}` : `done=${done}&${sort}`;
}

export function getBoard(
  projectId: string,
  done: DoneScope,
  order: BoardOrder,
  interaction: Interaction,
): Promise<ApiResult<ProjectBoard>> {
  const path = `/api/v1/projects/${encodeURIComponent(projectId)}/board?${boardQuery(done, order)}`;
  return requestJson<ProjectBoard>(path, { interaction });
}

export interface ColumnRequest {
  done: DoneScope;
  order: BoardOrder;
  cursor?: string;
  limit?: number;
}

// Packet 017 (KX-04): the next page of one column, or its first `limit` cards.
export function getColumn(
  projectId: string,
  status: WorkflowState,
  request: ColumnRequest,
  interaction: Interaction,
): Promise<ApiResult<ColumnPage>> {
  let query = boardQuery(request.done, request.order);
  if (request.limit !== undefined) {
    query += `&limit=${request.limit}`;
  }
  if (request.cursor !== undefined) {
    query += `&cursor=${encodeURIComponent(request.cursor)}`;
  }
  const path = `/api/v1/projects/${encodeURIComponent(projectId)}/board/columns/${status}?${query}`;
  return requestJson<ColumnPage>(path, { interaction });
}

// Packet 017 (KX-10): the board and the column that the board showed, and the placement. No
// rank: the server computes it.
export function reorderTask(
  card: TaskCard,
  placement: Placement,
  csrfToken: string,
): Promise<ApiResult<TaskCard>> {
  let path: string;
  try {
    path = `/api/v1/tasks/${encodeURIComponent(card.id)}/reorder`;
  } catch {
    return Promise.resolve({ kind: "failed" });
  }
  return requestJson<TaskCard>(path, {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: { board: "project", column: card.status, ...placement },
  });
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
