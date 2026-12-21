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
