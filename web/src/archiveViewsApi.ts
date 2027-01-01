// Packet 167 (I4-13, spec 147 section e): the archived task lists (D-06 Archived only, DEC-62.6)
// and the task counts of a project in an archive scope (DEC-62.7).
import { type ApiResult, type Interaction, requestJson } from "./api";
import type { ArchiveLabel, WorkflowState } from "./labels";
import type { ProjectDetail, ProjectPage } from "./projectsApi";

// D-06: the three archive scopes of the project list and the project page.
export type ArchiveScope = "unarchived_only" | "include_archived" | "archived_only";
export const ARCHIVE_SCOPES: ArchiveScope[] = ["unarchived_only", "include_archived", "archived_only"];
export const ARCHIVE_SCOPE_LABELS: Record<ArchiveScope, string> = {
  unarchived_only: "Unarchived only",
  include_archived: "Include archived",
  archived_only: "Archived only",
};

export function isArchiveScope(value: string): value is ArchiveScope {
  return (ARCHIVE_SCOPES as string[]).includes(value);
}

export interface ArchivedTask {
  id: string;
  display_id: string;
  title: string;
  status: WorkflowState;
  team: { id: string; name: string };
  project: { id: string; display_id: string; name: string } | null;
  archive_labels: ArchiveLabel[];
  // CON-01: the `If-Match` value of a restore.
  scope_revision: number;
  // AC-14, AC-17, LIF-02: the task has its own archive flag and the reader can restore it.
  can_restore: boolean;
}

export interface ArchivedTaskPage {
  items: ArchivedTask[];
  total: number;
  next_cursor: string | null;
}

export type ArchiveEntry = "projects" | "teams";

export function getArchivedTasks(
  entry: ArchiveEntry,
  id: string,
  cursor: string | null,
  interaction: Interaction,
): Promise<ApiResult<ArchivedTaskPage>> {
  const query = ["limit=50"];
  if (cursor !== null) {
    query.push(`cursor=${encodeURIComponent(cursor)}`);
  }
  const path = `/api/v1/${entry}/${encodeURIComponent(id)}/archived-tasks?${query.join("&")}`;
  return requestJson<ArchivedTaskPage>(path, { interaction });
}

// The project list in a scope. Unarchived only sends no parameter, as before.
export function listProjectsInScope(scope: ArchiveScope, interaction: Interaction): Promise<ApiResult<ProjectPage>> {
  const extra = scope === "unarchived_only" ? "" : `&archive_scope=${scope}`;
  return requestJson<ProjectPage>(`/api/v1/projects?limit=200${extra}`, { interaction });
}

// One project with its counts in a scope, for the scope choice of the project page.
export function getProjectInScope(
  projectId: string,
  scope: ArchiveScope,
  interaction: Interaction,
): Promise<ApiResult<ProjectDetail>> {
  const path = `/api/v1/projects/${encodeURIComponent(projectId)}?archive_scope=${scope}`;
  return requestJson<ProjectDetail>(path, { interaction });
}
