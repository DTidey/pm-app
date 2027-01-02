// Packet 013: the project routes of packets 008 and 012.
import type { GrantView } from "./accessApi";
import { type ApiResult, type Interaction, currentSession, inSession, requestJson } from "./api";
import type { LifecycleStatus, Priority, RagRating, Visibility } from "./labels";
import type { RecordFieldValue } from "./RecordFields";

// The API maximum page size (ARCHITECTURE.md 10.2). Load more waits for Increment 2.
export const PROJECT_PAGE_LIMIT = 200;

export interface TaskCounts {
  todo: number;
  in_progress: number;
  blocked: number;
  done: number;
}

export interface Project {
  id: string;
  display_id: string;
  name: string;
  lifecycle_status: LifecycleStatus;
  task_counts: TaskCounts;
  // Packet 167 (D-06): shown as "Project archived" under the other scopes. Optional for fixtures.
  archived?: boolean;
  // Packet 168 (AT-76): the readable organisation project fields with their values. Optional for
  // older fixtures.
  custom_values?: RecordFieldValue[];
}

export interface ProjectPage {
  items: Project[];
  total: number;
  next_cursor?: string | null;
}

export interface ProjectCreateBody {
  name: string;
  description?: string;
  start_date?: string;
  target_date?: string;
  priority: Priority;
  visibility: Visibility;
  // Packet 154 (PR-02, PR-05): an optional first rating with its reason, both or neither.
  rag?: Exclude<RagRating, "not_rated">;
  rag_reason?: string;
  // Packet 172 (CF-05): the values of the organisation project fields, by key.
  custom_values?: Record<string, unknown>;
}

export function listProjects(interaction: Interaction): Promise<ApiResult<ProjectPage>> {
  return requestJson<ProjectPage>(`/api/v1/projects?limit=${PROJECT_PAGE_LIMIT}`, { interaction });
}

// Packet 076 (KX-06, AC-06, LIF-01, LIF-02): the projects where the actor can create a task. These
// are the unarchived projects that the actor can see, in an open lifecycle status. The server
// checks the create again. Every page belongs to the session of the first page (packet 051).
const OPEN_LIFECYCLE: readonly LifecycleStatus[] = ["planned", "active", "on_hold"];

export async function listCreatableProjects(interaction: Interaction): Promise<ApiResult<Project[]>> {
  const projects: Project[] = [];
  const session = currentSession();
  let cursor: string | null = null;
  for (;;) {
    const after: string = cursor === null ? "" : `&cursor=${encodeURIComponent(cursor)}`;
    const path: string = `/api/v1/projects?limit=${PROJECT_PAGE_LIMIT}${after}`;
    const page: ApiResult<ProjectPage> = await inSession(
      session,
      (): Promise<ApiResult<ProjectPage>> => requestJson<ProjectPage>(path, { interaction }),
    );
    if (page.kind !== "ok") {
      return page;
    }
    projects.push(...page.data.items.filter((item) => OPEN_LIFECYCLE.includes(item.lifecycle_status)));
    cursor = page.data.next_cursor ?? null;
    if (cursor === null) {
      return { kind: "ok", data: projects };
    }
  }
}

// Packet 045 (KX-06): the fields of one project that the task create notes show. Every project
// reader reads them (`ProjectView`). The grant list is for the owner and administrators only.
export interface ProjectSummary {
  id: string;
  display_id: string;
  name: string;
  owner: { id: string; name: string };
  visibility: Visibility;
}

export function getProject(projectId: string, interaction: Interaction): Promise<ApiResult<ProjectSummary>> {
  return requestJson<ProjectSummary>(`/api/v1/projects/${encodeURIComponent(projectId)}`, { interaction });
}

// Creating a project is a user action (SES-01 item 3).
export function createProject(
  body: ProjectCreateBody,
  csrfToken: string,
): Promise<ApiResult<Project>> {
  return requestJson<Project>("/api/v1/projects", {
    interaction: "user",
    method: "POST",
    csrfToken,
    body,
  });
}

// Packet 152 (PR-02, AC-02, AC-10): the project page reads every field of `ProjectView`. The
// owner and administrators get `ProjectManagerView`, which adds `revision` and `grants`. The page
// shows the edit form only when the answer holds `revision` and the project is not archived.
export interface ProjectDetail extends Project {
  owner: { id: string; name: string };
  visibility: Visibility;
  archived: boolean;
  description: string | null;
  start_date: string | null;
  target_date: string | null;
  priority: Priority;
  // Packet 154 (PR-05, AC-10 note 6): the current RAG entry, for every reader.
  rag: RagView;
  // Packet 162 (02, PUB-03): the unresolved risks and issues that are not withdrawn.
  risk_count: number;
  issue_count: number;
  revision?: number;
  // Packet 165 (AC-12): the grants of the manager view, oldest first. Absent for other readers.
  grants?: GrantView[];
  // Packet 168 (spec 147 section f): the readable organisation project fields with their values.
  // Optional for older fixtures.
  custom_values?: RecordFieldValue[];
}

// Packet 154: the current RAG entry. A project that was never rated has `not_rated` and nulls.
export interface RagView {
  rating: RagRating;
  reason: string | null;
  set_at: string | null;
  set_by: { id: string; name: string } | null;
}

// Packet 154 (PR-02, DEC-62.11): the RAG reason limit, in characters (code points).
export const RAG_REASON_MAX = 500;

export interface RagChangeBody {
  rating: RagRating;
  reason: string;
}

// Packet 154: a RAG change is a user action (SES-01 item 3). `If-Match` holds the revision of the
// read. The answer is the manager view.
export function setProjectRag(
  projectId: string,
  revision: number,
  body: RagChangeBody,
  csrfToken: string,
): Promise<ApiResult<ProjectDetail>> {
  return requestJson<ProjectDetail>(`/api/v1/projects/${encodeURIComponent(projectId)}/rag`, {
    interaction: "user",
    method: "PUT",
    csrfToken,
    ifMatch: revision,
    body,
  });
}

// Packet 166 (AC-13, spec 147 section e): archive (`archive=true`) or restore the project, with
// the revision that the user saw (CON-01). The answer is the manager view.
export function changeProjectArchive(
  projectId: string,
  revision: number,
  archive: boolean,
  csrfToken: string,
): Promise<ApiResult<ProjectDetail>> {
  const verb = archive ? "archive" : "restore";
  return requestJson<ProjectDetail>(`/api/v1/projects/${encodeURIComponent(projectId)}/${verb}`, {
    interaction: "user",
    method: "POST",
    csrfToken,
    ifMatch: revision,
  });
}

// Packet 154 (DEC-62.12, AC-10 note 6): the project history, for the owner and administrators.
interface HistoryEntryBase {
  id: string;
  occurred_at: string;
  actor: { id: string; name: string };
}

export type ProjectHistoryEntry =
  | (HistoryEntryBase & { action: "project.rag_changed"; rating: RagRating; reason: string })
  | (HistoryEntryBase & { action: "project.edited"; fields: string[] })
  | (HistoryEntryBase & {
      action: "project.lifecycle_changed";
      fields: string[];
      from_status: LifecycleStatus;
      to_status: LifecycleStatus;
    })
  // Packet 158 (DEC-62.12): the grant and visibility entries. The access screen comes with I4-11.
  | (HistoryEntryBase & {
      action: "project.grant_added" | "project.grant_removed";
      grantee_type: "user" | "team";
      grantee: { id: string; name: string };
    })
  | (HistoryEntryBase & {
      action: "project.visibility_changed";
      from_visibility: Visibility;
      to_visibility: Visibility;
    })
  // Packet 165 (DEC-62.12): the owner transfer, with the current names of both owners.
  | (HistoryEntryBase & {
      action: "project.owner_changed";
      from_owner: { id: string; name: string };
      to_owner: { id: string; name: string };
    })
  // Packet 166 (DEC-62.12): a project archive or restore. The entry holds the actor and the time.
  | (HistoryEntryBase & { action: "project.archived" | "project.restored" });

export interface ProjectHistoryPage {
  items: ProjectHistoryEntry[];
  total: number;
  next_cursor: string | null;
}

export function getProjectHistory(
  projectId: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<ProjectHistoryPage>> {
  const after = cursor === null ? "" : `?cursor=${encodeURIComponent(cursor)}`;
  return requestJson<ProjectHistoryPage>(`/api/v1/projects/${encodeURIComponent(projectId)}/history${after}`, {
    interaction,
  });
}

// Packet 152: the limits of `ProjectUpdate` (01-work-management section 12.1, DEC-62.11). The
// server counts characters (code points), so the form counts them in the same way.
export const PROJECT_NAME_MAX = 200;
export const PROJECT_DESCRIPTION_MAX = 20_000;

export function textLength(text: string): number {
  return [...text].length;
}

export function getProjectDetail(projectId: string, interaction: Interaction): Promise<ApiResult<ProjectDetail>> {
  return requestJson<ProjectDetail>(`/api/v1/projects/${encodeURIComponent(projectId)}`, { interaction });
}

// The named fields only. Null clears the description or a date (packet 150).
export interface ProjectUpdateBody {
  name?: string;
  description?: string | null;
  start_date?: string | null;
  target_date?: string | null;
  priority?: Priority;
  lifecycle_status?: LifecycleStatus;
  // Packet 168: the named keys only. Null clears one key.
  custom_values?: Record<string, unknown>;
}

// True when `value` is a project record of `projectId`, for example the `current` of a 409.
export function isProjectDetail(value: unknown, projectId: string): value is ProjectDetail {
  const record = value as Partial<ProjectDetail> | null;
  return typeof record === "object" && record !== null && record.id === projectId && typeof record.name === "string";
}

// Saving the edit is a user action (SES-01 item 3). `If-Match` holds the revision of the read.
export function updateProject(
  projectId: string,
  revision: number,
  body: ProjectUpdateBody,
  csrfToken: string,
): Promise<ApiResult<ProjectDetail>> {
  return requestJson<ProjectDetail>(`/api/v1/projects/${encodeURIComponent(projectId)}`, {
    interaction: "user",
    method: "PATCH",
    csrfToken,
    ifMatch: revision,
    body,
  });
}
