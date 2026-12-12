// Packet 013: the project routes of packets 008 and 012.
import { type ApiResult, type Interaction, requestJson } from "./api";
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
