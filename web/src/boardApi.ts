// Packet 013: the board and task routes of packet 012. Packet 017: Sort by, Load more and the
// reorder. Packet 076: the team board read routes of packet 075 through the same functions.
import { type ApiResult, type Interaction, currentSession, inSession, requestJson } from "./api";
import { type BoardFilters, NO_FILTERS, apiFilterQuery } from "./boardFilters";
import { type BoardOrder, orderQuery } from "./boardSort";
import type { WorkflowState } from "./labels";
import type { FieldPerson } from "./taskApi";

export type DoneScope = "recent" | "all";

// Packet 076: the board that a request reads. A project board or a team board (KB-02).
export type BoardTarget = { kind: "project"; id: string } | { kind: "team"; id: string };

// Packet 076 (KX-02): the project of a team board card.
export interface ProjectRef {
  id: string;
  display_id: string;
  name: string;
}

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
  // Packet 076 (KX-02): a team board card names its project, or null for operational work. A
  // project board card has no such key.
  project?: ProjectRef | null;
  // Packet 096 (ON-03, DEC-52.9): state not Done and no stored assignee currently eligible.
  needs_active_assignee: boolean;
  // Packet 102 (CF-06, KX-02): one value for each field of the board's `card_fields`. The board
  // reads send it. Optional, so the move and reorder answers and older fixtures stay valid.
  card_values?: CardValue[];
}

// Packet 102 (CF-06): a field that the board shows on its cards. The board answer lists it once.
export interface CardField {
  field_id: string;
  key: string;
  tier: "organisation" | "project";
  label: string;
  type: string;
  settings: Record<string, unknown>;
  display_order: number;
}

// Packet 102: the value of one card field on one card. `people` holds the stored people of a
// person field, with the current name and state. Null for the other types.
export interface CardValue {
  key: string;
  value: unknown;
  people: FieldPerson[] | null;
}

// Packet 109 (packet 097, ARCHITECTURE.md 5.3): the custom fields that the board ignored, because
// they are retired, unknown or not available here, and whether the sort fell back to manual order.
export interface FieldNotice {
  keys: string[];
  sort_reset: boolean;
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
  // Packet 167 (D-06): `archived` is true for an archived project. Optional for older fixtures.
  project: { id: string; display_id: string; name: string; archived?: boolean };
  columns: BoardColumn[];
  done_window: DoneWindow;
  // Packet 102 (CF-06): the fields on the cards. Optional for older fixtures.
  card_fields?: CardField[];
  // Packet 109: the notice of packet 097. Optional for older fixtures.
  field_notice?: FieldNotice | null;
}

// Packet 076: the team board of packet 075. Its cards hold `project`.
export interface TeamBoard {
  team: { id: string; name: string };
  columns: BoardColumn[];
  done_window: DoneWindow;
  // Packet 102 (CF-06): the fields on the cards. Optional for older fixtures.
  card_fields?: CardField[];
  // Packet 109: the notice of packet 097. Optional for older fixtures.
  field_notice?: FieldNotice | null;
}

export type AnyBoard = ProjectBoard | TeamBoard;

export interface ColumnPage extends BoardColumn {
  done_window: DoneWindow | null;
  // Packet 102 (CF-06): the fields on the cards. Optional for older fixtures.
  card_fields?: CardField[];
}

// KX-10: the new neighbours in the order the user saw, or an edge of the whole column.
export type Placement = { before_id?: string; after_id?: string } | { to: "top" | "bottom" };

export interface TaskCreateBody {
  title: string;
  description?: string;
  team_id?: string;
  // Packet 076 (KX-06): absent for an operational task created from a team board.
  project_id?: string;
  // Packet 045 (KX-06): the chosen assignees. The server saves them with the task.
  assignee_ids?: string[];
  // Packet 100 (DEC-52.11): the filled "More fields" values, by key.
  custom_values?: Record<string, unknown>;
}

// Packet 024: the filter parameters follow the sort (KX-03). No filter adds nothing.
function boardQuery(done: DoneScope, order: BoardOrder, filters: BoardFilters): string {
  return [`done=${done}`, orderQuery(order), apiFilterQuery(filters)]
    .filter((part) => part !== "")
    .join("&");
}

// Packet 076: the board route of a project board or a team board.
function boardPath(target: BoardTarget): string {
  const base = target.kind === "project" ? "projects" : "teams";
  return `/api/v1/${base}/${encodeURIComponent(target.id)}/board`;
}

export function getBoard(
  target: BoardTarget,
  done: DoneScope,
  order: BoardOrder,
  interaction: Interaction,
  filters: BoardFilters = NO_FILTERS,
  signal?: AbortSignal,
): Promise<ApiResult<AnyBoard>> {
  const query = boardQuery(done, order, filters);
  return requestJson<AnyBoard>(`${boardPath(target)}?${query}`, { interaction, signal });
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
  target: BoardTarget,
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
  const path = `${boardPath(target)}/columns/${status}?${query}`;
  return requestJson<ColumnPage>(path, { interaction, signal });
}

export interface PersonPage {
  items: Person[];
  total: number;
  next_cursor: string | null;
}

// Packet 024 (KX-03): one page of the eligible people that the assignment filter offers.
// Packet 076: a team board offers the enabled Contributor and administrator members of the team.
export function getBoardPeople(
  target: BoardTarget,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<PersonPage>> {
  let path = `${boardPath(target)}/people?limit=200`;
  if (cursor !== null) {
    path += `&cursor=${encodeURIComponent(cursor)}`;
  }
  return requestJson<PersonPage>(path, { interaction });
}

// Packet 076 (KX-03, D-06): the project choices of the team board filter.
export async function getTeamBoardProjects(
  teamId: string,
  interaction: Interaction,
): Promise<ApiResult<ProjectRef[]>> {
  const path = `${boardPath({ kind: "team", id: teamId })}/projects`;
  const result = await requestJson<{ items: ProjectRef[] }>(path, { interaction });
  return result.kind === "ok" ? { kind: "ok", data: result.data.items } : result;
}

// Packet 076 (AC-18): the teams whose board the actor can open, in name order.
export async function listTeamBoards(
  interaction: Interaction,
): Promise<ApiResult<{ id: string; name: string }[]>> {
  const result = await requestJson<{ items: { id: string; name: string }[] }>("/api/v1/team-boards", {
    interaction,
  });
  return result.kind === "ok" ? { kind: "ok", data: result.data.items } : result;
}

// Packet 045 (KX-06): every page of the eligible people of the project. They are the assignee
// candidates of a new project task, whatever the team (TK-03.P).
// Packet 051 round 2: every page belongs to the session of the first page. After an account
// change, no later page goes out with the new token, and the result is a failure.
// Packet 076 (KX-06, AC-17): on a team board, the eligible people of the team are the assignee
// candidates of a new operational task. They come from the team board people route.
export async function listEligiblePeople(
  projectId: string,
  interaction: Interaction,
): Promise<ApiResult<Person[]>> {
  return allPeople({ kind: "project", id: projectId }, interaction);
}

export async function listTeamPeople(teamId: string, interaction: Interaction): Promise<ApiResult<Person[]>> {
  return allPeople({ kind: "team", id: teamId }, interaction);
}

async function allPeople(target: BoardTarget, interaction: Interaction): Promise<ApiResult<Person[]>> {
  const people: Person[] = [];
  const session = currentSession();
  let cursor: string | null = null;
  for (;;) {
    const after: string | null = cursor;
    const page: ApiResult<PersonPage> = await inSession(
      session,
      (): Promise<ApiResult<PersonPage>> => getBoardPeople(target, after, interaction),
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
// rank: the server computes it. Packet 079 (I3-03): `board` names the board of the reorder.
export function reorderTask(
  card: TaskCard,
  placement: Placement,
  csrfToken: string,
  board: BoardTarget["kind"] = "project",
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
    body: { board, column: card.status, ...placement },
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
// Packet 079 (I3-03): the drop names the board of the drag, a project board or a team board.
export function moveTask(
  card: TaskCard,
  status: WorkflowState,
  csrfToken: string,
  drop?: Placement,
  board: BoardTarget["kind"] = "project",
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
      ...(drop === undefined ? {} : { drop: { board, ...drop } }),
    },
  });
}
