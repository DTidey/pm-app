// Packet 019: the task detail, the general update, the assignees and the activity (KX-07).
// Packet 043: the project-link change and its options (AC-15).
// Packet 077 (spec 065 section b, AT-105): the options hold the preview and a token for each
// choice. The move sends the token of the confirmed preview.
import { type ApiResult, type Interaction, currentSession, requestJson } from "./api";
import type { Person } from "./boardApi";
import type { FieldChangeState } from "./fieldsApi";
import type { ArchiveLabel, Visibility, WorkflowState } from "./labels";

export interface TaskDetail {
  id: string;
  display_id: string;
  title: string;
  description: string | null;
  status: WorkflowState;
  archived: boolean;
  // Packet 157 (D-06): `archived`, `project_archived` or both. The server always sends it.
  // Optional here, so the task fixtures of earlier packets stay valid.
  archive_labels?: ArchiveLabel[];
  project: { id: string; display_id: string; name: string } | null;
  team: { id: string; name: string };
  assignees: Person[];
  detail_revision: number;
  workflow_revision: number;
  scope_revision: number;
  // Packet 030 (DEC-45.9, RT-03): rises with every change of the task, in commit order. An open
  // editor compares it with its base. `If-Match` stays on `detail_revision`.
  change_revision: number;
  // The actor of the latest committed change ("Changed by <name>").
  updated_by: Person;
  // Packet 086 (CF-06, KX-07): the active fields of the task with their values. The server always
  // sends it. Optional here, so the task fixtures of earlier packets stay valid.
  custom_fields?: FieldValue[];
}

// Packet 086: one active custom field of a task. `value` is the stored value (option IDs for the
// select types), or null when the task has no value. The task page shows them from I3-15 on.
export interface FieldValue {
  field_id: string;
  key: string;
  tier: "organisation" | "project";
  label: string;
  help_text: string | null;
  type: string;
  settings: Record<string, unknown>;
  display_order: number;
  value: unknown;
  // Packet 094 (CF-16, CF-08): the stored people of a person field, with the current name and
  // `active: false` for a suspended user. Null for the other types. Optional for older fixtures.
  people?: FieldPerson[] | null;
  // Packet 117 (spec 065 section g): the state of an active CF-10 change of the field, else null.
  // Optional for older fixtures.
  change_state?: FieldChangeState | null;
}

// Packet 094: one stored person of a person field.
export interface FieldPerson {
  id: string;
  name: string;
  active: boolean;
}

// Packet 086 (CF-12): one field of a value change. `values_shown` is false for a retired field
// and for long text. Select values hold the current option labels.
export interface ValueItem {
  key: string;
  label: string;
  values_shown: boolean;
  before: unknown;
  after: unknown;
}

// Only the fields that change. The edit form sends no project field: the project-link control
// uses its own endpoint (packet 043).
export interface TaskUpdateBody {
  title?: string;
  description?: string | null;
  team_id?: string;
  // Packet 100: the custom field values to set, by key. Null clears a key (packet 086).
  custom_values?: Record<string, unknown>;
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
    | { action: "task.project_changed"; from_project: ProjectLabel | null; to_project: ProjectLabel | null }
    | { action: "task.assignee_added" | "task.assignee_removed"; assignee: Person }
    // Packet 087: a bulk assignee replacement (spec 065 section e).
    | { action: "task.assignee_replaced"; removed_assignee: Person; added_assignee: Person }
    // Packet 077: a new comment. The entry holds no text (NT-02).
    | { action: "task.comment_added" }
    // Packet 157 (ACT-01): a task archive or restore. No other data.
    | { action: "task.archived" | "task.restored" }
    // Packet 086 (CF-12, CF-17): value changes, and the values that a project move removed.
    | { action: "task.custom_values_changed"; changes: ValueItem[] }
    | { action: "task.custom_values_removed"; project: ProjectLabel }
  );

// Packet 077 (AC-09, AT-29): one comment as the reader may see it. A hidden comment has a null
// body for every reader of a preview. `edited_at` is the "Edited" marker (CO-01).
export interface TaskComment {
  id: string;
  task_id: string;
  author: Person;
  created_at: string;
  edited_at: string | null;
  hidden: boolean;
  body: string | null;
  revision: number;
  moderation: { hidden_at: string; hidden_by: Person } | null;
}

// Packet 043: a project that the actor can move the task into, and who reads the task there.
export interface LinkDestination {
  project: { id: string; display_id: string; name: string };
  visibility: Visibility;
  // Null when the owner reads no task there (suspended, or not a Contributor).
  owner: Person | null;
  people: Person[];
  teams: { id: string; name: string }[];
  // Packet 077: the token of the preview with this destination.
  preview_token: string;
}

// Packet 043 (KX-07): the choices of the actor. `team` is the team whose Contributor members read
// operational work, or null for a retired team (administrators only).
export interface ProjectLinkOptions {
  team: { id: string; name: string } | null;
  detach: boolean;
  destinations: LinkDestination[];
  total: number;
  // Packet 077 (AT-105): the token of the move to operational work, the preview text of the task
  // and the comments that become visible (oldest first, at most 200 of `comment_total`).
  detach_preview_token: string | null;
  detail_revision: number;
  description: string | null;
  comments: TaskComment[];
  comment_total: number;
  // Round 2: null when `comments` holds every comment. Otherwise the cursor of the next page.
  comments_next_cursor: string | null;
  // Packet 086 (CF-17): the fields of the current project whose values every move removes. The
  // server always sends it. Optional here, so the fixtures of earlier packets stay valid.
  removed_fields?: { key: string; label: string }[];
}

// Packet 077 round 2: a next page of the preview comments.
export interface PreviewCommentPage {
  items: TaskComment[];
  total: number;
  next_cursor: string | null;
}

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

// Packet 044 round 5: the board passes the abort signal of its view reads.
export function getTask(
  taskId: string,
  interaction: Interaction,
  signal?: AbortSignal,
): Promise<ApiResult<TaskDetail>> {
  const path = taskPath(taskId);
  return path === null ? failed() : requestJson<TaskDetail>(path, { interaction, signal });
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

export function getProjectLinkOptions(
  taskId: string,
  interaction: Interaction,
): Promise<ApiResult<ProjectLinkOptions>> {
  const path = taskPath(taskId, "/project-link-options");
  return path === null ? failed() : requestJson<ProjectLinkOptions>(path, { interaction });
}

// Packet 077 round 2 (AT-105): the next page of the preview comments. `409 link_preview_changed`
// when the task text or the discussion changed since the preview.
export function getPreviewComments(
  taskId: string,
  cursor: string,
  interaction: Interaction,
): Promise<ApiResult<PreviewCommentPage>> {
  const path = taskPath(taskId, `/project-link-comments?limit=200&cursor=${encodeURIComponent(cursor)}`);
  return path === null ? failed() : requestJson<PreviewCommentPage>(path, { interaction });
}

// Packet 043 (AC-15, CON-01): null moves the task to operational work. `revision` is the detail
// revision that the user saw, sent in `If-Match`. Packet 077: `previewToken` is the token of the
// preview that the user confirmed (409 `link_preview_changed` when it no longer matches).
export function linkProject(
  taskId: string,
  revision: number,
  projectId: string | null,
  previewToken: string,
  csrfToken: string,
): Promise<ApiResult<TaskDetail>> {
  const path = taskPath(taskId, "/project-link");
  if (path === null) {
    return failed();
  }
  return requestJson<TaskDetail>(path, {
    interaction: "user",
    method: "POST",
    csrfToken,
    ifMatch: revision,
    body: { project_id: projectId, preview_token: previewToken },
  });
}

// Packet 157 (AC-14, CON-01): archive or restore the task. `scopeRevision` is the scope revision
// that the user saw, sent in `If-Match`. The answer is the task detail.
export function changeArchive(
  taskId: string,
  scopeRevision: number,
  archive: boolean,
  csrfToken: string,
): Promise<ApiResult<TaskDetail>> {
  const path = taskPath(taskId, archive ? "/archive" : "/restore");
  if (path === null) {
    return failed();
  }
  return requestJson<TaskDetail>(path, {
    interaction: "user",
    method: "POST",
    csrfToken,
    ifMatch: scopeRevision,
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
  // Packet 051 round 2: every page belongs to the session of the first page.
  const session = currentSession();
  let cursor: string | undefined;
  for (;;) {
    const path = taskPath(taskId, `/assignee-candidates${withCursor(200, cursor)}`);
    if (path === null) {
      return { kind: "failed" };
    }
    const page = await guard(() => requestJson<Page<Person>>(path, { interaction, session }));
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

// Packet 157 (D-06): the task flag or the project flag. LIF-02 refuses every write except archive,
// restore and moderation then.
export function effectivelyArchived(task: TaskDetail): boolean {
  return task.archived || (task.archive_labels?.includes("project_archived") ?? false);
}

export function personName(person: Person): string {
  return person.name === "" ? "Unnamed user" : person.name;
}
