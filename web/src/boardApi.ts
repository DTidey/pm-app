// Packet 013: the board and task routes of packet 012. Packet 017: Sort by, Load more and the
// reorder.
import { type ApiResult, type Interaction, currentSession, inSession, requestJson } from "./api";
import { type BoardFilters, NO_FILTERS, apiFilterQuery } from "./boardFilters";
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
  // Packet 045 (KX-06): the chosen assignees. The server saves them with the task.
  assignee_ids?: string[];
}

// Packet 024: the filter parameters follow the sort (KX-03). No filter adds nothing.
function boardQuery(done: DoneScope, order: BoardOrder, filters: BoardFilters): string {
  return [`done=${done}`, orderQuery(order), apiFilterQuery(filters)]
    .filter((part) => part !== "")
    .join("&");
}

export function getBoard(
  projectId: string,
  done: DoneScope,
  order: BoardOrder,
  interaction: Interaction,
  filters: BoardFilters = NO_FILTERS,
  signal?: AbortSignal,
): Promise<ApiResult<ProjectBoard>> {
  const query = boardQuery(done, order, filters);
  const path = `/api/v1/projects/${encodeURIComponent(projectId)}/board?${query}`;
  return requestJson<ProjectBoard>(path, { interaction, signal });
}

export interface ColumnRequest {
  done: DoneScope;
  order: BoardOrder;
  // Packet 024: the filter of the shown answer. The cursor is bound to it.
  filters?: BoardFilters;
  cursor?: string;
  limit?: number;
}

// Packet 017 (KX-04): the next page of one column, or its first `limit` cards.
export function getColumn(
  projectId: string,
  status: WorkflowState,
  request: ColumnRequest,
  interaction: Interaction,
  signal?: AbortSignal,
): Promise<ApiResult<ColumnPage>> {
  let query = boardQuery(request.done, request.order, request.filters ?? NO_FILTERS);
  if (request.limit !== undefined) {
    query += `&limit=${request.limit}`;
  }
  if (request.cursor !== undefined) {
    query += `&cursor=${encodeURIComponent(request.cursor)}`;
  }
  const path = `/api/v1/projects/${encodeURIComponent(projectId)}/board/columns/${status}?${query}`;
  return requestJson<ColumnPage>(path, { interaction, signal });
}

export interface PersonPage {
  items: Person[];
  total: number;
  next_cursor: string | null;
}

// Packet 024 (KX-03): one page of the eligible people that the assignment filter offers.
export function getBoardPeople(
  projectId: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<PersonPage>> {
  let path = `/api/v1/projects/${encodeURIComponent(projectId)}/board/people?limit=200`;
  if (cursor !== null) {
    path += `&cursor=${encodeURIComponent(cursor)}`;
  }
  return requestJson<PersonPage>(path, { interaction });
}

// Packet 045 (KX-06): every page of the eligible people of the project. They are the assignee
// candidates of a new project task, whatever the team (TK-03.P).
// Packet 051 round 2: every page belongs to the session of the first page. After an account
// change, no later page goes out with the new token, and the result is a failure.
export async function listEligiblePeople(
  projectId: string,
  interaction: Interaction,
): Promise<ApiResult<Person[]>> {
  const people: Person[] = [];
  const session = currentSession();
  let cursor: string | null = null;
  for (;;) {
    const after: string | null = cursor;
    const page: ApiResult<PersonPage> = await inSession(
      session,
      (): Promise<ApiResult<PersonPage>> => getBoardPeople(projectId, after, interaction),
    );
    if (page.kind !== "ok") {
      return page;
    }
    people.push(...page.data.items);
    cursor = page.data.next_cursor;
    if (cursor === null) {
      return { kind: "ok", data: people };
    }
  }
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

// KX-08: the destination and the revisions that the board showed, nothing else. Packet 044
// (KX-04, DEC-27): a drag to another column adds its drop position on the project board.
export function moveTask(
  card: TaskCard,
  status: WorkflowState,
  csrfToken: string,
  drop?: Placement,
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
      ...(drop === undefined ? {} : { drop: { board: "project", ...drop } }),
    },
  });
}
