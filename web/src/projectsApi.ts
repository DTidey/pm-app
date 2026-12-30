// Packet 013: the project routes of packets 008 and 012.
import { type ApiResult, type Interaction, currentSession, inSession, requestJson } from "./api";
import type { LifecycleStatus, Priority, Visibility } from "./labels";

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
  revision?: number;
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
