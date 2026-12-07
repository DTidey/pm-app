// Packet 019: the task detail, the general update, the assignees and the activity (KX-07).
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { Person } from "./boardApi";
import type { WorkflowState } from "./labels";

export interface TaskDetail {
  id: string;
  display_id: string;
  title: string;
  description: string | null;
  status: WorkflowState;
  archived: boolean;
  project: { id: string; display_id: string; name: string } | null;
  team: { id: string; name: string };
  assignees: Person[];
  detail_revision: number;
  workflow_revision: number;
  scope_revision: number;
}

// Only the fields that change. No project field: a project-link change is not built (AC-15).
export interface TaskUpdateBody {
  title?: string;
  description?: string | null;
  team_id?: string;
}

// A team or a project that the reader cannot read now has null fields (ACT-01 redaction).
export interface TeamLabel {
  id: string | null;
  name: string | null;
}

export interface ProjectLabel {
  id: string | null;
  display_id: string | null;
  name: string | null;
}

interface EntryBase {
  id: string;
  occurred_at: string;
  actor: Person;
}

export type ActivityEntry = EntryBase &
  (
    | { action: "task.created"; state: WorkflowState; team: TeamLabel; project: ProjectLabel | null }
    | { action: "task.workflow_changed"; from_state: WorkflowState; to_state: WorkflowState }
    | { action: "task.edited"; fields: ("title" | "description")[] }
    | { action: "task.team_changed"; from_team: TeamLabel; to_team: TeamLabel }
    | { action: "task.assignee_added" | "task.assignee_removed"; assignee: Person }
  );

export interface Page<T> {
  items: T[];
  total: number;
  next_cursor: string | null;
}

// A task ID that `encodeURIComponent` cannot encode (an unpaired surrogate) is a failure, not an
// exception (packet 013 rule).
function taskPath(taskId: string, suffix = ""): string | null {
  try {
    return `/api/v1/tasks/${encodeURIComponent(taskId)}${suffix}`;
  } catch {
    return null;
  }
}

function failed<T>(): Promise<ApiResult<T>> {
  return Promise.resolve({ kind: "failed" });
}

export function getTask(taskId: string, interaction: Interaction): Promise<ApiResult<TaskDetail>> {
  const path = taskPath(taskId);
  return path === null ? failed() : requestJson<TaskDetail>(path, { interaction });
}

export function updateTask(
  taskId: string,
  revision: number,
  body: TaskUpdateBody,
  csrfToken: string,
): Promise<ApiResult<TaskDetail>> {
  const path = taskPath(taskId);
  if (path === null) {
    return failed();
  }
  return requestJson<TaskDetail>(path, {
    interaction: "user",
    method: "PATCH",
    csrfToken,
    ifMatch: revision,
    body,
  });
}

export function addAssignee(
  taskId: string,
  userId: string,
  csrfToken: string,
): Promise<ApiResult<TaskDetail>> {
  const path = taskPath(taskId, "/assignees");
  if (path === null) {
    return failed();
  }
  return requestJson<TaskDetail>(path, {
    interaction: "user",
    method: "POST",
    csrfToken,
    body: { user_id: userId },
  });
}

export function removeAssignee(
  taskId: string,
  userId: string,
  csrfToken: string,
): Promise<ApiResult<TaskDetail>> {
  let path: string | null;
  try {
    path = taskPath(taskId, `/assignees/${encodeURIComponent(userId)}`);
  } catch {
    path = null;
  }
  if (path === null) {
    return failed();
  }
  return requestJson<TaskDetail>(path, { interaction: "user", method: "DELETE", csrfToken });
}

function withCursor(limit: number, cursor: string | undefined): string {
  return cursor === undefined ? `?limit=${limit}` : `?limit=${limit}&cursor=${encodeURIComponent(cursor)}`;
}

export function getActivity(
  taskId: string,
  cursor: string | undefined,
  interaction: Interaction,
): Promise<ApiResult<Page<ActivityEntry>>> {
  const path = taskPath(taskId, `/activity${withCursor(50, cursor)}`);
  return path === null ? failed() : requestJson<Page<ActivityEntry>>(path, { interaction });
}

type Guard = <T>(call: () => Promise<ApiResult<T>>) => Promise<ApiResult<T> | null>;

// Every eligible person, page after page (200 each). The list is short: the people of the
// organisation who can read the task. Review round 1: every page request goes through `guard`
// (the page rule). Null means that the page closed, and then no further page is requested.
export async function getCandidates(
  taskId: string,
  interaction: Interaction,
  guard: Guard,
): Promise<ApiResult<Person[]> | null> {
  const people: Person[] = [];
  let cursor: string | undefined;
  for (;;) {
    const path = taskPath(taskId, `/assignee-candidates${withCursor(200, cursor)}`);
    if (path === null) {
      return { kind: "failed" };
    }
    const page = await guard(() => requestJson<Page<Person>>(path, { interaction }));
    if (page === null || page.kind !== "ok") {
      return page;
    }
    people.push(...page.data.items);
    if (page.data.next_cursor === null) {
      return { kind: "ok", data: people };
    }
    cursor = page.data.next_cursor;
  }
}

// A task detail of the server, for example the `current` record of a 409 body.
export function isTaskDetail(value: unknown, taskId: string): value is TaskDetail {
  if (typeof value !== "object" || value === null) {
    return false;
  }
  const record = value as Partial<TaskDetail>;
  return record.id === taskId && typeof record.detail_revision === "number";
}

export function personName(person: Person): string {
  return person.name === "" ? "Unnamed user" : person.name;
}
